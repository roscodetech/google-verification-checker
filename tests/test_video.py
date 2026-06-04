from pathlib import Path

from gverify.video import VideoResult, fetch_demo_video


def test_video_download_failure_returns_not_ok(monkeypatch, tmp_path):
    import gverify.video as video

    def boom(cmd, **k):
        raise FileNotFoundError("yt-dlp not installed")

    monkeypatch.setattr(video, "_run", boom)
    result = fetch_demo_video("https://youtu.be/x", tmp_path)
    assert isinstance(result, VideoResult)
    assert result.ok is False
    assert "yt-dlp" in result.message


def test_video_success(monkeypatch, tmp_path):
    import gverify.video as video

    (tmp_path / "video.mp4").write_bytes(b"fake")
    frames_dir = tmp_path / "frames"
    frames_dir.mkdir()
    for i in range(1, 4):
        (frames_dir / f"frame-{i:02d}.jpg").write_bytes(b"img")

    monkeypatch.setattr(video, "_run", lambda *a, **k: None)
    monkeypatch.setattr(video, "_download", lambda url, out: out / "video.mp4")
    monkeypatch.setattr(video, "_extract_frames", lambda v, out, n: sorted(frames_dir.glob("*.jpg")))
    monkeypatch.setattr(video, "_transcribe", lambda v, out: "they click allow on the consent screen")

    result = fetch_demo_video("https://youtu.be/x", tmp_path, max_frames=3)
    assert result.ok is True
    assert len(result.frames) == 3
    assert "consent screen" in result.transcript
