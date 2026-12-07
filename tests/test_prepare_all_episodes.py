import json
from scripts.prepare_all_episodes import prepare_all


def test_preparation_builds_all_episode_packs_with_safe_defaults(tmp_path, monkeypatch):
    import scripts.prepare_all_episodes as module
    monkeypatch.setattr(module, "DESTINATION", tmp_path / "preproduction")
    report = prepare_all()
    assert report["catalogue_count"] == 100
    assert report["prepared_count"] == 100, report["errors"][:10]
    assert report["error_count"] == 0
    assert report["provider_calls_made"] == 0
    assert report["paid_generation_enabled"] is False
    assert report["publishing_enabled"] is False
    saved = json.loads((tmp_path / "preproduction" / "preproduction_readiness.json").read_text())
    assert saved["prepared_count"] == 100
