from gverify.models import CheckResult, Requirement, Verdict
from gverify.report import build_report, summarize


def _r(req, verdict):
    return CheckResult(req, verdict, "msg")


def test_build_report_shape():
    results = [_r(Requirement.HOMEPAGE, Verdict.PASS),
               _r(Requirement.PRIVACY_POLICY, Verdict.FAIL)]
    report = build_report(
        url="https://gettaily.app", app_name="Taily", project_id="taily-60f4a",
        scopes=["openid"], results=results,
        video={"ok": True, "frames": ["f1.jpg"], "transcript": "t"},
    )
    assert report["app"]["url"] == "https://gettaily.app"
    assert report["overall"] == "NOT READY"  # a FAIL present
    assert len(report["results"]) == 2
    assert report["pending_judgment"] == []  # none flagged needs_judgment here
    assert report["video"]["ok"] is True


def test_summarize_counts():
    results = [_r(Requirement.HOMEPAGE, Verdict.PASS),
               _r(Requirement.BRANDING, Verdict.WARN),
               _r(Requirement.PRIVACY_POLICY, Verdict.FAIL)]
    counts, overall = summarize(results)
    assert counts["PASS"] == 1 and counts["WARN"] == 1 and counts["FAIL"] == 1
    assert overall == "NOT READY"


def test_summarize_ready_when_no_fail():
    results = [_r(Requirement.HOMEPAGE, Verdict.PASS),
               _r(Requirement.CASA, Verdict.NA)]
    _, overall = summarize(results)
    assert overall == "READY"
