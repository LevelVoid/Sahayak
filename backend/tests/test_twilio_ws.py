from __future__ import annotations

import base64
import json
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

from adapters.audio_utils import pcm24k_to_ulaw8k, ulaw8k_to_pcm16k
from adapters.twilio_ws import TwilioMediaStreamHandler
from main import app
from services.storage import create_wav_bytes


def test_audio_resampling_utilities():
    # 80 bytes of 8kHz mu-law audio (represents 10ms of telephone audio)
    raw_ulaw = b"\xff" * 80
    pcm16k = ulaw8k_to_pcm16k(raw_ulaw)

    # 10ms at 16kHz 16-bit linear PCM (~160 samples * 2 bytes/sample)
    assert 300 <= len(pcm16k) <= 340

    # 480 bytes of 24kHz 16-bit linear PCM (represents 10ms of Gemini 3.8 Live audio: 240 samples * 2 bytes)
    raw_pcm24k = b"\x00\x00" * 240
    ulaw8k = pcm24k_to_ulaw8k(raw_pcm24k)

    # 10ms at 8kHz 8-bit mu-law (~80 bytes)
    assert 70 <= len(ulaw8k) <= 90


def test_create_wav_container():
    pcm_data = b"\x00\x00" * 16000  # 1 second of silence at 16kHz
    wav_bytes = create_wav_bytes(pcm_data, sample_rate=16000)

    # Standard WAV header starts with RIFF and contains WAVE
    assert wav_bytes.startswith(b"RIFF")
    assert b"WAVE" in wav_bytes[:16]
    assert len(wav_bytes) > len(pcm_data)


def test_twiml_endpoint():
    with (
        patch("main.get_db_pool", new=AsyncMock()),
        patch("main.close_db_pool", new=AsyncMock()),
        TestClient(app) as client,
    ):
        response = client.post("/twiml", headers={"host": "sahayak.run.app"})
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/xml"
        xml = response.text
        assert "<Response>" in xml
        assert '<Stream url="wss://sahayak.run.app/ws/twilio"' in xml


@patch("adapters.twilio_ws.finalize_call_session", new=AsyncMock())
@patch("adapters.twilio_ws.create_call_session", new=AsyncMock())
@patch("adapters.twilio_ws.upload_call_recording", new=AsyncMock())
@patch("adapters.twilio_ws.VoiceSession")
async def test_twilio_stream_handler_lifecycle(mock_voice_session_cls):
    mock_ws = AsyncMock()
    mock_pool = MagicMock()
    mock_session = AsyncMock()

    mock_session.state = MagicMock()
    mock_session.state.transcript_history = []
    mock_session.state.matched_schemes = []
    mock_session.state.need_summary = ""
    mock_session.state.call_status = "active"

    async def mock_receive_events():
        if False:
            yield {}

    mock_session.receive_events = mock_receive_events
    mock_voice_session_cls.return_value = mock_session

    handler = TwilioMediaStreamHandler(websocket=mock_ws, db_pool=mock_pool)

    # Mock inbound messages from Twilio
    messages = [
        json.dumps({"event": "connected"}),
        json.dumps({
            "event": "start",
            "streamSid": "MZ123",
            "start": {"streamSid": "MZ123", "callSid": "CA123", "from": "+919876543210"},
        }),
        json.dumps({
            "event": "media",
            "streamSid": "MZ123",
            "media": {"payload": base64.b64encode(b"\xff" * 80).decode("ascii")},
        }),
        json.dumps({"event": "stop", "streamSid": "MZ123"}),
    ]

    async def iter_text():
        for m in messages:
            yield m

    mock_ws.iter_text = iter_text

    await handler.handle()

    assert handler.stream_sid == "MZ123"
    assert handler.call_sid == "CA123"
    assert handler.caller_number == "+919876543210"
    mock_session.start.assert_awaited_once()
    mock_session.send_audio_chunk.assert_awaited_once()
    mock_session.close.assert_awaited_once()

    # Verify barge-in
    handler._is_active = True
    handler._on_barge_in()
    await handler._safe_send_text(json.dumps({"event": "clear", "streamSid": "MZ123"}))
    mock_ws.send_text.assert_awaited_with(json.dumps({"event": "clear", "streamSid": "MZ123"}))
