import json
from pathlib import Path
from app.catalog import load_characters

ROOT = Path(__file__).resolve().parents[1]
SCENE_BEATS = [
    "A little hello", "A curious discovery", "A gentle challenge",
    "Trying an idea", "Working together", "A happy reflection"
]
SCENE_LENGTHS = [35, 40, 40, 45, 40, 40]


def load_story_seeds() -> dict:
    return json.loads((ROOT / "seed" / "story_seeds.json").read_text(encoding="utf-8"))


def build_story_pack(episode: dict, destination: Path) -> dict:
    destination.mkdir(parents=True, exist_ok=True)
    seeds = load_story_seeds()
    outline = seeds.get(episode["episode_id"])
    if not outline:
        raise ValueError(f"No unique story seed exists for {episode['episode_id']}.")
    bible = load_characters()
    cast = {character["id"]: character for character in bible["characters"]}
    cast_ids = [key for key in episode.get("characters", []) if key in cast]
    characters = [cast[key] for key in cast_ids]
    names = {item["id"]: item["name"] for item in characters}
    mama, papa = names.get("baby_mama", "Baby Mama"), names.get("baby_papa", "Baby Papa")
    guest = next((names[key] for key in cast_ids if key not in {"baby_mama", "baby_papa"}), "Teddy")
    scenes_content = [
        ("opening", outline["premise"],
         f"Welcome, little friends! Today, we're exploring {episode['title']}.",
         [(mama, "Hello, friends! Are you ready for a little adventure?"),
          (papa, "I am! Let's look around together.")]),
        ("discovery", f"The friends look closely and notice what is happening. {outline['premise']}",
         outline["premise"],
         [(papa, "I wonder what we will discover next."),
          (mama, "Let's take our time and look carefully.")]),
        ("challenge", outline["challenge"],
         outline["challenge"],
         [(mama, "Hmm, that is a little tricky. What could we try?"),
          (papa, "We can pause, listen, and think of a kind idea.")]),
        ("activity", outline["activity"],
         outline["activity"],
         [(mama, "I have an idea. Let's try it gently, one step at a time."),
          (papa, "Good thinking! We can take turns and help each other.")]),
        ("resolution", outline["resolution"],
         outline["resolution"],
         [(papa, f"Look, {guest} can join us too!"),
          (mama, "We did it by listening and working together!")]),
        ("reflection", f"{outline['resolution']} The friends remember that {episode['learning_moment'].rstrip('.').lower()}.",
         f"What did we learn today? {episode['learning_moment']}",
         [(mama, "What was your favorite part of our adventure?"),
          (papa, f"We learned that {episode['learning_moment'].rstrip('.').lower()}.")])
    ]
    character_descriptions = "; ".join(
        f"{c['name']}: {c.get('appearance','')}; signature {c.get('signature','')}; outfit {c.get('outfit','')}"
        for c in characters
    )
    scenes, voice_lines = [], []
    markdown = [
        f"# {episode['title']}", "",
        f"**Episode:** {episode['episode_id']}  ",
        f"**Season:** {episode['season']} — {episode.get('season_title','')}  ",
        f"**Target runtime:** {episode.get('target_duration_seconds',240)} seconds  ",
        f"**Learning moment:** {episode['learning_moment']}", "",
        "## Full episode screenplay", "",
        "Narrator: Welcome to Baby Mama & Baby Papa, where little discoveries become big adventures!", ""
    ]
    voice_lines.append({"speaker":"narrator","text":"Welcome to Baby Mama and Baby Papa, where little discoveries become big adventures!","scene":0})
    for number, ((key, action, narration, dialogue), duration) in enumerate(zip(scenes_content, SCENE_LENGTHS), start=1):
        visual = (
            f"Original polished 3D family animation, cinematic 16:9 composition, soft gentle studio lighting. "
            f"Episode {episode['episode_id']}: {episode['title']}. Scene {number}: {action} "
            f"Use only these consistent fictional characters: {character_descriptions}. "
            "Keep facial features, skin tone, hair, signature accessories, outfit colors and proportions consistent. "
            "Warm expressions, safe child-friendly environment, no text, no logos, no recognizable copyrighted characters."
        )
        lines = [{"speaker": speaker, "text": text} for speaker, text in dialogue]
        scenes.append({
            "scene": number, "beat": SCENE_BEATS[number-1], "beat_key": key,
            "duration_seconds": duration, "characters": [c["name"] for c in characters],
            "action": action, "narration": narration, "dialogue": lines,
            "visual_prompt": visual
        })
        markdown += [
            f"### Scene {number} — {SCENE_BEATS[number-1]} ({duration} sec)",
            f"**Visual direction:** {action}",
            f"**Narrator:** {narration}",
            *[f"**{item['speaker']}:** “{item['text']}”" for item in lines], ""
        ]
        voice_lines.append({"speaker":"narrator","text":narration,"scene":number})
        for item in lines:
            speaker_id = next((c["id"] for c in characters if c["name"] == item["speaker"]), "narrator")
            voice_lines.append({"speaker":speaker_id,"text":item["text"],"scene":number})

    short_lines = [
        episode["short_hook"], outline["challenge"], outline["activity"],
        outline["resolution"], f"Today we learned: {episode['learning_moment']}"
    ]
    social_copy = {
        "youtube_title": f"{episode['title']} | Baby Mama & Baby Papa",
        "youtube_description": f"Join Baby Mama and Baby Papa for {episode['title']}. {outline['resolution']} Learning moment: {episode['learning_moment']} An original gentle story for families.",
        "instagram_caption": f"{episode['short_hook']} ✨\n\n{episode['learning_moment']} Come explore another little adventure with Baby Mama & Baby Papa!",
        "hashtags": ["#BabyMamaAndBabyPapa", "#KidsStories", "#FamilyFriendly", "#LittleDiscoveries"],
        "made_for_kids": True,
        "synthetic_voice_disclosure": "Narration and character voices are AI-generated."
    }
    markdown += [
        "## Short-form version (15–60 seconds)", "",
        *[f"- {line}" for line in short_lines], "",
        "## Closing", "Baby Mama: “Thanks for exploring with us!”",
        "Baby Papa: “See you in our next little adventure!”", ""
    ]
    assets = {
        "script.md": "\n".join(markdown),
        "shotlist.json": json.dumps(scenes, indent=2, ensure_ascii=False),
        "voice_lines.json": json.dumps(voice_lines, indent=2, ensure_ascii=False),
        "narration.txt": "\n".join(f"{line['speaker']}: {line['text']}" for line in voice_lines),
        "short_script.txt": "\n".join(short_lines),
        "social_copy.json": json.dumps(social_copy, indent=2, ensure_ascii=False),
        "render_manifest.json": json.dumps({
            "episode_id": episode["episode_id"], "planned_runtime_seconds": sum(SCENE_LENGTHS),
            "master_format": "16:9 landscape MP4", "short_format": "9:16 vertical MP4",
            "required_scene_assets": 6, "voiceover": "voiceover.mp3",
            "subtitles": "subtitles.srt", "status": "story_pack_created_media_not_generated"
        }, indent=2)
    }
    for name, content in assets.items():
        (destination / name).write_text(content, encoding="utf-8")
    return {
        "script": str(destination / "script.md"),
        "shotlist": str(destination / "shotlist.json"),
        "voice_lines": str(destination / "voice_lines.json"),
        "narration": str(destination / "narration.txt"),
        "social_copy": str(destination / "social_copy.json"),
        "scene_count": len(scenes),
        "planned_runtime_seconds": sum(SCENE_LENGTHS)
    }
