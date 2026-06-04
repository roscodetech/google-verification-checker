from gverify.checks.scopecheck import check_scopes
from gverify.models import Requirement, Verdict
from gverify.scopes import load_registry

REG = load_registry()


def test_unknown_scope_warns():
    results = check_scopes(["https://example.com/auth/made-up"], REG)
    by_req = {r.requirement: r for r in results}
    assert by_req[Requirement.MINIMUM_SCOPES].verdict == Verdict.WARN


def test_restricted_triggers_casa_applicable():
    results = check_scopes(["https://mail.google.com/"], REG)
    by_req = {r.requirement: r for r in results}
    assert by_req[Requirement.CASA].verdict == Verdict.MANUAL  # applicable -> human action
    assert by_req[Requirement.DEMO_VIDEO].needs_judgment is True


def test_nonsensitive_only_marks_casa_na():
    results = check_scopes(["openid", "email"], REG)
    by_req = {r.requirement: r for r in results}
    assert by_req[Requirement.CASA].verdict == Verdict.NA
    assert by_req[Requirement.MINIMUM_SCOPES].verdict == Verdict.PASS


def test_in_app_testing_present():
    results = check_scopes(["openid"], REG)
    assert any(r.requirement == Requirement.IN_APP_TESTING for r in results)
