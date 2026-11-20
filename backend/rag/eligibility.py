from __future__ import annotations

from typing import Any

import asyncpg
from google.genai import types
from pydantic import BaseModel

from config import get_embedding_client, get_settings

HYBRID_ELIGIBILITY_SQL = """
SELECT
    slug, scheme_name, level, state, benefits, eligibility,
    application, documents,
    1 - (embedding <=> $1::vector) AS similarity
FROM schemes
WHERE target_audience = 'individual'
  AND (level = 'Central' OR LOWER(state) = LOWER($2))
  AND ($3::INT IS NULL OR min_age IS NULL OR $3 >= min_age)
  AND ($3::INT IS NULL OR max_age IS NULL OR $3 <= max_age)
  AND ($4::INT IS NULL OR max_income IS NULL OR $4 <= max_income)
  AND ($5::TEXT IS NULL OR gender = 'all' OR LOWER(gender) = LOWER($5))
  AND ($6::TEXT IS NULL OR category = 'all' OR LOWER(category) = LOWER($6))
  AND (bpl_required = FALSE OR $7::BOOLEAN = TRUE)
ORDER BY embedding <=> $1::vector
LIMIT 3;
"""


class CallerProfile(BaseModel):
    state: str
    age: int | None = None
    annual_income: int | None = None
    gender: str | None = None       # 'male' | 'female' | 'transgender'
    category: str | None = None     # 'SC' | 'ST' | 'OBC' | 'EWS' | 'Minority' | 'General'
    is_bpl: bool = False


async def embed_need_summary(need_summary: str) -> list[float]:
    """Embed a citizen's need summary using global gemini-embedding-2 (768 dims)."""
    settings = get_settings()
    client = get_embedding_client()
    response = await client.aio.models.embed_content(
        model=settings.embedding_model,
        contents=need_summary,
        config=types.EmbedContentConfig(
            output_dimensionality=settings.embedding_dimensions,
            auto_truncate=True,
        ),
    )
    if not response.embeddings:
        raise RuntimeError("Vertex AI returned no embeddings for need_summary.")
    return list(response.embeddings[0].values)


async def query_eligible_schemes(
    pool: asyncpg.Pool,
    profile: CallerProfile,
    query_embedding: list[float],
) -> list[dict[str, Any]]:
    """Run Stage A (hard SQL WHERE) + Stage B (ScaNN cosine ranking) on AlloyDB."""
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            HYBRID_ELIGIBILITY_SQL,
            query_embedding,
            profile.state,
            profile.age,
            profile.annual_income,
            profile.gender,
            profile.category,
            profile.is_bpl,
        )

    return [
        {
            "slug": row["slug"],
            "scheme_name": row["scheme_name"],
            "level": row["level"],
            "state": row["state"],
            "benefits": row["benefits"],
            "eligibility": row["eligibility"],
            "application": row["application"],
            "documents": row["documents"],
            "similarity": float(row["similarity"]),
        }
        for row in rows
    ]


async def check_scheme_eligibility(
    pool: asyncpg.Pool,
    profile: CallerProfile,
    need_summary: str,
) -> dict[str, Any]:
    """3-Stage Hybrid RAG eligibility engine returning strictly grounded AlloyDB rows."""
    query_embedding = await embed_need_summary(need_summary)
    schemes = await query_eligible_schemes(pool, profile, query_embedding)

    if not schemes:
        return {"status": "no_match", "count": 0, "schemes": []}

    return {
        "status": "matched",
        "count": len(schemes),
        "schemes": schemes,
    }
