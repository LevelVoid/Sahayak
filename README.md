# Sahayak — Multilingual Citizen Scheme Voice Agent & Accessible Mobile App

**Sahayak** (*सहायक*) is a real-time, zero-hallucination, multilingual Voice AI and mobile platform designed to help Indian citizens discover, verify eligibility for, and apply to Central and State government welfare schemes—over **any basic phone call (PSTN)**, a **live web voice interface**, or an **accessible 5-language mobile app** (Hindi, English, Marathi, Tamil, and Bengali).

> **Note:** Cloud deployments have been spun down after the buildathon demo. Follow the [Setup & Running Locally](#6-setup--running-locally) and [Deployment](#7-deployment) sections below to run or deploy your own instance.

---

## 1. The Need & Problem Statement

Hundreds of Central and State government welfare schemes exist across India (pensions, farmer subsidies, disaster relief, scholarships, insurance, housing), yet millions of eligible citizens never receive them due to **four compounding barriers**:

| Barrier | Ground Reality | How Sahayak Solves It |
|---|---|---|
| **Lack of Literacy** | Existing portals (`myScheme`, state websites) require reading dense English/formal text and filling long forms. | Native voice-first conversation (`gemini-3.8-live`) + 5-language Read-Aloud TTS — zero reading or typing required. |
| **Lack of Technology** | Rural and elderly citizens often rely on ₹1,000 2G keypad phones without smartphones, apps, or reliable mobile data. | **Phone-first PSTN architecture** (Twilio / Exotel) works over a standard cellular voice call with no app or internet, alongside a lightweight mobile web/Expo app. |
| **Lack of Accessibility** | Complex menus, small text, and unclear document lists cause repeated lost daily-wage trips to government offices. | Senior-friendly UI (large tap targets, high contrast, audio replay), mid-sentence voice **barge-in**, and a **<300-character native-language SMS checklist** listing exact documents and the office to visit. |
| **Lack of Awareness** | Citizens rarely know which state or central schemes apply to their age, occupation, income, or crisis. | **3-Stage Hybrid RAG** (AlloyDB SQL + ScaNN) surfaces strictly eligible schemes with **0% hallucination**, plus automatic escalation for urgent distress or bribery (`rishwat`) grievances. |

---

## 2. System Architecture

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│                         1. CITIZEN CHANNELS (FRONTENDS)                      │
├──────────────────────────┬───────────────────────────┬───────────────────────┤
│  Firebase Hosting / Expo │  Live Web Voice Demo      │  PSTN Telephony       │
│  Mobile / Web App        │  FastAPI GET /demo        │  Twilio / Exotel      │
│  • 5-lang accessible UI  │  • Browser Mic (AEC on)   │  • 8kHz μ-law (Twilio)│
│  • TTS + /api/tts MP3    │  • 16kHz in / 24kHz out   │  • 16kHz PCM (Exotel) │
│  • 6-step Questionnaire  │  • Live cards & barge-in  │  • Works on 2G phones │
└─────────────┬────────────┴─────────────┬─────────────┴───────────┬───────────┘
              │ POST /api/eligibility    │ WSS /ws/mobile          │ POST /twiml
              │ GET  /api/tts            │ (Raw PCM + JSON UI)     │ WSS /ws/twilio
              │                          │                         │ WSS /ws/exotel
              ▼                          ▼                         ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│          2. FASTAPI BACKEND ON GOOGLE CLOUD RUN (asia-south1, Mumbai)        │
│   --min-instances=1  •  --session-affinity  •  --timeout=3600 (60m calls)    │
├──────────────────────────────────────────────────────────────────────────────┤
│  Transport Adapters (adapters/)                                              │
│  • mobile_ws.py  — 16kHz/24kHz raw PCM + live JSON UI events                 │
│  • twilio_ws.py  — 8kHz G.711 μ-law ↔ 16k/24k PCM resampling + barge-in      │
│  • exotel_ws.py  — India Voicebot PCM16 (320-byte aligned) + barge-in        │
├──────────────────────────────────────────────────────────────────────────────┤
│  Shared Real-Time Voice Core (core/voice_session.py + core/state.py)         │
│  • Persistent bidirectional WebSocket to Vertex AI gemini-3.8-live           │
│  • Deterministic Pydantic CallSessionState (profile slots + transcripts)     │
│  • Built-in input/output transcription + instant barge-in interruption       │
│  • Zero-hallucination tool binding: check_scheme_eligibility()               │
├──────────────────────────────────────────────────────────────────────────────┤
│  3-Stage Hybrid RAG Engine (rag/eligibility.py)                              │
│  • Stage A: Hard SQL WHERE (audience, state/level, age, income, gender, BPL) │
│  • Stage B: AlloyDB ScaNN 768-dim cosine similarity ranking                  │
│  • Stage C: Grounded Top-3 DB rows + Flash-Lite verification & translation   │
├──────────────────────────────────────────────────────────────────────────────┤
│  Post-Call Intelligence & Audit (services/ + db/call_repository.py)          │
│  • escalation.py       — <1ms keyword fast-path + Flash-Lite severity triage │
│  • post_call_sms.py    — Flash-Lite <300-char native SMS + Twilio SMS        │
│  • scheme_localizer.py — Flash-Lite relevance filter + 5-lang translation    │
│  • storage.py          — 16kHz WAV call recording upload to GCS              │
└───────────────┬──────────────────────────────┬───────────────────────────────┘
                │                              │
                ▼                              ▼
┌──────────────────────────────────┐  ┌────────────────────────────────────────┐
│  3. VERTEX AI (Dual-Region)      │  │  4. DATA & STORAGE LAYER               │
│  • asia-south1 (Mumbai):         │  │  • AlloyDB for PostgreSQL (PG 18)      │
│    - gemini-3.8-live (Voice)     │  │    - pgvector + alloydb_scann index    │
│    - gemini-3.5-flash-lite       │  │    - schemes (filter cols + 768d vec)  │
│      (ETL, Verify/Translate,     │  │    - call_sessions (JSONB audit logs)  │
│       Escalation, SMS)           │  │  • Google Cloud Storage (asia-south1)  │
│  • global:                       │  │    - Call WAV audio archive            │
│    - gemini-embedding-2 (768d)   │  │                                        │
└──────────────────────────────────┘  └────────────────────────────────────────┘
```

### How the 3 Core Flows Work

1. **Offline Dataset ETL (`data/etl_load_schemes.py`):**
   - Cleans `data/schemes.csv` (~3,400 Indian Central & State schemes), skips already-loaded slugs in AlloyDB for resumability, runs concurrent `gemini-3.5-flash-lite` workers (`temp=0.0`, Pydantic JSON schema) to extract deterministic filter columns (`state`, `target_audience`, `min_age`, `max_age`, `max_income`, `gender`, `category`, `bpl_required`), generates batched 768-dim multilingual vectors via `gemini-embedding-2` (`location="global"`), upserts into AlloyDB, and builds the `alloydb_scann` cosine index.
2. **Real-Time Voice Call (Web `/ws/mobile`, Twilio `/ws/twilio`, Exotel `/ws/exotel`):**
   - Streams 16kHz PCM in / 24kHz PCM out directly with `gemini-3.8-live` in `asia-south1`.
   - Supports natural **barge-in** (`interrupted=True` → instant `clear` / `clear_audio` buffer flush).
   - When the citizen shares their state/need/age/income, Gemini calls `check_scheme_eligibility()` → AlloyDB Hybrid RAG returns strictly grounded DB rows → Gemini speaks only real schemes.
   - On hang-up, uploads the 16kHz WAV to GCS, runs dual-layer escalation, sends a native-language SMS checklist, and finalizes the `call_sessions` audit record in AlloyDB.
3. **Accessible Mobile / Web Questionnaire (`mobile/` on Firebase Hosting):**
   - 5-language guided questionnaire (`en`, `hi`, `mr`, `ta`, `bn`) with Read-Aloud TTS (native OS speech + `/api/tts` MP3 fallback so Bangla and Tamil speak reliably on every browser).
   - Submits normalized answers to `POST /api/eligibility`, where `verify_and_localize_schemes()` filters out unrelated rows and translates matched schemes into the user's selected language (or renders a clearly labeled localized sample scheme when no exact match exists).

---

## 3. Technologies Used & Architectural Rationale

| Technology | Role in Sahayak | Why This (Over Alternatives) |
|---|---|---|
| **Vertex AI `gemini-3.8-live` (`asia-south1`)** | Real-time native audio-to-audio voice agent, VAD, barge-in, transcription | Eliminates multi-hop STT → LLM → TTS latency (2–4s) and handles Indian code-switching (*Hinglish*, Tamil, Bengali, Marathi) natively in Mumbai (`asia-south1`). |
| **Vertex AI `gemini-3.5-flash-lite` (`asia-south1`)** | ETL extraction, eligibility verification, 5-language translation, escalation, SMS | Fast (~400ms), low-cost structured JSON output (`Pydantic`) where regex fails on messy government text and heavyweight models are unnecessarily slow. |
| **Vertex AI `gemini-embedding-2` (`global`, 768-dim)** | Multilingual semantic embeddings | Cross-lingual matching (Hindi/Tamil/Bengali/Marathi queries match English scheme docs); 768-dim Matryoshka vectors cut index RAM by 4× vs 3072-dim. |
| **AlloyDB for PostgreSQL + `pgvector` + `alloydb_scann`** | Hybrid RAG (`schemes`) & call audit (`call_sessions`) | Unlike standalone vector DBs (Pinecone/Qdrant), enforces strict SQL `WHERE` eligibility guards (`age`, `state`, `income`, `audience`, `BPL`) *inline* with Google's ScaNN vector index in **1.39 ms** server-side. |
| **Python 3.12 (`uv`) + FastAPI + `asyncpg`** | Async REST & bidirectional WebSocket backend | High-concurrency non-blocking audio streaming, fast binary Postgres/pgvector driver, deterministic `uv.lock` builds. |
| **Google Cloud Run (`asia-south1`)** | Serverless container hosting | Supports 60-min sticky WebSockets (`--session-affinity`, `--timeout=3600`) and zero cold starts (`--min-instances=1`), unlike Cloud Functions; automatic IAM Service Account auth. |
| **Twilio Media Streams & Exotel Voicebot** | PSTN telephony + Programmable SMS | Enables true last-mile access on 2G feature phones via thin transport adapters sharing one `VoiceSession` core. |
| **Expo / React Native + Firebase Hosting + `gTTS`** | Cross-platform citizen app & reliable Indian-language TTS | Single TypeScript codebase deploys to Firebase Hosting (web/PWA), Android APK, and iOS; `/api/tts` guarantees Bangla & Tamil audio even when browsers lack local voices. |

---

## 4. Verified Prototype Benchmarks

- **AlloyDB SQL + ScaNN Query Latency:** **1.39 ms** server-side (`EXPLAIN ANALYZE`, well under our 100 ms target).
- **Retrieval & Grounding:** **5/5** live AlloyDB RAG guard tests passing (exact positive match, audience guard excluding institutional `astpss`, age boundary guard excluding `75 > 60`, state isolation guard, and latency check) — **0% hallucinated schemes**.
- **Automated Test Suite:** **18/18** passing (13 backend unit tests + 5 live AlloyDB integration tests) + zero `ruff` lint errors.
- **Language Coverage:** Verified live across **Hindi, English, Marathi, Tamil, and Bengali** (mobile UI, `/api/eligibility` translation, `/api/tts` MP3 synthesis, and live `gemini-3.8-live` voice).

---

## 5. Repository Structure

```text
.
├── AGENT.md                        # Architecture & environment specification
├── README.md
├── .env.example                    # Environment variable template
├── firebase.json                   # Firebase Hosting config (serves mobile/dist)
├── .firebaserc                     # Default Firebase project
├── data/
│   ├── schemes.csv                 # Indian government schemes dataset (~3,400 rows)
│   └── etl_load_schemes.py         # Resumable async ETL (Flash-Lite + gemini-embedding-2 + ScaNN)
├── backend/
│   ├── Dockerfile                  # Python 3.12 + uv Cloud Run container
│   ├── pyproject.toml              # uv dependencies, pytest, ruff config
│   ├── config.py                   # Settings & dual Vertex AI clients (asia-south1 + global)
│   ├── main.py                     # FastAPI routes (/health, /demo, /api/eligibility, /api/tts, /twiml, /ws/*)
│   ├── db/                         # schema.sql, asyncpg+pgvector session pool, call_repository.py
│   ├── rag/                        # 3-stage Hybrid RAG eligibility engine
│   ├── core/                       # CallSessionState & Gemini 3.8 Live VoiceSession
│   ├── adapters/                   # mobile_ws.py, twilio_ws.py, exotel_ws.py, audio_utils.py
│   ├── services/                   # scheme_localizer.py, escalation.py, post_call_sms.py, storage.py
│   ├── static/demo.html            # Live browser voice demo UI (/demo)
│   ├── scripts/                    # local_mic_test.py, run_e2e_simulation.py, trigger_demo_call.py
│   └── tests/                      # Unit & AlloyDB integration pytest suite
└── mobile/                         # Expo / React Native multilingual citizen app
    └── src/
        ├── config.ts               # Backend API_BASE_URL
        ├── screens/                # LanguageScreen, QuestionScreen, PhoneScreen, ResultsScreen
        ├── services/               # schemeService.ts (REST integration + sample fallback)
        ├── components/             # TopHeaderBar, BigOptionButton, SchemeCard
        ├── context/                # QuestionnaireContext, SpeechContext (TTS + /api/tts fallback)
        └── i18n/                   # en, hi, mr, ta, bn translations
```

---

## 6. Setup & Running Locally

### Prerequisites
- **Python 3.12** & [`uv`](https://docs.astral.sh/uv/)
- **Node.js 20+** & `npm`
- **Google Cloud SDK (`gcloud`)** authenticated:
  ```bash
  gcloud auth login
  gcloud auth application-default login
  ```

### Environment Variables
```bash
cp .env.example .env
```
Configure `GCP_PROJECT_ID`, `DATABASE_URL` (AlloyDB PostgreSQL URI), `GCS_BUCKET_NAME`, and `TWILIO_*` in `.env`.

### Backend Setup, ETL & Tests
```bash
cd backend
uv sync

# Load first 200 schemes (fast prototype) or omit --limit for all ~3,400 schemes
uv run python ../data/etl_load_schemes.py --limit 200

# Run linter & test suite
uv run ruff check . ../data/etl_load_schemes.py
uv run pytest -v

# Start local FastAPI server
uv run uvicorn main:app --host 0.0.0.0 --port 8080 --reload
```

### Local Interactive Voice & E2E Harnesses
```bash
cd backend
uv run python scripts/local_mic_test.py --mode sim   # Simulated live Gemini 3.8 + AlloyDB call
uv run python scripts/local_mic_test.py --mode mic   # Live laptop mic & speaker session
uv run python scripts/run_e2e_simulation.py          # 3-scenario escalation + multilingual SMS test
```

### Mobile App Locally
```bash
cd mobile
npm install
npx expo start
```

---

## 7. Deployment

### Backend → Google Cloud Run (`asia-south1`)
```bash
gcloud run deploy sahayak-backend \
  --source=backend \
  --region=asia-south1 \
  --project=<YOUR_GCP_PROJECT_ID> \
  --allow-unauthenticated \
  --min-instances=1 \
  --session-affinity \
  --timeout=3600
```

### Mobile App → Firebase Hosting (Mobile Web / PWA)
```bash
cd mobile
npm install
npx expo export --platform web
cd ..
npx -y firebase-tools@latest deploy --only hosting --project <YOUR_GCP_PROJECT_ID>
```

### Mobile App → Firebase App Distribution (Native Android `.apk`)
```bash
cd mobile
npx expo prebuild --platform android
cd android && ./gradlew assembleRelease
npx -y firebase-tools@latest appdistribution:distribute \
  app/build/outputs/apk/release/app-release.apk \
  --app <YOUR_FIREBASE_ANDROID_APP_ID> \
  --groups "testers"
```
