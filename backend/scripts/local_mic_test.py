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


async def main():
    parser = argparse.ArgumentParser(description="Sahayak Local Live Session Tester")
    parser.add_argument("--mode", choices=["sim", "mic"], default="sim", help="Test mode (sim or mic)")
    args = parser.parse_args()

    pool = await get_db_pool()
    try:
        if args.mode == "sim":
            await run_text_simulation(pool)
        else:
            print("Mic mode requires sounddevice / pyaudio installed locally.")
    finally:
        await close_db_pool()


if __name__ == "__main__":
    asyncio.run(main())
