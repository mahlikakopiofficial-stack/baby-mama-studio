from pathlib import Path
from app.catalog import load_episodes
from app.story import build_story_pack

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "storage" / "preproduction"


def main() -> None:
    for episode in load_episodes():
        build_story_pack(episode, DESTINATION / episode["episode_id"])
    print(f"Created 100 episode story packs in {DESTINATION}")


if __name__ == "__main__":
    main()
