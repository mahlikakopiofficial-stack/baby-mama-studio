import json
from pathlib import Path
from app.catalog import load_characters

BEATS = [
    "Open with a warm, visually clear introduction to the little question.",
    "The friends notice details and share their ideas.",
    "They try a simple, safe, age-appropriate activity together.",
    "A small friendly surprise invites them to pause and think.",
    "They cooperate and ask a trusted grown-up when help is needed.",
    "They celebrate their effort and restate the gentle learning moment."
]


def build_story_pack(episode: dict, destination: Path) -> dict:
    destination.mkdir(parents=True, exist_ok=True)
    bible = load_characters()
    cast = {character["id"]: character for character in bible["characters"]}
    names = [cast[key]["name"] for key in episode["characters"] if key in cast]
    scenes = []
    for number, beat in enumerate(BEATS, start=1):
        action = episode["summary"] if number == 1 else (
            f"{names[0]} and {names[1]} explore the idea together: {episode['learning_moment']}"
        )
        scenes.append({
            "scene": number,
            "beat": beat,
            "duration_seconds": 35 if number < 6 else 30,
            "characters": names,
            "action": action,
            "visual_prompt": (
                f"Original family-friendly animated scene for '{episode['title']}'. "
                f"Follow the permanent character bible. {action} "
                "Use gentle expressions, safe surroundings, no brands, no copyrighted characters."
            )
        })
    lines = [
        f"# {episode['title']}", "",
        f"**Episode:** {episode['episode_id']}",
        f"**Season:** {episode['season']}",
        f"**Learning moment:** {episode['learning_moment']}", "",
        "## Scene-by-scene script", ""
    ]
    for scene in scenes:
        lines.extend([
            f"### Scene {scene['scene']}",
            scene["beat"],
            scene["action"],
            "Baby Mama: \"Let's try together!\"",
            "Baby Papa: \"We can do it one step at a time!\"",
            ""
        ])
    lines.extend(["## Short-form hook", episode["short_hook"], "",
                  "## Closing", "Two little characters. One big adventure!", ""])
    (destination / "script.md").write_text("\n".join(lines), encoding="utf-8")
    (destination / "shotlist.json").write_text(json.dumps(scenes, indent=2, ensure_ascii=False), encoding="utf-8")
    (destination / "narration.txt").write_text(
        " ".join(f"{scene['beat']} {scene['action']}" for scene in scenes), encoding="utf-8"
    )
    return {"script": str(destination / "script.md"),
            "shotlist": str(destination / "shotlist.json"),
            "narration": str(destination / "narration.txt"),
            "scene_count": len(scenes)}
