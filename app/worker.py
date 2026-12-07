import time
from pathlib import Path
from app.config import settings
from app.db import claim_job, update_job, get_episode
from app.story import build_story_pack


def process_one() -> bool:
    job = claim_job()
    if not job:
        return False
    episode = get_episode(job["episode_id"])
    try:
        folder = settings.storage_dir / job["job_id"]
        pack = build_story_pack(episode, folder)
        update_job(job["job_id"], status="awaiting_assets", stage="story_pack_ready",
                   story_path=pack["script"], error=None)
        return True
    except Exception as exc:
        update_job(job["job_id"], status="failed", stage="failed", error=str(exc))
        return True


def run_worker() -> None:
    print("Baby Mama Studio worker started.")
    while True:
        if not process_one():
            time.sleep(max(0.5, settings.worker_poll_seconds))


if __name__ == "__main__":
    from app.db import init_db
    from app.catalog import load_episodes
    init_db()
    from app.db import seed_catalogue
    seed_catalogue(load_episodes())
    run_worker()
