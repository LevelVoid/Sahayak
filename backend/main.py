from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from urllib.parse import parse_qs
from xml.sax.saxutils import escape

from fastapi import FastAPI, Request, Response, WebSocket

from adapters.exotel_ws import ExotelVoicebotHandler
from adapters.twilio_ws import TwilioMediaStreamHandler
from config import get_settings
from db.session import close_db_pool, get_db_pool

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


@app.get("/health")
async def health() -> dict[str, str]:
    return {
        "status": "ok",
        "location": settings.gcp_location,
        "voice_model": settings.voice_model,
    }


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
