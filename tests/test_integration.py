import json
from pathlib import Path

import pytest

from gverify.cli import run
from gverify.crawl import FetchedPage

FIX = Path(__file__).parent / "fixtures"


@pytest.mark.integration
def test_full_run_on_fixture_site(monkeypatch, tmp_path):
    import gverify.cli as cli

    home_html = (FIX / "gettaily_home.html").read_text(encoding="utf-8")
    privacy_html = (FIX / "gettaily_privacy.html").read_text(encoding="utf-8")

    def fake_fetch(url, timeout=15.0):
        html = privacy_html if "privacy" in url else home_html
        final = url if url.endswith("/") or "privacy" in url else url + "/"
        return FetchedPage(url=url, status=200, final_url=final, html=html)

    monkeypatch.setattr(cli, "fetch", fake_fetch)
    monkeypatch.setattr(cli, "fetch_demo_video",
                        lambda url, out, max_frames=14: cli.VideoResult(
                            ok=True, frames=[], transcript="user clicks Allow on the consent screen"))

    out = run(url="https://gettaily.app",
              scopes=["https://www.googleapis.com/auth/calendar", "openid"],
              video="https://youtu.be/x", app_name="Taily",
              project_id="taily-60f4a", out=tmp_path)

    report = json.loads((Path(out) / "report.json").read_text())
    by_req = {r["requirement"]: r["verdict"] for r in report["results"]}
    assert by_req["App Homepage"] == "PASS"
    assert by_req["Privacy Policy"] == "PASS"
    assert by_req["Domain Verification"] == "PASS"
    assert by_req["Demo Video"] == "MANUAL"   # sensitive scope -> applicable, Claude judges
    assert report["app"]["app_name"] == "Taily"
