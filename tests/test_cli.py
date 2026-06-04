import json
from pathlib import Path

from gverify.cli import run


def test_run_writes_report(monkeypatch, tmp_path):
    import gverify.cli as cli

    home = cli_fetched("https://gettaily.app/",
        "<title>Taily</title><h1>Taily</h1>" + "<p>" + "x" * 400 + "</p>"
        '<a href="/privacy">Privacy</a><a href="/terms">Terms</a>'
        '<meta name="google-site-verification" content="abc">')
    privacy = cli_fetched("https://gettaily.app/privacy", "privacy " + "x" * 400)
    terms = cli_fetched("https://gettaily.app/terms", "terms " + "x" * 400)

    def fake_fetch(url, timeout=15.0):
        return {"https://gettaily.app": home, "https://gettaily.app/": home,
                "https://gettaily.app/privacy": privacy,
                "https://gettaily.app/terms": terms}.get(url, home)

    monkeypatch.setattr(cli, "fetch", fake_fetch)
    monkeypatch.setattr(cli, "fetch_demo_video",
                        lambda url, out, max_frames=14: cli.VideoResult(
                            ok=True, frames=[], transcript="clicks allow on consent screen"))

    out_dir = run(url="https://gettaily.app", scopes=["openid", "email"],
                  video="https://youtu.be/x", app_name="Taily",
                  project_id="taily-60f4a", out=tmp_path)

    report = json.loads((Path(out_dir) / "report.json").read_text())
    assert report["app"]["app_name"] == "Taily"
    assert report["overall"] in ("READY", "NOT READY")
    assert (Path(out_dir) / "evidence.json").exists()


def cli_fetched(url, html, status=200):
    from gverify.crawl import FetchedPage
    return FetchedPage(url=url, status=status, final_url=url, html=html)


# ---------------------------------------------------------------------------
# _domain helper
# ---------------------------------------------------------------------------

def test_domain_with_scheme():
    from gverify.cli import _domain
    assert _domain("https://x.com/path") == "x.com"


def test_domain_without_scheme():
    from gverify.cli import _domain
    assert _domain("gettaily.app") == "gettaily.app"


# ---------------------------------------------------------------------------
# run() with video=None (covers the else-branch in run)
# ---------------------------------------------------------------------------

def test_run_no_video(monkeypatch, tmp_path):
    import gverify.cli as cli

    home = cli_fetched("https://gettaily.app/",
        "<title>Taily</title><h1>Taily</h1><p>" + "x" * 400 + "</p>"
        '<a href="/privacy">Privacy</a>')
    privacy = cli_fetched("https://gettaily.app/privacy", "privacy " + "x" * 400)

    def fake_fetch(url, timeout=15.0):
        return {"https://gettaily.app": home, "https://gettaily.app/": home,
                "https://gettaily.app/privacy": privacy}.get(url, home)

    monkeypatch.setattr(cli, "fetch", fake_fetch)

    out_dir = run(url="https://gettaily.app", scopes=["openid"],
                  video=None, app_name="Taily",
                  project_id=None, out=tmp_path / "no_video")

    report = json.loads((Path(out_dir) / "report.json").read_text())
    assert report["video"]["ok"] is False
    assert report["video"]["message"] == "No demo video URL provided."


# ---------------------------------------------------------------------------
# run() with no privacy page discovered (privacy_page=None branch)
# ---------------------------------------------------------------------------

def test_run_no_privacy_page(monkeypatch, tmp_path):
    import gverify.cli as cli

    # HTML with no privacy link → privacy_url=None → privacy_page=None
    home = cli_fetched("https://gettaily.app/",
        "<title>Taily</title><h1>Taily</h1><p>" + "x" * 400 + "</p>")

    def fake_fetch(url, timeout=15.0):
        return home

    monkeypatch.setattr(cli, "fetch", fake_fetch)
    monkeypatch.setattr(cli, "fetch_demo_video",
                        lambda url, out, max_frames=14: cli.VideoResult(
                            ok=True, frames=[], transcript="demo"))

    out_dir = run(url="https://gettaily.app", scopes=["openid"],
                  video="https://youtu.be/x", app_name="Taily",
                  project_id=None, out=tmp_path / "no_privacy")

    evidence = json.loads((Path(out_dir) / "evidence.json").read_text())
    assert evidence["privacy"] is None


# ---------------------------------------------------------------------------
# main() — covers argument parsing + print + return 0
# ---------------------------------------------------------------------------

def test_main_returns_zero(monkeypatch, tmp_path, capsys):
    import gverify.cli as cli

    home = cli_fetched("https://gettaily.app/",
        "<title>Taily</title><h1>Taily</h1><p>" + "x" * 400 + "</p>")

    monkeypatch.setattr(cli, "fetch", lambda url, timeout=15.0: home)
    monkeypatch.setattr(cli, "fetch_demo_video",
                        lambda url, out, max_frames=14: cli.VideoResult(
                            ok=False, frames=[], transcript=""))

    # Patch time.strftime so the timestamped subdir is predictable and under tmp_path
    import time as _time
    monkeypatch.setattr(_time, "strftime", lambda fmt: "20260604-000000")

    run_out = str(tmp_path / "output")
    result = cli.main(["--url", "https://gettaily.app",
                       "--scopes", "openid,email",
                       "--out", run_out])

    assert result == 0
    captured = capsys.readouterr()
    assert "20260604-000000" in captured.out
