from __future__ import annotations

import asyncio
import base64
import json
import logging
from typing import Any

import asyncpg
from fastapi import WebSocket, WebSocketDisconnect

from adapters.audio_utils import resample_pcm16
from core.voice_session import VoiceSession
from db.call_repository import create_call_session, finalize_call_session
from services.escalation import evaluate_escalation
from services.post_call_sms import generate_sms_checklist, send_twilio_sms
from services.storage import upload_call_recording

logger = logging.getLogger(__name__)

# Exotel requires outbound PCM chunks to be multiples of 320 bytes (minimum ~3.2 KB recommended)
EXOTEL_CHUNK_ALIGN = 320
EXOTEL_TARGET_CHUNK_BYTES = 3200


class ExotelVoicebotHandler:
    """Handles bidirectional PCM16 WebSocket streaming for Exotel Voicebot Applet (AgentStream)."""

    def __init__(
        self,
        websocket: WebSocket,
        db_pool: asyncpg.Pool | None,
        sample_rate: int = 8000,
    ) -> None:
        self.websocket = websocket
        self.db_pool = db_pool
        self.sample_rate = sample_rate if sample_rate in (8000, 16000, 24000) else 8000
        self.stream_sid: str = ""
        self.call_sid: str = ""
        self.caller_number: str = ""
        self.voice_session: VoiceSession | None = None
        self.inbound_audio_buffer: bytearray = bytearray()
        self._outbound_buffer: bytearray = bytearray()
        self._is_active = False

    async def handle(self) -> None:
        await self.websocket.accept()
        self._is_active = True
        logger.info("Exotel Voicebot WebSocket connected (sample_rate=%d)", self.sample_rate)

        try:
            async for raw_message in self.websocket.iter_text():
                message: dict[str, Any] = json.loads(raw_message)
                event = message.get("event")

                if event == "connected":
                    logger.info("Exotel Voicebot handshake completed")

                elif event == "start":
                    start_data = message.get("start", {})
                    self.stream_sid = (
                        message.get("stream_sid")
                        or start_data.get("stream_sid")
                        or message.get("streamSid", "")
                    )
                    self.call_sid = start_data.get("call_sid") or start_data.get("callSid", "")
                    custom_params = start_data.get("custom_parameters", {}) or {}
                    self.caller_number = (
                        start_data.get("from")
                        or custom_params.get("from")
                        or custom_params.get("CallFrom")
                        or ""
                    )

                    logger.info(
                        "Exotel stream started: call_sid=%s stream_sid=%s from=%s rate=%d",
                        self.call_sid,
                        self.stream_sid,
                        self.caller_number,
                        self.sample_rate,
                    )

                    session_id = self.call_sid or self.stream_sid or "exotel-unknown"
                    self.voice_session = VoiceSession(
                        session_id=session_id,
                        db_pool=self.db_pool,
                        on_barge_in=self._on_barge_in,
                    )
                    if self.db_pool:
                        asyncio.create_task(
                            create_call_session(
                                self.db_pool,
                                session_id,
                                self.caller_number,
                                channel="exotel",
                            )
                        )
                    await self.voice_session.start()
                    asyncio.create_task(self._stream_model_audio_to_exotel())

                elif event == "media":
                    media_payload = message.get("media", {})
                    b64_audio = media_payload.get("payload", "")
                    if b64_audio and self.voice_session:
                        raw_pcm = base64.b64decode(b64_audio)
                        pcm16k = resample_pcm16(raw_pcm, self.sample_rate, 16000)
                        self.inbound_audio_buffer.extend(pcm16k)
                        await self.voice_session.send_audio_chunk(pcm16k)

                elif event == "stop":
                    logger.info("Exotel stream stopped for call_sid=%s", self.call_sid)
                    break

        except WebSocketDisconnect:
            logger.info("Exotel WebSocket disconnected for call_sid=%s", self.call_sid)
        except Exception:
            logger.exception("Error handling Exotel Voicebot stream")
        finally:
            await self._cleanup()

    def _on_barge_in(self) -> None:
        """Flushes buffered outbound audio and sends Exotel 'clear' event on barge-in."""
        self._outbound_buffer.clear()
        if self._is_active and self.stream_sid:
            clear_msg = json.dumps({"event": "clear", "stream_sid": self.stream_sid})
            asyncio.create_task(self._safe_send_text(clear_msg))
            logger.info("Barge-in: sent Exotel clear event for stream_sid=%s", self.stream_sid)

    async def _safe_send_text(self, text: str) -> None:
        try:
            if self._is_active:
                await self.websocket.send_text(text)
        except Exception:
            logger.debug("Failed to send text to Exotel WebSocket", exc_info=True)

    async def _flush_outbound_chunks(self) -> None:
        while len(self._outbound_buffer) >= EXOTEL_TARGET_CHUNK_BYTES:
            chunk = bytes(self._outbound_buffer[:EXOTEL_TARGET_CHUNK_BYTES])
            del self._outbound_buffer[:EXOTEL_TARGET_CHUNK_BYTES]
            media_msg = json.dumps(
                {
                    "event": "media",
                    "stream_sid": self.stream_sid,
                    "media": {"payload": base64.b64encode(chunk).decode("ascii")},
                }
            )
            await self._safe_send_text(media_msg)

    async def _stream_model_audio_to_exotel(self) -> None:
        """Converts Gemini 24kHz PCM16 to Exotel's configured sample_rate and streams back."""
        if not self.voice_session:
            return

        try:
            async for event in self.voice_session.receive_events():
                if event.get("type") == "audio" and self._is_active and self.stream_sid:
                    pcm24k = event.get("data", b"")
                    if pcm24k:
                        pcm_out = resample_pcm16(pcm24k, 24000, self.sample_rate)
                        self._outbound_buffer.extend(pcm_out)
                        await self._flush_outbound_chunks()
        except asyncio.CancelledError:
            pass
        except Exception:
            logger.exception("Error streaming model audio to Exotel")

    async def _cleanup(self) -> None:
        self._is_active = False
        recording_url: str | None = None
        session_id = self.call_sid or self.stream_sid or "exotel-unknown"

        if self.inbound_audio_buffer:
            recording_url = await upload_call_recording(
                session_id, bytes(self.inbound_audio_buffer)
            )

        if self.voice_session:
            await self.voice_session.close()

            transcript_text = "\n".join(
                f"{t.role}: {t.text}" for t in self.voice_session.state.transcript_history
            )
            escalation_result = await evaluate_escalation(transcript_text)
            if escalation_result.escalate:
                self.voice_session.state.call_status = "escalated"
                self.voice_session.state.escalation_needed = True

            sms_text: str | None = None
            sms_status = "not_applicable"
            if self.voice_session.state.matched_schemes:
                sms_checklist = await generate_sms_checklist(
                    matched_schemes=self.voice_session.state.matched_schemes,
                    conversation_summary=self.voice_session.state.need_summary,
                )
                sms_text = sms_checklist.sms_text
                if self.caller_number:
                    sid = send_twilio_sms(self.caller_number, sms_text)
                    sms_status = "sent" if sid else "failed"

            if self.db_pool:
                await finalize_call_session(
                    self.db_pool,
                    session_id,
                    self.voice_session.state,
                    recording_url=recording_url,
                    escalation_reason=escalation_result.reason if escalation_result.escalate else None,
                    sms_text=sms_text,
                    sms_status=sms_status,
                )
