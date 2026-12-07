from app.catalog import load_episodes
from app.story import build_story_pack


def test_story_pack_contains_six_scenes(tmp_path):
    result = build_story_pack(load_episodes()[0], tmp_path / "episode")
    assert result["scene_count"] == 6
    assert (tmp_path / "episode" / "script.md").exists()
    assert (tmp_path / "episode" / "shotlist.json").exists()
    assert (tmp_path / "episode" / "narration.txt").exists()
