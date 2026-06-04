"""Privacy Policy check: linked, reachable, same domain. Claude judges completeness."""
from __future__ import annotations

from urllib.parse import urlparse

from gverify.crawl import FetchedPage
from gverify.models import CheckResult, Requirement, Verdict


def _registrable(host: str) -> str:
    parts = host.lower().lstrip(".").split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else host.lower()


def check_privacy(
    privacy_url: str | None,
    page: FetchedPage | None,
    homepage_domain: str,
    required: bool,
) -> CheckResult:
    if not required:
        return CheckResult(
            Requirement.PRIVACY_POLICY, Verdict.NA,
            "No sensitive/restricted scopes requested — a privacy policy is not "
            "strictly required, but recommended.",
        )
    if not privacy_url or page is None:
        return CheckResult(
            Requirement.PRIVACY_POLICY, Verdict.FAIL,
            "No privacy policy link found on the homepage. Google requires one for "
            "sensitive/restricted scopes.",
        )
    if page.status == 0 or page.status >= 400 or not page.html:
        return CheckResult(
            Requirement.PRIVACY_POLICY, Verdict.FAIL,
            f"Privacy policy URL not reachable (status {page.status}).",
            evidence={"url": privacy_url, "status": page.status},
        )
    policy_host = urlparse(page.final_url).hostname or ""
    if _registrable(policy_host) != _registrable(homepage_domain):
        return CheckResult(
            Requirement.PRIVACY_POLICY, Verdict.WARN,
            f"Privacy policy is hosted on a different domain ({policy_host}) than the "
            f"app ({homepage_domain}). Google prefers it on your own domain.",
            evidence={"policy_host": policy_host}, needs_judgment=True,
        )
    return CheckResult(
        Requirement.PRIVACY_POLICY, Verdict.PASS,
        "Privacy policy is linked, reachable, and on the app's domain.",
        evidence={"url": page.final_url}, needs_judgment=True,
    )
