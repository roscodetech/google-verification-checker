from gverify.checks.privacy import check_privacy
from gverify.crawl import FetchedPage
from gverify.models import Requirement, Verdict


def _page(url, status=200, html="privacy policy " + "x" * 400):
    return FetchedPage(url=url, status=status, final_url=url, html=html)


def test_privacy_missing_link_fails():
    r = check_privacy(privacy_url=None, page=None, homepage_domain="gettaily.app", required=True)
    assert r.requirement == Requirement.PRIVACY_POLICY
    assert r.verdict == Verdict.FAIL
    assert "No privacy policy" in r.message


def test_privacy_present_same_domain_passes_needs_judgment():
    page = _page("https://gettaily.app/privacy")
    r = check_privacy("https://gettaily.app/privacy", page, "gettaily.app", required=True)
    assert r.verdict == Verdict.PASS
    assert r.needs_judgment is True


def test_privacy_offdomain_warns():
    page = _page("https://sites.google.com/x/privacy")
    r = check_privacy("https://sites.google.com/x/privacy", page, "gettaily.app", required=True)
    assert r.verdict == Verdict.WARN
    assert "domain" in r.message.lower()


def test_privacy_unreachable_fails():
    page = _page("https://gettaily.app/privacy", status=404, html="")
    r = check_privacy("https://gettaily.app/privacy", page, "gettaily.app", required=True)
    assert r.verdict == Verdict.FAIL


def test_privacy_not_required_is_na():
    r = check_privacy(None, None, "gettaily.app", required=False)
    assert r.verdict == Verdict.NA
