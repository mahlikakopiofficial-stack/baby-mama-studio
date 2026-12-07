from contextlib import asynccontextmanager
from pathlib import Path
from io import BytesIO
import importlib.util
import json
import secrets
import os
import shutil
import zipfile
from fastapi import FastAPI, Depends, Header, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse, StreamingResponse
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
        "voice_generation_available": importlib.util.find_spec("edge_tts") is not None and shutil.which(settings.ffmpeg_bin) is not None,
        "video_generation_configured": False,
        "notes": ["Voice generation uses the optional edge-tts online service.", "Animated footage still requires a separately authorized video-generation provider."]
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



@app.post("/api/jobs/{job_id}/voice", dependencies=[Depends(require_dashboard_key)])
def generate_job_voice(job_id: str):
    job = get_job(job_id)
    if not job or not job.get("story_path"):
        raise HTTPException(404, "Create the episode story pack before generating voice.")
    folder = Path(job["story_path"]).resolve().parent
    try:
        folder.relative_to(settings.storage_dir.resolve())
    except ValueError:
        raise HTTPException(403, "Story assets must remain inside configured storage.")
    if not (folder / "voice_lines.json").is_file():
        raise HTTPException(409, "Voice lines are not ready.")
    try:
        from app.audio import generate_voice_track
        result = generate_voice_track(
            folder, ffmpeg_bin=settings.ffmpeg_bin, ffprobe_bin=settings.ffprobe_bin,
            mama_voice=os.getenv("VOICE_BABY_MAMA", "en-US-AvaNeural"),
            papa_voice=os.getenv("VOICE_BABY_PAPA", "en-US-AndrewNeural"),
            narrator_voice=os.getenv("VOICE_NARRATOR", "en-US-JennyNeural")
        )
    except ImportError:
        raise HTTPException(503, "Install voice support with: pip install -r requirements-media.txt")
    except Exception as exc:
        raise HTTPException(502, f"Voice generation failed: {exc}")
    return {"status": "voice_ready", **result}


@app.get("/api/jobs/{job_id}/voice", dependencies=[Depends(require_dashboard_key)])
def download_job_voice(job_id: str):
    job = get_job(job_id)
    if not job or not job.get("story_path"):
        raise HTTPException(404, "Job not found.")
    folder = Path(job["story_path"]).resolve().parent
    audio_file = folder / "voiceover.mp3"
    if not audio_file.is_file():
        raise HTTPException(404, "Voice track has not been generated yet.")
    try:
        audio_file.resolve().relative_to(settings.storage_dir.resolve())
    except ValueError:
        raise HTTPException(403, "Audio must remain inside configured storage.")
    return FileResponse(audio_file, media_type="audio/mpeg",
                        filename=f"{job['episode_id']}-voiceover.mp3")


@app.get("/api/jobs/{job_id}/production-pack", dependencies=[Depends(require_dashboard_key)])
def download_production_pack(job_id: str):
    job = get_job(job_id)
    if not job or not job.get("story_path"):
        raise HTTPException(404, "Story pack is not ready.")
    folder = Path(job["story_path"]).resolve().parent
    try:
        folder.relative_to(settings.storage_dir.resolve())
    except ValueError:
        raise HTTPException(403, "Production assets must remain inside configured storage.")
    if not folder.is_dir():
        raise HTTPException(404, "Story pack folder is missing.")
    buffer = BytesIO()
    include = ["script.md", "shotlist.json", "voice_lines.json", "narration.txt",
               "short_script.txt", "social_copy.json", "render_manifest.json",
               "scene_generation_manifest.json", "voiceover.mp3", "subtitles.srt",
               "short_voiceover.mp3", "short_subtitles.srt"]
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in include:
            path = folder / name
            if path.is_file():
                archive.write(path, arcname=name)
        for subfolder in ("scene_prompts", "character_prompts"):
            source = folder / subfolder
            if source.is_dir():
                for path in sorted(source.glob("*.json")):
                    archive.write(path, arcname=str(Path(subfolder) / path.name))
        archive.write(ROOT / "seed" / "characters.json", arcname="characters.json")
        reference_dir = folder / "assets" / "characters"
        if reference_dir.is_dir():
            for path in sorted(reference_dir.glob("*.png")):
                archive.write(path, arcname=str(Path("assets") / "characters" / path.name))
    buffer.seek(0)
    return StreamingResponse(
        buffer, media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={job['episode_id']}-production-pack.zip"}
    )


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
    destinations.update({f"scene_{index:02}": f"assets/scenes/scene-{index:02}.mp4"
                         for index in range(1, 7)})
    if asset_type not in destinations:
        raise HTTPException(400, "asset_type must be master_video, vertical_video or scene_01 through scene_06.")
    if Path(file.filename or "").suffix.lower() != ".mp4":
        raise HTTPException(400, "Upload MP4 files only.")
    folder = settings.storage_dir / job_id
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / destinations[asset_type]
    path.parent.mkdir(parents=True, exist_ok=True)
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
    if asset_type.startswith("scene_"):
        if not job.get("story_path"):
            path.unlink(missing_ok=True)
            raise HTTPException(409, "Create the story pack before uploading scene clips.")
        episode_folder = Path(job["story_path"]).resolve().parent
        manifest_path = episode_folder / "scene_generation_manifest.json"
        if not manifest_path.is_file():
            path.unlink(missing_ok=True)
            raise HTTPException(409, "Scene generation manifest is missing.")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        scene_number = int(asset_type[-2:])
        for scene in manifest.get("scenes", []):
            if int(scene.get("scene", 0)) == scene_number:
                scene["generation_status"] = "uploaded"
                scene["provider"] = "uploaded_by_user"
        for output in manifest.get("required_outputs", []):
            if output.get("path") == destinations[asset_type]:
                output["status"] = "uploaded"
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
        prompt_path = episode_folder / "scene_prompts" / f"scene-{scene_number:02}.json"
        if prompt_path.is_file():
            prompt = json.loads(prompt_path.read_text(encoding="utf-8"))
            prompt["generation_status"] = "uploaded"
            prompt["provider"] = "uploaded_by_user"
            prompt_path.write_text(json.dumps(prompt, indent=2, ensure_ascii=False), encoding="utf-8")
        update_job(job_id, status="review_required", stage=f"{asset_type}_uploaded")
        automatic_check = None
    elif asset_type in {"master_video", "vertical_video"}:
        field = "master_path" if asset_type == "master_video" else "vertical_path"
        update_job(job_id, **{field: str(path)}, status="review_required", stage="asset_uploaded")
        latest = get_job(job_id)
        automatic_check = None
        if latest.get("master_path") and latest.get("vertical_path"):
            automatic_check = _run_quality_check(job_id)
    else:
        update_job(job_id, status="review_required", stage=f"{asset_type}_uploaded")
        automatic_check = None
    return {"asset_type": asset_type, "bytes": size, "status": "uploaded",
            "quality_check": automatic_check}




