"""Supporting Pages: are the privacy/terms (and ideally about/pricing) pages present?"""
from __future__ import annotations

from gverify.models import CheckResult, Requirement, Verdict

_REQUIRED = ("privacy", "terms")
_RECOMMENDED = ("about", "pricing")


def check_required_pages(discovered: dict[str, str]) -> CheckResult:
    missing_required = [p for p in _REQUIRED if p not in discovered]
    missing_recommended = [p for p in _RECOMMENDED if p not in discovered]
    if missing_required:
        return CheckResult(
            Requirement.SUPPORT_PAGES, Verdict.WARN,
            f"Missing required supporting page link(s): {', '.join(missing_required)}. "
            "Google expects privacy policy and terms to be discoverable from the site.",
            evidence={"missing_required": missing_required,
                      "missing_recommended": missing_recommended,
                      "found": sorted(discovered)},
        )
    return CheckResult(
        Requirement.SUPPORT_PAGES, Verdict.PASS,
        "Privacy and terms links found." + (
            f" (Recommended also missing: {', '.join(missing_recommended)}.)"
            if missing_recommended else ""),
        evidence={"found": sorted(discovered),
                  "missing_recommended": missing_recommended},
    )
