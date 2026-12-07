import os
import time
from pathlib import Path
from urllib.parse import quote
import requests


def publish_reel(path: str, caption: str) -> dict:
    version = os.getenv("META_GRAPH_VERSION", "").strip()
    user_id = os.getenv("INSTAGRAM_USER_ID", "").strip()
    token = os.getenv("INSTAGRAM_ACCESS_TOKEN", "").strip()
    public_base = os.getenv("PUBLIC_MEDIA_BASE_URL", "").rstrip("/")
    storage = Path(os.getenv("STORAGE_DIR", "storage")).resolve()
    file_path = Path(path).resolve()
    if not all([version, user_id, token, public_base]):
        raise RuntimeError("Set META_GRAPH_VERSION, INSTAGRAM_USER_ID, INSTAGRAM_ACCESS_TOKEN and PUBLIC_MEDIA_BASE_URL.")
    if not file_path.is_file():
        raise FileNotFoundError(path)
    try:
        relative = file_path.relative_to(storage).as_posix()
    except ValueError as exc:
        raise RuntimeError("Instagram media must be stored inside STORAGE_DIR.") from exc

    # The public URL must point to this individual MP4, not an exposed storage directory.
    video_url = public_base + "/" + quote(relative, safe="/")
    root = f"https://graph.facebook.com/{version}"
    created = requests.post(
        f"{root}/{user_id}/media",
        data={"media_type": "REELS", "video_url": video_url, "caption": caption,
              "share_to_feed": "true", "access_token": token},
        timeout=45
    )
    created.raise_for_status()
    container_id = created.json().get("id")
    if not container_id:
        raise RuntimeError("Meta did not return a media container ID.")

    state = None
    for _ in range(30):
        check = requests.get(
            f"{root}/{container_id}",
            params={"fields": "status_code", "access_token": token},
            timeout=30
        )
        check.raise_for_status()
        state = check.json().get("status_code")
        if state == "FINISHED":
            break
        if state in {"ERROR", "EXPIRED"}:
            raise RuntimeError(f"Instagram media processing status: {state}")
        time.sleep(5)
    if state != "FINISHED":
        raise RuntimeError("Instagram media processing timed out.")

    published = requests.post(
        f"{root}/{user_id}/media_publish",
        data={"creation_id": container_id, "access_token": token},
        timeout=45
    )
    published.raise_for_status()
    media_id = published.json().get("id")
    if not media_id:
        raise RuntimeError("Meta publish response did not include a media ID.")
    return {"media_id": media_id, "container_id": container_id}
