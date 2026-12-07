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


def generate_voice_track(folder: Path, ffmpeg_bin: str = "ffmpeg",
                         ffprobe_bin: str = "ffprobe", mama_voice: str = "en-US-JennyNeural",
                         papa_voice: str = "en-US-JennyNeural",
                         narrator_voice: str = "en-US-JennyNeural") -> dict:
    try:
        import edge_tts
    except ImportError as exc:
        raise RuntimeError("Install voice support with: pip install -r requirements-media.txt") from exc

    lines = json.loads((folder / "voice_lines.json").read_text(encoding="utf-8"))
    voices = {"baby_mama": mama_voice, "baby_papa": papa_voice, "narrator": narrator_voice}
    audio_folder = folder / "audio_segments"
    audio_folder.mkdir(exist_ok=True)
    outputs = []

    async def synthesize() -> None:
        for index, line in enumerate(lines, 1):
            text = str(line.get("text", "")).strip()
            if not text:
                continue
            target = audio_folder / f"line_{index:03}.mp3"
            voice = voices.get(line.get("speaker"), narrator_voice)
            # Keep one recognisable narrator performance across every episode.
            # Slightly upbeat delivery with clear, gentle emphasis for family storytelling.
            await edge_tts.Communicate(
                text, voice, rate="+4%", pitch="+2Hz", volume="+0%"
            ).save(str(target))
            outputs.append((target, line))

    asyncio.run(synthesize())
    if not outputs:
        raise RuntimeError("No narration lines were generated.")

    concat = folder / "audio_concat.txt"
    concat.write_text("\n".join(
        "file '" + path.resolve().as_posix().replace("'", "'\\''") + "'" for path, _ in outputs
    ) + "\n", encoding="utf-8")
    final_audio = folder / "voiceover.mp3"
    subprocess.run(
        [ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
         "-c:a", "libmp3lame", "-b:a", "128k", str(final_audio)],
        check=True, capture_output=True, text=True, timeout=600
    )
    subtitles, cursor = [], 0.0
    for index, (path, line) in enumerate(outputs, 1):
        try:
            length = _duration(path, ffprobe_bin)
        except Exception:
            length = max(1.2, len(line["text"].split()) / 2.2)
        subtitles += [str(index), f"{_srt_time(cursor)} --> {_srt_time(cursor + length)}",
                      f"{line.get('speaker', 'narrator')}: {line['text']}", ""]
        cursor += length + 0.18
    (folder / "subtitles.srt").write_text("\n".join(subtitles), encoding="utf-8")
    concat.unlink(missing_ok=True)
    return {"audio_path": str(final_audio), "subtitle_path": str(folder / "subtitles.srt"),
            "segments": len(outputs), "duration_seconds": round(cursor, 2),
            "provider": "edge-tts (online service)"}
