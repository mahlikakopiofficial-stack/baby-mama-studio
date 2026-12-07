# Operations

## Windows quick start
1. Install Docker Desktop (recommended) or Python 3.11+ and FFmpeg.
2. Copy `.env.example` to `.env`.
3. Keep `PUBLISHING_ENABLED=false`.
4. Run `docker compose up --build`.
5. Open `http://localhost:8000`.
6. Select one episode and create a batch.
7. The worker writes `script.md`, `shotlist.json` and `narration.txt` into `storage/<job-id>/`.

## Python setup
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```
In another PowerShell terminal:
```powershell
.\.venv\Scripts\Activate.ps1
python -m app.worker
```

## Complete one episode
1. Review the story pack and character bible.
2. Generate/record the actual video and narration with an approved provider and properly licensed/original assets.
3. Make one 16:9 master (target 3–5 minutes) and one separate 9:16 short (target 15–60 seconds).
4. Upload both MP4 files to the job in the dashboard.
5. Run the quality check. Resolve any blockers before publishing.
6. Test platform uploads privately with the adult account owner before enabling any public posting.

## Backups and recovery
Back up the SQLite database and the storage folder separately. Do not back up secrets in Git. Before retrying a failed upload, check the platform account: a remote upload can succeed even if the local request times out. The unique job/platform record blocks blind duplicate retries.
