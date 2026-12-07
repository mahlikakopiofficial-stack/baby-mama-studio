from contextlib import asynccontextmanager
from pathlib import Path
import secrets
import os
from fastapi import FastAPI, Depends, Header, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.config import settings
from app.catalog import load_episodes, load_characters
from app.db import (init_db, seed_catalogue, list_episodes, get_episode, create_job,
                    create_batch, get_job, list_jobs, update_job, reserve_publish, complete_publish)
from app.quality import inspect_video

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


@asynccontextmanager
async def lifespan(_app):
    settings.validate()
    init_db()
    seed_catalogue(load_episodes())
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(title="Baby Mama Studio", version="0.1.0", lifespan=lifespan)


async def require_dashboard_key(authorization: str | None = Header(default=None)):
    if not settings.dashboard_api_key:
        return
    expected = f"Bearer {settings.dashboard_api_key}"
    if not authorization or not secrets.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Dashboard API key required.")


class JobInput(BaseModel):
    episode_id: str


class BatchInput(BaseModel):
    episode_ids: list[str] = Field(min_length=1, max_length=10)


@app.get("/health")
def health():
    return {"status": "ok", "service": "baby-mama-studio",
            "publishing_enabled": settings.publishing_enabled}


@app.get("/api/dashboard", dependencies=[Depends(require_dashboard_key)])
def dashboard():
    jobs = list_jobs(30)
    counts = {}
    for item in jobs:
        counts[item["status"]] = counts.get(item["status"], 0) + 1
    return {"episodes": len(list_episodes()), "jobs": len(jobs),
            "job_counts": counts, "publishing_enabled": settings.publishing_enabled}


@app.get("/api/configuration", dependencies=[Depends(require_dashboard_key)])
def configuration():
    youtube_client = Path(os.getenv("YOUTUBE_CLIENT_SECRETS", "secrets/youtube-client.json"))
    youtube_token = Path(os.getenv("YOUTUBE_TOKEN_PATH", "secrets/youtube-token.json"))
    instagram_fields = all(os.getenv(key, "").strip() for key in
                           ("META_GRAPH_VERSION", "INSTAGRAM_USER_ID", "INSTAGRAM_ACCESS_TOKEN"))
    public_media = bool(os.getenv("PUBLIC_MEDIA_BASE_URL", "").strip())
    platforms = [item.strip() for item in settings.auto_publish_platforms.split(",") if item.strip()]
    missing_platforms = [item for item in platforms if not _platform_is_configured(item)]
    return {
        "youtube_client_present": youtube_client.is_file(),
        "youtube_token_present": youtube_token.is_file(),
        "youtube_configured": youtube_client.is_file() and youtube_token.is_file(),
        "instagram_configured": instagram_fields,
        "public_media_configured": public_media,
        "publishing_enabled": settings.publishing_enabled,
        "auto_publish_enabled": settings.auto_publish,
        "auto_publish_platforms": platforms,
        "automatic_publishing_ready": settings.auto_publish and settings.publishing_enabled and not missing_platforms,
        "missing_platforms": missing_platforms,
        "video_generation_configured": False,
        "notes": ["An external AI video provider has not been connected in this build."]
    }


@app.get("/api/episodes", dependencies=[Depends(require_dashboard_key)])
def episodes():
    return list_episodes()


@app.get("/api/characters", dependencies=[Depends(require_dashboard_key)])
def characters():
    return load_characters()


@app.post("/api/jobs", dependencies=[Depends(require_dashboard_key)])
def enqueue(payload: JobInput):
    if not get_episode(payload.episode_id):
        raise HTTPException(404, "Episode not found.")
    return create_job(payload.episode_id)


@app.post("/api/jobs/batch", dependencies=[Depends(require_dashboard_key)])
def enqueue_batch(payload: BatchInput):
    ids = list(dict.fromkeys(payload.episode_ids))
    if len(ids) > settings.batch_max_size:
        raise HTTPException(400, f"Batch maximum is {settings.batch_max_size}.")
    missing = [item for item in ids if not get_episode(item)]
    if missing:
        raise HTTPException(404, f"Unknown episode IDs: {', '.join(missing)}")
    return {"jobs": create_batch(ids)}


@app.get("/api/jobs", dependencies=[Depends(require_dashboard_key)])
def jobs(limit: int = 30):
    return list_jobs(max(1, min(limit, 100)))


