from __future__ import annotations

import json
import logging

import asyncpg

from core.state import CallSessionState

logger = logging.getLogger(__name__)


async def create_call_session(
    pool: asyncpg.Pool,
    session_id: str,
    caller_phone: str | None = None,
    channel: str = "twilio",
) -> None:
    """Inserts an initial call session row upon connection."""
    if not pool:
        return
    query = """
    INSERT INTO call_sessions (session_id, caller_phone, channel, status)
    VALUES ($1, $2, $3, 'active')
    ON CONFLICT (session_id) DO NOTHING;
    """
    try:
        async with pool.acquire() as conn:
            await conn.execute(query, session_id, caller_phone, channel)
    except Exception:
        logger.exception("Failed to insert call_session %s into database", session_id)


async def update_call_session_profile(
    pool: asyncpg.Pool,
    session_id: str,
    state: CallSessionState,
) -> None:
    """Persists extracted profile slots and matched schemes in real time during the call."""
    if not pool:
        return
    query = """
    UPDATE call_sessions
    SET
        state = $2,
        age = $3,
        annual_income = $4,
        gender = $5,
        category = $6,
        is_bpl = $7,
        need_summary = $8,
        matched_schemes = $9::jsonb,
        updated_at = NOW()
    WHERE session_id = $1;
    """
    try:
        profile = state.caller_profile
        matched_schemes_json = json.dumps(state.matched_schemes)
        async with pool.acquire() as conn:
            await conn.execute(
                query,
                session_id,
                profile.state,
                profile.age,
                profile.annual_income,
                profile.gender,
                profile.category,
                profile.is_bpl,
                state.need_summary,
                matched_schemes_json,
            )
    except Exception:
        logger.exception("Failed to update call_session %s profile in database", session_id)


async def finalize_call_session(
    pool: asyncpg.Pool,
    session_id: str,
    state: CallSessionState,
    recording_url: str | None = None,
    escalation_reason: str | None = None,
    sms_text: str | None = None,
    sms_status: str | None = None,
) -> None:
    """Persists final transcript, recording URL, escalation, SMS, and marks the session status."""
    if not pool:
        return
    query = """
    UPDATE call_sessions
    SET
        transcript = $2::jsonb,
        recording_url = COALESCE($3, recording_url),
        status = $4,
        escalation_reason = $5,
        sms_text = $6,
        sms_status = $7,
        updated_at = NOW()
    WHERE session_id = $1;
    """
    try:
        transcript_data = [
            {"role": t.role, "text": t.text, "timestamp": t.timestamp.isoformat()}
            for t in state.transcript_history
        ]
        async with pool.acquire() as conn:
            await conn.execute(
                query,
                session_id,
                json.dumps(transcript_data),
                recording_url,
                state.call_status,
                escalation_reason,
                sms_text,
                sms_status,
            )
    except Exception:
        logger.exception("Failed to finalize call_session %s in database", session_id)
