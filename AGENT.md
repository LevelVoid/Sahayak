# AGENT.md — Multilingual Citizen Scheme Voice Agent

## 1. Project Overview
We are building a real-time, multilingual Voice AI system for Indian citizens to discover government welfare schemes with **zero hallucination**. It operates over two channels using a single shared backend:
1. **PSTN Phone Calls** via Twilio Media Streams (with automatic Caller ID / CLI capture and post-call native-language SMS checklists).
2. **Cross-Platform Mobile App** via React Native CLI (Android APK + iOS) over WebSockets.

*Note: Step 6 (Operator Command Center TUI) is out of scope for the current MVP.*

---

## 2. Architecture & Tech Stack (GCP-First, India-Focused)

- **Cloud & Region:** Google Cloud Platform (GCP), pinned to `asia-south1` (Mumbai) for all compute, database, storage, and live AI endpoints.
- **Voice AI Core:** Vertex AI `gemini-3.8-live` (`asia-south1`) — native speech-to-speech (`16kHz` PCM in, `24kHz` PCM out) with automatic Indic language/dialect detection and built-in input/output audio transcription.
- **Structured Extraction & Post-Call Summaries:** Vertex AI `gemini-3.5-flash-lite` (`asia-south1`).
- **Embeddings:** Vertex AI `gemini-embedding-2` (`output_dimensionality=768`, called via `global` endpoint as it is hosted on global/US/EU).
- **Database & Hybrid RAG:** Cloud SQL for PostgreSQL 16 (`asia-south1`) with `pgvector` extension.
- **Backend API & Orchestrator:** Python 3.12 + FastAPI deployed on Cloud Run (`asia-south1`, `--min-instances=1`, `--session-affinity`, `--timeout=3600`).
- **Audio Storage:** Google Cloud Storage (`asia-south1`).
- **Telephony & SMS:** Twilio Programmable Voice (Media Streams `8kHz G.711 μ-law`) + Twilio Programmable SMS.
- **Mobile Client:** React Native CLI (TypeScript) using `react-native-audio-api` (v1.0+) for full-duplex audio with hardware Acoustic Echo Cancellation (AEC).

---

## 3. Monorepo Structure

```text
/
├── AGENT.md
├── data/
│   ├── schemes.csv                  # Kaggle: jainamgada45/indian-government-schemes
│   └── etl_load_schemes.py          # CSV cleaner + Flash-Lite extractor + pgvector loader
├── backend/
│   ├── main.py                      # FastAPI entrypoint, /health, /twiml, WebSocket routes
│   ├── config.py                    # Env vars & GCP client initialization
│   ├── db/
│   │   ├── schema.sql               # PostgreSQL + pgvector tables & HNSW index
│   │   └── session.py               # Asyncpg / SQLAlchemy pool
│   ├── rag/
│   │   └── eligibility.py           # 3-Stage Hybrid RAG (SQL Filter -> Vector Rank -> Strict JSON)
│   ├── core/
│   │   ├── voice_session.py         # Channel-agnostic Gemini 3.8 Live session + tool router
│   │   └── slot_state.py            # Pydantic CallSessionState for deterministic slot filling
│   ├── adapters/
│   │   ├── twilio_ws.py             # /ws/twilio (8kHz u-law <-> 16k/24k PCM + barge-in clear)
│   │   └── mobile_ws.py             # /ws/mobile (Raw 16k/24k PCM binary + JSON UI events)
│   ├── services/
│   │   ├── post_call_sms.py         # Flash-Lite native-language checklist + Twilio SMS
│   │   └── escalation.py            # Rule + sentiment escalation classifier
│   ├── tests/
│   │   └── test_eligibility.py      # Zero-hallucination & SQL boundary tests
│   └── Dockerfile
└── mobile/                          # React Native CLI (Android APK + iOS)
    ├── src/
    │   ├── audio/VoiceClient.ts     # react-native-audio-api + OkHttp/WS binary+JSON client
    │   ├── screens/HomeScreen.tsx
    │   ├── screens/CallScreen.tsx
    │   └── screens/SummaryScreen.tsx
    ├── android/
    └── ios/