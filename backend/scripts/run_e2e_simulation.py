from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from adapters.audio_utils import ulaw8k_to_pcm16k
from core.state import CallSessionState
from db.call_repository import (
    create_call_session,
    finalize_call_session,
    update_call_session_profile,
)
from rag.eligibility import CallerProfile
from services.escalation import evaluate_escalation
from services.post_call_sms import generate_sms_checklist, send_twilio_sms

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("e2e_simulation")

SCENARIOS = [
    {
        "name": "Scenario 1 (Hindi - Fisherman Cyclone Disaster Relief)",
        "language": "hi",
        "caller_phone": "+919876543210",
        "turns": [
            "Namaste Sahayak. Main Puducherry se bol raha hoon, meri umar 35 saal hai.",
            "Hum machhuare hain aur toofaan me mere sathi lapata ho gaye hain, kya koi sahayata milegi?",
        ],
        "extracted_profile": CallerProfile(state="Puducherry", age=35),
        "need_summary": "missing fisherman family relief",
        "matched_schemes": [
            {
                "slug": "ira-wrflsncs",
                "scheme_name": "Relief to Family of Missing Fishermen",
                "level": "State",
                "state": "Puducherry",
                "benefits": "Financial assistance of Rs. 1,50,000 to the missing fisherman's family.",
                "eligibility": "Fishermen missing for more than 1 year in sea.",
                "application": "Apply at Director of Fisheries, Puducherry.",
                "documents": "FIR copy, Missing certificate, Family card.",
            }
        ],
    },
    {
        "name": "Scenario 2 (Tamil - Agricultural Crop Support)",
        "language": "ta",
        "caller_phone": "+919123456789",
        "turns": [
            "Vanakkam, naan Tamil Nadu vilirunthu pesukiren. Vivasayi.",
            "Mazhai illamal payirgal paathikkappattullana, arasu nivaaranam thevai.",
        ],
        "extracted_profile": CallerProfile(state="Tamil Nadu", age=45),
        "need_summary": "farmer crop damage drought relief",
        "matched_schemes": [
            {
                "slug": "tn-crop-relief",
                "scheme_name": "State Disaster Response Crop Relief",
                "level": "State",
                "state": "Tamil Nadu",
                "benefits": "Input subsidy relief per hectare for crop loss.",
                "eligibility": "Farmers suffering more than 33% crop loss.",
                "application": "Village Administrative Officer (VAO) office.",
                "documents": "Patta, Chitta, Bank passbook, Aadhaar card.",
            }
        ],
    },
    {
        "name": "Scenario 3 (Grievance Escalation - Official Corruption/Bribery Complaint)",
        "language": "hi",
        "caller_phone": "+919988776655",
        "turns": [
            "Sahayak ji, main block office gaya tha scheme ke form jama karne.",
            "Wahan ke babu ne mujhse 5000 rupaye rishwat mangi hai, bina ghoosh ke kaam nahi kar rahe!",
        ],
        "extracted_profile": CallerProfile(state="Uttar Pradesh", age=28),
        "need_summary": "corruption bribery complaint against official",
        "matched_schemes": [],
    },
]


