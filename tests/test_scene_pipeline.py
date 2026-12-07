import json

from app.scene_pipeline import build_scene_generation_pack


def test_scene_pack_creates_character_and_scene_prompts_without_provider_calls(tmp_path):
    characters = [
        {"id": "baby_mama", "name": "Baby Mama", "appearance": "warm brown skin, curls",
         "signature": "mint bow", "outfit": "yellow romper"},
        {"id": "baby_papa", "name": "Baby Papa", "appearance": "warm brown skin, curls",
         "signature": "teddy emblem", "outfit": "blue romper"},
    ]
    scenes = [
        {"scene": 1, "beat": "The setup", "duration_seconds": 35,
         "characters": ["Baby Mama", "Baby Papa"], "visual_prompt": "A sunny garden scene."},
        {"scene": 2, "beat": "The discovery", "duration_seconds": 40,
         "characters": ["Baby Mama"], "visual_prompt": "Baby Mama discovers a flower."},
    ]

    result = build_scene_generation_pack("BM-001", "A Garden Surprise",
                                          scenes, characters, tmp_path)

    assert len(result["scenes"]) == 2
    assert result["provider_calls_made"] == 0
    assert result["spend_authorized"] is False
    assert (tmp_path / "character_prompts" / "baby_mama.json").is_file()
    assert (tmp_path / "scene_prompts" / "scene-01.json").is_file()
    first = json.loads((tmp_path / "scene_prompts" / "scene-01.json").read_text())
    assert len(first["character_reference_assets"]) == 2
    assert first["generation_status"] == "not_generated"
    assert first["aspect_ratio"] == "16:9"