@app.get("/api/jobs/{job_id}", dependencies=[Depends(require_dashboard_key)])
def job_detail(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found.")
    return job


@app.get("/api/jobs/{job_id}/script", dependencies=[Depends(require_dashboard_key)])
def job_script(job_id: str):
    job = get_job(job_id)
    if not job or not job.get("story_path") or not Path(job["story_path"]).exists():
        raise HTTPException(404, "Script is not ready.")
    return FileResponse(job["story_path"], media_type="text/markdown", filename="episode-script.md")


def _platform_is_configured(platform: str) -> bool:
    if platform in {"youtube", "youtube_short"}:
        client = Path(os.getenv("YOUTUBE_CLIENT_SECRETS", "secrets/youtube-client.json"))
        token = Path(os.getenv("YOUTUBE_TOKEN_PATH", "secrets/youtube-token.json"))
        return client.is_file() and token.is_file()
    if platform == "instagram":
        required = ("META_GRAPH_VERSION", "INSTAGRAM_USER_ID", "INSTAGRAM_ACCESS_TOKEN", "PUBLIC_MEDIA_BASE_URL")
        return all(os.getenv(key, "").strip() for key in required)
    return False


def _publish_one(job_id: str, platform: str) -> dict:
    job = get_job(job_id)
    if not job:
        return {"status": "blocked", "reason": "Job not found."}
    if not settings.publishing_enabled:
        return {"status": "blocked", "reason": "PUBLISHING_ENABLED is false."}
    if platform not in {"youtube", "youtube_short", "instagram"}:
        return {"status": "blocked", "reason": f"Unsupported platform: {platform}"}
    if job["status"] not in {"ready", "published"} or not job["qc"].get("passed"):
        return {"status": "blocked", "reason": "Both video formats must pass QA first."}
    if not _platform_is_configured(platform):
        return {"status": "waiting_for_credentials", "reason": f"{platform} credentials or media hosting are missing."}
    if not reserve_publish(job_id, platform):
        return {"status": "duplicate_blocked", "reason": "A previous publish attempt exists. Check the platform before retrying."}
    path = job["master_path"] if platform == "youtube" else job["vertical_path"]
    try:
        if platform in {"youtube", "youtube_short"}:
            from publishers.youtube import upload_video
            title = job["episode_title"] + (" #Shorts" if platform == "youtube_short" else "")
            result = upload_video(path, title, "Baby Mama & Baby Papa — a gentle original story.")
            external_id = result["video_id"]
        else:
            from publishers.instagram import publish_reel
            result = publish_reel(path, job["episode_title"] + " | Baby Mama & Baby Papa")
            external_id = result["media_id"]
        complete_publish(job_id, platform, external_id)
        update_job(job_id, status="ready", stage=f"published_{platform}", error=None)
        return {"status": "published", "result": result}
    except Exception as exc:
        update_job(job_id, status="ready", stage=f"publish_failed_{platform}", error=str(exc))
        return {"status": "failed", "reason": str(exc)}


def _auto_publish(job_id: str) -> dict:
    if not settings.auto_publish:
        return {"state": "not_armed"}
    if not settings.publishing_enabled:
        return {"state": "blocked", "reason": "PUBLISHING_ENABLED is false; no posts were sent."}
    platforms = [item.strip() for item in settings.auto_publish_platforms.split(",") if item.strip()]
    missing = [item for item in platforms if not _platform_is_configured(item)]
    if missing:
        return {"state": "waiting_for_configuration", "missing": missing}
    results = {platform: _publish_one(job_id, platform) for platform in platforms}
    all_done = all(item.get("status") == "published" for item in results.values())
    return {"state": "published" if all_done else "partial_or_blocked", "results": results}


def _run_quality_check(job_id: str) -> dict:
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found.")
    if not job.get("master_path") or not job.get("vertical_path"):
        raise HTTPException(400, "Upload both full episode and vertical version first.")
    report = {
        "master": inspect_video(job["master_path"], "landscape"),
        "vertical": inspect_video(job["vertical_path"], "vertical")
    }
    report["passed"] = report["master"]["passed"] and report["vertical"]["passed"]
    update_job(job_id, qc=report, status="ready" if report["passed"] else "review_required",
               stage="quality_passed" if report["passed"] else "quality_blocked")
    if report["passed"]:
        report["auto_publish"] = _auto_publish(job_id)
    return report


def _platform_is_configured(platform: str) -> bool:
    if platform in {"youtube", "youtube_short"}:
        client = Path(os.getenv("YOUTUBE_CLIENT_SECRETS", "secrets/youtube-client.json"))
        token = Path(os.getenv("YOUTUBE_TOKEN_PATH", "secrets/youtube-token.json"))
        return client.is_file() and token.is_file()
    if platform == "instagram":
        required = ("META_GRAPH_VERSION", "INSTAGRAM_USER_ID", "INSTAGRAM_ACCESS_TOKEN", "PUBLIC_MEDIA_BASE_URL")
        return all(os.getenv(key, "").strip() for key in required)
    return False


def _publish_one(job_id: str, platform: str) -> dict:
    job = get_job(job_id)
    if not job:
        return {"status": "blocked", "reason": "Job not found."}
    if not settings.publishing_enabled:
        return {"status": "blocked", "reason": "PUBLISHING_ENABLED is false."}
    if platform not in {"youtube", "youtube_short", "instagram"}:
        return {"status": "blocked", "reason": f"Unsupported platform: {platform}"}
    if job["status"] not in {"ready", "published"} or not job["qc"].get("passed"):
        return {"status": "blocked", "reason": "Both video formats must pass QA first."}
    if not _platform_is_configured(platform):
        return {"status": "waiting_for_credentials", "reason": f"{platform} credentials or media hosting are missing."}
    if not reserve_publish(job_id, platform):
        return {"status": "duplicate_blocked", "reason": "A previous publish attempt exists. Check the platform before retrying."}
    path = job["master_path"] if platform == "youtube" else job["vertical_path"]
    try:
        if platform in {"youtube", "youtube_short"}:
            from publishers.youtube import upload_video
            title = job["episode_title"] + (" #Shorts" if platform == "youtube_short" else "")
            result = upload_video(path, title, "Baby Mama & Baby Papa — a gentle original story.")
            external_id = result["video_id"]
        else:
            from publishers.instagram import publish_reel
            result = publish_reel(path, job["episode_title"] + " | Baby Mama & Baby Papa")
            external_id = result["media_id"]
        complete_publish(job_id, platform, external_id)
        update_job(job_id, status="ready", stage=f"published_{platform}", error=None)
        return {"status": "published", "result": result}
    except Exception as exc:
        update_job(job_id, status="ready", stage=f"publish_failed_{platform}", error=str(exc))
        return {"status": "failed", "reason": str(exc)}


def _auto_publish(job_id: str) -> dict:
    if not settings.auto_publish:
        return {"state": "not_armed"}
    if not settings.publishing_enabled:
        return {"state": "blocked", "reason": "PUBLISHING_ENABLED is false; no posts were sent."}
    platforms = [item.strip() for item in settings.auto_publish_platforms.split(",") if item.strip()]
    missing = [item for item in platforms if not _platform_is_configured(item)]
    if missing:
        return {"state": "waiting_for_configuration", "missing": missing}
    results = {platform: _publish_one(job_id, platform) for platform in platforms}
    all_done = all(item.get("status") == "published" for item in results.values())
    return {"state": "published" if all_done else "partial_or_blocked", "results": results}


def _run_quality_check(job_id: str) -> dict:
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found.")
    if not job.get("master_path") or not job.get("vertical_path"):
        raise HTTPException(400, "Upload both full episode and vertical version first.")
    report = {
        "master": inspect_video(job["master_path"], "landscape"),
        "vertical": inspect_video(job["vertical_path"], "vertical")
    }
    report["passed"] = report["master"]["passed"] and report["vertical"]["passed"]
    update_job(job_id, qc=report, status="ready" if report["passed"] else "review_required",
               stage="quality_passed" if report["passed"] else "quality_blocked")
    if report["passed"]:
        report["auto_publish"] = _auto_publish(job_id)
    return report


@app.post("/api/jobs/{job_id}/assets", dependencies=[Depends(require_dashboard_key)])
async def upload_asset(job_id: str, asset_type: str = Form(...), file: UploadFile = File(...)):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found.")
    destinations = {"master_video": "master.mp4", "vertical_video": "vertical.mp4"}
    if asset_type not in destinations:
        raise HTTPException(400, "asset_type must be master_video or vertical_video.")
    if Path(file.filename or "").suffix.lower() != ".mp4":
        raise HTTPException(400, "Upload MP4 files only.")
    folder = settings.storage_dir / job_id
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / destinations[asset_type]
    size = 0
    with path.open("wb") as output:
        while chunk := await file.read(1024 * 1024):
            size += len(chunk)
            if size > 1024 * 1024 * 1024:
                path.unlink(missing_ok=True)
                raise HTTPException(413, "Maximum upload size is 1 GB.")
            output.write(chunk)
    if size < 1024:
        path.unlink(missing_ok=True)
        raise HTTPException(400, "Uploaded file is empty.")
    field = "master_path" if asset_type == "master_video" else "vertical_path"
    update_job(job_id, **{field: str(path)}, status="review_required", stage="asset_uploaded")
    latest = get_job(job_id)
    automatic_check = None
    if latest.get("master_path") and latest.get("vertical_path"):
        automatic_check = _run_quality_check(job_id)
    return {"asset_type": asset_type, "bytes": size, "status": "uploaded",
            "quality_check": automatic_check}


@app.post("/api/jobs/{job_id}/quality-check", dependencies=[Depends(require_dashboard_key)])
def quality_check(job_id: str):
    return _run_quality_check(job_id)


@app.post("/api/jobs/{job_id}/publish/{platform}", dependencies=[Depends(require_dashboard_key)])
def publish(job_id: str, platform: str):
    result = _publish_one(job_id, platform)
    if result["status"] == "blocked":
        raise HTTPException(403, result["reason"])
    if result["status"] == "waiting_for_credentials":
        raise HTTPException(409, result["reason"])
    if result["status"] == "duplicate_blocked":
        raise HTTPException(409, result["reason"])
    if result["status"] == "failed":
        raise HTTPException(502, result["reason"])
    return result


app.mount("/static", StaticFiles(directory=str(WEB)), name="static")


@app.get("/")
def home():
    return FileResponse(WEB / "index.html")
