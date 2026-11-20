from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response, WebSocket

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
    host = request.headers.get("host", "localhost:8080")
    protocol = "wss" if request.url.scheme == "https" or "run.app" in host else "ws"
    ws_url = f"{protocol}://{host}/ws/twilio"

    twiml_response = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Connect>
        <Stream url="{ws_url}" />
    </Connect>
</Response>"""

    return Response(content=twiml_response, media_type="application/xml")


@app.websocket("/ws/twilio")
async def twilio_media_stream(websocket: WebSocket) -> None:
    """Twilio Media Stream bidirectional WebSocket endpoint."""
    handler = TwilioMediaStreamHandler(
        websocket=websocket,
        db_pool=websocket.app.state.db_pool,
    )
    await handler.handle()
