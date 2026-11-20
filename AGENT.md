# AGENT.md — Multilingual Citizen Scheme Voice Agent (Call + React Native)

## 1. Project Overview
Build a real-time, multilingual Voice AI system for Indian citizens to discover government welfare schemes over **PSTN phone calls (Twilio)** and a **cross-platform mobile app (React Native — Android APK & iOS)**.
- **Scope:** Steps 1–5 of the architecture (Telephony/Mobile Ingestion, Real-Time Voice Core, Hybrid RAG Eligibility Engine, FastAPI Backend & Escalation, Post-Call SMS/Checklist).
- **Out of Scope (for now):** Operator Command Center TUI / Admin Dashboard.

## 2. Tech Stack & Strict Environment Rules
- **Cloud Provider:** Google Cloud Platform (GCP), pinned to **`asia-south1` (Mumbai)** for minimum round-trip latency.
- **IDE & DB Tooling:** Antigravity IDE with **Google Cloud Data Agent Kit** (use Data Agent Kit MCP tools for Cloud SQL inspection, migrations, and GCS checks).
- **AI Models (Vertex AI via `google-genai` SDK):**
  - **Voice Core:** `gemini-3.8-live` in `asia-south1` (Native Audio-to-Audio, 16kHz PCM in / 24kHz PCM out, built-in input/output transcription).
  - **ETL Extraction, Escalation & Post-Call SMS:** `gemini-3.5-flash-lite` in `asia-south1`.
  - **Embeddings:** `gemini-embedding-2` (`output_dimensionality=768`) — **IMPORTANT:** instantiate a separate client with `location="global"` for embeddings, as `gemini-embedding-2` is hosted on `global`/`us`/`eu`.
- **Database:** Cloud SQL for PostgreSQL 16 + `pgvector` extension (`asia-south1`).
- **Backend:** Python 3.12 (using uv) + FastAPI deployed on **Cloud Run** (`asia-south1`, `--min-instances=1`, `--session-affinity`, `--timeout=3600`).
- **Storage:** Google Cloud Storage (GCS) bucket in `asia-south1` for call WAV recordings.
- **Telephony & SMS:** Twilio Media Streams (`8kHz G.711 μ-law` WebSocket) + Twilio Programmable SMS.
- **Mobile App:** React Native CLI (TypeScript) using `react-native-audio-api` (v1.0+) for full-duplex PCM audio with hardware Acoustic Echo Cancellation (AEC).

## 3. Repository Structure
```text
/
├── agent.md
├── data/
│   ├── schemes.csv                  # Full Kaggle dataset: jainamgada45/indian-government-schemes
│   └── etl_load_schemes.py          # Async, batched, resumable ETL with --limit flag
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py                      # FastAPI entrypoint, /health, /twiml, WS routes
│   ├── config.py                    # Env vars & Vertex AI clients (asia-south1 + global)
│   ├── db/
│   │   ├── schema.sql               # PostgreSQL + pgvector tables
│   │   └── session.py               # Async SQLAlchemy / asyncpg pool
│   ├── rag/
│   │   └── eligibility.py           # 3-Stage Hybrid RAG (SQL filter + pgvector + grounding)
│   ├── core/
│   │   ├── state.py                 # Pydantic CallSessionState (deterministic slots)
│   │   └── voice_session.py         # Shared Gemini 3.8 Live bidirectional session manager
│   ├── adapters/
│   │   ├── twilio_ws.py             # /ws/twilio (8kHz u-law <-> 16kHz/24kHz PCM + barge-in)
│   │   └── mobile_ws.py             # /ws/mobile (16kHz/24kHz raw PCM + JSON UI events)
│   ├── services/
│   │   ├── escalation.py            # Rule + Flash-Lite sentiment/grievance classifier
│   │   └── post_call_sms.py         # Flash-Lite native-language checklist + Twilio SMS
│   ├── scripts/
│   │   └── local_mic_test.py        # Local mic/speaker CLI tester for Step 2
│   └── tests/
│       └── test_eligibility.py      # Zero-hallucination pytest suite
└── mobile/                          # React Native CLI (Android APK + iOS)
    └── src/
        ├── audio/VoiceClient.ts     # WebSocket + react-native-audio-api (AEC enabled)
        └── screens/
            ├── HomeScreen.tsx
            ├── CallScreen.tsx       # Live transcript, profile chips, scheme cards
            └── SummaryScreen.tsx    # Post-call native-language checklist