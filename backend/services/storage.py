from __future__ import annotations

import io
import logging
import wave
from datetime import UTC, datetime

from google.cloud import storage

from config import get_settings

logger = logging.getLogger(__name__)


def create_wav_bytes(pcm_16k_data: bytes, sample_rate: int = 16000) -> bytes:
    """Wraps raw 16-bit mono PCM bytes in a standard WAV container."""
    wav_io = io.BytesIO()
    with wave.open(wav_io, "wb") as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(pcm_16k_data)
    return wav_io.getvalue()


async def upload_call_recording(session_id: str, pcm_16k_data: bytes) -> str | None:
    """Uploads the session's WAV recording to GCS bucket in asia-south1."""
    settings = get_settings()
    bucket_name = settings.gcs_bucket_name
    if not bucket_name:
        logger.warning("GCS_BUCKET_NAME not set; skipping upload for %s", session_id)
        return None

    try:
        wav_bytes = create_wav_bytes(pcm_16k_data, sample_rate=16000)
        timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        blob_name = f"recordings/{timestamp}_{session_id}.wav"

        client = storage.Client(project=settings.gcp_project_id)
        bucket = client.bucket(bucket_name)
        blob = bucket.blob(blob_name)
        blob.upload_from_string(wav_bytes, content_type="audio/wav")

        gcs_uri = f"gs://{bucket_name}/{blob_name}"
        logger.info("Uploaded call recording for %s to %s", session_id, gcs_uri)
        return gcs_uri
    except Exception:
        logger.exception("Failed to upload call recording to GCS for %s", session_id)
        return None
