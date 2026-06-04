"""Turn requested scopes into requirement results (minimum scopes + conditional reqs)."""
from __future__ import annotations

from gverify.models import CheckResult, Requirement, Verdict
from gverify.scopes import applicable_requirements, classify


def check_scopes(scopes: list[str], registry: dict[str, dict]) -> list[CheckResult]:
    infos = [classify(s, registry) for s in scopes]
    unknown = [i.scope for i in infos if i.sensitivity == "unknown"]
    reqs = applicable_requirements(scopes, registry)
    results: list[CheckResult] = []

    if unknown:
        results.append(CheckResult(
            Requirement.MINIMUM_SCOPES, Verdict.WARN,
            f"Unrecognised scope(s): {', '.join(unknown)}. Confirm classification and "
            "whether a narrower scope exists.",
            evidence={"unknown": unknown}, needs_judgment=True))
    else:
        results.append(CheckResult(
            Requirement.MINIMUM_SCOPES, Verdict.PASS,
            "All requested scopes are recognised. Claude should still confirm none are "
            "broader than the use case needs.",
            evidence={"scopes": scopes,
                      "sensitivities": {i.scope: i.sensitivity for i in infos}},
            needs_judgment=True))

    results.append(CheckResult(
        Requirement.USE_CASES, Verdict.MANUAL,
        "Each requested scope needs a written use-case justification — Claude judges "
        "whether the site/video justify them.",
        evidence={"scopes": scopes}, needs_judgment=True))

    results.append(_conditional(Requirement.DEMO_VIDEO, reqs["demo_video"],
        "A demo video is required for sensitive/restricted scopes.",
        needs_judgment=True))
    results.append(_conditional(Requirement.CASA, reqs["casa"],
        "Restricted scopes require an annual CASA security assessment."))
    results.append(_conditional(Requirement.DATA_PORTABILITY, reqs["data_portability"],
        "Data Portability API scopes detected — extra Data Portability app review applies."))
    results.append(_conditional(Requirement.AIML_DISCLOSURE, reqs["aiml_disclosure"],
        "If the app uses Google Workspace data for AI/ML, the privacy policy must "
        "disclose no-training / Limited Use.", needs_judgment=True))
    results.append(CheckResult(
        Requirement.CLOUD_ABUSE, Verdict.MANUAL,
        "Cloud Abuse Project History is account-level; ensure the project has no "
        "outstanding abuse flags in the Cloud Console."))
    results.append(CheckResult(
        Requirement.IN_APP_TESTING, Verdict.MANUAL,
        "Provide Google a working test account (and any setup steps) so reviewers "
        "can exercise every requested scope in the app.", needs_judgment=False))
    return results


def _conditional(req: Requirement, applies: bool, msg: str, needs_judgment: bool = False) -> CheckResult:
    if not applies:
        return CheckResult(req, Verdict.NA, "Not applicable for the requested scopes.")
    return CheckResult(req, Verdict.MANUAL, msg, needs_judgment=needs_judgment)
