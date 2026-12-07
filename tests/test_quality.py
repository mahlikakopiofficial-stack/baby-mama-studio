from app.quality import inspect_video


def test_missing_video_is_blocked(tmp_path):
    report = inspect_video(str(tmp_path / "missing.mp4"), "landscape")
    assert report["passed"] is False
    assert report["blockers"]
