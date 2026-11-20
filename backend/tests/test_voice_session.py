from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from core.state import CallSessionState
from core.voice_session import VoiceSession


def test_call_session_state_updates():
    state = CallSessionState(session_id="test-session-1")
    assert state.session_id == "test-session-1"
    assert state.call_status == "active"
    assert len(state.transcript_history) == 0

    state.append_transcript("user", "Namaste Sahayak")
    assert len(state.transcript_history) == 1
    assert state.transcript_history[0].role == "user"
    assert state.transcript_history[0].text == "Namaste Sahayak"

    state.update_profile(state="Puducherry", age=35, is_bpl=True)
    assert state.caller_profile.state == "Puducherry"
    assert state.caller_profile.age == 35
    assert state.caller_profile.is_bpl is True


@pytest.mark.asyncio
async def test_voice_session_tool_handler():
    mock_pool = AsyncMock()
    mock_result = {
        "status": "matched",
        "count": 1,
        "schemes": [
            {
                "slug": "ira-wrflsncs",
                "scheme_name": "Relief to Family of Missing Fishermen",
                "level": "State",
                "state": "Puducherry",
                "benefits": "Financial assistance of Rs. 1,50,000",
                "eligibility": "Fishermen missing for more than 1 year",
                "application": "Apply at Fisheries Department",
                "documents": "FIR copy, Family certificate",
                "similarity": 0.88,
            }
        ],
    }

    with patch("core.voice_session.check_scheme_eligibility", new=AsyncMock(return_value=mock_result)):
        session = VoiceSession(session_id="test-session-2", db_pool=mock_pool)
        args = {
            "state": "Puducherry",
            "age": 35,
            "need_summary": "missing fisherman family relief",
        }
        result = await session._handle_scheme_eligibility(args)

        assert result["status"] == "matched"
        assert result["count"] == 1
        assert result["schemes"][0]["slug"] == "ira-wrflsncs"
        assert session.state.caller_profile.state == "Puducherry"
        assert session.state.caller_profile.age == 35
        assert len(session.state.matched_schemes) == 1
        assert session.state.matched_schemes[0]["slug"] == "ira-wrflsncs"
