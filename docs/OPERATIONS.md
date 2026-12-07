# Operations

## Windows quick start
1. Install Python 3.11+ and FFmpeg or Docker Desktop.
2. Copy `.env.example` to `.env`. Keep `PUBLISHING_ENABLED=false` and `AUTO_PUBLISH=false`.
3. Install `pip install -r requirements-media.txt` (this also installs the core app dependencies).
4. Start the API with `uvicorn app.main:app --reload`.
5. In a second terminal run `python -m app.worker`.
6. Open `http://localhost:8000`.

## Export all episode scripts
Run `python scripts/export_all_scripts.py`. It creates 100 separate preproduction packs under `storage/preproduction/`, including six-scene scripts, dialogue, voice lines, visual prompts, short-form copy, social copy and render manifests.

## Create a pilot
1. Create a job for BM-001 in the dashboard.
2. Wait for the worker to create the story pack.
3. Click **Generate voice**, then **Play voice** to listen. Check the generated SRT subtitles.
4. Download the production pack ZIP and use its scene prompts and character bible in a video provider that the responsible adult owner has authorized.
5. Edit the footage and voice into one 16:9 3–5 minute master and one 9:16 15–60 second short.
6. Upload both videos. The app checks for video and audio streams, aspect ratios, dimensions and duration warnings.
7. Keep uploads private/unlisted until the adult account owner inspects the output and connects the authorized platform accounts.

## Backups and recovery
Back up the SQLite database and storage folder separately. Never commit secret files or private media to Git. Before retrying a failed platform upload, check the platform itself: a remote upload can succeed even if the local request times out.
