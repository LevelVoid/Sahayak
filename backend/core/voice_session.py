from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncGenerator, Callable
from typing import Any

import asyncpg
from google.genai import types

from config import get_settings, get_vertex_client
from core.state import CallSessionState
from db.call_repository import update_call_session_profile
from rag.eligibility import CallerProfile, check_scheme_eligibility

logger = logging.getLogger(__name__)

SAHAYAK_SYSTEM_INSTRUCTION = """
You are Sahayak, an empathetic, polite, and helpful multilingual citizen welfare AI assistant for India.
Your mission is to help Indian citizens discover and apply for government welfare schemes (Central and State).

GUIDELINES & BEHAVIOR:
1. Multilingual Adaptability: Greet warmly and immediately adapt to whatever Indian language or dialect the citizen speaks (Hindi, Hinglish, Tamil, Telugu, Kannada, Bengali, Marathi, Gujarati, English, etc.).
2. Conversational Slot Collection:
   - Ask polite, natural questions to understand their need or grievance.
   - Gently collect necessary details: State/UT (mandatory for state-level schemes), occupation/need, age, gender, social category (SC/ST/OBC/General), or approximate annual income if relevant.
   - Keep replies short, conversational, and easy to understand over voice. Do not recite long paragraphs.
3. Tool Usage (ZERO HALLUCINATION):
   - Whenever the citizen shares their location, background, or requirement, invoke the tool `check_scheme_eligibility`.
   - Never invent or assume government schemes. ONLY recommend schemes returned by the tool.
   - If no scheme matches, honestly state that no matching scheme was found and suggest consulting the nearest Gram Panchayat or CSC (Common Service Center).
4. Clarity: When a scheme is found, clearly explain:
   - The scheme name.
   - Key direct financial or welfare benefits.
   - Essential eligibility criteria and documents required.
"""

ELIGIBILITY_TOOL_DECLARATION = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="check_scheme_eligibility",
            description="Searches AlloyDB for government welfare schemes strictly matching citizen profile and need description.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "state": types.Schema(
                        type=types.Type.STRING,
                        description="Citizen's Indian State or Union Territory (e.g. 'Puducherry', 'Uttar Pradesh', 'Maharashtra').",
                    ),
                    "need_summary": types.Schema(
                        type=types.Type.STRING,
                        description="Summary of citizen's need, profession, or disaster situation (e.g. 'missing fisherman family relief', 'farmer crop insurance').",
                    ),
                    "age": types.Schema(
                        type=types.Type.INTEGER,
                        description="Age of the citizen in years if mentioned.",
                    ),
                    "annual_income": types.Schema(
                        type=types.Type.INTEGER,
                        description="Citizen or family annual income in INR if mentioned.",
                    ),
                    "gender": types.Schema(
                        type=types.Type.STRING,
                        description="Gender if relevant: 'male', 'female', or 'transgender'.",
                    ),
                    "category": types.Schema(
                        type=types.Type.STRING,
                        description="Social reservation category if mentioned: 'SC', 'ST', 'OBC', 'EWS', 'Minority', or 'General'.",
                    ),
                    "is_bpl": types.Schema(
                        type=types.Type.BOOLEAN,
                        description="True if citizen holds a BPL (Below Poverty Line) card or lives below poverty line.",
                    ),
                },
                required=["state", "need_summary"],
            ),
        )
    ]
)


LANGUAGE_DIRECTIVES: dict[str, str] = {
    "hi": "Hindi (हिन्दी) — speak naturally in Hindi.",
    "en": "English — speak clearly in simple Indian English.",
    "mr": "Marathi (मराठी) — speak naturally in Marathi.",
    "ta": "Tamil (தமிழ்) — speak naturally and fluently in Tamil.",
    "bn": "Bengali / Bangla (বাংলা) — speak naturally and fluently in Bengali.",
}


