import asyncio
import json
import subprocess
from pathlib import Path


def _duration(path: Path, ffprobe_bin: str) -> float:
    result = subprocess.run(
        [ffprobe_bin, "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True, timeout=30
    )
    return max(0.2, float(result.stdout.strip()))


def _srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    hours, ms = divmod(ms, 3600000)
    minutes, ms = divmod(ms, 60000)
    secs, ms = divmod(ms, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{ms:03}"


def _write_subtitles(outputs: list, destination: Path, ffprobe_bin: str) -> float:
    subtitles, cursor = [], 0.0
    for index, (path, line) in enumerate(outputs, 1):
        try:
            length = _duration(path, ffprobe_bin)
        except Exception:
            length = max(1.2, len(line["text"].split()) / 2.2)
        speaker = line.get("speaker", "narrator")
        label = {"baby_mama": "Baby Mama", "baby_papa": "Baby Papa"}.get(speaker, "")
        caption = f"{label}: {line['text']}" if label else line["text"]
        subtitles += [str(index), f"{_srt_time(cursor)} --> {_srt_time(cursor + length)}",
                      caption, ""]
        cursor += length + 0.18
    destination.write_text("\n".join(subtitles), encoding="utf-8")
    return cursor


def _concat_audio(outputs: list, destination: Path, concat_file: Path,
                  ffmpeg_bin: str) -> None:
    concat_file.write_text("\n".join(
        "file '" + path.resolve().as_posix().replace("'", "'\\''") + "'"
        for path, _ in outputs
    ) + "\n", encoding="utf-8")
    subprocess.run(
        [ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
         "-c:a", "libmp3lame", "-b:a", "128k", str(destination)],
        check=True, capture_output=True, text=True, timeout=600
    )


def generate_voice_track(folder: Path, ffmpeg_bin: str = "ffmpeg",
                         ffprobe_bin: str = "ffprobe", mama_voice: str = "en-US-JennyNeural",
                         papa_voice: str = "en-US-JennyNeural",
                         narrator_voice: str = "en-US-JennyNeural") -> dict:
    try:
        import edge_tts
    except ImportError as exc:
        raise RuntimeError("Install voice support with: pip install -r requirements-media.txt") from exc

    folder = Path(folder)
    lines = json.loads((folder / "voice_lines.json").read_text(encoding="utf-8"))
    voices = {"baby_mama": mama_voice, "baby_papa": papa_voice, "narrator": narrator_voice}
    audio_folder = folder / "audio_segments"
    audio_folder.mkdir(exist_ok=True)
    outputs = []

    async def synthesize_lines(items: list, prefix: str, voice_map: dict) -> list:
        generated = []
        for index, line in enumerate(items, 1):
            text = str(line.get("text", "")).strip()
            if not text:
                continue
            target = audio_folder / f"{prefix}_{index:03}.mp3"
            voice = voice_map.get(line.get("speaker"), narrator_voice)
            await edge_tts.Communicate(
                text, voice, rate="+4%", pitch="+2Hz", volume="+0%"
            ).save(str(target))
            generated.append((target, line))
        return generated

    outputs = asyncio.run(synthesize_lines(lines, "episode", voices))
    if not outputs:
        raise RuntimeError("No narration lines were generated.")

    final_audio = folder / "voiceover.mp3"
    concat = folder / "audio_concat.txt"
    _concat_audio(outputs, final_audio, concat, ffmpeg_bin)
    episode_duration = _write_subtitles(outputs, folder / "subtitles.srt", ffprobe_bin)

    # The vertical social cut has its own concise narration and timed captions.
    # It is intentionally independent of the full-episode voice track.
    short_script = folder / "short_script.txt"
    short_lines = [line.strip() for line in short_script.read_text(encoding="utf-8").splitlines()
                   if line.strip()] if short_script.is_file() else []
    if not short_lines:
        raise RuntimeError("Short-form script is missing or empty.")
    short_items = [{"speaker": "narrator", "text": line} for line in short_lines]
    short_outputs = asyncio.run(synthesize_lines(
        short_items, "short", {"narrator": narrator_voice}
    ))
    short_audio = folder / "short_voiceover.mp3"
    _concat_audio(short_outputs, short_audio, folder / "short_audio_concat.txt", ffmpeg_bin)
    short_duration = _write_subtitles(
        short_outputs, folder / "short_subtitles.srt", ffprobe_bin
    )
    concat.unlink(missing_ok=True)
    (folder / "short_audio_concat.txt").unlink(missing_ok=True)
    return {
        "audio_path": str(final_audio),
        "subtitle_path": str(folder / "subtitles.srt"),
        "segments": len(outputs),
        "duration_seconds": round(episode_duration, 2),
        "short_audio_path": str(short_audio),
        "short_subtitle_path": str(folder / "short_subtitles.srt"),
        "short_segments": len(short_outputs),
        "short_duration_seconds": round(short_duration, 2),
        "provider": "edge-tts (online service)"
    }
