"""CLI: crawl + check + classify + watch video, write report.json/evidence.json."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from gverify import DEFAULT_MAX_FRAMES
from gverify.checks.branding import check_branding
from gverify.checks.domain import check_domain
from gverify.checks.homepage import check_homepage
from gverify.checks.links import check_required_pages
from gverify.checks.privacy import check_privacy
from gverify.checks.scopecheck import check_scopes
from gverify.crawl import discover_links, fetch
from gverify.report import build_report
from gverify.scopes import applicable_requirements, load_registry
from gverify.video import VideoResult, fetch_demo_video


def _domain(url: str) -> str:
    from urllib.parse import urlparse
    return urlparse(url if "://" in url else "https://" + url).hostname or url


def run(*, url: str, scopes: list[str], video: str | None, app_name: str | None,
        project_id: str | None, out: Path) -> str:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    registry = load_registry()
    homepage_domain = _domain(url)

    home = fetch(url)
    discovered = discover_links(home.html, home.final_url or url)
    reqs = applicable_requirements(scopes, registry)

    privacy_url = discovered.get("privacy")
    privacy_page = fetch(privacy_url) if privacy_url else None

    results = [
        check_homepage(home),
        check_privacy(privacy_url, privacy_page, homepage_domain, required=reqs["privacy_policy"]),
        check_branding(home, app_name),
        check_domain(home, homepage_domain),
        check_required_pages(discovered),
        *check_scopes(scopes, registry),
    ]

    video_result = (fetch_demo_video(video, out, DEFAULT_MAX_FRAMES)
                    if video else VideoResult(ok=False, message="No demo video URL provided."))

    report = build_report(url=url, app_name=app_name, project_id=project_id,
                          scopes=scopes, results=results,
                          video={"ok": video_result.ok, "frames": video_result.frames,
                                 "transcript": video_result.transcript,
                                 "message": video_result.message})
    evidence = {
        "homepage": {"final_url": home.final_url, "status": home.status,
                     "html_len": len(home.html), "discovered": discovered},
        "privacy": ({"final_url": privacy_page.final_url, "status": privacy_page.status,
                     "html_len": len(privacy_page.html)} if privacy_page else None),
        "video": {"ok": video_result.ok, "frames": video_result.frames,
                  "transcript": video_result.transcript, "message": video_result.message},
    }
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (out / "evidence.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    return str(out)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="gverify",
        description="Audit a web app against Google OAuth verification requirements.")
    p.add_argument("--url", required=True, help="App homepage URL (e.g. https://gettaily.app)")
    p.add_argument("--scopes", default="", help="Comma-separated requested OAuth scopes")
    p.add_argument("--video", default=None, help="Demo video URL")
    p.add_argument("--app-name", default=None, help="Declared OAuth consent-screen app name")
    p.add_argument("--project-id", default=None, help="GCP project ID")
    p.add_argument("--out", default="output", help="Output directory root")
    args = p.parse_args(argv)

    scopes = [s.strip() for s in args.scopes.split(",") if s.strip()]
    import time
    run_dir = Path(args.out) / time.strftime("%Y%m%d-%H%M%S")
    out_dir = run(url=args.url, scopes=scopes, video=args.video, app_name=args.app_name,
                  project_id=args.project_id, out=run_dir)
    print(out_dir)  # final stdout line = output dir (consumed by the skill)
    return 0
