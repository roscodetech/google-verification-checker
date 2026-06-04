"""Assemble the machine-readable report.json from check results."""
from __future__ import annotations

from gverify.models import CheckResult, Verdict


def summarize(results: list[CheckResult]) -> tuple[dict[str, int], str]:
    counts = {v.value: 0 for v in Verdict}
    for r in results:
        counts[r.verdict.value] += 1
    overall = "NOT READY" if counts[Verdict.FAIL.value] > 0 else "READY"
    return counts, overall


def build_report(
    *, url: str, app_name: str | None, project_id: str | None,
    scopes: list[str], results: list[CheckResult], video: dict,
) -> dict:
    counts, overall = summarize(results)
    return {
        "app": {"url": url, "app_name": app_name, "project_id": project_id, "scopes": scopes},
        "overall": overall,
        "counts": counts,
        "results": [r.to_dict() for r in results],
        "pending_judgment": [r.to_dict() for r in results if r.needs_judgment],
        "video": video,
    }
