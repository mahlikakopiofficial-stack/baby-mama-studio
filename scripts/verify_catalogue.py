import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.catalog import load_episodes, load_characters
from app.story import load_story_seeds


def main() -> None:
    episodes, characters, stories = load_episodes(), load_characters(), load_story_seeds()
    ids = [episode["episode_id"] for episode in episodes]
    assert len(episodes) == 100, f"Expected 100 episodes, got {len(episodes)}"
    assert len(set(ids)) == 100, "Episode IDs must be unique"
    assert len(characters.get("characters", [])) >= 7, "Character bible is incomplete"
    assert set(ids) == set(stories), "Every episode must have one story outline"
    fields = {"premise", "challenge", "activity", "resolution"}
    for episode_id, outline in stories.items():
        assert fields.issubset(outline), f"{episode_id} is missing story fields"
        assert all(outline[field].strip() for field in fields), f"{episode_id} has an empty story field"
    assert len({item["premise"] for item in stories.values()}) == 100, "Story premises must be unique"
    print("Catalogue OK: 100 episodes, 7+ characters, and 100 episode-specific story outlines.")


if __name__ == "__main__":
    main()
