from __future__ import annotations

import asyncio
import base64
import json
import logging
from typing import Any

import asyncpg
from fastapi import WebSocket, WebSocketDisconnect

from adapters.audio_utils import pcm24k_to_ulaw8k, ulaw8k_to_pcm16k
from core.voice_session import VoiceSession
from db.call_repository import create_call_session, finalize_call_session
from services.storage import upload_call_recording

logger = logging.getLogger(__name__)


class TwilioMediaStreamHandler:
    """Handles real-time bi-directional audio streaming between Twilio and Gemini 3.8 Live."""

    def __init__(self, websocket: WebSocket, db_pool: asyncpg.Pool) -> None:
        self.websocket = websocket
        self.db_pool = db_pool
        self.stream_sid: str = ""
        self.call_sid: str = ""
        self.caller_number: str = ""
        self.voice_session: VoiceSession | None = None
        self.inbound_audio_buffer: bytearray = bytearray()
        self._is_active = False

    async def handle(self) -> None:
        await self.websocket.accept()
        self._is_active = True
        logger.info("Twilio WebSocket client connected")

        try:
            # First message from Twilio should be 'connected' or 'start'
            async for raw_message in self.websocket.iter_text():
                message: dict[str, Any] = json.loads(raw_message)
                event = message.get("event")

                if event == "connected":
                    logger.info("Twilio Media Stream protocol handshake completed")

                elif event == "start":
                    start_data = message.get("start", {})
                    self.stream_sid = message.get("streamSid") or start_data.get("streamSid", "")
                    self.call_sid = start_data.get("callSid", "")
                    custom_params = start_data.get("customParameters", {})
                    self.caller_number = custom_params.get("from") or start_data.get("from", "")

                    logger.info(
                        "Starting call stream: call_sid=%s, stream_sid=%s, from=%s",
                        self.call_sid,
                        self.stream_sid,
                        self.caller_number,
                    )

                    # Initialize the Gemini 3.8 Live Voice Session
                    self.voice_session = VoiceSession(
                        session_id=self.call_sid or self.stream_sid,
                        db_pool=self.db_pool,
                        on_barge_in=self._on_barge_in,
                    )
                    # Persist new call row into database
                    if self.db_pool:
                        asyncio.create_task(
                            create_call_session(
                                self.db_pool,
                                self.call_sid or self.stream_sid,
                                self.caller_number,
                                channel="twilio",
                            )
                        )
                    await self.voice_session.start()

                    # Start background loop to stream outbound audio from Gemini Live back to Twilio
                    asyncio.create_task(self._stream_model_audio_to_twilio())

                elif event == "media":
                    # Inbound audio chunk from citizen via Twilio
                    media_payload = message.get("media", {})
                    base64_payload = media_payload.get("payload", "")
                    if base64_payload and self.voice_session:
                        ulaw_bytes = base64.b64decode(base64_payload)
                        pcm16k_bytes = ulaw8k_to_pcm16k(ulaw_bytes)
                        # Record audio for auditing/GCS
                        self.inbound_audio_buffer.extend(pcm16k_bytes)
                        # Forward to Gemini 3.8 Live
                        await self.voice_session.send_audio_chunk(pcm16k_bytes)

                elif event == "stop":
                    logger.info("Twilio Media Stream stopped for call_sid=%s", self.call_sid)
                    break

        except WebSocketDisconnect:
            logger.info("Twilio WebSocket disconnected for call_sid=%s", self.call_sid)
        except Exception:
            logger.exception("Error handling Twilio Media Stream")
        finally:
            await self._cleanup()

    def _on_barge_in(self) -> None:
        """Triggered when Gemini detects the citizen speaking while the AI is talking.

        Sends an instant 'clear' event to Twilio to purge the citizen's phone buffer.
        """
        if self._is_active and self.stream_sid:
            clear_event = json.dumps({"event": "clear", "streamSid": self.stream_sid})
            asyncio.create_task(self._safe_send_text(clear_event))
            logger.info("Barge-in triggered: sent clear event to Twilio for stream_sid=%s", self.stream_sid)

    async def _safe_send_text(self, text: str) -> None:
        try:
            if self._is_active:
                await self.websocket.send_text(text)
        except Exception:
            logger.debug("Failed to send text to Twilio WebSocket", exc_info=True)

    async def _stream_model_audio_to_twilio(self) -> None:
        """Listens for audio events from Gemini Live, converts 24kHz PCM to 8kHz mu-law, and sends to Twilio."""
        if not self.voice_session:
            return

        try:
            async for event in self.voice_session.receive_events():
                event_type = event.get("type")
                if event_type == "audio" and self._is_active and self.stream_sid:
                    pcm24k_bytes = event.get("data", b"")
                    if pcm24k_bytes:
                        ulaw_bytes = pcm24k_to_ulaw8k(pcm24k_bytes)
                        base64_audio = base64.b64encode(ulaw_bytes).decode("ascii")
                        media_message = json.dumps(
                            {
                                "event": "media",
                                "streamSid": self.stream_sid,
                                "media": {"payload": base64_audio},
                            }
                        )
                        await self._safe_send_text(media_message)

        except asyncio.CancelledError:
            pass
        except Exception:
            logger.exception("Error streaming model audio to Twilio")

    async def _cleanup(self) -> None:
        """Closes VoiceSession, uploads WAV recording to GCS, and finalizes call record in DB."""
        self._is_active = False
        recording_url: str | None = None
        session_id = self.call_sid or self.stream_sid or "unknown"

        if self.inbound_audio_buffer:
            recording_url = await upload_call_recording(
                session_id, bytes(self.inbound_audio_buffer)
            )

        if self.voice_session:
            await self.voice_session.close()
            if self.db_pool:
                await finalize_call_session(
                    self.db_pool,
                    session_id,
                    self.voice_session.state,
                    recording_url=recording_url,
                )