@app.post("/api/jobs/{job_id}/character-reference", dependencies=[Depends(require_dashboard_key)])
async def upload_character_reference(job_id: str, character_id: str = Form(...), file: UploadFile = File(...)):
    job = get_job(job_id)
    if not job or not job.get("story_path"):
        raise HTTPException(404, "Create the episode story pack before uploading character references.")
    valid_ids = {item["id"] for item in load_characters()["characters"]}
    if character_id not in valid_ids:
        raise HTTPException(400, "Unknown character ID.")
    if Path(file.filename or "").suffix.lower() != ".png":
        raise HTTPException(400, "Character references must be PNG files.")
    folder = Path(job["story_path"]).resolve().parent
    try:
        folder.relative_to(settings.storage_dir.resolve())
    except ValueError:
        raise HTTPException(403, "Character references must remain inside configured storage.")
    target = folder / "assets" / "characters" / f"{character_id}.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    size = 0
    with target.open("wb") as output:
        while chunk := await file.read(1024 * 1024):
            size += len(chunk)
            if size > 20 * 1024 * 1024:
                target.unlink(missing_ok=True)
                raise HTTPException(413, "Character reference maximum size is 20 MB.")
            output.write(chunk)
    if size < 1024:
        target.unlink(missing_ok=True)
        raise HTTPException(400, "Character reference is empty or too small.")
    if target.read_bytes()[:8] != b"\x89PNG\r\n\x1a\n":
        target.unlink(missing_ok=True)
        raise HTTPException(400, "File does not contain a valid PNG header.")
    manifest_path = folder / "scene_generation_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    relative = target.relative_to(folder).as_posix()
    matched = False
    for item in manifest.get("character_references", []):
        if item.get("character_id") == character_id:
            item["reference_asset"] = relative
            item["status"] = "uploaded"
            matched = True
    if not matched:
        character = next(item for item in load_characters()["characters"] if item["id"] == character_id)
        manifest.setdefault("character_references", []).append({
            "character_id": character_id, "name": character["name"],
            "reference_asset": relative, "status": "uploaded"
        })
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    prompt_path = folder / "character_prompts" / f"{character_id}.json"
    if prompt_path.is_file():
        prompt = json.loads(prompt_path.read_text(encoding="utf-8"))
        prompt["reference_asset"] = relative
        prompt["generation_status"] = "uploaded"
        prompt_path.write_text(json.dumps(prompt, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"character_id": character_id, "status": "uploaded", "bytes": size,
            "reference_asset": relative}


@app.post("/api/jobs/{job_id}/assemble", dependencies=[Depends(require_dashboard_key)])
def assemble_job(job_id: str):
    job = get_job(job_id)
    if not job or not job.get("story_path"):
        raise HTTPException(404, "Create the episode story pack before assembly.")
    folder = Path(job["story_path"]).resolve().parent
    try:
        folder.relative_to(settings.storage_dir.resolve())
    except ValueError:
        raise HTTPException(403, "Episode assets must remain inside configured storage.")
    try:
        from scripts.assemble_episode import assemble
        result = assemble(folder, settings.ffmpeg_bin)
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        raise HTTPException(409, str(exc))
    master_path = str(folder / result["master_video"])
    vertical_path = str(folder / result["vertical_video"])
    update_job(job_id, master_path=master_path, vertical_path=vertical_path,
               status="review_required", stage="assembled")
    report = _run_quality_check(job_id)
    return {"status": "assembled", "assembly": result, "quality_check": report}

@app.get("/api/jobs/{job_id}/render/{kind}", dependencies=[Depends(require_dashboard_key)])
def download_render(job_id: str, kind: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found.")
    fields = {"master": "master_path", "short": "vertical_path"}
    if kind not in fields:
        raise HTTPException(400, "Render kind must be master or short.")
    raw_path = job.get(fields[kind])
    if not raw_path:
        raise HTTPException(404, "This render is not ready.")
    path = Path(raw_path).resolve()
    try:
        path.relative_to(settings.storage_dir.resolve())
    except ValueError:
        raise HTTPException(403, "Render must remain inside configured storage.")
    if not path.is_file():
        raise HTTPException(404, "Render file is missing.")
    return FileResponse(path, media_type="video/mp4", filename=path.name)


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
