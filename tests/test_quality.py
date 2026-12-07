import json
from app.quality import inspect_video


def test_missing_video_is_blocked(tmp_path):
    report = inspect_video(str(tmp_path / "missing.mp4"), "landscape")
    assert report["passed"] is False
    assert report["blockers"]


def test_duration_outside_platform_targets_is_blocked(tmp_path, monkeypatch):
    import app.quality as quality
    video = tmp_path / "sample.mp4"
    video.write_bytes(b"x" * 2048)
    monkeypatch.setattr(quality.shutil, "which", lambda _: "/usr/bin/ffprobe")
    payload = {"streams": [{"codec_type": "video", "width": 1080, "height": 1920},
                           {"codec_type": "audio"}],
               "format": {"duration": "240"}}
    class Result:
        stdout = json.dumps(payload)
    monkeypatch.setattr(quality.subprocess, "run", lambda *a, **k: Result())
    report = inspect_video(str(video), "vertical")
    assert report["passed"] is False
    assert any("15–60 seconds" in item for item in report["blockers"])


def test_valid_vertical_short_passes_duration_gate(tmp_path, monkeypatch):
    import app.quality as quality
    video = tmp_path / "short.mp4"
    video.write_bytes(b"x" * 2048)
    monkeypatch.setattr(quality.shutil, "which", lambda _: "/usr/bin/ffprobe")
    payload = {"streams": [{"codec_type": "video", "width": 1080, "height": 1920},
                           {"codec_type": "audio"}],
               "format": {"duration": "42"}}
    class Result:
        stdout = json.dumps(payload)
    monkeypatch.setattr(quality.subprocess, "run", lambda *a, **k: Result())
    assert inspect_video(str(video), "vertical")["passed"] is True


def test_low_resolution_video_is_blocked(tmp_path, monkeypatch):
    import app.quality as quality
    video = tmp_path / "low-res.mp4"
    video.write_bytes(b"x" * 2048)
    monkeypatch.setattr(quality.shutil, "which", lambda _: "/usr/bin/ffprobe")
    payload = {"streams": [{"codec_type": "video", "width": 640, "height": 360},
                           {"codec_type": "audio"}],
               "format": {"duration": "240"}}
    class Result:
        stdout = json.dumps(payload)
    monkeypatch.setattr(quality.subprocess, "run", lambda *a, **k: Result())
    report = inspect_video(str(video), "landscape")
    assert report["passed"] is False
    assert any("at least 720" in item for item in report["blockers"])
