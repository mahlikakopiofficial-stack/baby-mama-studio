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
    import json
    copy = json.loads((tmp_path / "first" / "social_copy.json").read_text(encoding="utf-8"))
    assert copy["youtube_title"] and copy["youtube_description"]
    assert copy["youtube_tags"] and copy["instagram_caption"] and copy["hashtags"]
    assert "vertical" in copy["vertical_edit_notes"]
    assert "little explorers" in first_script


def test_all_100_generated_episodes_have_distinct_scripts_hooks_and_scene_actions(tmp_path):
    episodes = load_episodes()
    scripts, hooks, scene_action_sets = set(), set(), set()
    for episode in episodes:
        folder = tmp_path / episode["episode_id"]
        build_story_pack(episode, folder)
        script = (folder / "script.md").read_text(encoding="utf-8")
        short_script = (folder / "short_script.txt").read_text(encoding="utf-8")
        import json
        shots = json.loads((folder / "shotlist.json").read_text(encoding="utf-8"))
        scripts.add(script)
        hooks.add(short_script.splitlines()[0])
        scene_action_sets.add(tuple(scene["action"] for scene in shots))
        assert len(shots) == 6
        assert len({scene["visual_prompt"] for scene in shots}) == 6
        assert all(episode["title"] in scene["visual_prompt"] for scene in shots)
        assert all(scene["action"] in scene["visual_prompt"] for scene in shots)
        assert all("Camera and composition:" in scene["visual_prompt"] for scene in shots)
    assert len(scripts) == 100
    assert len(hooks) == 100
    assert len(scene_action_sets) == 100
