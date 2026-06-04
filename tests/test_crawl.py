from gverify.crawl import discover_links, fetch, FetchedPage


def test_fetch_handles_network_error(monkeypatch):
    import gverify.crawl as crawl

    def boom(*a, **k):
        raise crawl.requests.RequestException("dns fail")

    monkeypatch.setattr(crawl.requests, "get", boom)
    page = fetch("https://nope.invalid")
    assert isinstance(page, FetchedPage)
    assert page.status == 0
    assert page.error is not None
    assert page.html == ""


def test_fetch_success(monkeypatch):
    import gverify.crawl as crawl

    class Resp:
        status_code = 200
        url = "https://gettaily.app/"
        text = "<html><body>hi</body></html>"
        headers = {"content-type": "text/html"}

    monkeypatch.setattr(crawl.requests, "get", lambda *a, **k: Resp())
    page = fetch("https://gettaily.app")
    assert page.status == 200
    assert page.final_url == "https://gettaily.app/"
    assert "hi" in page.html


def test_discover_links_finds_known_pages():
    html = """
    <a href="/privacy-policy">Privacy</a>
    <a href="/terms">Terms of Service</a>
    <a href="/about-us">About</a>
    <a href="/pricing">Plans</a>
    <a href="/blog">Blog</a>
    """
    links = discover_links(html, "https://gettaily.app")
    assert links["privacy"] == "https://gettaily.app/privacy-policy"
    assert links["terms"] == "https://gettaily.app/terms"
    assert links["about"] == "https://gettaily.app/about-us"
    assert links["pricing"] == "https://gettaily.app/pricing"
    assert "blog" not in links
