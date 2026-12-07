import json
import shutil
import subprocess
from pathlib import Path
from app.config import settings


def inspect_video(path: str, orientation: str) -> dict:
    file_path = Path(path)
    if not file_path.is_file() or file_path.stat().st_size < 1024:
        return {"passed": False, "blockers": ["Video file is missing or too small."], "warnings": []}
    if not shutil.which(settings.ffprobe_bin):
        return {"passed": False, "blockers": ["ffprobe is not installed."], "warnings": []}
    command = [
        settings.ffprobe_bin, "-v", "error", "-show_entries",
        "format=duration:stream=codec_type,width,height", "-of", "json", str(file_path)
    ]
    try:
        raw = subprocess.run(command, capture_output=True, text=True, check=True, timeout=30).stdout
        payload = json.loads(raw)
        streams = payload.get("streams", [])
        video = next((item for item in streams if item.get("codec_type") == "video"), None)
        audio = any(item.get("codec_type") == "audio" for item in streams)
        if not video:
            return {"passed": False, "blockers": ["No video stream found."], "warnings": []}
        width, height = int(video.get("width", 0)), int(video.get("height", 0))
        duration = float(payload.get("format", {}).get("duration", 0))
        blockers, warnings = [], []
        ratio = width / height if height else 0
        if orientation == "landscape":
            if width <= height or abs(ratio - 16 / 9) > 0.08:
                blockers.append("Full episode must be close to 16:9 landscape.")
            if not 180 <= duration <= 300:
                blockers.append("Full episode must be 3–5 minutes (180–300 seconds).")
        elif orientation == "vertical":
            if height <= width or abs(ratio - 9 / 16) > 0.08:
                blockers.append("Short/Reel must be close to 9:16 vertical.")
            if not 15 <= duration <= 60:
                blockers.append("Short/Reel must be 15–60 seconds.")
        else:
            blockers.append("Orientation must be 'landscape' or 'vertical'.")
        if min(width, height) < 720:
            blockers.append("Resolution must be at least 720 pixels on the short side.")
        if not audio:
            blockers.append("Audio track is required for release.")
        return {
            "passed": not blockers, "blockers": blockers, "warnings": warnings,
            "duration_seconds": round(duration, 2), "width": width, "height": height
        }
    except (subprocess.SubprocessError, ValueError, OSError, KeyError) as exc:
        return {"passed": False, "blockers": [f"Unable to inspect video: {exc}"], "warnings": []}
