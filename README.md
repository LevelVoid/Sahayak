# Sahayak — Multilingual Citizen Scheme Voice Agent & Mobile App

**Sahayak** is a real-time, zero-hallucination multilingual AI assistant helping Indian citizens discover and apply for Central and State government welfare schemes over **live voice** (Web / Mobile / PSTN telephony) and an accessible **senior-friendly mobile app** (Hindi, English, Marathi, Tamil, Bengali).

- **Live Cloud Run Backend (`asia-south1`):** https://sahayak-backend-410000033119.asia-south1.run.app
- **Live Browser Voice Demo:** https://sahayak-backend-410000033119.asia-south1.run.app/demo

---

## Architecture

```text
Citizen (Mobile App / Web / PSTN Phone)
   │
   ├── Questionnaire (REST) ──► POST /api/eligibility ──┐
   ├── Mobile/Web Voice     ──► WSS  /ws/mobile       ──┤
   ├── Twilio PSTN          ──► POST /twiml + /ws/twilio├─► Cloud Run (asia-south1)
   └── Exotel India PSTN    ──► WSS  /ws/exotel       ──┘     │
                                                              ├──► Vertex AI gemini-3.8-live (asia-south1)
                                                              ├──► Vertex AI gemini-3.5-flash-lite (asia-south1)
                                                              ├──► Vertex AI gemini-embedding-2 (global, 768-dim)
                                                              ├──► AlloyDB PostgreSQL 16 + pgvector + ScaNN
                                                              ├──► Cloud Storage (WAV call recordings)
                                                              └──► Twilio SMS (native-language checklist)
```

### Tech Stack
- **Voice Core:** Vertex AI `gemini-3.8-live` (`asia-south1`, 16kHz PCM in / 24kHz PCM out, barge-in + transcription)
- **Extraction, Escalation & SMS:** Vertex AI `gemini-3.5-flash-lite` (`asia-south1`)
- **Multilingual Embeddings:** Vertex AI `gemini-embedding-2` (`global`, `output_dimensionality=768`)
- **Database & Hybrid RAG:** AlloyDB for PostgreSQL 16 + `pgvector` + `alloydb_scann` (deterministic SQL filtering + cosine vector ranking)
- **Backend:** Python 3.12 (`uv`) + FastAPI on Google Cloud Run (`asia-south1`, `--min-instances=1`, `--session-affinity`, `--timeout=3600`)
- **Mobile App:** Expo / React Native (TypeScript) with `expo-speech` TTS and Cloud Run API integration

---

## Repository Structure

```text
.
├── AGENT.md                        # System architecture & environment specification
├── README.md
├── .env.example                    # Environment variable template
├── firebase.json                   # Firebase Hosting config for mobile web export
├── .firebaserc                     # Default Firebase/GCP project (sahayak-515309)
├── data/
│   ├── schemes.csv                 # Indian government schemes dataset (~3,400 rows)
│   └── etl_load_schemes.py         # Resumable async ETL (Flash-Lite + gemini-embedding-2 + ScaNN)
├── backend/
│   ├── Dockerfile                  # Python 3.12 + uv Cloud Run container
│   ├── pyproject.toml              # uv dependencies, pytest, ruff config
│   ├── config.py                   # Settings & dual Vertex AI clients (asia-south1 + global)
│   ├── main.py                     # FastAPI routes (/health, /demo, /api/eligibility, /twiml, /ws/*)
│   ├── db/                         # schema.sql, asyncpg+pgvector session pool, call_repository
│   ├── rag/                        # 3-stage Hybrid RAG eligibility engine
│   ├── core/                       # CallSessionState & Gemini 3.8 Live VoiceSession manager
│   ├── adapters/                   # twilio_ws.py, exotel_ws.py, mobile_ws.py, audio_utils.py
│   ├── services/                   # escalation.py, post_call_sms.py, storage.py
│   ├── static/demo.html            # Live browser voice test UI (/demo)
│   ├── scripts/                    # local_mic_test.py, run_e2e_simulation.py, trigger_demo_call.py
│   └── tests/                      # Unit & AlloyDB integration pytest suite
└── mobile/                         # Expo / React Native multilingual citizen app
    └── src/
        ├── config.ts               # Cloud Run API_BASE_URL
        ├── screens/                # Language, Question (6 steps), Phone, Results
        ├── services/               # schemeService.ts (calls POST /api/eligibility)
        ├── components/             # TopHeaderBar, BigOptionButton, SchemeCard
        ├── context/                # QuestionnaireContext, SpeechContext
        └── i18n/                   # en, hi, mr, ta, bn translations
```

---

## 1. Prerequisites

