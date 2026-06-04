"""Fetch the homepage and discover/fetch its key linked pages."""
from __future__ import annotations

from dataclasses import dataclass, field
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from gverify import DEFAULT_TIMEOUT, USER_AGENT

PAGE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "privacy": ("privacy",),
    "terms": ("terms", "tos", "conditions"),
    "about": ("about",),
    "pricing": ("pricing", "plans", "/price"),
}


@dataclass(frozen=True)
class FetchedPage:
    url: str
    status: int
    final_url: str
    html: str
    headers: dict = field(default_factory=dict)
    error: str | None = None


def fetch(url: str, timeout: float = DEFAULT_TIMEOUT) -> FetchedPage:
    try:
        resp = requests.get(url, timeout=timeout, headers={"User-Agent": USER_AGENT},
                            allow_redirects=True)
        return FetchedPage(url=url, status=resp.status_code, final_url=str(resp.url),
                           html=resp.text, headers=dict(resp.headers))
    except requests.RequestException as exc:
        return FetchedPage(url=url, status=0, final_url=url, html="", error=str(exc))


def discover_links(html: str, base_url: str) -> dict[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    found: dict[str, str] = {}
    for anchor in soup.find_all("a", href=True):
        haystack = (anchor["href"] + " " + (anchor.get_text() or "")).lower()
        for kind, keywords in PAGE_KEYWORDS.items():
            if kind not in found and any(kw in haystack for kw in keywords):
                found[kind] = urljoin(base_url, anchor["href"])
    return found
