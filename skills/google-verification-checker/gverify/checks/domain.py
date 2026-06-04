"""Domain Verification: heuristic check for a google-site-verification meta tag.

Real verification happens in Search Console; we can only detect the common
meta-tag signal. Absence is MANUAL (verify in Search Console), not FAIL.
"""
from __future__ import annotations

from bs4 import BeautifulSoup

from gverify.crawl import FetchedPage
from gverify.models import CheckResult, Requirement, Verdict


def check_domain(page: FetchedPage, homepage_domain: str) -> CheckResult:
    soup = BeautifulSoup(page.html or "", "html.parser")
    tag = soup.find("meta", attrs={"name": "google-site-verification"})
    if tag and tag.get("content"):
        return CheckResult(
            Requirement.DOMAIN_VERIFICATION, Verdict.PASS,
            f"Found a google-site-verification meta tag on {homepage_domain}.",
            evidence={"content": tag.get("content")},
        )
    return CheckResult(
        Requirement.DOMAIN_VERIFICATION, Verdict.MANUAL,
        f"No google-site-verification meta tag found on {homepage_domain}. Confirm "
        "the domain is verified in Google Search Console under the same account as "
        "the Cloud project (meta-tag is only one of several valid methods).",
    )
