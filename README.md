# Baby Mama Studio

**Baby Mama & Baby Papa** is an original family-friendly animated story series. The studio contains a 100-episode catalogue, character bible, individual episode story seeds, screenplay generation, optional voice generation, a dashboard, media QA and social-platform adapters.

## Implemented in this repository
- 100 episodes across 10 seasons, each with its own story premise, challenge, activity and resolution.
- A permanent character bible and consistency prompt embedded into every generated scene.
- Six-scene episode script, 240-second scene plan, dialogue/narration lines, visual prompts, 15–60 second short-form script and social copy.
- Provider-neutral character and scene generation packs: one reference prompt per cast member, six separate scene prompt JSON files, continuity reference paths and a generation-status manifest. This preparation step makes no external provider calls and spends no credits.
- Optional AI voice generation through the community-maintained `edge-tts` Python package, producing separate full-episode and Short/Reel narration tracks with independently timed SRT captions.
- Dashboard controls to generate/listen to the voice track and download a production ZIP.
- Local FFmpeg assembly from six uploaded scene clips, with burned-in captions and a separate six-beat 9:16 Short/Reel edit.
- Strict FFprobe release gates: landscape must be 3–5 minutes and vertical must be 15–60 seconds; out-of-range duration blocks release.
- YouTube and Instagram publishing adapters with disabled-by-default publishing and duplicate-send protection.

## What is not yet automated
This code does **not** generate finished animated video scenes. It creates story and visual prompts, and it can create speech audio after the optional voice dependency is installed. The actual animated footage still requires a video-generation service and editing into:
- YouTube master: 16:9, target 3–5 minutes.
- Shorts/Reels: 9:16, target 15–60 seconds.

Higgsfield's developer API is a separate paid service with a prepaid API balance. A website plan does not automatically include API generation credit. Do not configure an API key, enable billing or submit paid generation without the responsible adult account owner choosing a model and approving the spending limit. See `docs/MEDIA_GENERATION.md`.

## Windows setup (one-run helper)
1. Install Python 3.11+ and FFmpeg, then download/clone this repository to your Windows PC.
2. Open PowerShell in the repository folder and run:
   ```powershell
   Set-ExecutionPolicy -Scope Process Bypass
   .\\scripts\\setup_windows.ps1
   ```
   The helper creates `.env` if needed, explicitly keeps publishing disabled, installs local voice dependencies, verifies the catalogue, exports all 100 written episode packs, starts the API and worker in separate PowerShell windows, and opens the dashboard at `http://127.0.0.1:8000`.
3. If you prefer manual setup, follow the steps below.

## Manual Windows setup
1. Install Python 3.11+ and FFmpeg (or Docker Desktop).
2. Copy `.env.example` to `.env`. Keep `PUBLISHING_ENABLED=false` and `AUTO_PUBLISH=false`.
3. Install dependencies:
   ```powershell
   pip install -r requirements-dev.txt -r requirements-media.txt
   ```
4. Start the API and worker in separate PowerShell terminals:
   ```powershell
   uvicorn app.main:app --reload
   ```
   ```powershell
   python -m app.worker
   ```
5. Open `http://localhost:8000`.

Docker: `docker compose up --build` (the API and worker share the local data and storage volumes).

## Prepare all 100 written episode packs
```powershell
python scripts/export_all_scripts.py
```
This writes each episode's screenplay, shot list, voice lines, short-form script, social copy and render manifest under `storage/preproduction/BM-001` through `BM-100`. It does not produce video footage.

## Create one production
1. Select an episode in the dashboard and create a batch of one.
2. When the worker marks it `awaiting_assets`, open or download its production pack.
3. Select **Generate voice**; then **Play voice** to review the MP3 and check SRT subtitles.
4. Generate the six scene clips and character references with a provider selected and authorized by the responsible account owner. Save each scene as MP4.
5. Upload the six scene MP4s in the episode card, generate the voice tracks, then choose **Assemble episode + Short**. The local app builds the 16:9 master and a separate 9:16 six-beat Short with its own narration and captions.
6. Review both finished exports and run the technical QA checks. Duration outside the platform targets blocks release.
7. Publishing integrations remain off. Account authorization and any public release must be handled and reviewed by the responsible adult account owner.

## API
- `GET /health`, `GET /api/configuration`, `GET /api/episodes`, `GET /api/characters`
- `POST /api/jobs`, `POST /api/jobs/batch`, `GET /api/jobs`, `GET /api/jobs/{job_id}`
- `GET /api/jobs/{job_id}/script`
- `POST /api/jobs/{job_id}/voice`, `GET /api/jobs/{job_id}/voice`
- `GET /api/jobs/{job_id}/production-pack`
- `POST /api/jobs/{job_id}/assets` (master, vertical, or scene_01–scene_06), `POST /api/jobs/{job_id}/assemble`, `POST /api/jobs/{job_id}/quality-check`
- `POST /api/jobs/{job_id}/publish/{youtube|youtube_short|instagram}`

Tests: `python scripts/verify_catalogue.py` and `pytest -q`.

Never commit API keys, OAuth tokens, client-secret files, generated private media or personal information. Publishing and any paid generation must stay disabled until the responsible adult account owner has reviewed and authorized the setup.
