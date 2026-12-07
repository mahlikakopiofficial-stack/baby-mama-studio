from pathlib import Path
import json
import pytest

from scripts.assemble_episode import assemble


def test_assembly_stops_when_scene_files_are_missing(tmp_path):
    manifest = {
        "episode_id": "BM-TEST",
        "scenes": [{"scene": 1, "output_asset": "assets/scenes/scene-01.mp4"}]
    }
    (tmp_path / "scene_generation_manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(FileNotFoundError, match="Scene clip missing"):
        assemble(tmp_path)
