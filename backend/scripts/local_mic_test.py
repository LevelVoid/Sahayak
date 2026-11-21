from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from core.voice_session import VoiceSession
from db.session import close_db_pool, get_db_pool

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("local_mic_test")


async def run_text_simulation(pool):
    """Simulates a citizen interacting with Sahayak via text turns on the Live voice session."""
    session = VoiceSession(
        session_id="local-test-sim-001",
        db_pool=pool,
        on_transcript=lambda role, text: print(f"[{role.upper()}]: {text}"),
        on_tool_call=lambda name, args: print(f"[TOOL_CALL {name}]: {args}"),
        on_barge_in=lambda: print("[BARGE-IN / INTERRUPTION TRIGGERED]"),
    )

    print("\n--- Connecting to Gemini Live Session (gemini-3.8-live) ---")
    await session.start()
    print("--- Connected! Sending initial citizen greeting ---")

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
            elif event_type == "interrupted":
                print("[EVENT: User interrupted model]")

    listener_task = asyncio.create_task(event_listener())

    try:
        # Turn 1: Greeting
        print("\nCitizen: 'Namaste Sahayak! Main Puducherry se bol raha hoon.'")
        await session.send_text_turn("Namaste Sahayak! Main Puducherry se bol raha hoon.")
        await asyncio.sleep(4)

        # Turn 2: Problem statement triggering tool
        print("\nCitizen: 'Main 35 saal ka machhuara hoon aur toofaan me mere sathi lapata ho gaye hain, koi sahayata milegi?'")
        await session.send_text_turn(
            "Main 35 saal ka machhuara hoon aur toofaan me mere sathi lapata ho gaye hain, koi sahayata milegi?"
        )
        await asyncio.sleep(8)

        print("\n--- Session Profile State ---")
        print("Accumulated Profile:", session.state.caller_profile.model_dump())
        print(f"Matched Schemes Count: {len(session.state.matched_schemes)}")
        for s in session.state.matched_schemes:
            print(f" - {s.get('scheme_name')} ({s.get('slug')})")

    finally:
        listener_task.cancel()
        try:
            await listener_task
        except asyncio.CancelledError:
            pass
        await session.close()


async def run_mic_session(pool):
    """Full-duplex local microphone (16kHz) & speaker (24kHz) session with Gemini 3.8 Live."""
    import numpy as np
    import sounddevice as sd

    loop = asyncio.get_running_loop()
    mic_queue: asyncio.Queue[bytes] = asyncio.Queue()
    playback_buffer = bytearray()

    def on_barge_in() -> None:
        playback_buffer.clear()
        print("\n[BARGE-IN: Cleared speaker playback buffer]")

    session = VoiceSession(
        session_id="local-mic-live-001",
        db_pool=pool,
        on_transcript=lambda role, text: print(f"[{role.upper()}]: {text}"),
        on_tool_call=lambda name, args: print(f"[TOOL_CALL {name}]: {args}"),
        on_barge_in=on_barge_in,
    )

    def mic_callback(indata, _frames, _time_info, _status) -> None:
        pcm_bytes = indata.astype(np.int16).tobytes()
        loop.call_soon_threadsafe(mic_queue.put_nowait, pcm_bytes)

    def speaker_callback(outdata, frames, _time_info, _status) -> None:
        needed = frames * 2  # 16-bit mono = 2 bytes per sample
        if len(playback_buffer) >= needed:
            chunk = bytes(playback_buffer[:needed])
            del playback_buffer[:needed]
        else:
            chunk = bytes(playback_buffer) + b"\x00" * (needed - len(playback_buffer))
            playback_buffer.clear()
        outdata[:, 0] = np.frombuffer(chunk, dtype=np.int16)

    print("\n--- Connecting to Gemini 3.8 Live (Mic Mode: 16kHz in / 24kHz out) ---")
    await session.start()
    print("--- Connected! Speak into your microphone (Ctrl+C to stop) ---")

    async def send_mic_loop() -> None:
        while True:
            pcm_bytes = await mic_queue.get()
            await session.send_audio_chunk(pcm_bytes)

    async def recv_audio_loop() -> None:
        async for event in session.receive_events():
            if event.get("type") == "audio" and event.get("data"):
                playback_buffer.extend(event["data"])
            elif event.get("type") == "tool_call":
                print(f"[TOOL EXECUTED] Matched count: {event['result'].get('count')}")

    with (
        sd.InputStream(samplerate=16000, channels=1, dtype="int16", blocksize=1600, callback=mic_callback),
        sd.OutputStream(samplerate=24000, channels=1, dtype="int16", blocksize=2400, callback=speaker_callback),
    ):
        send_task = asyncio.create_task(send_mic_loop())
        recv_task = asyncio.create_task(recv_audio_loop())
        try:
            await asyncio.gather(send_task, recv_task)
        except (KeyboardInterrupt, asyncio.CancelledError):
            pass
        finally:
            send_task.cancel()
            recv_task.cancel()
            await session.close()


async def main():
    parser = argparse.ArgumentParser(description="Sahayak Local Live Session Tester")
    parser.add_argument("--mode", choices=["sim", "mic"], default="sim", help="Test mode (sim or mic)")
    args = parser.parse_args()

    pool = await get_db_pool()
    try:
        if args.mode == "sim":
            await run_text_simulation(pool)
        else:
            await run_mic_session(pool)
    finally:
        await close_db_pool()


if __name__ == "__main__":
    asyncio.run(main())
