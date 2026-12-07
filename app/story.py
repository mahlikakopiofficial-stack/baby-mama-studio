import json
from pathlib import Path
from app.catalog import load_characters
from app.scene_pipeline import build_scene_generation_pack

ROOT = Path(__file__).resolve().parents[1]
SCENE_BEATS = [
    "The setup", "The discovery", "The challenge", "The plan",
    "The big moment", "The reflection"
]
SCENE_LENGTHS = [35, 40, 40, 45, 40, 40]
SCENE_CAMERA = [
    "wide establishing shot introducing the location and main characters",
    "medium two-shot with a gentle push-in as the problem is discovered",
    "over-the-shoulder close-up as the characters examine a story clue or object",
    "child-eye-level tracking shot following the characters as they try their plan",
    "expressive close-up followed by a reveal of the result",
    "warm wide closing shot with a slow pull-back showing the completed activity",
]


def load_story_seeds() -> dict:
    return json.loads((ROOT / "seed" / "story_seeds.json").read_text(encoding="utf-8"))


def _sentence(text: str) -> str:
    text = (text or "").strip()
    if not text:
        return ""
    return text[0].upper() + text[1:]


def _period(text: str) -> str:
    return _sentence(text).rstrip(".!?") + "."


def _lesson(outline: dict) -> str:
    return _period(outline["resolution"])


def _episode_hook(episode: dict, outline: dict) -> str:
    # A short curiosity-led opening, unique to the episode's actual dilemma.
    challenge = _sentence(outline["challenge"]).rstrip(".!?")
    return f"Oh, look! {episode['title']} — {challenge[0].lower() + challenge[1:]} What happens next?"


