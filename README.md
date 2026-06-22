# Video2Docs

Upload a project demo video, narrate what you built, and get clean, beginner-friendly
documentation generated automatically — no local ML models, no paid APIs, runs fine on
an 8GB laptop with no GPU.

Every AI step (transcription, vision, doc writing) happens over HTTP through free-tier
cloud APIs:

- **Transcription** — [Groq](https://groq.com) running `whisper-large-v3-turbo`
- **Vision** (reading code/UI/terminal frames) — [Google Gemini](https://ai.google.dev) running `gemini-2.0-flash`
- **Doc-writing LLM** — Groq running `llama-3.3-70b-versatile` (falls back to `gpt-oss-120b`)

## Getting free API keys

### Groq (transcription + doc-writing LLM)

1. Go to [console.groq.com](https://console.groq.com) and sign up (no credit card required).
2. Open **API Keys** in the left sidebar and click **Create API Key**.
3. Copy the key — it starts with `gsk_`.

### Google Gemini (vision)

1. Go to [aistudio.google.com/apikey](https://aistudio.google.com/apikey) and sign in with a Google account.
2. Click **Create API key** (the free tier needs no credit card).
3. Copy the key.

Put both keys in `.env` (see setup below). Free tiers have rate limits — if a job fails
with a rate-limit error, use the **Retry** button in the UI; only the failed step re-runs,
not the whole pipeline.

## Requirements

- Python 3.11+ (3.14 has been tested and works)
- Node.js 18+
- [ffmpeg](https://ffmpeg.org/download.html) installed and on your `PATH` (used for audio/keyframe extraction — verify with `ffmpeg -version`)

## Setup

### 1. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in `GROQ_API_KEY` and `GEMINI_API_KEY`.

The frontend needs its own copy of the `NEXT_PUBLIC_*` variables (Next.js only reads
env files from inside `frontend/`, not the project root):

```bash
cp .env.example frontend/.env.local
```

(Only the `NEXT_PUBLIC_*` lines in that file matter — the rest are ignored by Next.js.)

### 2. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API runs at `http://localhost:8000`. A SQLite database file (`video2docs.db`) and
the `storage/`, `docs_output/` folders are created automatically on first run.

### 3. Frontend

In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`, drag in a demo video, and watch it turn into docs.

## How it works

1. You upload a video. The backend checks its size/length against the limits in `.env`,
   saves it, and creates a job.
2. A background task extracts the audio track with ffmpeg and sends it to Groq for
   transcription.
3. ffmpeg also pulls a sparse set of keyframes (about one every 10-15 seconds, capped at
   `MAX_KEYFRAMES`), and each one is sent to Gemini to describe what's on screen.
4. The transcript and frame descriptions are combined and sent to the doc-writing LLM
   twice: once to extract structured facts (project name, tech stack, features, setup
   steps, timeline), and once to write the final markdown doc in a fixed,
   beginner-friendly template.
5. The frontend polls `/status/{job_id}` and shows live progress, then renders the
   finished doc with copy/download buttons.

If a step fails (e.g. a rate limit), the job is marked `failed` with the error message.
Hitting **Retry** re-runs only the step that failed — completed steps (transcript, frame
descriptions, extracted facts) are cached and skipped.

## Project structure

```
video2docs/
├── frontend/           Next.js + Tailwind UI
├── backend/
│   └── app/
│       ├── config.py              the only place that reads .env
│       ├── api/routes/             upload, status, docs endpoints
│       ├── services/
│       │   ├── transcription/      Groq Whisper adapter (+ base interface)
│       │   ├── vision/             Gemini adapter (+ base interface)
│       │   ├── doc_generation/     Groq LLM adapter (+ base interface)
│       │   └── video_processing/   ffmpeg wrapper
│       ├── pipeline/orchestrator.py   runs the job step by step
│       ├── prompts/doc_template.py    the documentation prompt templates
│       └── models/                 SQLAlchemy models (Job, Document)
├── storage/            uploaded videos + temp audio/frames (gitignored)
└── docs_output/        generated markdown docs (gitignored)
```

## Swapping providers or models

Everything is driven by environment variables in `.env` — change a model name or
provider there and restart the backend, no code changes needed. To add a new provider
(e.g. a different transcription API), implement the relevant `base.py` interface in
`backend/app/services/<concern>/` and wire it into that folder's provider factory.

## Limits (configurable in `.env`)

- `MAX_UPLOAD_MB` — max upload size (default 300MB)
- `MAX_VIDEO_MINUTES` — max video length (default 10 minutes)
- `MAX_KEYFRAMES` — max number of keyframes analyzed per video (default 12)
