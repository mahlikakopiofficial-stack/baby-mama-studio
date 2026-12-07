"""Assemble generated scene clips into landscape and vertical episode videos.

Run from the repository root:
  python scripts/assemble_episode.py storage/preproduction/BM-001
Requires FFmpeg and six generated scene clips listed in scene_generation_manifest.json.
"""
import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path


def run(command):
    subprocess.run(command, check=True)


def assemble(folder: Path, ffmpeg: str = "ffmpeg") -> dict:
    folder = folder.resolve()
    manifest_path = folder / "scene_generation_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    scenes = sorted(manifest.get("scenes", []), key=lambda item: int(item["scene"]))
    if not scenes:
        raise ValueError("Manifest contains no scenes.")
    clips = []
    for scene in scenes:
        clip = folder / scene["output_asset"]
        if not clip.is_file() or clip.stat().st_size < 1024:
            raise FileNotFoundError(f"Scene clip missing or empty: {clip}")
        clips.append(clip)
    voice = folder / "voiceover.mp3"
    if not voice.is_file():
        raise FileNotFoundError("Generate/review voiceover.mp3 before assembly.")
    if not shutil.which(ffmpeg):
        raise RuntimeError(f"FFmpeg executable not found: {ffmpeg}")

    output = folder / "renders"
    output.mkdir(exist_ok=True)
    master = output / f"{manifest['episode_id']}-master-16x9.mp4"
    vertical = output / f"{manifest['episode_id']}-short-9x16.mp4"
    with tempfile.TemporaryDirectory(prefix="baby-mama-") as temp:
        concat = Path(temp) / "clips.txt"
        concat.write_text("".join(
            "file '" + str(path).replace("'", "'\\''") + "'\n" for path in clips
        ), encoding="utf-8")
        run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
             "-i", str(voice), "-map", "0:v:0", "-map", "1:a:0",
             "-c:v", "libx264", "-preset", "medium", "-crf", "20",
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
             "-shortest", "-movflags", "+faststart", str(master)])
    run([ffmpeg, "-y", "-i", str(master), "-vf",
         "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
         "-c:v", "libx264", "-preset", "medium", "-crf", "21",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", str(vertical)])
    subtitles = folder / "subtitles.srt"
    return {
        "episode_id": manifest["episode_id"],
        "master_video": str(master.relative_to(folder)),
        "vertical_video": str(vertical.relative_to(folder)),
        "subtitles": str(subtitles.relative_to(folder)) if subtitles.is_file() else None,
        "scene_count": len(clips),
        "publishing_performed": False,
        "note": "Run the dashboard quality check on both MP4 files before any release."
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode_folder", type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    result = assemble(args.episode_folder, args.ffmpeg)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
