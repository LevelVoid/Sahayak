from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

from core.state import CallSessionState
from main import app
from services.escalation import EscalationResult


def test_mobile_ws_lifecycle_audio_and_events() -> None:
    app.state.db_pool = None

    async def fake_receive_events():
        yield {"type": "transcript", "role": "model", "text": "Namaste! Main Sahayak hoon."}
        yield {"type": "audio", "data": b"\x01\x02" * 160}
        yield {
            "type": "tool_call",
            "name": "check_scheme_eligibility",
            "args": {"state": "Puducherry", "age": 35},
            "result": {
                "status": "matched",
                "count": 1,
                "schemes": [{"slug": "ira-wrflsncs", "scheme_name": "Fishermen Relief"}],
            },
        }

    mock_session = MagicMock()
    mock_session.state = CallSessionState(session_id="mob-test")
    mock_session.start = AsyncMock()
    mock_session.send_audio_chunk = AsyncMock()
    mock_session.send_text_turn = AsyncMock()
    mock_session.close = AsyncMock()
    mock_session.receive_events = fake_receive_events

    with (
        patch("adapters.mobile_ws.VoiceSession", return_value=mock_session),
        patch("adapters.mobile_ws.upload_call_recording", new=AsyncMock(return_value=None)),
        patch(
            "adapters.mobile_ws.evaluate_escalation",
            new=AsyncMock(
                return_value=EscalationResult(escalate=False, urgency="low", reason="ok")
            ),
        ),
    ):
        client = TestClient(app)
        with client.websocket_connect("/ws/mobile?lang=hi&greet=0") as ws:
            ready = ws.receive_json()
            assert ready["type"] == "ready"
            assert ready["session_id"].startswith("mob-")

            # Send binary PCM16 chunk and text stop
            ws.send_bytes(b"\x00\x00" * 160)
            tx = ws.receive_json()
            assert tx["type"] == "transcript"
            audio = ws.receive_bytes()
            assert len(audio) == 320
            prof = ws.receive_json()
            assert prof["type"] == "profile_update"
            matched = ws.receive_json()
            assert matched["type"] == "schemes_matched"
            assert matched["schemes"][0]["slug"] == "ira-wrflsncs"
            ws.send_json({"type": "stop"})

    mock_session.start.assert_awaited_once()
    mock_session.send_audio_chunk.assert_awaited_once()
    mock_session.close.assert_awaited_once()
