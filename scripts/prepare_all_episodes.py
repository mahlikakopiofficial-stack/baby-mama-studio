"""Build and validate complete pre-production packs for the full episode catalogue.

This prepares scripts, voice lines, scene prompts, character prompts and manifests.
It deliberately does not call video providers, spend credits, or publish.
"""
import json
from pathlib import Path
from app.catalog import load_episodes, load_characters
from app.story import build_story_pack

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "storage" / "preproduction"


def prepare_all() -> dict:
    episodes = load_episodes()
    character_data = load_characters()
    known = {item["id"] for item in character_data["characters"]}
    seeds = json.loads((ROOT / "seed" / "story_seeds.json").read_text(encoding="utf-8"))
    errors, prepared = [], []
    for episode in episodes:
        eid = episode["episode_id"]
        missing_cast = sorted(set(episode.get("characters", [])) - known)
        if missing_cast:
            errors.append(f"{eid}: unknown character IDs: {', '.join(missing_cast)}")
            continue
        if eid not in seeds:
            errors.append(f"{eid}: missing unique story seed")
            continue
        try:
            folder = DESTINATION / eid
            result = build_story_pack(episode, folder)
            manifest = json.loads((folder / "scene_generation_manifest.json").read_text(encoding="utf-8"))
            scene_files = sorted((folder / "scene_prompts").glob("scene-*.json"))
            character_files = list((folder / "character_prompts").glob("*.json"))
            required = ["script.md", "shotlist.json", "voice_lines.json", "narration.txt",
                        "short_script.txt", "social_copy.json", "render_manifest.json",
                        "scene_generation_manifest.json"]
            missing = [name for name in required if not (folder / name).is_file()]
            if len(scene_files) != 6:
                errors.append(f"{eid}: expected 6 scene prompt files, found {len(scene_files)}")
            if not character_files:
                errors.append(f"{eid}: no character prompt files")
            if missing:
                errors.append(f"{eid}: missing pack files: {', '.join(missing)}")
            if manifest.get("provider_calls_made") != 0 or manifest.get("spend_authorized") is not False:
                errors.append(f"{eid}: unsafe provider/spend defaults")
            if len(manifest.get("scenes", [])) != 6:
                errors.append(f"{eid}: manifest must contain six scenes")
            try:
                folder_label = str(folder.resolve().relative_to(ROOT.resolve()))
            except ValueError:
                # Tests and custom callers may intentionally prepare packs outside the repo.
                folder_label = str(folder.resolve())
            prepared.append({
                "episode_id": eid, "title": episode["title"],
                "folder": folder_label,
                "scene_prompts": len(scene_files),
                "character_prompts": len(character_files),
                "planned_runtime_seconds": result["planned_runtime_seconds"],
                "video_generation_status": "not_generated"
            })
        except Exception as exc:
            errors.append(f"{eid}: {type(exc).__name__}: {exc}")
    report = {
        "catalogue_count": len(episodes),
        "prepared_count": len(prepared),
        "error_count": len(errors),
        "video_provider_configured": False,
        "provider_calls_made": 0,
        "paid_generation_enabled": False,
        "publishing_enabled": False,
        "episodes": prepared,
        "errors": errors,
        "next_required_stage": (
            "Generate and review character reference images, then six distinct scene clips "
            "per episode with an adult-authorized video provider. No video has been generated."
        )
    }
    DESTINATION.mkdir(parents=True, exist_ok=True)
    (DESTINATION / "preproduction_readiness.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return report


if __name__ == "__main__":
    result = prepare_all()
    print(json.dumps({key: result[key] for key in (
        "catalogue_count", "prepared_count", "error_count",
        "video_provider_configured", "provider_calls_made",
        "paid_generation_enabled", "publishing_enabled", "errors"
    )}, indent=2))
    raise SystemExit(1 if result["error_count"] else 0)
