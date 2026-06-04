from gverify.checks.branding import check_branding
from gverify.crawl import FetchedPage
from gverify.models import Requirement, Verdict


def _page(html):
    return FetchedPage("https://gettaily.app/", 200, "https://gettaily.app/", html)


def test_branding_name_match_passes():
    page = _page("<title>Taily — pet care</title><h1>Taily</h1>")
    r = check_branding(page, declared_app_name="Taily")
    assert r.requirement == Requirement.BRANDING
    assert r.verdict == Verdict.PASS
    assert r.needs_judgment is True


def test_branding_name_absent_warns():
    page = _page("<title>Some Other Product</title>")
    r = check_branding(page, declared_app_name="Taily")
    assert r.verdict == Verdict.WARN
    assert "Taily" in r.message


def test_branding_no_declared_name_is_manual():
    page = _page("<title>Taily</title>")
    r = check_branding(page, declared_app_name=None)
    assert r.verdict == Verdict.MANUAL
