from pathlib import Path
import json
import pytest

import scripts.assemble_episode as assembly
from scripts.assemble_episode import assemble


def test_assembly_stops_when_scene_files_are_missing(tmp_path):
    manifest = {
        "episode_id": "BM-TEST",
        "scenes": [{"scene": 1, "output_asset": "assets/scenes/scene-01.mp4"}]
    }
    (tmp_path / "scene_generation_manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(FileNotFoundError, match="Scene clip missing"):
        assemble(tmp_path)


def test_subtitle_filter_escapes_windows_drive_and_special_characters(tmp_path):
    subtitle = tmp_path / "captions: final, v1.srt"
    subtitle.write_text("captions")
    result = assembly._subtitle_filter(subtitle, 24)
    assert "captions\\: final\\, v1.srt" in result
    assert "FontSize=24" in result


def test_assembly_burns_subtitles_and_labels_vertical_as_full_episode(tmp_path, monkeypatch):
    (tmp_path / "assets" / "scenes").mkdir(parents=True)
    clip = tmp_path / "assets" / "scenes" / "scene-01.mp4"
    clip.write_bytes(b"x" * 2048)
    (tmp_path / "voiceover.mp3").write_bytes(b"x" * 2048)
    (tmp_path / "subtitles.srt").write_text("1\\n00:00:00,000 --> 00:00:01,000\\nHello\\n")
    (tmp_path / "scene_generation_manifest.json").write_text(json.dumps({
        "episode_id": "BM-TEST",
        "scenes": [{"scene": 1, "output_asset": "assets/scenes/scene-01.mp4"}]
    }))
    commands = []
    monkeypatch.setattr(assembly.shutil, "which", lambda _: "/usr/bin/ffmpeg")
    monkeypatch.setattr(assembly, "run", lambda command: commands.append(command))
    result = assemble(tmp_path)
    assert result["subtitles_burned_in"] is True
    assert result["vertical_video"].endswith("BM-TEST-vertical-9x16.mp4")
    assert "full-episode 9:16" in result["note"]
    assert any("-vf" in command and "subtitles=" in " ".join(command) for command in commands)
    assert len(commands) == 2
