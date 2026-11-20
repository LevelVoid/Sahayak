from __future__ import annotations

import argparse
import asyncio
import logging
import queue
import sys
from pathlib import Path
from typing import Any

# Ensure backend root is on sys.path when running script directly
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import numpy as np
import sounddevice as sd

from core.voice_session import VoiceSession
from db.session import close_db_pool, get_db_pool

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("local_mic_test")

INPUT_SAMPLE_RATE = 16000  # 16kHz PCM for Gemini Live
OUTPUT_SAMPLE_RATE = 24000  # 24kHz PCM from Gemini Live
CHANNELS = 1
CHUNK_SIZE = 1024


async def run_live_mic(pool: Any) -> None:
    """Connects to Gemini 3.8 Live and streams your microphone and speaker in real time."""
    audio_in_queue: queue.Queue[bytes] = queue.Queue()
    audio_out_queue: queue.Queue[bytes] = queue.Queue()

    def mic_callback(indata, frames, time_info, status):
        if status:
            logger.warning("Mic status: %s", status)
        # Convert int16 bytes
        audio_in_queue.put(bytes(indata))

    def speaker_callback(outdata, frames, time_info, status):
        if status:
            logger.warning("Speaker status: %s", status)
        bytes_needed = frames * 2  # 16-bit mono = 2 bytes per sample
        data = bytearray()
        while len(data) < bytes_needed:
            try:
                chunk = audio_out_queue.get_nowait()
                data.extend(chunk)
            except queue.Empty:
                break
        if len(data) < bytes_needed:
            data.extend(b"\x00" * (bytes_needed - len(data)))
        outdata[:] = np.frombuffer(data[:bytes_needed], dtype=np.int16).reshape(-1, 1)

    session = VoiceSession(
        session_id="local-mic-live-session",
        db_pool=pool,
        on_transcript=lambda role, text: print(f"\n[{role.upper()}]: {text}"),
        on_tool_call=lambda name, args: print(f"\n[TOOL_CALL {name}]: {args}"),
        on_barge_in=lambda: (
            print("\n[⚡ BARGE-IN DETECTED: Clearing audio playback queue]"),
            audio_out_queue.queue.clear(),
        ),
    )

    print("\n" + "=" * 60)
    print("🎙️  SAHAYAK LIVE MULTILINGUAL VOICE AGENT READY")
    print("=" * 60)
    print("• Speak into your microphone in ANY language: Hindi, Tamil, Telugu,")
    print("  Marathi, Kannada, Bengali, Gujarati, Hinglish, or English.")
    print("• Sahayak will answer back through your speakers.")
    print("• You can interrupt (barge-in) anytime while it is speaking.")
    print("• Press Ctrl+C in this terminal to end the session.")
    print("=" * 60 + "\n")

    await session.start()

    # Open microphone (16kHz in) and speaker (24kHz out) streams
    input_stream = sd.RawInputStream(
        samplerate=INPUT_SAMPLE_RATE,
        blocksize=CHUNK_SIZE,
        channels=CHANNELS,
        dtype="int16",
        callback=mic_callback,
    )
    output_stream = sd.RawOutputStream(
        samplerate=OUTPUT_SAMPLE_RATE,
        blocksize=CHUNK_SIZE,
        channels=CHANNELS,
        dtype="int16",
        callback=speaker_callback,
    )

    async def send_mic_loop():
        """Reads audio chunks from mic and forwards to Gemini Live."""
        loop = asyncio.get_running_loop()
        while True:
            try:
                pcm_data = await loop.run_in_executor(None, audio_in_queue.get)
                await session.send_audio_chunk(pcm_data)
            except asyncio.CancelledError:
                break
            except Exception as e:  # noqa: BLE001
                logger.error("Error sending mic chunk: %s", e)

    async def receive_events_loop():
        """Listens for speaker audio chunks and prints transcripts."""
        async for event in session.receive_events():
            event_type = event.get("type")
            if event_type == "audio":
                audio_out_queue.put(event["data"])
            elif event_type == "tool_call":
                print(f"[TOOL EXECUTED] Matched {event['result'].get('count', 0)} scheme(s)")

    with input_stream, output_stream:
        send_task = asyncio.create_task(send_mic_loop())
        recv_task = asyncio.create_task(receive_events_loop())

        try:
            print("Listening... start speaking now!\n")
            await asyncio.gather(send_task, recv_task)
        except (KeyboardInterrupt, asyncio.CancelledError):
            print("\nClosing session...")
        finally:
            send_task.cancel()
            recv_task.cancel()
            await session.close()


async def run_text_simulation(pool: Any) -> None:
    """Fallback text simulation if microphone is not available."""
    session = VoiceSession(
        session_id="local-test-sim-001",
        db_pool=pool,
        on_transcript=lambda role, text: print(f"[{role.upper()}]: {text}"),
        on_tool_call=lambda name, args: print(f"[TOOL_CALL {name}]: {args}"),
        on_barge_in=lambda: print("[BARGE-IN / INTERRUPTION TRIGGERED]"),
    )

    print("\n--- Connecting to Gemini Live Session (gemini-3.8-live) ---")
    await session.start()
    print("--- Connected! ---")

    async def event_listener():
        audio_chunk_count = 0
        async for event in session.receive_events():
            event_type = event.get("type")
            if event_type == "audio":
                audio_chunk_count += 1
                if audio_chunk_count % 10 == 1:
                    print(f"Received audio chunk #{audio_chunk_count} ({len(event['data'])} bytes)")
            elif event_type == "tool_call":
                print(f"[TOOL EXECUTED] Matched count: {event['result'].get('count')}")

    listener_task = asyncio.create_task(event_listener())

    try:
        print("\nCitizen: 'Namaste Sahayak! Main UP se kisan hoon, mujhe fasal bima ke baare me batao.'")
        await session.send_text_turn("Namaste Sahayak! Main UP se kisan hoon, mujhe fasal bima ke baare me batao.")
        await asyncio.sleep(8)
    finally:
        listener_task.cancel()
        try:
            await listener_task
        except asyncio.CancelledError:
            pass
        await session.close()


async def main() -> None:
    parser = argparse.ArgumentParser(description="Sahayak Local Live Session Tester")
    parser.add_argument("--mode", choices=["mic", "sim"], default="mic", help="Run with live mic/speaker or text sim")
    args = parser.parse_args()

    # Note: If AlloyDB is running remotely or locally, pool connects; if unreachable, mock pool is used for testing
    pool = None
    try:
        pool = await get_db_pool()
    except Exception as e:  # noqa: BLE001
        logger.warning("AlloyDB not connected (%s). Running with in-memory fallback for voice.", e)

    try:
        if args.mode == "mic":
            await run_live_mic(pool)
        else:
            await run_text_simulation(pool)
    finally:
        if pool:
            await close_db_pool()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nExited.")
        sys.exit(0)
