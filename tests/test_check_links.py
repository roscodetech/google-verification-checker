from gverify.checks.links import check_required_pages
from gverify.models import Requirement, Verdict


def test_all_pages_present_passes():
    discovered = {"privacy": "u", "terms": "u", "about": "u", "pricing": "u"}
    r = check_required_pages(discovered)
    assert r.requirement == Requirement.SUPPORT_PAGES
    assert r.verdict == Verdict.PASS


def test_missing_terms_warns():
    discovered = {"privacy": "u"}
    r = check_required_pages(discovered)
    assert r.requirement == Requirement.SUPPORT_PAGES
    assert r.verdict == Verdict.WARN
    assert "terms" in r.message.lower()
