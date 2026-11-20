from __future__ import annotations

import audioop


def ulaw8k_to_pcm16k(ulaw_data: bytes) -> bytes:
    """Converts 8kHz 8-bit G.711 mu-law bytes to 16kHz 16-bit linear PCM bytes.

    Twilio sends 8kHz G.711 mu-law audio; Gemini 3.8 Live requires 16kHz PCM16.
    """
    if not ulaw_data:
        return b""
    # 1. Decode mu-law to 16-bit linear PCM at 8kHz (sample width = 2 bytes)
    pcm_8k = audioop.ulaw2lin(ulaw_data, 2)
    # 2. Resample from 8000Hz to 16000Hz (rate change factor 2)
    pcm_16k, _ = audioop.ratecv(pcm_8k, 2, 1, 8000, 16000, None)
    return pcm_16k


def pcm24k_to_ulaw8k(pcm24k_data: bytes) -> bytes:
    """Converts 24kHz 16-bit linear PCM bytes to 8kHz 8-bit G.711 mu-law bytes.

    Gemini 3.8 Live outputs 24kHz PCM16 audio; Twilio requires 8kHz G.711 mu-law.
    """
    if not pcm24k_data:
        return b""
    # 1. Resample from 24000Hz to 8000Hz (downsample by 3, sample width = 2 bytes)
    pcm_8k, _ = audioop.ratecv(pcm24k_data, 2, 1, 24000, 8000, None)
    # 2. Encode 16-bit linear PCM at 8kHz to 8-bit mu-law
    ulaw_8k = audioop.lin2ulaw(pcm_8k, 2)
    return ulaw_8k


def resample_pcm16(pcm_data: bytes, from_rate: int, to_rate: int) -> bytes:
    """Resamples 16-bit signed mono linear PCM between sample rates (e.g. 8k/16k/24k)."""
    if not pcm_data or from_rate == to_rate:
        return pcm_data
    resampled, _ = audioop.ratecv(pcm_data, 2, 1, from_rate, to_rate, None)
    return resampled
