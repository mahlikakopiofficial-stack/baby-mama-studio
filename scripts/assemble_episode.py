"""Assemble six generated scenes into a captioned episode and a real short-form cut.

Requires six scene MP4s, voiceover.mp3, short_voiceover.mp3, FFmpeg and SRT files.
"""
import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path


def run(command):
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or str(exc)).strip()[-1600:]
        raise RuntimeError(f"FFmpeg assembly failed: {detail}") from exc


def _subtitle_filter(path: Path, font_size: int) -> str:
    value = path.resolve().as_posix()
    value = (value.replace("\\", "\\\\").replace(":", "\\:")
             .replace("'", "\\'").replace(",", "\\,")
             .replace("[", "\\[").replace("]", "\\]"))
    style = f"FontName=Arial,FontSize={font_size},Outline=2,Shadow=1,MarginV=48"
    return f"subtitles='{value}':force_style='{style}'"


def assemble(folder: Path, ffmpeg: str = "ffmpeg") -> dict:
    folder = folder.resolve()
    manifest_path = folder / "scene_generation_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    scenes = sorted(manifest.get("scenes", []), key=lambda item: int(item["scene"]))
    if len(scenes) != 6:
        raise ValueError("Exactly six scene clips are required for a complete episode.")
    clips = []
    for scene in scenes:
        clip = folder / scene["output_asset"]
        if not clip.is_file() or clip.stat().st_size < 1024:
            raise FileNotFoundError(f"Scene clip missing or empty: {clip}")
        clips.append(clip)
    voice = folder / "voiceover.mp3"
    short_voice = folder / "short_voiceover.mp3"
    if not voice.is_file():
        raise FileNotFoundError("Generate/review voiceover.mp3 before assembly.")
    if not short_voice.is_file():
        raise FileNotFoundError("Generate/review short_voiceover.mp3 before assembly.")
    if not shutil.which(ffmpeg):
        raise RuntimeError(f"FFmpeg executable not found: {ffmpeg}")

    output = folder / "renders"
    output.mkdir(exist_ok=True)
    episode_id = manifest["episode_id"]
    master = output / f"{episode_id}-master-16x9.mp4"
    vertical = output / f"{episode_id}-short-9x16.mp4"
    subtitles = folder / "subtitles.srt"
    short_subtitles = folder / "short_subtitles.srt"

    with tempfile.TemporaryDirectory(prefix="baby-mama-") as temp:
        concat = Path(temp) / "clips.txt"
        concat.write_text("".join(
            "file '" + path.as_posix().replace("'", "'\\''") + "'\n" for path in clips
        ), encoding="utf-8")
        master_command = [
            ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
            "-i", str(voice), "-map", "0:v:0", "-map", "1:a:0",
        ]
        if subtitles.is_file():
            master_command += ["-vf", _subtitle_filter(subtitles, 24)]
        master_command += [
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-shortest", "-movflags", "+faststart", str(master)
        ]
        run(master_command)

    # A short is built from the story's six beats, not by cropping the entire episode.
    # Seven seconds from each scene gives a ~42-second visual arc with its own voice track.
    filters = []
    labels = []
    for index in range(6):
        label = f"v{index}"
        filters.append(
            f"[{index}:v]trim=duration=7,setpts=PTS-STARTPTS,"
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            f"crop=1080:1920,setsar=1[{label}]"
        )
        labels.append(f"[{label}]")
    filters.append("".join(labels) + "concat=n=6:v=1:a=0[vout]")
    if short_subtitles.is_file():
        filters.append(f"[vout]{_subtitle_filter(short_subtitles, 38)}[vfinal]")
        video_map = "[vfinal]"
    else:
        video_map = "[vout]"
    short_command = [ffmpeg, "-y"]
    for clip in clips:
        short_command += ["-i", str(clip)]
    short_command += [
        "-i", str(short_voice), "-filter_complex", ";".join(filters),
        "-map", video_map, "-map", "6:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "21",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-shortest", "-movflags", "+faststart", str(vertical)
    ]
    run(short_command)

    return {
        "episode_id": episode_id,
        "master_video": str(master.relative_to(folder)),
        "vertical_video": str(vertical.relative_to(folder)),
        "subtitles_burned_in": subtitles.is_file(),
        "short_subtitles_burned_in": short_subtitles.is_file(),
        "scene_count": len(clips),
        "short_visual_seconds": 42,
        "publishing_performed": False,
        "note": "The vertical output is a separate six-beat short-form edit with its own narration and captions. Review pacing, crop, captions and audio before release."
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
