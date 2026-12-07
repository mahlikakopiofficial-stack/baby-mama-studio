from app.catalog import load_episodes
from app.story import build_story_pack, load_story_seeds


def test_every_episode_has_a_distinct_story_outline():
    seeds = load_story_seeds()
    episodes = load_episodes()
    assert len(seeds) == 100
    assert set(seeds) == {item["episode_id"] for item in episodes}
    assert len({item["premise"] for item in seeds.values()}) == 100


def test_story_pack_contains_script_shots_voice_lines_and_social_copy(tmp_path):
    episodes = load_episodes()
    first = build_story_pack(episodes[0], tmp_path / "first")
    second = build_story_pack(episodes[1], tmp_path / "second")
    assert first["scene_count"] == 6
    assert first["planned_runtime_seconds"] == 240
    for filename in ["script.md", "shotlist.json", "voice_lines.json", "narration.txt",
                     "short_script.txt", "social_copy.json", "render_manifest.json"]:
        assert (tmp_path / "first" / filename).is_file()
    first_script = (tmp_path / "first" / "script.md").read_text(encoding="utf-8")
    second_script = (tmp_path / "second" / "script.md").read_text(encoding="utf-8")
    assert episodes[0]["title"] in first_script
    assert episodes[1]["title"] in second_script
    assert first_script != second_script
    assert "Where Is Teddy?" not in first_script
