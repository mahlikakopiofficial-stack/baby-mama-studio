# Baby Mama Studio

**Baby Mama & Baby Papa** is an original, family-friendly short and long-form children's entertainment series. This repository contains the production planning app and workflows for a 100-episode roadmap.

## What this project provides
- A 100-episode catalogue across 10 seasons.
- A canonical character bible for Baby Mama, Baby Papa and recurring friends.
- Story-pack generation: episode script, six-scene shot list, narration draft and social copy.
- Batch job queue and a web dashboard.
- Asset upload workflow for landscape YouTube episodes and vertical Shorts/Reels.
- FFprobe quality checks before release.
- YouTube Data API and Instagram Graph API publishing adapters.
- Docker setup, CI tests, security controls and cloud deployment guidance.

## Current integration status
This is a **production-planning and orchestration foundation**, not an unlimited AI-video service. Real video/image/voice generation requires a separately authorized provider; the app creates story packs and accepts finished video assets. Publishing is disabled by default. YouTube uploads default to private, and content is marked made-for-kids in upload metadata. A parent/guardian or authorized adult account owner must manage platform verification, OAuth and any paid services.

## Quick start (Windows)
1. Install Python 3.11+ and FFmpeg, or install Docker Desktop.
2. Copy `.env.example` to `.env`. Keep publishing disabled while testing.
3. Run `docker compose up --build`, or use the Python instructions below.
4. Open `http://localhost:8000`.
5. Select one episode, create a batch, and review the generated story pack.

Python:
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```
In a second terminal run `python -m app.workers.runner`.

## Production flow
`planned → queued → scripting → awaiting_assets → review_required → ready → publishing → published`

The dashboard lets you:
1. Choose one episode or a batch of up to 10.
2. Generate its script, narration and shot-list.
3. Upload a finished 16:9 MP4 and a separate 9:16 MP4.
4. Run media validation. Both cuts must pass before a job can be marked ready.
5. Use the optional platform adapters after credentials are configured and an adult account owner approves the release setup.

## API
- `GET /health`
- `GET /api/configuration` — reports missing integrations without exposing secrets.
- `GET /api/episodes`
- `POST /api/jobs` — `{"episode_id":"BM-001"}`
- `POST /api/jobs/batch` — `{"episode_ids":["BM-001","BM-002"]}`
- `GET /api/jobs`
- `GET /api/jobs/{job_id}`
- `POST /api/jobs/{job_id}/assets` — multipart `asset_type` and `file`
- `POST /api/jobs/{job_id}/quality-check`
- `POST /api/jobs/{job_id}/publish/youtube`
- `POST /api/jobs/{job_id}/publish/youtube_short`
- `POST /api/jobs/{job_id}/publish/instagram`

## Test
`pip install -r requirements-dev.txt`, then run `python scripts/verify_catalogue.py` and `pytest -q`.

## Security
Never commit `.env`, OAuth tokens, client-secret files, access tokens, private media or personal information. See `docs/SAFETY_AND_PUBLISHING.md`, `docs/PROVIDERS.md`, `docs/OPERATIONS.md`, `docs/CLOUD_DEPLOYMENT.md` and `docs/CONNECTION_CHECKLIST.md`.