from __future__ import annotations

import argparse
import asyncio
import csv
import logging
import random
import re
import sys
from pathlib import Path
from typing import Any, Literal

import asyncpg
from google.genai import types
from pydantic import BaseModel

# Ensure backend/ is importable whether invoked from backend/ or repo root
REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from config import get_embedding_client, get_settings, get_vertex_client
from db.session import _normalize_dsn, close_db_pool, get_db_pool

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("etl_load_schemes")

EMBEDDING_BATCH_SIZE = 50
MAX_RETRIES = 5
BASE_BACKOFF_SECONDS = 1.5

EXTRACTION_SYSTEM_PROMPT = """\
You extract structured eligibility metadata from Indian government welfare schemes.
Return strictly valid JSON matching the requested schema.

Rules:
- state: If level is "Central", return null. If level is "State", return the normalized official \
Indian State or Union Territory name (e.g., "Puducherry", "Maharashtra", "Tamil Nadu", "Delhi"), \
removing prefixes like "State of " or "Union territory of ".
- target_audience:
  - "institution" if the direct applicant/recipient is an educational institution, college, \
university, AICTE institute, school, NGO, research body, or government organization (even if \
faculty or students benefit indirectly).
  - "business" if the direct applicant/recipient is a company, startup, MSME, enterprise, or firm.
  - "individual" if the direct applicant/recipient is an individual citizen, family, legal heir, \
student, farmer, worker, or household.
- min_age / max_age: Integer age bounds if explicitly stated in the eligibility text (including \
the required age of the beneficiary or deceased breadwinner), else null.
- max_income: Integer annual income cap in INR if explicitly stated (e.g., 2.5 lakh -> 250000), \
else null.
- gender: "female", "male", or "transgender" ONLY if restricted to that gender; otherwise "all".
- category: "SC", "ST", "OBC", "EWS", or "Minority" ONLY if restricted to that single category; \
otherwise "all".
- bpl_required: true ONLY if a Below Poverty Line (BPL) or Antyodaya card is strictly required; \
otherwise false.
"""

UPSERT_SQL = """
INSERT INTO schemes (
    slug, scheme_name, details, benefits, eligibility,
    application, documents, level, scheme_category, tags,
    state, target_audience, min_age, max_age, max_income,
    gender, category, bpl_required, embedding, updated_at
)
VALUES (
    $1, $2, $3, $4, $5,
    $6, $7, $8, $9, $10,
    $11, $12, $13, $14, $15,
    $16, $17, $18, $19, NOW()
)
ON CONFLICT (slug) DO UPDATE SET
    scheme_name     = EXCLUDED.scheme_name,
    details         = EXCLUDED.details,
    benefits        = EXCLUDED.benefits,
    eligibility     = EXCLUDED.eligibility,
    application     = EXCLUDED.application,
    documents       = EXCLUDED.documents,
    level           = EXCLUDED.level,
    scheme_category = EXCLUDED.scheme_category,
    tags            = EXCLUDED.tags,
    state           = EXCLUDED.state,
    target_audience = EXCLUDED.target_audience,
    min_age         = EXCLUDED.min_age,
    max_age         = EXCLUDED.max_age,
    max_income      = EXCLUDED.max_income,
    gender          = EXCLUDED.gender,
    category        = EXCLUDED.category,
    bpl_required    = EXCLUDED.bpl_required,
    embedding       = EXCLUDED.embedding,
    updated_at      = NOW();
"""

SCANN_INDEX_SQL = """
CREATE INDEX IF NOT EXISTS idx_schemes_embedding_scann
    ON schemes USING scann (embedding cosine)
    WITH (num_leaves = 50);
"""


class SchemeMetadata(BaseModel):
    state: str | None = None
    target_audience: Literal["individual", "institution", "business"]
    min_age: int | None = None
    max_age: int | None = None
    max_income: int | None = None
    gender: Literal["all", "male", "female", "transgender"] = "all"
    category: Literal["all", "SC", "ST", "OBC", "EWS", "Minority"] = "all"
    bpl_required: bool = False


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    cleaned = value.replace("\ufeff", "").replace("\u200b", "")
    return re.sub(r"\s+", " ", cleaned).strip()


