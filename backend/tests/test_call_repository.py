from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from core.state import CallSessionState
from db.call_repository import (
    create_call_session,
    finalize_call_session,
    update_call_session_profile,
)


@pytest.mark.asyncio
async def test_call_repository_lifecycle():
    mock_conn = AsyncMock()
    mock_pool = MagicMock()
    mock_ctx = AsyncMock()
    mock_ctx.__aenter__.return_value = mock_conn
    mock_pool.acquire.return_value = mock_ctx

    # 1. Test create_call_session
    await create_call_session(mock_pool, "call_123", "+919876543210", channel="twilio")
    assert mock_conn.execute.await_count == 1
    call_args = mock_conn.execute.await_args[0]
    assert "INSERT INTO call_sessions" in call_args[0]
    assert call_args[1] == "call_123"
    assert call_args[2] == "+919876543210"

    # 2. Test update_call_session_profile
    state = CallSessionState(session_id="call_123")
    state.update_profile(state="Puducherry", age=35, is_bpl=True)
    state.need_summary = "fisherman cyclone relief"
    state.matched_schemes = [{"slug": "ira-wrflsncs"}]

    await update_call_session_profile(mock_pool, "call_123", state)
    assert mock_conn.execute.await_count == 2
    update_args = mock_conn.execute.await_args[0]
    assert "UPDATE call_sessions" in update_args[0]
    assert update_args[2] == "Puducherry"
    assert update_args[3] == 35

    # 3. Test finalize_call_session
    state.append_transcript("user", "Namaste")
    state.append_transcript("model", "Namaste, how can I help?")
    state.call_status = "completed"

    await finalize_call_session(
        mock_pool, "call_123", state, recording_url="gs://bucket/rec.wav"
    )
    assert mock_conn.execute.await_count == 3
    final_args = mock_conn.execute.await_args[0]
    assert "recording_url = COALESCE($3, recording_url)" in final_args[0]
    assert final_args[3] == "gs://bucket/rec.wav"
    assert final_args[4] == "completed"
