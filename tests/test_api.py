def test_health(client):
    result = client.get("/health")
    assert result.status_code == 200
    assert result.json()["status"] == "ok"


def test_catalog_endpoint_returns_100(client):
    result = client.get("/api/episodes")
    assert result.status_code == 200
    assert len(result.json()) == 100


def test_create_job_and_batch(client):
    one = client.post("/api/jobs", json={"episode_id": "BM-001"})
    assert one.status_code == 200
    assert one.json()["status"] == "queued"
    batch = client.post("/api/jobs/batch", json={"episode_ids": ["BM-002", "BM-003"]})
    assert batch.status_code == 200
    assert len(batch.json()["jobs"]) == 2


def test_unknown_episode_is_rejected(client):
    assert client.post("/api/jobs", json={"episode_id": "BM-999"}).status_code == 404


def test_publish_disabled_by_default(client):
    result = client.get("/api/configuration")
    assert result.status_code == 200
    assert result.json()["publishing_enabled"] is False


def test_auto_publish_waits_for_global_enable_switch(client):
    from app.config import settings
    from app.main import _auto_publish
    settings.auto_publish = True
    settings.publishing_enabled = False
    result = _auto_publish("not-a-real-job")
    assert result["state"] == "blocked"
    assert "no posts were sent" in result["reason"]


def test_character_and_scene_assets_are_wired_to_episode_manifest(client):
    from app.worker import process_one
    import json
    from app.config import settings

    created = client.post("/api/jobs", json={"episode_id": "BM-001"})
    job_id = created.json()["job_id"]
    assert process_one() is True

    png = b"\x89PNG\r\n\x1a\n" + (b"fake-image-data" * 100)
    character = client.post(
        f"/api/jobs/{job_id}/character-reference",
        data={"character_id": "baby_mama"},
        files={"file": ("baby_mama.png", png, "image/png")}
    )
    assert character.status_code == 200
    assert character.json()["status"] == "uploaded"

    scene = client.post(
        f"/api/jobs/{job_id}/assets",
        data={"asset_type": "scene_01"},
        files={"file": ("scene-01.mp4", b"0" * 2048, "video/mp4")}
    )
    assert scene.status_code == 200
    folder = settings.storage_dir / job_id
    manifest = json.loads((folder / "scene_generation_manifest.json").read_text())
    assert next(item for item in manifest["character_references"]
                if item["character_id"] == "baby_mama")["status"] == "uploaded"
    assert manifest["scenes"][0]["generation_status"] == "uploaded"