def load_and_clean_csv(csv_path: Path, limit: int | None = None) -> list[dict[str, str]]:
    """Load CSV, drop unnamed/empty columns, clean whitespace/BOM, and deduplicate by slug."""
    rows: list[dict[str, str]] = []
    seen_slugs: set[str] = set()

    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError(f"CSV file {csv_path} has no header row.")

        valid_fields = [f for f in reader.fieldnames if f and f.strip()]

        for raw_row in reader:
            cleaned = {field: clean_text(raw_row.get(field)) for field in valid_fields}
            slug = cleaned.get("slug", "")
            if not slug or slug in seen_slugs:
                continue
            seen_slugs.add(slug)

            rows.append(
                {
                    "slug": slug,
                    "scheme_name": cleaned.get("scheme_name", ""),
                    "details": cleaned.get("details", ""),
                    "benefits": cleaned.get("benefits", ""),
                    "eligibility": cleaned.get("eligibility", ""),
                    "application": cleaned.get("application", ""),
                    "documents": cleaned.get("documents", ""),
                    "level": cleaned.get("level", "") or "Central",
                    "scheme_category": cleaned.get("schemeCategory", ""),
                    "tags": cleaned.get("tags", ""),
                }
            )
            if limit is not None and len(rows) >= limit:
                break

    return rows


async def apply_schema() -> None:
    """Apply backend/db/schema.sql idempotently before initializing pgvector pool."""
    settings = get_settings()
    schema_sql = (BACKEND_DIR / "db" / "schema.sql").read_text(encoding="utf-8")
    conn = await asyncpg.connect(dsn=_normalize_dsn(settings.database_url))
    try:
        await conn.execute(schema_sql)
    finally:
        await conn.close()


async def with_backoff(coro_factory: Any, label: str) -> Any:
    """Retry transient / 429 Vertex AI errors with exponential backoff and jitter."""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return await coro_factory()
        except Exception as exc:
            status_code = getattr(exc, "code", None)
            is_permanent_client_error = (
                isinstance(status_code, int)
                and 400 <= status_code < 500
                and status_code not in (408, 429)
            )
            if is_permanent_client_error or attempt == MAX_RETRIES:
                logger.error("Failed %s (attempt %d/%d): %s", label, attempt, MAX_RETRIES, exc)
                raise
            delay = BASE_BACKOFF_SECONDS * (2 ** (attempt - 1)) + random.uniform(0.0, 0.5)
            logger.warning(
                "Transient error on %s (attempt %d/%d): %s. Retrying in %.2fs...",
                label,
                attempt,
                MAX_RETRIES,
                exc,
                delay,
            )
            await asyncio.sleep(delay)


async def extract_metadata(
    row: dict[str, str],
    semaphore: asyncio.Semaphore,
) -> tuple[dict[str, str], SchemeMetadata]:
    """Use regional gemini-3.5-flash-lite (JSON mode, temp=0.0) to extract filter columns."""
    settings = get_settings()
    client = get_vertex_client()

    prompt = (
        f"Scheme Name: {row['scheme_name']}\n"
        f"Level: {row['level']}\n"
        f"Category: {row['scheme_category']}\n"
        f"Tags: {row['tags']}\n"
        f"Details: {row['details'][:4000]}\n"
        f"Benefits: {row['benefits'][:2000]}\n"
        f"Eligibility: {row['eligibility'][:4000]}"
    )

    async def _call() -> SchemeMetadata:
        response = await client.aio.models.generate_content(
            model=settings.flash_lite_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=EXTRACTION_SYSTEM_PROMPT,
                temperature=0.0,
                response_mime_type="application/json",
                response_schema=SchemeMetadata,
            ),
        )
        if response.parsed is not None and isinstance(response.parsed, SchemeMetadata):
            meta = response.parsed
        else:
            meta = SchemeMetadata.model_validate_json(response.text or "{}")

        if row["level"].strip().lower() == "central":
            meta.state = None
        return meta

    async with semaphore:
        metadata = await with_backoff(_call, label=f"extract:{row['slug']}")
        return row, metadata


def build_embedding_text(row: dict[str, str]) -> str:
    return (
        f"{row['scheme_name']}. "
        f"Category: {row['scheme_category']}. "
        f"Tags: {row['tags']}. "
        f"Details: {row['details']}. "
        f"Benefits: {row['benefits']}. "
        f"Eligibility: {row['eligibility']}"
    )


async def embed_batch(texts: list[str], batch_idx: int) -> list[list[float]]:
    """Embed a batch of scheme descriptions via global gemini-embedding-2 (768 dims)."""
    settings = get_settings()
    client = get_embedding_client()
    # Wrap each text in its own Content so multimodal gemini-embedding-2 returns 1 vector per item.
    contents = [types.Content(parts=[types.Part.from_text(text=t)]) for t in texts]

    async def _call() -> list[list[float]]:
        response = await client.aio.models.embed_content(
            model=settings.embedding_model,
            contents=contents,
            config=types.EmbedContentConfig(
                output_dimensionality=settings.embedding_dimensions,
                auto_truncate=True,
            ),
        )
        if not response.embeddings or len(response.embeddings) != len(texts):
            raise RuntimeError(
                f"Expected {len(texts)} embeddings, got {len(response.embeddings or [])}"
            )
        return [list(emb.values) for emb in response.embeddings]

    return await with_backoff(_call, label=f"embed:batch-{batch_idx}")


