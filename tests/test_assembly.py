from pathlib import Path
import json
import pytest

import scripts.assemble_episode as assembly
from scripts.assemble_episode import assemble


def _manifest(folder):
    scenes = []
    for index in range(1, 7):
        relative = f"assets/scenes/scene-{index:02}.mp4"
        target = folder / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"x" * 2048)
        scenes.append({"scene": index, "output_asset": relative})
    (folder / "scene_generation_manifest.json").write_text(json.dumps({
        "episode_id": "BM-TEST", "scenes": scenes
    }))


def test_assembly_stops_when_scene_files_are_missing(tmp_path):
    (tmp_path / "scene_generation_manifest.json").write_text(json.dumps({
        "episode_id": "BM-TEST",
        "scenes": [{"scene": 1, "output_asset": "assets/scenes/scene-01.mp4"}]
    }))
    with pytest.raises(ValueError, match="Exactly six"):
        assemble(tmp_path)


def test_subtitle_filter_escapes_windows_drive_and_special_characters(tmp_path):
    subtitle = tmp_path / "captions: final, v1.srt"
    subtitle.write_text("captions")
    result = assembly._subtitle_filter(subtitle, 24)
    assert "captions\\: final\\, v1.srt" in result
    assert "FontSize=24" in result


def test_assembly_requires_both_voice_tracks_and_builds_separate_short(tmp_path, monkeypatch):
    _manifest(tmp_path)
    (tmp_path / "voiceover.mp3").write_bytes(b"x" * 2048)
    (tmp_path / "short_voiceover.mp3").write_bytes(b"x" * 2048)
    (tmp_path / "subtitles.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nHello\n")
    (tmp_path / "short_subtitles.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nHello\n")
    commands = []
    monkeypatch.setattr(assembly.shutil, "which", lambda _: "/usr/bin/ffmpeg")
    monkeypatch.setattr(assembly, "run", lambda command: commands.append(command))
    result = assemble(tmp_path)
    assert result["short_subtitles_burned_in"] is True
    assert result["vertical_video"].endswith("BM-TEST-short-9x16.mp4")
    assert result["short_visual_seconds"] == 42
    assert len(commands) == 2
    assert "-filter_complex" in commands[1]
    assert "short_voiceover.mp3" in " ".join(commands[1])
    assert commands[0][commands[0].index("-af") + 1].startswith("loudnorm=")
    assert commands[1][commands[1].index("-af") + 1].startswith("loudnorm=")
