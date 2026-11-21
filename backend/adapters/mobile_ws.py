from __future__ import annotations

import asyncio
import json
import logging
import uuid
from typing import Any

import asyncpg
from fastapi import WebSocket, WebSocketDisconnect

from core.voice_session import VoiceSession
from db.call_repository import create_call_session, finalize_call_session
from services.escalation import evaluate_escalation
from services.post_call_sms import generate_sms_checklist, send_twilio_sms
from services.storage import upload_call_recording

logger = logging.getLogger(__name__)


class MobileVoiceStreamHandler:
    """Full-duplex raw PCM WebSocket handler for mobile/web clients (/ws/mobile).

    Protocol:
      - Client -> Server binary frames: 16kHz signed 16-bit mono little-endian PCM
      - Server -> Client binary frames: 24kHz signed 16-bit mono little-endian PCM
      - Text frames (both directions): JSON UI & control events
    """

    def __init__(self, websocket: WebSocket, db_pool: asyncpg.Pool | None) -> None:
        self.websocket = websocket
        self.db_pool = db_pool
        self.session_id = f"mob-{uuid.uuid4().hex[:12]}"
        self.caller_phone: str = ""
        self.language: str = "hi"
        self.voice_session: VoiceSession | None = None
        self.inbound_audio_buffer: bytearray = bytearray()
        self._is_active = False
        self._receiver_task: asyncio.Task[None] | None = None

    async def handle(self) -> None:
        await self.websocket.accept()
        self._is_active = True
        self.caller_phone = self.websocket.query_params.get("phone", "")
        self.language = self.websocket.query_params.get("lang", "hi")
        logger.info("Mobile WebSocket connected: session_id=%s", self.session_id)

        try:
            self.voice_session = VoiceSession(
                session_id=self.session_id,
                db_pool=self.db_pool,
                on_barge_in=self._on_barge_in,
                preferred_language=self.language,
            )
            if self.db_pool:
                asyncio.create_task(
                    create_call_session(
                        self.db_pool,
                        self.session_id,
                        self.caller_phone,
                        channel="mobile",
                    )
                )

            await self.voice_session.start()
            await self._safe_send_json({"type": "ready", "session_id": self.session_id})
            self._receiver_task = asyncio.create_task(self._forward_model_events())

            # Trigger an immediate short greeting in the caller's selected language (ta/bn/mr/hi/en)
            greeting_prompts = {
                "hi": "Greet the citizen warmly in Hindi in one short sentence and ask how you can help.",
                "en": "Greet the citizen warmly in simple English in one short sentence and ask how you can help.",
                "mr": "Greet the citizen warmly in Marathi in one short sentence and ask how you can help.",
                "ta": "Greet the citizen warmly in Tamil (தமிழ்) in one short sentence and ask how you can help.",
                "bn": "Greet the citizen warmly in Bengali (বাংলা) in one short sentence and ask how you can help.",
            }
            if self.websocket.query_params.get("greet", "1") != "0":
                await self.voice_session.send_text_turn(
                    greeting_prompts.get(self.language, greeting_prompts["hi"]),
                    record_transcript=False,
                )

            while self._is_active:
                message = await self.websocket.receive()
                msg_type = message.get("type")
                if msg_type == "websocket.disconnect":
                    break

                if message.get("bytes"):
                    pcm16k: bytes = message["bytes"]
                    self.inbound_audio_buffer.extend(pcm16k)
                    await self.voice_session.send_audio_chunk(pcm16k)
                elif message.get("text"):
                    await self._handle_client_json(message["text"])

        except WebSocketDisconnect:
            logger.info("Mobile WebSocket disconnected: session_id=%s", self.session_id)
        except Exception:
            logger.exception("Error in MobileVoiceStreamHandler for %s", self.session_id)
            await self._safe_send_json({"type": "error", "message": "Voice session error"})
        finally:
            await self._cleanup()

    async def _handle_client_json(self, raw_text: str) -> None:
        try:
            payload: dict[str, Any] = json.loads(raw_text)
        except json.JSONDecodeError:
            return

        event_type = payload.get("type")
        if event_type == "config":
            if payload.get("phone"):
                self.caller_phone = str(payload["phone"])
            if payload.get("language"):
                self.language = str(payload["language"])
        elif event_type == "text" and payload.get("text") and self.voice_session:
            await self.voice_session.send_text_turn(str(payload["text"]))
        elif event_type == "stop":
            self._is_active = False

    def _on_barge_in(self) -> None:
        if self._is_active:
            asyncio.create_task(self._safe_send_json({"type": "clear_audio"}))

    async def _safe_send_json(self, data: dict[str, Any]) -> None:
        try:
            if self._is_active:
                await self.websocket.send_text(json.dumps(data))
        except Exception:
            logger.debug("Failed sending JSON to mobile WS", exc_info=True)

    async def _safe_send_bytes(self, data: bytes) -> None:
        try:
            if self._is_active:
                await self.websocket.send_bytes(data)
        except Exception:
            logger.debug("Failed sending PCM bytes to mobile WS", exc_info=True)

    async def _forward_model_events(self) -> None:
        if not self.voice_session:
            return
        try:
            async for event in self.voice_session.receive_events():
                ev_type = event.get("type")
                if ev_type == "audio" and event.get("data"):
                    await self._safe_send_bytes(event["data"])
                elif ev_type == "transcript":
                    await self._safe_send_json(
                        {
                            "type": "transcript",
                            "role": event.get("role", "model"),
                            "text": event.get("text", ""),
                        }
                    )
                elif ev_type == "tool_call":
                    await self._safe_send_json(
                        {
                            "type": "profile_update",
                            "profile": self.voice_session.state.caller_profile.model_dump(),
                            "need_summary": self.voice_session.state.need_summary,
                        }
                    )
                    result = event.get("result") or {}
                    await self._safe_send_json(
                        {
                            "type": "schemes_matched",
                            "status": result.get("status", "no_match"),
                            "schemes": result.get("schemes", []),
                        }
                    )
                elif ev_type == "interrupted":
                    await self._safe_send_json({"type": "clear_audio"})
        except asyncio.CancelledError:
            pass
        except Exception:
            logger.exception("Error forwarding Gemini events to mobile WS %s", self.session_id)

    async def _cleanup(self) -> None:
        was_active = self._is_active
        self._is_active = False

        if self._receiver_task and not self._receiver_task.done():
            self._receiver_task.cancel()
            try:
                await self._receiver_task
            except asyncio.CancelledError:
                pass

        recording_url: str | None = None
        if self.inbound_audio_buffer:
            recording_url = await upload_call_recording(
                self.session_id, bytes(self.inbound_audio_buffer)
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
                checklist = await generate_sms_checklist(
                    matched_schemes=self.voice_session.state.matched_schemes,
                    conversation_summary=self.voice_session.state.need_summary,
                    preferred_language=self.language,
                )
                sms_text = checklist.sms_text
                if self.caller_phone:
                    digits = "".join(ch for ch in self.caller_phone if ch.isdigit())
                    to_phone = f"+91{digits}" if len(digits) == 10 else self.caller_phone
                    sid = send_twilio_sms(to_phone, sms_text)
                    sms_status = "sent" if sid else "failed"

            if was_active:
                try:
                    await self.websocket.send_text(
                        json.dumps(
                            {
                                "type": "post_call_summary",
                                "session_id": self.session_id,
                                "status": self.voice_session.state.call_status,
                                "escalation": escalation_result.model_dump(),
                                "sms_text": sms_text,
                                "sms_status": sms_status,
                                "recording_url": recording_url,
                                "schemes": self.voice_session.state.matched_schemes,
                            }
                        )
                    )
                except (WebSocketDisconnect, RuntimeError):
                    logger.debug("WebSocket already closed before post_call_summary")

            if self.db_pool:
                await finalize_call_session(
                    self.db_pool,
                    self.session_id,
                    self.voice_session.state,
                    recording_url=recording_url,
                    escalation_reason=escalation_result.reason
                    if escalation_result.escalate
                    else None,
                    sms_text=sms_text,
                    sms_status=sms_status,
                )