async def upsert_batch(
    pool: asyncpg.Pool,
    enriched_rows: list[tuple[dict[str, str], SchemeMetadata]],
    embeddings: list[list[float]],
) -> None:
    records = [
        (
            row["slug"],
            row["scheme_name"],
            row["details"],
            row["benefits"],
            row["eligibility"],
            row["application"] or None,
            row["documents"] or None,
            row["level"],
            row["scheme_category"] or None,
            row["tags"] or None,
            meta.state,
            meta.target_audience,
            meta.min_age,
            meta.max_age,
            meta.max_income,
            meta.gender,
            meta.category,
            meta.bpl_required,
            vec,
        )
        for (row, meta), vec in zip(enriched_rows, embeddings, strict=True)
    ]

    async with pool.acquire() as conn, conn.transaction():
        await conn.executemany(UPSERT_SQL, records)


async def run_etl(csv_path: Path, limit: int | None, concurrency: int) -> None:
    logger.info("Applying schema from %s...", BACKEND_DIR / "db" / "schema.sql")
    await apply_schema()

    rows = load_and_clean_csv(csv_path, limit=limit)
    logger.info("Loaded %d cleaned schemes from %s", len(rows), csv_path)

    pool = await get_db_pool()
    try:
        async with pool.acquire() as conn:
            existing_records = await conn.fetch("SELECT slug FROM schemes;")
        existing_slugs = {rec["slug"] for rec in existing_records}

        pending_rows = [row for row in rows if row["slug"] not in existing_slugs]
        logger.info(
            "Checkpoint: %d already in AlloyDB, %d pending processing.",
            len(rows) - len(pending_rows),
            len(pending_rows),
        )

        if pending_rows:
            semaphore = asyncio.Semaphore(concurrency)
            total_batches = (len(pending_rows) + EMBEDDING_BATCH_SIZE - 1) // EMBEDDING_BATCH_SIZE

            for batch_idx in range(total_batches):
                start = batch_idx * EMBEDDING_BATCH_SIZE
                batch_rows = pending_rows[start : start + EMBEDDING_BATCH_SIZE]
                logger.info(
                    "Processing batch %d/%d (%d rows)...",
                    batch_idx + 1,
                    total_batches,
                    len(batch_rows),
                )

                enriched = await asyncio.gather(
                    *(extract_metadata(row, semaphore) for row in batch_rows)
                )
                texts = [build_embedding_text(row) for row, _ in enriched]
                embeddings = await embed_batch(texts, batch_idx=batch_idx + 1)
                await upsert_batch(pool, list(enriched), embeddings)

                logger.info(
                    "Upserted batch %d/%d (%d rows).",
                    batch_idx + 1,
                    total_batches,
                    len(batch_rows),
                )

        async with pool.acquire() as conn:
            total_count: int = await conn.fetchval("SELECT COUNT(*) FROM schemes;")
            logger.info("Total rows in AlloyDB schemes table: %d", total_count)
            if total_count >= 50:
                logger.info("Ensuring AlloyDB ScaNN vector index exists...")
                await conn.execute(SCANN_INDEX_SQL)
                logger.info("ScaNN index ready.")
            else:
                logger.warning(
                    "Skipping ScaNN index creation: need >= 50 rows, found %d.",
                    total_count,
                )
    finally:
        await close_db_pool()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Resumable async ETL for Indian government schemes into AlloyDB."
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=Path("../data/schemes.csv"),
        help="Path to schemes CSV file (default: ../data/schemes.csv).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional max number of CSV rows to process (e.g., --limit 200).",
    )
    parser.add_argument(
        "--concurrency",
        type=int,
        default=15,
        help="Max concurrent Gemini Flash-Lite extraction calls (default: 15).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    csv_path = args.csv
    if not csv_path.exists():
        fallback = REPO_ROOT / "data" / "schemes.csv"
        if fallback.exists():
            csv_path = fallback
        else:
            raise FileNotFoundError(f"CSV not found at {csv_path} or {fallback}")

    asyncio.run(run_etl(csv_path=csv_path, limit=args.limit, concurrency=args.concurrency))


if __name__ == "__main__":
    main()
