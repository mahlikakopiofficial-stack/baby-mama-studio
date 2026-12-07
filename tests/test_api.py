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
