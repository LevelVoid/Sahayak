from __future__ import annotations

import json
import logging
import re
from typing import Literal

from google.genai import types
from pydantic import BaseModel

from config import get_settings, get_vertex_client

logger = logging.getLogger(__name__)

CRITICAL_KEYWORDS = [
    r"\brishwat\b",
    r"\bbribe\b",
    r"\bcorruption\b",
    r"\bthreat\b",
    r"\bdhamki\b",
    r"\bsuicide\b",
    r"\batmahatya\b",
    r"\bpolice\b",
    r"\bfir\b",
    r"\bghoosh\b",
]


class EscalationResult(BaseModel):
    escalate: bool
    urgency: Literal["low", "medium", "high", "critical"]
    reason: str
    detected_language: str = "hi"


ESCALATION_PROMPT = """
Analyze this conversation transcript between an Indian citizen and the Sahayak AI assistant.
Determine if human operator escalation is required.

ESCALATION CRITERIA:
1. High distress, life threat, or suicide mentions.
2. Bribery, extortion, or corruption allegations against officials.
3. Complex grievance requiring manual administrative intervention.
4. If it is an ordinary welfare scheme discovery query, DO NOT escalate (escalate=False, urgency="low").

Respond strictly with this JSON structure:
{
  "escalate": true | false,
  "urgency": "low" | "medium" | "high" | "critical",
  "reason": "short explanation",
  "detected_language": "hi" | "en" | "ta" | "te" | "mr" | etc.
}
"""


def check_fast_path_escalation(transcript_text: str) -> EscalationResult | None:
    """Fast regex scanner for immediate critical distress or corruption terms."""
    lower_text = transcript_text.lower()
    for pattern in CRITICAL_KEYWORDS:
        if re.search(pattern, lower_text):
            return EscalationResult(
                escalate=True,
                urgency="high",
                reason=f"Fast-path trigger: matched critical term '{pattern.strip(r'\b')}'",
                detected_language="mixed",
            )
    return None


async def evaluate_escalation(transcript_text: str) -> EscalationResult:
    """Evaluates whether a call needs human supervisor escalation using Flash-Lite in asia-south1."""
    if not transcript_text.strip():
        return EscalationResult(escalate=False, urgency="low", reason="Empty transcript")

    # 1. Fast path check
    fast_result = check_fast_path_escalation(transcript_text)
    if fast_result:
        return fast_result

    # 2. Flash-Lite evaluation in asia-south1
    settings = get_settings()
    client = get_vertex_client()

    try:
        response = await client.aio.models.generate_content(
            model=settings.flash_lite_model,
            contents=[
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_text(text=ESCALATION_PROMPT),
                        types.Part.from_text(text=f"Transcript:\n{transcript_text}"),
                    ],
                )
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.0,
            ),
        )

        data = json.loads(response.text)
        return EscalationResult(**data)
    except Exception:
        logger.warning("Flash-lite escalation check failed; defaulting to non-escalation", exc_info=True)
        return EscalationResult(escalate=False, urgency="low", reason="Evaluation fallback")
