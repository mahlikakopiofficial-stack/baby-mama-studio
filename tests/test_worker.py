from app.db import create_job, get_job
from app.worker import process_one


def test_worker_creates_story_pack(client):
    job = create_job("BM-001")
    assert process_one() is True
    updated = get_job(job["job_id"])
    assert updated["status"] == "awaiting_assets"
    assert updated["story_path"]