def _dialogue(mama: str, papa: str, guest: str, outline: dict) -> list:
    premise = _period(outline["premise"])
    challenge = _period(outline["challenge"])
    activity = _period(outline["activity"])
    resolution = _period(outline["resolution"])
    return [
        ("opening", [(mama, f"Papa, come and see! {premise}"),
                     (papa, "This is a brand-new adventure. Let's look around together.")]),
        ("discovery", [(papa, f"Something needs our attention. {challenge}"),
                       (mama, "Let's stop for a moment and work out what is happening.")]),
        ("challenge", [(mama, "We have an idea, but we should make sure it works for everyone."),
                       (papa, f"Let's remember the important part: {challenge}")]),
        ("activity", [(mama, f"Here is what we can try. {activity}"),
                      (papa, "One little step at a time. We can help each other as we go.")]),
        ("resolution", [(papa, f"{guest}, look what happened! {resolution}"),
                        (mama, "We did it by paying attention and trying our plan.")]),
        ("reflection", [(mama, "Let's remember the special moment from this adventure."),
                        (papa, f"And our story's lesson is simple: {resolution}")])
    ]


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
    mama = names.get("baby_mama", "Baby Mama")
    papa = names.get("baby_papa", "Baby Papa")
    guest = next((names[key] for key in cast_ids if key not in {"baby_mama", "baby_papa"}), "Teddy")

    premise = _period(outline["premise"])
    challenge = _period(outline["challenge"])
    activity = _period(outline["activity"])
    resolution = _period(outline["resolution"])
    lesson = _lesson(outline)
    hook = _episode_hook(episode, outline)
    beats = _dialogue(mama, papa, guest, outline)

    character_descriptions = "; ".join(
        f"{c['name']}: {c.get('appearance','')}; signature {c.get('signature','')}; outfit {c.get('outfit','')}"
        for c in characters
    )
    scene_specs = [
        ("opening", premise, f"Today, {mama} and {papa} begin a new adventure. {premise}",
         beats[0][1]),
        ("discovery", challenge, f"Then something unexpected happens. {challenge}",
         beats[1][1]),
        ("challenge", challenge, f"The friends pause, notice the details, and decide how to respond. {challenge}",
         beats[2][1]),
        ("activity", activity, f"They put their idea into action. {activity}",
         beats[3][1]),
        ("resolution", resolution, f"Now the friends can see what their teamwork has changed. {resolution}",
         beats[4][1]),
        ("reflection", lesson, f"Before the adventure ends, the friends remember what this moment taught them. {lesson}",
         beats[5][1])
    ]

    scenes, voice_lines = [], []
    markdown = [
        f"# {episode['title']}", "",
        f"**Episode:** {episode['episode_id']}  ",
        f"**Season:** {episode['season']} — {episode.get('season_title','')}  ",
        f"**Target runtime:** {episode.get('target_duration_seconds',240)} seconds  ",
        f"**Episode takeaway:** {lesson}", "",
        "## Full episode screenplay", "",
        f"Narrator: Hello, little explorers! Welcome back to Baby Mama and Baby Papa. Get ready for a brand-new little adventure: {episode['title']}!", "",
        "**Narrator performance:** Warm, bright, expressive and clear; smile in the voice, vary the energy gently, pause before surprises, and slow down for the lesson. Keep the same narrator voice in every episode.", ""
    ]
    voice_lines.append({
        "speaker": "narrator",
        "text": f"Hello, little explorers! Welcome back to Baby Mama and Baby Papa. Get ready for a brand-new little adventure: {episode['title']}!",
        "scene": 0
    })

    for number, ((key, action, narration, dialogue), duration) in enumerate(
        zip(scene_specs, SCENE_LENGTHS), start=1
    ):
        camera_direction = SCENE_CAMERA[number - 1]
        visual = (
            f"Create a new original 3D family-animation shot for episode {episode['episode_id']} "
            f"'{episode['title']}', scene {number} of 6. Show this exact story beat: {action} "
            f"Camera and composition: {camera_direction}. Animate a clear story-specific physical action, "
            "not a static character lineup. Use props and background details that belong to this episode. "
            "Make this shot visually distinct from the other five scenes and never reuse another episode's "
            "pose, background, prop arrangement, or storyboard image. "
            f"Characters: {character_descriptions}. Keep their established faces, skin tones, hair, "
            "signature accessories, outfit colors, and proportions consistent across the whole series. "
            "Warm cinematic lighting, expressive but gentle acting, safe child-friendly setting, 16:9, "
            "no text, no logos, and no recognizable copyrighted characters."
        )
        lines = [{"speaker": speaker, "text": text} for speaker, text in dialogue]
        scenes.append({
            "scene": number,
            "beat": SCENE_BEATS[number - 1],
            "beat_key": key,
            "duration_seconds": duration,
            "characters": [c["name"] for c in characters],
            "action": action,
            "narration": narration,
            "dialogue": lines,
            "visual_prompt": visual
        })
        markdown += [
            f"### Scene {number} — {SCENE_BEATS[number - 1]} ({duration} sec)",
            f"**Visual direction:** {action}",
            f"**Narrator:** {narration}",
            *[f"**{item['speaker']}:** “{item['text']}”" for item in lines],
            ""
        ]
        voice_lines.append({"speaker": "narrator", "text": narration, "scene": number})
        for item in lines:
            speaker_id = next(
                (c["id"] for c in characters if c["name"] == item["speaker"]),
                "narrator"
            )
            voice_lines.append({
                "speaker": speaker_id,
                "text": item["text"],
                "scene": number
            })

    short_lines = [
        hook,
        f"Can Baby Mama and Baby Papa figure it out? {challenge}",
        f"Watch their clever little plan: {activity}",
        f"And here comes the happy surprise! {resolution}",
        f"Come back for another little adventure with Baby Mama and Baby Papa!"
    ]
    social_copy = {
        "youtube_title": f"{episode['title']} | Baby Mama & Baby Papa | A Little Adventure",
        "youtube_description": (
            f"A brand-new Baby Mama & Baby Papa adventure! {premise} "
            f"{challenge} {activity} {resolution} "
            "Enjoy an original, gentle story about curiosity, friendship and learning together. "
            "Subscribe with a grown-up for more little adventures."
        ),
        "youtube_tags": ["Baby Mama and Baby Papa", "kids stories", "family friendly animation", "preschool stories", "friendship for kids", episode['title']],
        "instagram_caption": (
            f"{hook}\n\n{activity} ✨ {resolution}\n\nFollow along with Baby Mama & Baby Papa for another little adventure!"
        ),
        "hashtags": ["#BabyMamaAndBabyPapa", "#KidsStories", "#PreschoolStories", "#FamilyFriendly", "#LittleAdventures", "#AnimatedStories"],
        "made_for_kids": True,
        "synthetic_voice_disclosure": "Narration and character voices are AI-generated.",
        "audience_setting": "Made for Kids: review and set the correct audience designation in YouTube Studio.",
        "vertical_edit_notes": "Format as a 9:16 vertical short for Instagram Reels and YouTube Shorts. Open with the curiosity hook in the first 2 seconds; use large readable captions, quick visual changes, and a clear story payoff. Keep all important action inside the centre-safe area."
    }
    markdown += [
        "## Short-form version (15–60 seconds)", "",
        *[f"- {line}" for line in short_lines], "",
        "## Closing",
        f"{mama}: “Thanks for joining this adventure!”",
        f"{papa}: “We'll see you in another brand-new story!”", ""
    ]
    assets = {
        "script.md": "\n".join(markdown),
        "shotlist.json": json.dumps(scenes, indent=2, ensure_ascii=False),
        "voice_lines.json": json.dumps(voice_lines, indent=2, ensure_ascii=False),
        "narration.txt": "\n".join(f"{line['speaker']}: {line['text']}" for line in voice_lines),
        "short_script.txt": "\n".join(short_lines),
        "social_copy.json": json.dumps(social_copy, indent=2, ensure_ascii=False),
        "render_manifest.json": json.dumps({
            "episode_id": episode["episode_id"],
            "planned_runtime_seconds": sum(SCENE_LENGTHS),
            "master_format": "16:9 landscape MP4",
            "short_format": "9:16 vertical MP4",
            "required_scene_assets": 6,
            "voiceover": "voiceover.mp3",
            "narrator_voice": "en-US-JennyNeural",
            "narrator_direction": "Warm, bright, expressive, clear; gentle energy changes and short dramatic pauses.",
            "subtitles": "subtitles.srt",
            "status": "story_pack_created_media_not_generated"
        }, indent=2)
    }
    for name, content in assets.items():
        (destination / name).write_text(content, encoding="utf-8")
    build_scene_generation_pack(episode["episode_id"], episode["title"], scenes, characters, destination)
    return {
        "script": str(destination / "script.md"),
        "shotlist": str(destination / "shotlist.json"),
        "voice_lines": str(destination / "voice_lines.json"),
        "narration": str(destination / "narration.txt"),
        "social_copy": str(destination / "social_copy.json"),
        "scene_count": len(scenes),
        "planned_runtime_seconds": sum(SCENE_LENGTHS)
    }
