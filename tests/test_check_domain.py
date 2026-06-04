from gverify.checks.domain import check_domain
from gverify.crawl import FetchedPage
from gverify.models import Requirement, Verdict


def _page(html):
    return FetchedPage("https://gettaily.app/", 200, "https://gettaily.app/", html)


def test_domain_verification_tag_present_passes():
    page = _page('<meta name="google-site-verification" content="abc123">')
    r = check_domain(page, homepage_domain="gettaily.app")
    assert r.requirement == Requirement.DOMAIN_VERIFICATION
    assert r.verdict == Verdict.PASS


def test_domain_verification_tag_absent_is_manual():
    page = _page("<meta name='viewport' content='x'>")
    r = check_domain(page, homepage_domain="gettaily.app")
    assert r.verdict == Verdict.MANUAL
    assert "Search Console" in r.message
