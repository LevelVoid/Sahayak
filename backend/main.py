from __future__ import annotations

import asyncio
import io
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import parse_qs
from xml.sax.saxutils import escape

from fastapi import FastAPI, HTTPException, Query, Request, Response, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from gtts import gTTS
from pydantic import BaseModel

from adapters.exotel_ws import ExotelVoicebotHandler
from adapters.mobile_ws import MobileVoiceStreamHandler
from adapters.twilio_ws import TwilioMediaStreamHandler
from config import get_settings
from db.session import close_db_pool, get_db_pool
from rag.eligibility import CallerProfile, check_scheme_eligibility
from services.post_call_sms import generate_sms_checklist, send_twilio_sms
from services.scheme_localizer import verify_and_localize_schemes

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Initialize connection pool on startup if not already injected (e.g. in tests)
    if not hasattr(app.state, "db_pool") or app.state.db_pool is None:
        try:
            app.state.db_pool = await get_db_pool()
        except OSError:
            app.state.db_pool = None
    yield
    # Close connection pool on shutdown
    try:
        await close_db_pool()
    except OSError:
        pass


app = FastAPI(
    title="Sahayak — Multilingual Citizen Scheme Voice Agent",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class EligibilityRequest(BaseModel):
    state: str = "Central"
    age: int | None = None
    annual_income: int | None = None
    gender: str | None = None
    category: str | None = None
    is_bpl: bool = False
    need_summary: str = "government welfare scheme"
    language: str = "en"
    phone_number: str | None = None
    send_sms: bool = False


@app.get("/health")
async def health() -> dict[str, str]:
    return {
        "status": "ok",
        "location": settings.gcp_location,
        "voice_model": settings.voice_model,
    }


@app.get("/demo", response_class=HTMLResponse)
async def voice_demo_page() -> HTMLResponse:
    """Live full-duplex multilingual voice web demo backed by /ws/mobile."""
    demo_path = Path(__file__).resolve().parent / "static" / "demo.html"
    return HTMLResponse(content=demo_path.read_text(encoding="utf-8"))


@app.post("/api/eligibility")
async def api_check_eligibility(payload: EligibilityRequest, request: Request) -> dict:
    """REST eligibility endpoint powering the Sahayak mobile app questionnaire."""
    db_pool = getattr(request.app.state, "db_pool", None)
    if db_pool is None:
        try:
            db_pool = await get_db_pool()
            request.app.state.db_pool = db_pool
        except Exception as exc:
            raise HTTPException(status_code=503, detail="Database unavailable") from exc

    profile = CallerProfile(
        state=payload.state or "Central",
        age=payload.age,
        annual_income=payload.annual_income,
        gender=payload.gender,
        category=payload.category,
        is_bpl=payload.is_bpl,
    )
    result = await check_scheme_eligibility(
        pool=db_pool,
        profile=profile,
        need_summary=payload.need_summary or "government welfare scheme",
    )

    verified_schemes = await verify_and_localize_schemes(
        profile_summary=profile.model_dump(),
        need_summary=payload.need_summary or "government welfare scheme",
        candidate_schemes=result.get("schemes", []),
        target_language=payload.language or "en",
    )
    final_result = {
        "status": "matched" if verified_schemes else "no_match",
        "count": len(verified_schemes),
        "schemes": verified_schemes,
    }

    sms_status = "not_requested"
    if payload.send_sms and payload.phone_number and final_result["schemes"]:
        digits = "".join(ch for ch in payload.phone_number if ch.isdigit())
        to_phone = f"+91{digits}" if len(digits) == 10 else payload.phone_number
        checklist = await generate_sms_checklist(
            matched_schemes=final_result["schemes"],
            conversation_summary=payload.need_summary,
            preferred_language=payload.language,
        )
        sid = send_twilio_sms(to_phone, checklist.sms_text)
        sms_status = "sent" if sid else "failed"

    return {**final_result, "sms_status": sms_status}


def _synthesize_tts_mp3(text: str, lang: str) -> bytes:
    buf = io.BytesIO()
    gTTS(text=text, lang=lang, slow=False).write_to_fp(buf)
    return buf.getvalue()


@app.get("/api/tts")
async def api_tts(
    text: str = Query(..., min_length=1, max_length=600),
    lang: str = Query("hi"),
) -> Response:
    """Synthesizes reliable MP3 TTS for Indian languages (bn, ta, mr, hi, en)."""
    allowed = {"en", "hi", "mr", "ta", "bn"}
    safe_lang = lang if lang in allowed else "hi"
    try:
        mp3_bytes = await asyncio.to_thread(_synthesize_tts_mp3, text, safe_lang)
        return Response(
            content=mp3_bytes,
            media_type="audio/mpeg",
            headers={"Cache-Control": "public, max-age=3600"},
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail="TTS synthesis failed") from exc


@app.post("/twiml")
async def twiml_inbound_call(request: Request) -> Response:
    """Twilio Voice webhook endpoint.

    Returns TwiML telling Twilio to connect the PSTN call to our Media Stream WebSocket.
    """
    host = request.headers.get("x-forwarded-host") or request.headers.get("host", "localhost:8080")
    forwarded_proto = request.headers.get("x-forwarded-proto", "")
    is_https = (
        request.url.scheme == "https"
        or forwarded_proto == "https"
        or any(domain in host for domain in ("run.app", "trycloudflare.com", "ngrok"))
    )
    protocol = "wss" if is_https else "ws"
    ws_url = f"{protocol}://{host}/ws/twilio"

    body = (await request.body()).decode("utf-8", errors="ignore")
    form_data = parse_qs(body)
    direction = form_data.get("Direction", [""])[0]
    caller_from = (
        form_data.get("To", [""])[0]
        if direction.startswith("outbound")
        else form_data.get("From", [""])[0]
    )

    param_xml = ""
    if caller_from:
        param_xml = f'\n            <Parameter name="from" value="{escape(caller_from)}" />'

    twiml_response = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say>Namaste, connecting you to Sahayak.</Say>
    <Connect>
        <Stream url="{escape(ws_url)}">{param_xml}
        </Stream>
    </Connect>
</Response>"""

    print(f"[TWIML] host={host} proto={forwarded_proto} ws_url={ws_url} from={caller_from}", flush=True)
    return Response(content=twiml_response, media_type="application/xml")


@app.websocket("/ws/twilio")
async def twilio_media_stream(websocket: WebSocket) -> None:
    """Twilio Media Stream bidirectional WebSocket endpoint."""
    handler = TwilioMediaStreamHandler(
        websocket=websocket,
        db_pool=websocket.app.state.db_pool,
    )
    await handler.handle()


@app.websocket("/ws/exotel")
async def exotel_voicebot_stream(websocket: WebSocket) -> None:
    """Exotel Voicebot Applet (AgentStream) bidirectional PCM16 WebSocket endpoint."""
    raw_rate = websocket.query_params.get("sample-rate", "8000")
    try:
        sample_rate = int(raw_rate)
    except ValueError:
        sample_rate = 8000

    handler = ExotelVoicebotHandler(
        websocket=websocket,
        db_pool=websocket.app.state.db_pool,
        sample_rate=sample_rate,
    )
    await handler.handle()


@app.websocket("/ws/mobile")
async def mobile_voice_stream(websocket: WebSocket) -> None:
    """Full-duplex raw PCM WebSocket endpoint for mobile app and live web demo."""
    handler = MobileVoiceStreamHandler(
        websocket=websocket,
        db_pool=websocket.app.state.db_pool,
    )
    await handler.handle()
