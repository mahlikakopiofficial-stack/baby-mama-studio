"""Provider-neutral scene generation pack builder.

This module prepares prompts and asset manifests only. It does not call a paid
provider or claim that image/video files have been generated.
"""
import json
import re
from pathlib import Path


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9_-]+", "-", value.lower()).strip("-") or "character"


def build_scene_generation_pack(episode_id: str, episode_title: str, scenes: list,
                                characters: list, output_dir: Path) -> dict:
    output_dir = Path(output_dir)
    scene_dir = output_dir / "scene_prompts"
    character_dir = output_dir / "character_prompts"
    scene_dir.mkdir(parents=True, exist_ok=True)
    character_dir.mkdir(parents=True, exist_ok=True)

    character_assets = []
    for character in characters:
        cid = _slug(character.get("id", character.get("name", "character")))
        reference_path = f"assets/characters/{cid}.png"
        description = (
            f"{character.get('name', cid)}. Appearance: {character.get('appearance', '')}. "
            f"Signature: {character.get('signature', 'none specified')}. "
            f"Outfit: {character.get('outfit', 'none specified')}."
        )
        prompt = (
            "Create one clean, original, polished 3D family-animation character reference "
            "on a simple neutral studio background. Full body, front three-quarter view, "
            "friendly neutral expression, soft cinematic lighting, no text, no logo. "
            + description
            + " Preserve this exact design in all future scenes."
        )
        (character_dir / f"{cid}.json").write_text(
            json.dumps({"character_id": cid, "name": character.get("name", cid),
                        "reference_asset": reference_path, "prompt": prompt,
                        "generation_status": "not_generated"}, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )
        character_assets.append({
            "character_id": cid, "name": character.get("name", cid),
            "reference_asset": reference_path, "status": "missing"
        })

    name_to_id = {_slug(item.get("name", "")): _slug(item.get("id", item.get("name", "character")))
                  for item in characters}
    scene_records = []
    for scene in scenes:
        number = int(scene["scene"])
        scene_character_ids = {name_to_id.get(_slug(name), _slug(name))
                               for name in scene.get("characters", [])}
        refs = [item["reference_asset"] for item in character_assets
                if item["character_id"] in scene_character_ids]
        record = {
            "episode_id": episode_id,
            "episode_title": episode_title,
            "scene": number,
            "scene_id": f"{episode_id}-SC{number:02d}",
            "beat": scene.get("beat", ""),
            "duration_seconds": scene.get("duration_seconds", 0),
            "aspect_ratio": "16:9",
            "visual_prompt": scene.get("visual_prompt", ""),
            "negative_prompt": (
                "different character design, changed outfit colors, missing signature "
                "accessories, extra fingers or limbs, distorted faces, text, watermark, "
                "logo, copyrighted characters, unsafe or imitable activity"
            ),
            "character_reference_assets": refs,
            "output_asset": f"assets/scenes/scene-{number:02d}.mp4",
            "generation_status": "not_generated",
            "provider": "not_configured"
        }
        filename = scene_dir / f"scene-{number:02d}.json"
        filename.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
        scene_records.append(record)

    manifest = {
        "episode_id": episode_id,
        "episode_title": episode_title,
        "pipeline": "provider-neutral prompt preparation",
        "provider": "not_configured",
        "provider_calls_made": 0,
        "spend_authorized": False,
        "character_references": character_assets,
        "scenes": scene_records,
        "required_outputs": [
            {"path": item["output_asset"], "aspect_ratio": "16:9",
             "duration_seconds": item["duration_seconds"], "status": "not_generated"}
            for item in scene_records
        ],
        "next_action": (
            "Generate character reference images first, then generate each scene using "
            "the matching reference images. Connect a provider only after its account "
            "owner approves the service and any spending."
        )
    }
    (output_dir / "scene_generation_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return manifest
