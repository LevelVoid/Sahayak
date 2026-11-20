from fastapi import FastAPI

from config import get_settings

settings = get_settings()

app = FastAPI(
    title="Sahayak — Multilingual Citizen Scheme Voice Agent",
    version="0.1.0",
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {
        "status": "ok",
        "location": settings.gcp_location,
        "voice_model": settings.voice_model,
    }