- **Python 3.12** & [`uv`](https://docs.astral.sh/uv/)
- **Node.js 20+** & `npm`
- **Google Cloud SDK (`gcloud`)** authenticated with Application Default Credentials:
  ```bash
  gcloud auth login
  gcloud auth application-default login
  ```
- **Firebase CLI** (for mobile deployment):
  ```bash
  npm install -g firebase-tools
  firebase login
  ```

---

## 2. Environment Setup

Copy `.env.example` to `.env` at the repo root and fill in your GCP, AlloyDB, GCS, and Twilio values:

```bash
cp .env.example .env
```

Key variables:
- `GCP_PROJECT_ID` (`sahayak-515309`), `GCP_LOCATION=asia-south1`, `GCP_EMBEDDING_LOCATION=global`
- `DATABASE_URL` (AlloyDB PostgreSQL URI)
- `GCS_BUCKET_NAME` (GCS bucket for call WAV recordings)
- `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER`

---

## 3. Backend Setup, ETL & Testing

### Install Dependencies
```bash
cd backend
uv sync
```

### Load Schemes into AlloyDB (Resumable ETL)
```bash
cd backend
# Quick 200-scheme prototype load
uv run python ../data/etl_load_schemes.py --limit 200

# Full ~3,400-scheme backfill (automatically skips already-loaded slugs)
uv run python ../data/etl_load_schemes.py
```

### Run Backend Locally
```bash
cd backend
uv run uvicorn main:app --host 0.0.0.0 --port 8080 --reload
```

### Run Tests & Linter
```bash
cd backend
uv run ruff check . ../data/etl_load_schemes.py
uv run pytest -v
```

### Interactive Local Voice Tests
```bash
cd backend
# Simulated Hindi multi-turn conversation against live Gemini 3.8 Live + AlloyDB
uv run python scripts/local_mic_test.py --mode sim

# Live laptop microphone & speaker session (16kHz in / 24kHz out + barge-in)
uv run python scripts/local_mic_test.py --mode mic

# 3-scenario escalation + multilingual SMS simulation
uv run python scripts/run_e2e_simulation.py
```

---

## 4. Deploy Backend to Cloud Run (`asia-south1`)

```bash
gcloud run deploy sahayak-backend \
  --source=backend \
  --region=asia-south1 \
  --project=sahayak-515309 \
  --allow-unauthenticated \
  --min-instances=1 \
  --session-affinity \
  --timeout=3600
```

Verify live endpoints:
```bash
curl https://sahayak-backend-410000033119.asia-south1.run.app/health
```

---

## 5. Run Mobile App Locally (`mobile/`)

```bash
cd mobile
npm install
npx expo start
```
Scan the QR code in **Expo Go** (Android/iOS), or press `a` / `i` / `w` to open on Android Emulator, iOS Simulator, or Web.

To override the backend URL locally, set `EXPO_PUBLIC_API_URL` in `mobile/.env`:
```env
EXPO_PUBLIC_API_URL=https://sahayak-backend-410000033119.asia-south1.run.app
```

---

## 6. Deploy Mobile App to Firebase

This repo includes [firebase.json](firebase.json) and [.firebaserc](.firebaserc) pre-wired to GCP/Firebase project **`sahayak-515309`**. You can deploy the mobile app on Firebase in **two ways**:

### Option A: Firebase Hosting (Instant Mobile Web / PWA URL)
Deploys the Expo React Native app as a responsive mobile web app at `https://sahayak-515309.web.app`:

```bash
# 1. Install dependencies & export static web bundle into mobile/dist
cd mobile
npm install
npx expo install react-dom react-native-web @expo/metro-runtime
npx expo export --platform web

# 2. Deploy from repo root to Firebase Hosting
cd ..
firebase deploy --only hosting
```

### Option B: Firebase App Distribution (Native Android `.apk`)
Distributes a real installable Android `.apk` to testers/judges via Firebase:

```bash
# 1. Generate native Android project & build release APK (requires Android Studio / JDK 17)
cd mobile
npx expo prebuild --platform android
cd android
./gradlew assembleRelease

# 2. Upload APK to Firebase App Distribution
#    (Get your Android App ID from Firebase Console -> Project Settings -> Your Apps)
firebase appdistribution:distribute \
  app/build/outputs/apk/release/app-release.apk \
  --app <YOUR_FIREBASE_ANDROID_APP_ID> \
  --release-notes "Sahayak MVP connected to Cloud Run AlloyDB backend" \
  --groups "testers"
```

> **Note:** Enable Firebase on GCP project `sahayak-515309` once in [Firebase Console](https://console.firebase.google.com/) (*Add project → select existing GCP project `sahayak-515309`*) before running `firebase deploy` or `firebase appdistribution:distribute`.