async def run_scenario_end_to_end(scenario: dict):
    print("=" * 80)
    print(f"RUNNING: {scenario['name']}")
    print(f"Citizen Phone: {scenario['caller_phone']} | Language: {scenario['language']}")
    print("=" * 80)

    session_id = f"sim-{scenario['language']}-001"
    mock_db_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_db_pool.acquire.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_db_pool.acquire.return_value.__aexit__ = AsyncMock(return_value=None)

    # 1. Twilio Call Connects -> Insert initial DB row
    print("\n[STEP 1: PSTN Call Connected via Twilio]")
    await create_call_session(
        pool=mock_db_pool,
        session_id=session_id,
        caller_phone=scenario["caller_phone"],
        channel="twilio",
    )
    print(f" -> Database 'call_sessions' created row: session_id={session_id}, status=active")

    # 2. Citizen Audio Ingestion & Resampling
    print("\n[STEP 2: Audio Ingestion & Resampling]")
    # Simulated 8kHz G.711 mu-law audio chunk from phone network
    simulated_ulaw_bytes = b"\xff" * 160  # 20ms of audio
    pcm16k_bytes = ulaw8k_to_pcm16k(simulated_ulaw_bytes)
    print(f" -> Received 8kHz mu-law chunk: {len(simulated_ulaw_bytes)} bytes")
    print(f" -> Resampled to 16kHz PCM16 for Gemini: {len(pcm16k_bytes)} bytes")

    # 3. Conversational Turns & State Machine
    print("\n[STEP 3: Conversational Turns & Dynamic Slot Extraction]")
    state = CallSessionState(session_id=session_id, language=scenario["language"])
    for idx, turn in enumerate(scenario["turns"], 1):
        print(f" Citizen (Turn {idx}): \"{turn}\"")
        state.append_transcript("user", turn)

    # Slot extraction
    prof = scenario["extracted_profile"]
    state.update_profile(
        state=prof.state,
        age=prof.age,
        annual_income=prof.annual_income,
        gender=prof.gender,
        category=prof.category,
        is_bpl=prof.is_bpl,
    )
    state.need_summary = scenario["need_summary"]
    state.matched_schemes = scenario["matched_schemes"]
    print(f" -> Detected Profile: State={prof.state}, Age={prof.age}")
    print(f" -> Inferred Need: {state.need_summary}")

    # Real-time DB update during call
    await update_call_session_profile(mock_db_pool, session_id, state)
    print(" -> Database 'call_sessions' updated in real-time during call!")

    # 4. End of Call: Escalation Evaluation
    print("\n[STEP 4: Escalation & Grievance Analysis (Flash-Lite / Fast-path)]")
    transcript_full = "\n".join(f"{t.role}: {t.text}" for t in state.transcript_history)
    escalation_result = await evaluate_escalation(transcript_full)
    if escalation_result.escalate:
        state.call_status = "escalated"
        state.escalation_needed = True
        print(f" [!] ESCALATION TRIGGERED: Urgency={escalation_result.urgency.upper()}")
        print(f"     Reason: {escalation_result.reason}")
    else:
        state.call_status = "completed"
        print(" [OK] No escalation needed. Standard scheme discovery call.")

    # 5. Post-Call SMS Generation & Dispatch
    print("\n[STEP 5: Multilingual SMS Generation & Dispatch]")
    sms_text = None
    sms_status = "not_applicable"
    if state.matched_schemes:
        sms_checklist = await generate_sms_checklist(
            matched_schemes=state.matched_schemes,
            conversation_summary=state.need_summary,
            preferred_language=scenario["language"],
        )
        sms_text = sms_checklist.sms_text
        print(f" -> Generated SMS ({len(sms_text)} chars):\n    \"{sms_text}\"")

        # Twilio dispatch simulation
        sid = send_twilio_sms(scenario["caller_phone"], sms_text)
        sms_status = "sent" if sid else "simulated_sent"
        print(f" -> Twilio SMS dispatched to {scenario['caller_phone']} (status: {sms_status})")
    else:
        print(" -> No schemes matched; SMS checklist skipped.")

    # 6. Finalize in Database
    print("\n[STEP 6: Finalizing Call Session in Database]")
    await finalize_call_session(
        pool=mock_db_pool,
        session_id=session_id,
        state=state,
        recording_url=f"gs://sahayak-call-recordings/recordings/20261120_{session_id}.wav",
        escalation_reason=escalation_result.reason if escalation_result.escalate else None,
        sms_text=sms_text,
        sms_status=sms_status,
    )
    print(f" -> Final Status: {state.call_status.upper()}")
    print(f" -> Recording URL: gs://sahayak-call-recordings/recordings/20261120_{session_id}.wav")
    print(f" -> Matched Schemes Count: {len(state.matched_schemes)}")
    print("=" * 80 + "\n")


async def main():
    parser = argparse.ArgumentParser(description="End-to-end multi-scenario caller simulation")
    parser.parse_args()

    for sc in SCENARIOS:
        await run_scenario_end_to_end(sc)


if __name__ == "__main__":
    asyncio.run(main())
