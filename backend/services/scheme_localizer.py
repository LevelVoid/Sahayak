from __future__ import annotations

import json
import logging
from typing import Any

from google.genai import types
from pydantic import BaseModel

from config import get_settings, get_vertex_client

logger = logging.getLogger(__name__)

LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "hi": "Hindi (Devanagari script, हिन्दी)",
    "mr": "Marathi (Devanagari script, मराठी)",
    "ta": "Tamil (Tamil script, தமிழ்)",
    "bn": "Bengali / Bangla (Bengali script, বাংলা)",
}


class VerifiedLocalizedScheme(BaseModel):
    slug: str
    scheme_name: str
    benefits: str
    eligibility: str
    documents: str
    application: str


class VerificationLocalizationResponse(BaseModel):
    relevant_schemes: list[VerifiedLocalizedScheme]


VERIFY_AND_TRANSLATE_PROMPT = """\
You are a strict Indian government welfare eligibility verifier and translator.
You are given a citizen's profile, their stated need, and candidate schemes retrieved from our database.

TASK 1 — STRICT RELEVANCE FILTER (ZERO WRONG INFO):
- Keep ONLY candidate schemes that genuinely match the citizen's state/All-India eligibility, occupation, age, gender, and stated need.
- REJECT schemes meant for completely different groups! For example:
  - Reject Ex-Servicemen / Armed Forces schemes (like AFFDF) unless the citizen is an ex-serviceman/defence family.
  - Reject AICTE Professor / Research Fellowships / Engineering Student schemes unless the citizen is a student, researcher, or teacher.
  - Reject Fisherfolk schemes unless the citizen is a fisherman/coastal worker.
  - Reject state-specific schemes from a different state.
- If NO candidate scheme genuinely fits the citizen's profile and need, return {"relevant_schemes": []}.

TASK 2 — NATIVE LANGUAGE TRANSLATION:
- For every kept scheme, translate `scheme_name`, `benefits`, `eligibility`, `documents`, and `application` into the requested target language cleanly and naturally for a citizen.
- Keep `slug` EXACTLY unchanged from the candidate input.
- Keep `benefits` concise (1-2 clear sentences), `eligibility` concise (1 sentence), `documents` as a short period-separated list, and `application` as concise actionable steps.
- Never invent new schemes or benefits not present in the candidate text.
"""


async def verify_and_localize_schemes(
    profile_summary: dict[str, Any],
    need_summary: str,
    candidate_schemes: list[dict[str, Any]],
    target_language: str = "en",
) -> list[dict[str, Any]]:
    """Filters irrelevant candidates and translates surviving schemes into target_language."""
    if not candidate_schemes:
        return []

    lang_code = target_language if target_language in LANGUAGE_NAMES else "en"
    lang_label = LANGUAGE_NAMES[lang_code]
    settings = get_settings()
    client = get_vertex_client()

    compact_candidates = [
        {
            "slug": s.get("slug", ""),
            "scheme_name": s.get("scheme_name", ""),
            "level": s.get("level", ""),
            "state": s.get("state"),
            "benefits": (s.get("benefits") or "")[:500],
            "eligibility": (s.get("eligibility") or "")[:500],
            "documents": (s.get("documents") or "")[:350],
            "application": (s.get("application") or "")[:350],
        }
        for s in candidate_schemes
    ]

    user_payload = {
        "target_language_code": lang_code,
        "target_language": lang_label,
        "citizen_profile": profile_summary,
        "citizen_need": need_summary,
        "candidates": compact_candidates,
    }

    by_slug = {s["slug"]: s for s in candidate_schemes if s.get("slug")}

    try:
        response = await client.aio.models.generate_content(
            model=settings.flash_lite_model,
            contents=[
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_text(text=VERIFY_AND_TRANSLATE_PROMPT),
                        types.Part.from_text(text=json.dumps(user_payload, ensure_ascii=False)),
                    ],
                )
            ],
            config=types.GenerateContentConfig(
                temperature=0.0,
                response_mime_type="application/json",
                response_schema=VerificationLocalizationResponse,
            ),
        )

        if response.parsed is not None and isinstance(
            response.parsed, VerificationLocalizationResponse
        ):
            parsed = response.parsed
        else:
            parsed = VerificationLocalizationResponse.model_validate_json(
                response.text or '{"relevant_schemes": []}'
            )

        verified: list[dict[str, Any]] = []
        for item in parsed.relevant_schemes:
            orig = by_slug.get(item.slug)
            if not orig:
                continue
            verified.append(
                {
                    **orig,
                    "scheme_name": item.scheme_name,
                    "benefits": item.benefits,
                    "eligibility": item.eligibility,
                    "documents": item.documents,
                    "application": item.application,
                }
            )
        return verified[:3]
    except Exception:
        logger.warning(
            "Flash-lite verify_and_localize_schemes failed; returning raw candidates",
            exc_info=True,
        )
        return candidate_schemes[:3]
