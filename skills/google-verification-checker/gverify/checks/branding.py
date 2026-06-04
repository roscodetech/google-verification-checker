"""App Identity & Branding: declared name appears on the site. Claude judges consistency."""
from __future__ import annotations

from bs4 import BeautifulSoup

from gverify.crawl import FetchedPage
from gverify.models import CheckResult, Requirement, Verdict


def check_branding(page: FetchedPage, declared_app_name: str | None) -> CheckResult:
    if not declared_app_name:
        return CheckResult(
            Requirement.BRANDING, Verdict.MANUAL,
            "No declared app name supplied — confirm the consent-screen name matches "
            "the site branding by hand.",
        )
    soup = BeautifulSoup(page.html or "", "html.parser")
    text = soup.get_text(" ").lower()
    title = (soup.title.string if soup.title else "") or ""
    name = declared_app_name.lower()
    if name in text or name in title.lower():
        return CheckResult(
            Requirement.BRANDING, Verdict.PASS,
            f"Declared app name '{declared_app_name}' appears on the homepage.",
            evidence={"declared_app_name": declared_app_name}, needs_judgment=True,
        )
    return CheckResult(
        Requirement.BRANDING, Verdict.WARN,
        f"Declared app name '{declared_app_name}' was not found on the homepage. "
        "The consent-screen name must match the public branding.",
        evidence={"declared_app_name": declared_app_name}, needs_judgment=True,
    )