class VoiceSession:
    """Manages a bidirectional real-time audio session with Gemini 3.8 Live."""

    def __init__(
        self,
        session_id: str,
        db_pool: asyncpg.Pool,
        on_transcript: Callable[[str, str], None] | None = None,
        on_tool_call: Callable[[str, dict[str, Any]], None] | None = None,
        on_barge_in: Callable[[], None] | None = None,
        preferred_language: str = "hi",
    ) -> None:
        self.session_id = session_id
        self.db_pool = db_pool
        self.preferred_language = preferred_language if preferred_language in LANGUAGE_DIRECTIVES else "hi"
        self.state = CallSessionState(session_id=session_id, language=self.preferred_language)
        self.settings = get_settings()
        self.client = get_vertex_client()
        self.on_transcript = on_transcript
        self.on_tool_call = on_tool_call
        self.on_barge_in = on_barge_in
        self._session_ctx = None
        self._live_session = None
        self._running = False

    async def start(self) -> None:
        """Connects to the Gemini 3.8 Live bidirectional streaming endpoint."""
        lang_rule = LANGUAGE_DIRECTIVES[self.preferred_language]
        system_prompt = (
            f"{SAHAYAK_SYSTEM_INSTRUCTION}\n\n"
            f"PREFERRED LANGUAGE FOR THIS CALL:\n"
            f"- The citizen selected: {lang_rule}\n"
            f"- Start and continue the conversation in this language unless the citizen switches to another language."
        )
        config = types.LiveConnectConfig(
            response_modalities=[types.Modality.AUDIO],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Puck")
                )
            ),
            input_audio_transcription=types.AudioTranscriptionConfig(),
            output_audio_transcription=types.AudioTranscriptionConfig(),
            system_instruction=types.Content(
                parts=[types.Part.from_text(text=system_prompt)]
            ),
            tools=[ELIGIBILITY_TOOL_DECLARATION],
        )

        self._session_ctx = self.client.aio.live.connect(
            model=self.settings.voice_model,
            config=config,
        )
        self._live_session = await self._session_ctx.__aenter__()
        self._running = True
        logger.info("VoiceSession %s connected to %s", self.session_id, self.settings.voice_model)

    async def send_audio_chunk(self, pcm_bytes: bytes) -> None:
        """Sends raw 16kHz linear PCM audio chunk to the live session."""
        if not self._live_session or not self._running:
            raise RuntimeError("Live session is not active")

        await self._live_session.send_realtime_input(
            audio=types.Blob(
                data=pcm_bytes,
                mime_type="audio/pcm;rate=16000",
            )
        )

    async def send_text_turn(
        self,
        text: str,
        end_of_turn: bool = True,
        record_transcript: bool = True,
    ) -> None:
        """Sends text input for testing or conversational seeding."""
        if not self._live_session or not self._running:
            raise RuntimeError("Live session is not active")

        if record_transcript:
            self.state.append_transcript("user", text)
            if self.on_transcript:
                self.on_transcript("user", text)

        await self._live_session.send_client_content(
            turns=types.Content(role="user", parts=[types.Part.from_text(text=text)]),
            turn_complete=end_of_turn,
        )

    async def receive_events(self) -> AsyncGenerator[dict[str, Any], None]:
        """Listens for audio, transcript, tool calls, and interruption events from Gemini Live."""
        if not self._live_session or not self._running:
            raise RuntimeError("Live session is not active")

        try:
            while self._running:
                async for response in self._live_session.receive():
                    server_content = getattr(response, "server_content", None)
                    if server_content is not None:
                        # Check for barge-in / interruption
                        if getattr(server_content, "interrupted", False):
                            if self.on_barge_in:
                                self.on_barge_in()
                            yield {"type": "interrupted"}
                            continue

                        # Input audio transcription (caller speech)
                        input_tx = getattr(server_content, "input_transcription", None)
                        if input_tx and getattr(input_tx, "text", None):
                            self.state.append_transcript("user", input_tx.text)
                            if self.on_transcript:
                                self.on_transcript("user", input_tx.text)
                            yield {"type": "transcript", "role": "user", "text": input_tx.text}

                        # Output audio transcription (if enabled on Live session)
                        output_tx = getattr(server_content, "output_transcription", None)
                        if output_tx and getattr(output_tx, "text", None):
                            self.state.append_transcript("model", output_tx.text)
                            if self.on_transcript:
                                self.on_transcript("model", output_tx.text)
                            yield {"type": "transcript", "role": "model", "text": output_tx.text}

                        # Process model turn
                        model_turn = getattr(server_content, "model_turn", None)
                        if model_turn and hasattr(model_turn, "parts"):
                            for part in model_turn.parts:
                                # Audio chunk (24kHz PCM)
                                inline_data = getattr(part, "inline_data", None)
                                if inline_data and getattr(inline_data, "data", None):
                                    yield {
                                        "type": "audio",
                                        "data": inline_data.data,
                                        "mime_type": inline_data.mime_type,
                                    }

                                # Text / transcript
                                text = getattr(part, "text", None)
                                if text:
                                    self.state.append_transcript("model", text)
                                    if self.on_transcript:
                                        self.on_transcript("model", text)
                                    yield {"type": "transcript", "role": "model", "text": text}

                    # Process Tool Calls
                    tool_call = getattr(response, "tool_call", None)
                    if tool_call and hasattr(tool_call, "function_calls"):
                        for call in tool_call.function_calls:
                            call_name = getattr(call, "name", "")
                            call_args = getattr(call, "args", {}) or {}
                            call_id = getattr(call, "id", "")

                            if self.on_tool_call:
                                self.on_tool_call(call_name, dict(call_args))

                            if call_name == "check_scheme_eligibility":
                                result = await self._handle_scheme_eligibility(call_args)
                                yield {
                                    "type": "tool_call",
                                    "name": call_name,
                                    "args": dict(call_args),
                                    "result": result,
                                }
                                # Send tool response back to Gemini Live
                                await self._send_tool_response(call_id, call_name, result)

        except asyncio.CancelledError:
            logger.info("VoiceSession %s receive loop cancelled", self.session_id)
            raise
        except Exception:
            logger.exception("Error in VoiceSession %s receive loop", self.session_id)
            raise

    async def _handle_scheme_eligibility(self, args: dict[str, Any]) -> dict[str, Any]:
        """Updates internal slot state and runs Hybrid RAG against AlloyDB."""
        state = args.get("state")
        age = args.get("age")
        annual_income = args.get("annual_income")
        gender = args.get("gender")
        category = args.get("category")
        is_bpl = args.get("is_bpl", False)
        need_summary = args.get("need_summary", "")

        self.state.update_profile(
            state=state,
            age=age,
            annual_income=annual_income,
            gender=gender,
            category=category,
            is_bpl=is_bpl,
        )
        self.state.need_summary = need_summary

        profile = CallerProfile(
            state=state or self.state.caller_profile.state or "Central",
            age=age,
            annual_income=annual_income,
            gender=gender,
            category=category,
            is_bpl=bool(is_bpl),
        )

        result = await check_scheme_eligibility(
            pool=self.db_pool,
            profile=profile,
            need_summary=need_summary,
        )

        if result.get("status") == "matched":
            self.state.matched_schemes = result.get("schemes", [])

        # Persist extracted citizen slots and matched schemes to database in real time
        if self.db_pool:
            asyncio.create_task(
                update_call_session_profile(self.db_pool, self.session_id, self.state)
            )

        return result

    async def _send_tool_response(self, call_id: str, name: str, response_data: dict[str, Any]) -> None:
        """Pushes tool output back to the Gemini Live session."""
        if not self._live_session or not self._running:
            return

        await self._live_session.send_tool_response(
            function_responses=[
                types.FunctionResponse(
                    name=name,
                    id=call_id,
                    response={"result": response_data},
                )
            ]
        )

    async def close(self) -> None:
        """Closes the live session cleanly."""
        self._running = False
        if self._session_ctx:
            try:
                await self._session_ctx.__aexit__(None, None, None)
            except Exception:
                logger.warning("Error exiting Live session context", exc_info=True)
            finally:
                self._live_session = None
                self._session_ctx = None
        self.state.call_status = "completed"
        logger.info("VoiceSession %s closed", self.session_id)
