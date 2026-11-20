from __future__ import annotations

import json
import logging
from typing import Any

from google.genai import types
from pydantic import BaseModel
from twilio.rest import Client as TwilioClient

from config import get_settings, get_vertex_client

logger = logging.getLogger(__name__)


class SchemeSMSChecklist(BaseModel):
    sms_text: str
    language: str
    scheme_names: list[str]


SMS_PROMPT = """
You are an expert government welfare communicator for Indian citizens.
Generate a concise, actionable SMS checklist in the citizen's native language based on the matched schemes.

RULES:
1. Keep the entire SMS message under 300 characters.
2. Include: Scheme Name, Key Benefit, Office/Portal to visit, and Top 2-3 required documents.
3. Use plain, respectful native language (Hindi, Tamil, Marathi, Hinglish, etc.).
4. Do not include markdown or asterisks (clean SMS text).

Respond strictly with this JSON structure:
{
  "sms_text": "clean SMS under 300 chars",
  "language": "hi",
  "scheme_names": ["Scheme 1"]
}
"""


async def generate_sms_checklist(
    matched_schemes: list[dict[str, Any]],
    conversation_summary: str = "",
    preferred_language: str = "hi",
) -> SchemeSMSChecklist:
    """Uses gemini-3.5-flash-lite in asia-south1 to generate a native-language SMS checklist."""
    if not matched_schemes:
        return SchemeSMSChecklist(
            sms_text="Sahayak: Aapke profile ke anusaar koi scheme match nahi hui. Nazdeeki CSC kendra se sampark karein.",
            language=preferred_language,
            scheme_names=[],
        )

    settings = get_settings()
    client = get_vertex_client()

    context = {
        "schemes": [
            {
                "name": s.get("scheme_name"),
                "benefits": s.get("benefits", "")[:200],
                "documents": s.get("documents", "")[:200],
                "application": s.get("application", "")[:200],
            }
            for s in matched_schemes[:2]
        ],
        "conversation_summary": conversation_summary,
        "target_language": preferred_language,
    }

    try:
        response = await client.aio.models.generate_content(
            model=settings.flash_lite_model,
            contents=[
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_text(text=SMS_PROMPT),
                        types.Part.from_text(text=json.dumps(context)),
                    ],
                )
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
            ),
        )
        data = json.loads(response.text)
        return SchemeSMSChecklist(**data)
    except Exception:
        logger.warning("Flash-lite SMS generation failed; using deterministic fallback", exc_info=True)
        first_scheme = str(matched_schemes[0].get("scheme_name", "Yojana")) if matched_schemes else "Yojana"
        fallback_text = (
            f"Sahayak: Aapke liye '{first_scheme[:40]}' yojana uplabdh hai. "
            f"Aavedan aur dastavej jankari ke liye nazdeeki CSC ya block office jayein."
        )
        return SchemeSMSChecklist(
            sms_text=fallback_text,
            language=preferred_language,
            scheme_names=[first_scheme],
        )


def send_twilio_sms(to_phone: str, body: str) -> str | None:
    """Sends SMS via Twilio Programmable SMS client."""
    settings = get_settings()
    if not (settings.twilio_account_sid and settings.twilio_auth_token and settings.twilio_phone_number):
        logger.warning("Twilio credentials not configured; skipping SMS dispatch to %s", to_phone)
        return None

    try:
        twilio_client = TwilioClient(settings.twilio_account_sid, settings.twilio_auth_token)
        message = twilio_client.messages.create(
            body=body,
            from_=settings.twilio_phone_number,
            to=to_phone,
        )
        logger.info("Sent Twilio SMS to %s, sid=%s", to_phone, message.sid)
        return message.sid
    except Exception:
        logger.exception("Failed to send Twilio SMS to %s", to_phone)
        return None
