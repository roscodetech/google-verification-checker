from gverify.checks.homepage import check_homepage
from gverify.crawl import FetchedPage
from gverify.models import Requirement, Verdict


def _page(url="https://gettaily.app/", status=200, html="<h1>Taily</h1><p>" + "x" * 400 + "</p>", error=None):
    return FetchedPage(url=url, status=status, final_url=url, html=html, error=error)


def test_homepage_pass():
    r = check_homepage(_page())
    assert r.requirement == Requirement.HOMEPAGE
    assert r.verdict == Verdict.PASS
    assert r.needs_judgment is True  # Claude still judges clarity of description


def test_homepage_not_https_fails():
    r = check_homepage(_page(url="http://gettaily.app/"))
    assert r.verdict == Verdict.FAIL
    assert "HTTPS" in r.message


def test_homepage_unreachable_fails():
    r = check_homepage(_page(status=0, html="", error="dns fail"))
    assert r.verdict == Verdict.FAIL


def test_homepage_thin_content_warns():
    r = check_homepage(_page(html="<h1>Taily</h1>"))
    assert r.verdict == Verdict.WARN
