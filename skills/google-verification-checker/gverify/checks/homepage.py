"""App Homepage check: reachable, HTTPS, has real content. Claude judges clarity."""
from __future__ import annotations

from bs4 import BeautifulSoup

from gverify.crawl import FetchedPage
from gverify.models import CheckResult, Requirement, Verdict

_MIN_TEXT_CHARS = 200


def _visible_text_len(html: str) -> int:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    return len(soup.get_text(strip=True))


def check_homepage(page: FetchedPage) -> CheckResult:
    if page.status == 0 or page.status >= 400 or not page.html:
        return CheckResult(
            Requirement.HOMEPAGE, Verdict.FAIL,
            f"Homepage not reachable (status {page.status}, error={page.error}).",
            evidence={"status": page.status, "error": page.error},
        )
    if not page.final_url.lower().startswith("https://"):
        return CheckResult(
            Requirement.HOMEPAGE, Verdict.FAIL,
            "Homepage is not served over HTTPS. Google requires HTTPS.",
            evidence={"final_url": page.final_url},
        )
    text_len = _visible_text_len(page.html)
    if text_len < _MIN_TEXT_CHARS:
        return CheckResult(
            Requirement.HOMEPAGE, Verdict.WARN,
            f"Homepage has very little visible text ({text_len} chars) — may be a "
            "login wall or JS-only page. Google needs a public page describing the app.",
            evidence={"text_len": text_len}, needs_judgment=True,
        )
    return CheckResult(
        Requirement.HOMEPAGE, Verdict.PASS,
        "Homepage is live over HTTPS with visible content.",
        evidence={"final_url": page.final_url, "text_len": text_len},
        needs_judgment=True,
    )
