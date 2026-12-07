import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_episodes() -> list[dict]:
    return json.loads((ROOT / "seed" / "episodes.json").read_text(encoding="utf-8"))


def load_characters() -> dict:
    return json.loads((ROOT / "seed" / "characters.json").read_text(encoding="utf-8"))
