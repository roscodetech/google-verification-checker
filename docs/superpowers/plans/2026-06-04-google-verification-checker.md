# google-verification-checker Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Claude Code plugin that audits an app's website + OAuth config + demo video against every Google OAuth verification requirement and emits a submission-ready READY/NOT-READY report.

**Architecture:** A Python engine (`gverify`) does deterministic, unit-testable checks (page liveness, HTTPS, domain match, scope classification) and gathers raw evidence (page HTML, video keyframes + transcript) into `report.json` + `evidence.json`. The `SKILL.md` then has Claude judge the qualitative items (privacy-policy completeness, demo-video adequacy, use-case justification) against a bundled rules reference and write `verification-report.md`. Mirrors the `social-media-watcher` plugin: engine emits JSON/artifacts, Claude produces the human report.

**Tech Stack:** Python 3.12, `requests`, `beautifulsoup4`, `yt-dlp`, `openai-whisper`, `ffmpeg` (system). Tests: `pytest`. Plugin packaging: `.claude-plugin/{plugin.json,marketplace.json}` + `skills/google-verification-checker/`.

**Reference implementation to mirror:** `C:\ROSCODE TECH\Utility Apps\social-media-watcher` — copy its `pytest.ini`, `conftest.py` (sys.path insert), `.gitignore`, frozen-dataclass style, and `python -m <pkg>` entry convention.

**Repo root for all paths below:** `C:\ROSCODE TECH\Utility Apps\google-verification-checker` (git initialised on branch `dev`; the design spec is already committed).

---

## Type & path contract (used across all tasks — keep names identical)

Engine package lives at `skills/google-verification-checker/gverify/`. Tests live at `tests/`. Key public types:

```python
# gverify/models.py
class Verdict(str, Enum): PASS FAIL WARN MANUAL NA   # values "PASS","FAIL","WARN","MANUAL","N/A"
class Requirement(str, Enum): HOMEPAGE PRIVACY_POLICY BRANDING DOMAIN_VERIFICATION
    DEMO_VIDEO MINIMUM_SCOPES USE_CASES IN_APP_TESTING CLOUD_ABUSE CASA
    DATA_PORTABILITY AIML_DISCLOSURE
@dataclass(frozen=True) CheckResult(requirement, verdict, message, evidence: dict, needs_judgment: bool)

# gverify/crawl.py
@dataclass(frozen=True) FetchedPage(url, status:int, final_url, html, headers:dict, error:str|None)
fetch(url, timeout=15.0) -> FetchedPage
discover_links(html, base_url) -> dict[str,str]   # keys: privacy terms about pricing

# gverify/scopes.py
@dataclass(frozen=True) ScopeInfo(scope, sensitivity, requires_casa:bool, requires_demo_video:bool)
load_registry(path=_DATA) -> dict[str,dict]
classify(scope, registry) -> ScopeInfo
applicable_requirements(scopes:list[str], registry) -> dict[str,bool]   # keys: demo_video casa privacy_policy data_portability aiml_disclosure

# gverify/checks/*.py  — each: check_<name>(...) -> CheckResult
# gverify/video.py
@dataclass(frozen=True) VideoResult(ok:bool, frames:list[str], transcript:str, message:str)
fetch_demo_video(url, out_dir, max_frames=14) -> VideoResult
# gverify/evidence.py  build_evidence(...) -> dict
# gverify/report.py    build_report(...) -> dict
```

---

## Task 1: Repo scaffold & packaging

**Files:**
- Create: `.claude-plugin/plugin.json`
- Create: `.claude-plugin/marketplace.json`
- Create: `skills/google-verification-checker/gverify/__init__.py`
- Create: `skills/google-verification-checker/gverify/__main__.py`
- Create: `skills/google-verification-checker/gverify/checks/__init__.py`
- Create: `skills/google-verification-checker/requirements.txt`
- Create: `requirements-dev.txt`
- Create: `pytest.ini`
- Create: `conftest.py`
- Create: `.gitignore`
- Create: `LICENSE`
- Create: `README.md`

- [ ] **Step 1: Create packaging files**

`.claude-plugin/plugin.json`:
```json
{
  "name": "google-verification-checker",
  "version": "0.1.0",
  "description": "Audit a web app's site, OAuth config, and demo video against Google's OAuth verification requirements and get a submission-ready pass/fail report.",
  "author": {"name": "ROSCODE TECH", "url": "https://roscodetech.com", "email": "roscoe@roscodetech.com"},
  "homepage": "https://github.com/roscodetech/google-verification-checker",
  "repository": "https://github.com/roscodetech/google-verification-checker",
  "license": "MIT",
  "keywords": ["claude-code", "skill", "google", "oauth", "verification", "consent-screen", "privacy-policy", "compliance"]
}
```

`.claude-plugin/marketplace.json`:
```json
{
  "$schema": "https://anthropic.com/claude-code/marketplace.schema.json",
  "name": "google-verification-checker",
  "description": "Check a web app against Google's OAuth verification requirements before you submit.",
  "owner": {"name": "ROSCODE TECH", "email": "roscoe@roscodetech.com", "url": "https://roscodetech.com"},
  "metadata": {"description": "A Claude Code plugin that audits a site + OAuth config + demo video against Google OAuth verification requirements."},
  "plugins": [{
    "name": "google-verification-checker",
    "source": "./",
    "description": "Takes an app URL plus its OAuth details (requested scopes, demo-video URL, project ID, app name), crawls the site, classifies scopes, watches the demo video, and reports pass/fail against every Google OAuth verification requirement with a prioritized fix list.",
    "version": "0.1.0",
    "author": {"name": "ROSCODE TECH", "email": "roscoe@roscodetech.com", "url": "https://roscodetech.com"},
    "homepage": "https://github.com/roscodetech/google-verification-checker",
    "repository": "https://github.com/roscodetech/google-verification-checker",
    "license": "MIT",
    "keywords": ["google", "oauth", "verification", "consent-screen", "compliance"],
    "category": "developer-tools",
    "tags": ["google", "oauth", "verification", "compliance"],
    "strict": false
  }]
}
```

`skills/google-verification-checker/gverify/__init__.py`:
```python
"""gverify — audit a web app against Google OAuth verification requirements."""
from __future__ import annotations

__version__ = "0.1.0"

USER_AGENT = "gverify/0.1 (+https://github.com/roscodetech/google-verification-checker)"
DEFAULT_TIMEOUT = 15.0
DEFAULT_MAX_FRAMES = 14
REQUIRED_TOOLS = ("yt-dlp", "ffmpeg")
PAGE_KINDS = ("privacy", "terms", "about", "pricing")
```

`skills/google-verification-checker/gverify/__main__.py`:
```python
"""Entry point: `python -m gverify ...`."""
from __future__ import annotations

from gverify.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
```

`skills/google-verification-checker/gverify/checks/__init__.py`:
```python
"""Deterministic, unit-testable checks. Each returns a CheckResult."""
```

`skills/google-verification-checker/requirements.txt`:
```
requests>=2.31.0
beautifulsoup4>=4.12.0
yt-dlp>=2024.1.0
openai-whisper>=20231117
```

`requirements-dev.txt`:
```
-r skills/google-verification-checker/requirements.txt
pytest>=8.0
pytest-cov>=5.0
```

`pytest.ini`:
```ini
[pytest]
testpaths = tests
markers =
    integration: end-to-end tests that hit the network or external tools (deselect with -m "not integration")
```

`conftest.py`:
```python
"""Make the skill's gverify package importable from the test suite."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "skills" / "google-verification-checker"))
```

`.gitignore`:
```
output/
__pycache__/
*.pyc
.pytest_cache/
.ruff_cache/
.mypy_cache/
.coverage
htmlcov/
*.egg-info/
build/
dist/
venv/
.venv/
env/
```

`LICENSE`: MIT license text, copyright `2026 ROSCODE TECH`.

`README.md`: a short stub (one paragraph: what it is, how to install, `python -m gverify --help`). Will be expanded in Task 16.

- [ ] **Step 2: Verify the package imports**

Run: `cd "C:\ROSCODE TECH\Utility Apps\google-verification-checker" && python -c "import sys; sys.path.insert(0,'skills/google-verification-checker'); import gverify; print(gverify.__version__)"`
Expected: prints `0.1.0`

- [ ] **Step 3: Commit**

```bash
git add -A
git commit -m "chore: scaffold google-verification-checker plugin packaging"
```

---

## Task 2: Domain models

**Files:**
- Create: `skills/google-verification-checker/gverify/models.py`
- Test: `tests/test_models.py`

- [ ] **Step 1: Write the failing test**

`tests/test_models.py`:
```python
from gverify.models import CheckResult, Requirement, Verdict


def test_verdict_values():
    assert Verdict.NA.value == "N/A"
    assert Verdict.PASS.value == "PASS"


def test_checkresult_is_immutable_and_serializes():
    r = CheckResult(
        requirement=Requirement.HOMEPAGE,
        verdict=Verdict.PASS,
        message="Homepage is live over HTTPS.",
        evidence={"status": 200},
    )
    assert r.needs_judgment is False
    d = r.to_dict()
    assert d == {
        "requirement": "App Homepage",
        "verdict": "PASS",
        "message": "Homepage is live over HTTPS.",
        "evidence": {"status": 200},
        "needs_judgment": False,
    }
    import dataclasses
    try:
        r.verdict = Verdict.FAIL  # type: ignore[misc]
        assert False, "should be frozen"
    except dataclasses.FrozenInstanceError:
        pass
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_models.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'gverify.models'`

- [ ] **Step 3: Write minimal implementation**

`skills/google-verification-checker/gverify/models.py`:
```python
"""Immutable result/enums shared across the engine."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Verdict(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    WARN = "WARN"
    MANUAL = "MANUAL"
    NA = "N/A"


class Requirement(str, Enum):
    HOMEPAGE = "App Homepage"
    PRIVACY_POLICY = "Privacy Policy"
    BRANDING = "App Identity & Branding"
    DOMAIN_VERIFICATION = "Domain Verification"
    DEMO_VIDEO = "Demo Video"
    MINIMUM_SCOPES = "Requesting Minimum Scopes"
    USE_CASES = "Application Use Cases"
    IN_APP_TESTING = "In-app Testing"
    CLOUD_ABUSE = "Cloud Abuse Project History"
    CASA = "CASA Security Assessment"
    DATA_PORTABILITY = "Data Portability Apps"
    AIML_DISCLOSURE = "AI/ML Training Disclosure"


@dataclass(frozen=True)
class CheckResult:
    requirement: Requirement
    verdict: Verdict
    message: str
    evidence: dict = field(default_factory=dict)
    needs_judgment: bool = False

    def to_dict(self) -> dict:
        return {
            "requirement": self.requirement.value,
            "verdict": self.verdict.value,
            "message": self.message,
            "evidence": self.evidence,
            "needs_judgment": self.needs_judgment,
        }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_models.py -v`
Expected: PASS (2 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/test_models.py skills/google-verification-checker/gverify/models.py
git commit -m "feat: add Verdict/Requirement enums and CheckResult model"
```

---

## Task 3: Scope registry & classification

**Files:**
- Create: `skills/google-verification-checker/gverify/data/scopes.json`
- Create: `skills/google-verification-checker/gverify/scopes.py`
- Test: `tests/test_scopes.py`

> The seed registry covers the common Google scopes. It is intentionally
> extensible — unknown scopes classify as `"unknown"` and are surfaced as a WARN
> so the user adds them. During implementation, expand it from Google's published
> OAuth scope list (https://developers.google.com/identity/protocols/oauth2/scopes)
> — at minimum the Calendar, Drive, Gmail, People/Contacts, Fitness, and userinfo
> scopes. Classification rules: `userinfo.*`, `openid`, `email`, `profile` →
> non-sensitive; Calendar/Contacts/most Drive metadata → sensitive; Gmail
> message bodies, full Drive, restricted Fitness → restricted.

- [ ] **Step 1: Write the failing test**

`tests/test_scopes.py`:
```python
import json
from pathlib import Path

from gverify.scopes import (
    applicable_requirements,
    classify,
    load_registry,
)

REG = load_registry()


def test_registry_loads_and_has_known_scopes():
    assert "https://www.googleapis.com/auth/calendar" in REG
    assert REG["openid"]["sensitivity"] == "non-sensitive"


def test_classify_known_sensitive_scope():
    info = classify("https://www.googleapis.com/auth/calendar", REG)
    assert info.sensitivity == "sensitive"
    assert info.requires_demo_video is True
    assert info.requires_casa is False


def test_classify_unknown_scope_flags_unknown():
    info = classify("https://example.com/auth/made-up", REG)
    assert info.sensitivity == "unknown"


def test_applicable_requirements_for_restricted():
    reqs = applicable_requirements(
        ["https://mail.google.com/", "openid"], REG
    )
    assert reqs["casa"] is True
    assert reqs["demo_video"] is True
    assert reqs["privacy_policy"] is True


def test_applicable_requirements_nonsensitive_only():
    reqs = applicable_requirements(["openid", "email", "profile"], REG)
    assert reqs["casa"] is False
    assert reqs["demo_video"] is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_scopes.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'gverify.scopes'`

- [ ] **Step 3: Write minimal implementation**

`skills/google-verification-checker/gverify/data/scopes.json` (seed — expand per the note above):
```json
{
  "openid": {"sensitivity": "non-sensitive"},
  "email": {"sensitivity": "non-sensitive"},
  "profile": {"sensitivity": "non-sensitive"},
  "https://www.googleapis.com/auth/userinfo.email": {"sensitivity": "non-sensitive"},
  "https://www.googleapis.com/auth/userinfo.profile": {"sensitivity": "non-sensitive"},
  "https://www.googleapis.com/auth/calendar": {"sensitivity": "sensitive"},
  "https://www.googleapis.com/auth/calendar.readonly": {"sensitivity": "sensitive"},
  "https://www.googleapis.com/auth/calendar.events": {"sensitivity": "sensitive"},
  "https://www.googleapis.com/auth/calendar.events.readonly": {"sensitivity": "sensitive"},
  "https://www.googleapis.com/auth/contacts": {"sensitivity": "sensitive"},
  "https://www.googleapis.com/auth/contacts.readonly": {"sensitivity": "sensitive"},
  "https://www.googleapis.com/auth/drive.file": {"sensitivity": "sensitive"},
  "https://www.googleapis.com/auth/drive.metadata.readonly": {"sensitivity": "sensitive"},
  "https://www.googleapis.com/auth/drive": {"sensitivity": "restricted"},
  "https://www.googleapis.com/auth/drive.readonly": {"sensitivity": "restricted"},
  "https://mail.google.com/": {"sensitivity": "restricted"},
  "https://www.googleapis.com/auth/gmail.readonly": {"sensitivity": "restricted"},
  "https://www.googleapis.com/auth/gmail.modify": {"sensitivity": "restricted"}
}
```

`skills/google-verification-checker/gverify/scopes.py`:
```python
"""Load Google's scope registry and classify requested scopes."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

_DATA = Path(__file__).parent / "data" / "scopes.json"

_SENSITIVE_OR_RESTRICTED = ("sensitive", "restricted")


@dataclass(frozen=True)
class ScopeInfo:
    scope: str
    sensitivity: str  # non-sensitive | sensitive | restricted | unknown
    requires_casa: bool
    requires_demo_video: bool


def load_registry(path: Path = _DATA) -> dict[str, dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def classify(scope: str, registry: dict[str, dict]) -> ScopeInfo:
    entry = registry.get(scope)
    if entry is None:
        return ScopeInfo(scope, "unknown", requires_casa=False, requires_demo_video=False)
    sensitivity = entry["sensitivity"]
    return ScopeInfo(
        scope=scope,
        sensitivity=sensitivity,
        requires_casa=entry.get("requires_casa", sensitivity == "restricted"),
        requires_demo_video=entry.get(
            "requires_demo_video", sensitivity in _SENSITIVE_OR_RESTRICTED
        ),
    )


def applicable_requirements(scopes: list[str], registry: dict[str, dict]) -> dict[str, bool]:
    infos = [classify(s, registry) for s in scopes]
    has_restricted = any(i.sensitivity == "restricted" for i in infos)
    has_sens_or_restr = any(i.sensitivity in _SENSITIVE_OR_RESTRICTED for i in infos)
    return {
        "demo_video": has_sens_or_restr,
        "casa": has_restricted,
        "privacy_policy": has_sens_or_restr,
        "data_portability": any("dataportability" in i.scope for i in infos),
        "aiml_disclosure": has_sens_or_restr,
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_scopes.py -v`
Expected: PASS (5 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/test_scopes.py skills/google-verification-checker/gverify/scopes.py skills/google-verification-checker/gverify/data/scopes.json
git commit -m "feat: add scope registry and classification"
```

---

## Task 4: Site crawler

**Files:**
- Create: `skills/google-verification-checker/gverify/crawl.py`
- Test: `tests/test_crawl.py`

- [ ] **Step 1: Write the failing test**

`tests/test_crawl.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_crawl.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'gverify.crawl'`

- [ ] **Step 3: Write minimal implementation**

`skills/google-verification-checker/gverify/crawl.py`:
```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_crawl.py -v`
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/test_crawl.py skills/google-verification-checker/gverify/crawl.py
git commit -m "feat: add site crawler and link discovery"
```

---

## Task 5: Homepage check

**Files:**
- Create: `skills/google-verification-checker/gverify/checks/homepage.py`
- Test: `tests/test_check_homepage.py`

- [ ] **Step 1: Write the failing test**

`tests/test_check_homepage.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_check_homepage.py -v`
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Write minimal implementation**

`skills/google-verification-checker/gverify/checks/homepage.py`:
```python
"""App Homepage check: reachable, HTTPS, has real content. Claude judges clarity."""
from __future__ import annotations

from bs4 import BeautifulSoup

from gverify.crawl import FetchedPage
from gverify.models import CheckResult, Requirement, Verdict

_MIN_TEXT_CHARS = 200


def _visible_text_len(html: str) -> int:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    return len(soup.get_text(strip=True))


def check_homepage(page: FetchedPage) -> CheckResult:
    if page.status == 0 or page.status >= 400 or not page.html:
        return CheckResult(
            Requirement.HOMEPAGE, Verdict.FAIL,
            f"Homepage not reachable (status {page.status}, error={page.error}).",
            evidence={"status": page.status, "error": page.error},
        )
    if not page.final_url.lower().startswith("https://"):
        return CheckResult(
            Requirement.HOMEPAGE, Verdict.FAIL,
            "Homepage is not served over HTTPS. Google requires HTTPS.",
            evidence={"final_url": page.final_url},
        )
    text_len = _visible_text_len(page.html)
    if text_len < _MIN_TEXT_CHARS:
        return CheckResult(
            Requirement.HOMEPAGE, Verdict.WARN,
            f"Homepage has very little visible text ({text_len} chars) — may be a "
            "login wall or JS-only page. Google needs a public page describing the app.",
            evidence={"text_len": text_len}, needs_judgment=True,
        )
    return CheckResult(
        Requirement.HOMEPAGE, Verdict.PASS,
        "Homepage is live over HTTPS with visible content.",
        evidence={"final_url": page.final_url, "text_len": text_len},
        needs_judgment=True,
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_check_homepage.py -v`
Expected: PASS (4 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/test_check_homepage.py skills/google-verification-checker/gverify/checks/homepage.py
git commit -m "feat: add homepage check"
```

---

## Task 6: Privacy-policy check

**Files:**
- Create: `skills/google-verification-checker/gverify/checks/privacy.py`
- Test: `tests/test_check_privacy.py`

- [ ] **Step 1: Write the failing test**

`tests/test_check_privacy.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_check_privacy.py -v`
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Write minimal implementation**

`skills/google-verification-checker/gverify/checks/privacy.py`:
```python
"""Privacy Policy check: linked, reachable, same domain. Claude judges completeness."""
from __future__ import annotations

from urllib.parse import urlparse

from gverify.crawl import FetchedPage
from gverify.models import CheckResult, Requirement, Verdict


def _registrable(host: str) -> str:
    parts = host.lower().lstrip(".").split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else host.lower()


def check_privacy(
    privacy_url: str | None,
    page: FetchedPage | None,
    homepage_domain: str,
    required: bool,
) -> CheckResult:
    if not required:
        return CheckResult(
            Requirement.PRIVACY_POLICY, Verdict.NA,
            "No sensitive/restricted scopes requested — a privacy policy is not "
            "strictly required, but recommended.",
        )
    if not privacy_url or page is None:
        return CheckResult(
            Requirement.PRIVACY_POLICY, Verdict.FAIL,
            "No privacy policy link found on the homepage. Google requires one for "
            "sensitive/restricted scopes.",
        )
    if page.status == 0 or page.status >= 400 or not page.html:
        return CheckResult(
            Requirement.PRIVACY_POLICY, Verdict.FAIL,
            f"Privacy policy URL not reachable (status {page.status}).",
            evidence={"url": privacy_url, "status": page.status},
        )
    policy_host = urlparse(page.final_url).hostname or ""
    if _registrable(policy_host) != _registrable(homepage_domain):
        return CheckResult(
            Requirement.PRIVACY_POLICY, Verdict.WARN,
            f"Privacy policy is hosted on a different domain ({policy_host}) than the "
            f"app ({homepage_domain}). Google prefers it on your own domain.",
            evidence={"policy_host": policy_host}, needs_judgment=True,
        )
    return CheckResult(
        Requirement.PRIVACY_POLICY, Verdict.PASS,
        "Privacy policy is linked, reachable, and on the app's domain.",
        evidence={"url": page.final_url}, needs_judgment=True,
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_check_privacy.py -v`
Expected: PASS (5 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/test_check_privacy.py skills/google-verification-checker/gverify/checks/privacy.py
git commit -m "feat: add privacy-policy check"
```

---

## Task 7: Branding check

**Files:**
- Create: `skills/google-verification-checker/gverify/checks/branding.py`
- Test: `tests/test_check_branding.py`

- [ ] **Step 1: Write the failing test**

`tests/test_check_branding.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_check_branding.py -v`
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Write minimal implementation**

`skills/google-verification-checker/gverify/checks/branding.py`:
```python
"""App Identity & Branding: declared name appears on the site. Claude judges consistency."""
from __future__ import annotations

from bs4 import BeautifulSoup

from gverify.crawl import FetchedPage
from gverify.models import CheckResult, Requirement, Verdict


def check_branding(page: FetchedPage, declared_app_name: str | None) -> CheckResult:
    if not declared_app_name:
        return CheckResult(
            Requirement.BRANDING, Verdict.MANUAL,
            "No declared app name supplied — confirm the consent-screen name matches "
            "the site branding by hand.",
        )
    text = BeautifulSoup(page.html or "", "html.parser").get_text(" ").lower()
    title = (BeautifulSoup(page.html or "", "html.parser").title.string
             if BeautifulSoup(page.html or "", "html.parser").title else "") or ""
    name = declared_app_name.lower()
    if name in text or name in title.lower():
        return CheckResult(
            Requirement.BRANDING, Verdict.PASS,
            f"Declared app name '{declared_app_name}' appears on the homepage.",
            evidence={"declared_app_name": declared_app_name}, needs_judgment=True,
        )
    return CheckResult(
        Requirement.BRANDING, Verdict.WARN,
        f"Declared app name '{declared_app_name}' was not found on the homepage. "
        "The consent-screen name must match the public branding.",
        evidence={"declared_app_name": declared_app_name}, needs_judgment=True,
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_check_branding.py -v`
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/test_check_branding.py skills/google-verification-checker/gverify/checks/branding.py
git commit -m "feat: add branding check"
```

---

## Task 8: Domain-verification check

**Files:**
- Create: `skills/google-verification-checker/gverify/checks/domain.py`
- Test: `tests/test_check_domain.py`

- [ ] **Step 1: Write the failing test**

`tests/test_check_domain.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_check_domain.py -v`
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Write minimal implementation**

`skills/google-verification-checker/gverify/checks/domain.py`:
```python
"""Domain Verification: heuristic check for a google-site-verification meta tag.

Real verification happens in Search Console; we can only detect the common
meta-tag signal. Absence is MANUAL (verify in Search Console), not FAIL.
"""
from __future__ import annotations

from bs4 import BeautifulSoup

from gverify.crawl import FetchedPage
from gverify.models import CheckResult, Requirement, Verdict


def check_domain(page: FetchedPage, homepage_domain: str) -> CheckResult:
    soup = BeautifulSoup(page.html or "", "html.parser")
    tag = soup.find("meta", attrs={"name": "google-site-verification"})
    if tag and tag.get("content"):
        return CheckResult(
            Requirement.DOMAIN_VERIFICATION, Verdict.PASS,
            f"Found a google-site-verification meta tag on {homepage_domain}.",
            evidence={"content": tag.get("content")},
        )
    return CheckResult(
        Requirement.DOMAIN_VERIFICATION, Verdict.MANUAL,
        f"No google-site-verification meta tag found on {homepage_domain}. Confirm "
        "the domain is verified in Google Search Console under the same account as "
        "the Cloud project (meta-tag is only one of several valid methods).",
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_check_domain.py -v`
Expected: PASS (2 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/test_check_domain.py skills/google-verification-checker/gverify/checks/domain.py
git commit -m "feat: add domain-verification check"
```

---

## Task 9: Required-pages / links check

**Files:**
- Create: `skills/google-verification-checker/gverify/checks/links.py`
- Test: `tests/test_check_links.py`

- [ ] **Step 1: Write the failing test**

`tests/test_check_links.py`:
```python
from gverify.checks.links import check_required_pages
from gverify.models import Requirement, Verdict


def test_all_pages_present_passes():
    discovered = {"privacy": "u", "terms": "u", "about": "u", "pricing": "u"}
    r = check_required_pages(discovered)
    assert r.requirement == Requirement.IN_APP_TESTING  # reused bucket label below
    # NOTE: this check reports under a dedicated label; see implementation.


def test_missing_terms_warns():
    discovered = {"privacy": "u"}
    r = check_required_pages(discovered)
    assert r.verdict == Verdict.WARN
    assert "terms" in r.message.lower()
```

> Correction applied in implementation: this check reports under
> `Requirement.HOMEPAGE` evidence is wrong; instead it returns a standalone
> result tagged `Requirement.BRANDING`? No — to avoid overloading an enum value,
> this check returns its result with `requirement=Requirement.USE_CASES` is also
> wrong. **Use a dedicated approach:** the links check returns a `CheckResult`
> with `requirement=Requirement.HOMEPAGE` is misleading. Instead, the test above
> must assert the real requirement. Fix the test in Step 1 to:
> `assert r.requirement == Requirement.BRANDING` is also wrong.
>
> **Resolution (do this):** Add `SUPPORT_PAGES = "Supporting Pages"` to the
> `Requirement` enum in `models.py` (and a matching value `"Supporting Pages"`),
> update Task 2's enum, and assert `r.requirement == Requirement.SUPPORT_PAGES`
> in both tests here.

- [ ] **Step 2: Apply the enum addition**

Edit `skills/google-verification-checker/gverify/models.py`: add to `Requirement`:
```python
    SUPPORT_PAGES = "Supporting Pages"
```
And update the test in Task 2 only if it enumerates all members (it does not — no change needed there).

Then set both assertions in `tests/test_check_links.py` to:
```python
    assert r.requirement == Requirement.SUPPORT_PAGES
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest tests/test_check_links.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'gverify.checks.links'`

- [ ] **Step 4: Write minimal implementation**

`skills/google-verification-checker/gverify/checks/links.py`:
```python
"""Supporting Pages: are the privacy/terms (and ideally about/pricing) pages present?"""
from __future__ import annotations

from gverify.models import CheckResult, Requirement, Verdict

_REQUIRED = ("privacy", "terms")
_RECOMMENDED = ("about", "pricing")


def check_required_pages(discovered: dict[str, str]) -> CheckResult:
    missing_required = [p for p in _REQUIRED if p not in discovered]
    missing_recommended = [p for p in _RECOMMENDED if p not in discovered]
    if missing_required:
        return CheckResult(
            Requirement.SUPPORT_PAGES, Verdict.WARN,
            f"Missing required supporting page link(s): {', '.join(missing_required)}. "
            "Google expects privacy policy and terms to be discoverable from the site.",
            evidence={"missing_required": missing_required,
                      "missing_recommended": missing_recommended,
                      "found": sorted(discovered)},
        )
    return CheckResult(
        Requirement.SUPPORT_PAGES, Verdict.PASS,
        "Privacy and terms links found." + (
            f" (Recommended also missing: {', '.join(missing_recommended)}.)"
            if missing_recommended else ""),
        evidence={"found": sorted(discovered),
                  "missing_recommended": missing_recommended},
    )
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_check_links.py -v`
Expected: PASS (2 tests)

- [ ] **Step 6: Commit**

```bash
git add tests/test_check_links.py skills/google-verification-checker/gverify/checks/links.py skills/google-verification-checker/gverify/models.py
git commit -m "feat: add supporting-pages check and SUPPORT_PAGES requirement"
```

---

## Task 10: Demo-video fetcher

**Files:**
- Create: `skills/google-verification-checker/gverify/video.py`
- Test: `tests/test_video.py`

> Reuses the social-media-watcher approach: yt-dlp downloads, ffmpeg extracts
> evenly-spaced keyframes, whisper transcribes. Self-contained (no cross-plugin
> import). All subprocess calls go through one `_run` helper so tests can mock it.
> On any failure the function returns `VideoResult(ok=False, ...)` — never raises —
> so the orchestrator can mark video items MANUAL.

- [ ] **Step 1: Write the failing test**

`tests/test_video.py`:
```python
from pathlib import Path

from gverify.video import VideoResult, fetch_demo_video


def test_video_download_failure_returns_not_ok(monkeypatch, tmp_path):
    import gverify.video as video

    def boom(cmd, **k):
        raise FileNotFoundError("yt-dlp not installed")

    monkeypatch.setattr(video, "_run", boom)
    result = fetch_demo_video("https://youtu.be/x", tmp_path)
    assert isinstance(result, VideoResult)
    assert result.ok is False
    assert "yt-dlp" in result.message


def test_video_success(monkeypatch, tmp_path):
    import gverify.video as video

    (tmp_path / "video.mp4").write_bytes(b"fake")
    frames_dir = tmp_path / "frames"
    frames_dir.mkdir()
    for i in range(1, 4):
        (frames_dir / f"frame-{i:02d}.jpg").write_bytes(b"img")

    monkeypatch.setattr(video, "_run", lambda *a, **k: None)
    monkeypatch.setattr(video, "_download", lambda url, out: out / "video.mp4")
    monkeypatch.setattr(video, "_extract_frames", lambda v, out, n: sorted(frames_dir.glob("*.jpg")))
    monkeypatch.setattr(video, "_transcribe", lambda v, out: "they click allow on the consent screen")

    result = fetch_demo_video("https://youtu.be/x", tmp_path, max_frames=3)
    assert result.ok is True
    assert len(result.frames) == 3
    assert "consent screen" in result.transcript
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_video.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'gverify.video'`

- [ ] **Step 3: Write minimal implementation**

`skills/google-verification-checker/gverify/video.py`:
```python
"""Download the demo video and extract keyframes + transcript for Claude to watch."""
from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from gverify import DEFAULT_MAX_FRAMES

_SCALE = "scale=-2:'min(720,ih)'"


@dataclass(frozen=True)
class VideoResult:
    ok: bool
    frames: list[str] = field(default_factory=list)
    transcript: str = ""
    message: str = ""


def _run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True, capture_output=True)


def _download(url: str, out: Path) -> Path:
    target = out / "video.mp4"
    _run(["yt-dlp", "-f", "mp4/best", "-o", str(target), url])
    return target


def _extract_frames(video: Path, out: Path, max_frames: int) -> list[Path]:
    frames_dir = out / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    _run(["ffmpeg", "-y", "-i", str(video),
          "-vf", f"fps=1/5,{_SCALE}", str(frames_dir / "frame-%02d.jpg")])
    return sorted(frames_dir.glob("frame-*.jpg"))[:max_frames]


def _transcribe(video: Path, out: Path) -> str:
    audio = out / "audio.wav"
    _run(["ffmpeg", "-y", "-i", str(video), "-ar", "16000", "-ac", "1", str(audio)])
    txt = out / "transcript.txt"
    _run(["whisper", str(audio), "--model", "small", "--output_format", "txt",
          "--output_dir", str(out)])
    return txt.read_text(encoding="utf-8") if txt.exists() else ""


def fetch_demo_video(url: str, out_dir: Path, max_frames: int = DEFAULT_MAX_FRAMES) -> VideoResult:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        video = _download(url, out_dir)
        frames = _extract_frames(video, out_dir, max_frames)
        transcript = _transcribe(video, out_dir)
        return VideoResult(ok=True, frames=[str(f) for f in frames], transcript=transcript,
                           message="Downloaded and processed demo video.")
    except FileNotFoundError as exc:
        return VideoResult(ok=False, message=f"Tool missing: {exc}")
    except subprocess.CalledProcessError as exc:
        return VideoResult(ok=False, message=f"Video processing failed: {exc}")
    except Exception as exc:  # never let video kill the run
        return VideoResult(ok=False, message=f"Unexpected video error: {exc}")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_video.py -v`
Expected: PASS (2 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/test_video.py skills/google-verification-checker/gverify/video.py
git commit -m "feat: add demo-video fetcher (download + frames + transcript)"
```

---

## Task 11: Scope-derived requirement results

**Files:**
- Create: `skills/google-verification-checker/gverify/checks/scopecheck.py`
- Test: `tests/test_check_scopes.py`

- [ ] **Step 1: Write the failing test**

`tests/test_check_scopes.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_check_scopes.py -v`
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Write minimal implementation**

`skills/google-verification-checker/gverify/checks/scopecheck.py`:
```python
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
    return results


def _conditional(req: Requirement, applies: bool, msg: str, needs_judgment: bool = False) -> CheckResult:
    if not applies:
        return CheckResult(req, Verdict.NA, f"Not applicable for the requested scopes.")
    return CheckResult(req, Verdict.MANUAL, msg, needs_judgment=needs_judgment)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_check_scopes.py -v`
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/test_check_scopes.py skills/google-verification-checker/gverify/checks/scopecheck.py
git commit -m "feat: add scope-derived requirement results"
```

---

## Task 12: Report & evidence assembly

**Files:**
- Create: `skills/google-verification-checker/gverify/report.py`
- Test: `tests/test_report.py`

- [ ] **Step 1: Write the failing test**

`tests/test_report.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_report.py -v`
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Write minimal implementation**

`skills/google-verification-checker/gverify/report.py`:
```python
"""Assemble the machine-readable report.json from check results."""
from __future__ import annotations

from gverify.models import CheckResult, Verdict


def summarize(results: list[CheckResult]) -> tuple[dict[str, int], str]:
    counts = {v.value: 0 for v in Verdict}
    for r in results:
        counts[r.verdict.value] += 1
    overall = "NOT READY" if counts[Verdict.FAIL.value] > 0 else "READY"
    return counts, overall


def build_report(
    *, url: str, app_name: str | None, project_id: str | None,
    scopes: list[str], results: list[CheckResult], video: dict,
) -> dict:
    counts, overall = summarize(results)
    return {
        "app": {"url": url, "app_name": app_name, "project_id": project_id, "scopes": scopes},
        "overall": overall,
        "counts": counts,
        "results": [r.to_dict() for r in results],
        "pending_judgment": [r.to_dict() for r in results if r.needs_judgment],
        "video": video,
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_report.py -v`
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/test_report.py skills/google-verification-checker/gverify/report.py
git commit -m "feat: add report assembly and summary"
```

---

## Task 13: CLI orchestration

**Files:**
- Create: `skills/google-verification-checker/gverify/cli.py`
- Test: `tests/test_cli.py`

- [ ] **Step 1: Write the failing test**

`tests/test_cli.py`:
```python
import json
from pathlib import Path

from gverify.cli import run


def test_run_writes_report(monkeypatch, tmp_path):
    import gverify.cli as cli

    home = cli_fetched("https://gettaily.app/",
        "<title>Taily</title><h1>Taily</h1>" + "<p>" + "x" * 400 + "</p>"
        '<a href="/privacy">Privacy</a><a href="/terms">Terms</a>'
        '<meta name="google-site-verification" content="abc">')
    privacy = cli_fetched("https://gettaily.app/privacy", "privacy " + "x" * 400)
    terms = cli_fetched("https://gettaily.app/terms", "terms " + "x" * 400)

    def fake_fetch(url, timeout=15.0):
        return {"https://gettaily.app": home, "https://gettaily.app/": home,
                "https://gettaily.app/privacy": privacy,
                "https://gettaily.app/terms": terms}.get(url, home)

    monkeypatch.setattr(cli, "fetch", fake_fetch)
    monkeypatch.setattr(cli, "fetch_demo_video",
                        lambda url, out, max_frames=14: cli.VideoResult(
                            ok=True, frames=[], transcript="clicks allow on consent screen"))

    out_dir = run(url="https://gettaily.app", scopes=["openid", "email"],
                  video="https://youtu.be/x", app_name="Taily",
                  project_id="taily-60f4a", out=tmp_path)

    report = json.loads((Path(out_dir) / "report.json").read_text())
    assert report["app"]["app_name"] == "Taily"
    assert report["overall"] in ("READY", "NOT READY")
    assert (Path(out_dir) / "evidence.json").exists()


def cli_fetched(url, html, status=200):
    from gverify.crawl import FetchedPage
    return FetchedPage(url=url, status=status, final_url=url, html=html)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_cli.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'gverify.cli'`

- [ ] **Step 3: Write minimal implementation**

`skills/google-verification-checker/gverify/cli.py`:
```python
"""CLI: crawl + check + classify + watch video, write report.json/evidence.json."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from gverify import DEFAULT_MAX_FRAMES
from gverify.checks.branding import check_branding
from gverify.checks.domain import check_domain
from gverify.checks.homepage import check_homepage
from gverify.checks.links import check_required_pages
from gverify.checks.privacy import check_privacy
from gverify.checks.scopecheck import check_scopes
from gverify.crawl import discover_links, fetch
from gverify.report import build_report
from gverify.scopes import applicable_requirements, load_registry
from gverify.video import VideoResult, fetch_demo_video


def _domain(url: str) -> str:
    from urllib.parse import urlparse
    return urlparse(url if "://" in url else "https://" + url).hostname or url


def run(*, url: str, scopes: list[str], video: str | None, app_name: str | None,
        project_id: str | None, out: Path) -> str:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    registry = load_registry()
    homepage_domain = _domain(url)

    home = fetch(url)
    discovered = discover_links(home.html, home.final_url or url)
    reqs = applicable_requirements(scopes, registry)

    privacy_url = discovered.get("privacy")
    privacy_page = fetch(privacy_url) if privacy_url else None

    results = [
        check_homepage(home),
        check_privacy(privacy_url, privacy_page, homepage_domain, required=reqs["privacy_policy"]),
        check_branding(home, app_name),
        check_domain(home, homepage_domain),
        check_required_pages(discovered),
        *check_scopes(scopes, registry),
    ]

    video_result = (fetch_demo_video(video, out, DEFAULT_MAX_FRAMES)
                    if video else VideoResult(ok=False, message="No demo video URL provided."))

    report = build_report(url=url, app_name=app_name, project_id=project_id,
                          scopes=scopes, results=results,
                          video={"ok": video_result.ok, "frames": video_result.frames,
                                 "transcript": video_result.transcript,
                                 "message": video_result.message})
    evidence = {
        "homepage": {"final_url": home.final_url, "status": home.status,
                     "html_len": len(home.html), "discovered": discovered},
        "privacy": ({"final_url": privacy_page.final_url, "status": privacy_page.status,
                     "html_len": len(privacy_page.html)} if privacy_page else None),
        "video": {"ok": video_result.ok, "frames": video_result.frames,
                  "transcript": video_result.transcript, "message": video_result.message},
    }
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (out / "evidence.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    return str(out)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="gverify",
        description="Audit a web app against Google OAuth verification requirements.")
    p.add_argument("--url", required=True, help="App homepage URL (e.g. https://gettaily.app)")
    p.add_argument("--scopes", default="", help="Comma-separated requested OAuth scopes")
    p.add_argument("--video", default=None, help="Demo video URL")
    p.add_argument("--app-name", default=None, help="Declared OAuth consent-screen app name")
    p.add_argument("--project-id", default=None, help="GCP project ID")
    p.add_argument("--out", default="output", help="Output directory root")
    args = p.parse_args(argv)

    scopes = [s.strip() for s in args.scopes.split(",") if s.strip()]
    # Per-run subdir so repeated runs don't clobber each other.
    import time
    run_dir = Path(args.out) / time.strftime("%Y%m%d-%H%M%S")
    out_dir = run(url=args.url, scopes=scopes, video=args.video, app_name=args.app_name,
                  project_id=args.project_id, out=run_dir)
    print(out_dir)  # final stdout line = output dir (consumed by the skill)
    return 0
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_cli.py -v`
Expected: PASS (1 test)

- [ ] **Step 5: Run the full suite + coverage gate**

Run: `pytest --cov=gverify --cov-report=term-missing -q`
Expected: all tests PASS; coverage ≥ 80%. If under 80%, add unit tests for the uncovered lines (most likely in `cli.main` arg parsing and `video.py` helpers) before committing.

- [ ] **Step 6: Commit**

```bash
git add tests/test_cli.py skills/google-verification-checker/gverify/cli.py
git commit -m "feat: add CLI orchestration writing report.json and evidence.json"
```

---

## Task 14: Google requirements reference doc

**Files:**
- Create: `skills/google-verification-checker/references/google-oauth-requirements.md`

- [ ] **Step 1: Write the reference doc**

Write a concise rules reference Claude will read when judging qualitative items.
It MUST contain one section per requirement, each with: what Google requires, and
a checklist of pass criteria Claude can apply. Derive content from the OAuth
Quick Reference Guides (App Homepage, App Privacy Policy, App Identity & Branding,
Cloud Abuse Project History, Demo Video, Domain Verification, In-app Testing,
Application Use Cases, Requesting Minimum Scopes, Data Portability Apps, Brand
Approvals & Auto-Cancellations). For each, write 4-8 bullet pass criteria. The
**Demo Video** section MUST require: (a) the OAuth consent screen is shown,
(b) the client/app name on the consent screen matches the project, (c) each
requested scope is shown being used in-app, (d) the video is public/unlisted and
intelligible. The **Privacy Policy** section MUST require disclosure of: data
accessed, how used, how stored, how shared, how deleted, and Limited Use language
for restricted scopes.

> No code; this is a content deliverable. Keep it under ~400 lines. Cite the
> guide URLs inline so it can be refreshed when Google changes the rules.

- [ ] **Step 2: Commit**

```bash
git add skills/google-verification-checker/references/google-oauth-requirements.md
git commit -m "docs: add Google OAuth requirements reference for qualitative judgment"
```

---

## Task 15: SKILL.md orchestration

**Files:**
- Create: `skills/google-verification-checker/SKILL.md`

- [ ] **Step 1: Write SKILL.md**

Frontmatter:
```markdown
---
name: google-verification-checker
description: Use when the user wants to check whether a web app will pass Google OAuth app verification — before submitting. Give it the app URL (e.g. gettaily.app) and Claude collects the OAuth details (requested scopes, demo-video URL, project ID, app name), crawls the site, classifies scopes, watches the demo video, and produces a submission-ready pass/fail report with a prioritized fix list. Triggers on "check my Google OAuth verification", "will my app pass Google verification", "audit my consent screen / privacy policy for Google", or a Cloud Console verification URL.
---
```

Body sections (write these out fully):

1. **Prerequisites** — `python`, `yt-dlp`, `ffmpeg` on PATH (whisper optional; if
   missing, video transcript is skipped and the video item relies on frames).
   `pip install -r requirements.txt` in the skill dir; `winget install Gyan.FFmpeg`.
   If `python` is missing, stop and tell the user.

2. **Collect inputs** — Take the app URL from the user. Then ask (only for what
   wasn't given): requested scopes (comma-separated), demo-video URL, GCP project
   ID, declared consent-screen app name. If they don't have a demo video yet, note
   the Demo Video item will be MANUAL.

3. **Run the engine** — from the skill directory:
   ```
   python -m gverify --url "<URL>" --scopes "<a,b,c>" --video "<video-url>" --app-name "<name>" --project-id "<id>"
   ```
   The final stdout line is the output directory. Non-zero exit → report the error
   verbatim and stop.

4. **Read the machine output** — Read `<out>/report.json` and `<out>/evidence.json`.
   Note `overall`, `counts`, and the `pending_judgment` list.

5. **Watch the demo video** — if `report.video.ok`, use the Read tool on **every**
   frame in `report.video.frames` so you actually see whether the OAuth consent
   screen appears, and read the transcript. If `report.video.ok` is false, mark the
   Demo Video item MANUAL and tell the user why (quote `report.video.message`).

6. **Judge the qualitative items** — read
   `references/google-oauth-requirements.md`. For every result with
   `needs_judgment: true`, apply that requirement's pass criteria against the
   evidence (and, for the video, the frames you just viewed). Produce a verdict +
   one specific fix per item.

7. **Write `verification-report.md`** in the output dir: a table with columns
   `Requirement | Status | Finding | Fix`, then an **Overall: READY / NOT READY**
   line, then a prioritized fix list (FAILs first, then WARNs, then MANUALs).

8. **Report back** — print the table + overall verdict in chat and give the
   artifact path. Be explicit about the Demo Video verdict (this is the item that
   most often causes rejection).

> Mirror the tone and structure of `social-media-watcher/skills/.../SKILL.md`.

- [ ] **Step 2: Commit**

```bash
git add skills/google-verification-checker/SKILL.md
git commit -m "feat: add SKILL.md orchestration"
```

---

## Task 16: README

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Expand the README**

Cover: what it does (one paragraph), the requirement coverage table (reuse the
spec's table), install (`pip install -r skills/google-verification-checker/requirements.txt`,
ffmpeg note), usage as a Claude Code plugin (the `/` trigger + example with
gettaily.app), engine CLI usage (`python -m gverify --help`), output artifacts
(`report.json`, `evidence.json`, `verification-report.md`), and a "not affiliated
with Google / heuristic, not a guarantee" disclaimer. Link the design spec.

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: write README"
```

---

## Task 17: Integration test against a fixture site

**Files:**
- Create: `tests/fixtures/gettaily_home.html`
- Create: `tests/fixtures/gettaily_privacy.html`
- Create: `tests/test_integration.py`

- [ ] **Step 1: Create fixtures**

`tests/fixtures/gettaily_home.html`: a realistic homepage with `<title>Taily</title>`,
an `<h1>Taily</h1>`, 400+ chars of body copy describing a pet-care app, a
`google-site-verification` meta tag, and anchors to `/privacy`, `/terms`,
`/about`, `/pricing`.
`tests/fixtures/gettaily_privacy.html`: a privacy-policy page (400+ chars)
mentioning data collection, storage, sharing, deletion, and Google user data.

- [ ] **Step 2: Write the integration test**

`tests/test_integration.py`:
```python
import json
from pathlib import Path

import pytest

from gverify.cli import run
from gverify.crawl import FetchedPage

FIX = Path(__file__).parent / "fixtures"


@pytest.mark.integration
def test_full_run_on_fixture_site(monkeypatch, tmp_path):
    import gverify.cli as cli

    home_html = (FIX / "gettaily_home.html").read_text(encoding="utf-8")
    privacy_html = (FIX / "gettaily_privacy.html").read_text(encoding="utf-8")

    def fake_fetch(url, timeout=15.0):
        html = privacy_html if "privacy" in url else home_html
        final = url if url.endswith("/") or "privacy" in url else url + "/"
        return FetchedPage(url=url, status=200, final_url=final, html=html)

    monkeypatch.setattr(cli, "fetch", fake_fetch)
    monkeypatch.setattr(cli, "fetch_demo_video",
                        lambda url, out, max_frames=14: cli.VideoResult(
                            ok=True, frames=[], transcript="user clicks Allow on the consent screen"))

    out = run(url="https://gettaily.app",
              scopes=["https://www.googleapis.com/auth/calendar", "openid"],
              video="https://youtu.be/x", app_name="Taily",
              project_id="taily-60f4a", out=tmp_path)

    report = json.loads((Path(out) / "report.json").read_text())
    by_req = {r["requirement"]: r["verdict"] for r in report["results"]}
    assert by_req["App Homepage"] == "PASS"
    assert by_req["Privacy Policy"] == "PASS"
    assert by_req["Domain Verification"] == "PASS"
    assert by_req["Demo Video"] == "MANUAL"   # sensitive scope -> applicable, Claude judges
    assert report["app"]["app_name"] == "Taily"
```

- [ ] **Step 3: Run it**

Run: `pytest tests/test_integration.py -v -m integration`
Expected: PASS (1 test)

- [ ] **Step 4: Run the whole suite (default deselects integration network tests if any)**

Run: `pytest -q`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/fixtures/ tests/test_integration.py
git commit -m "test: add integration test over a fixture site"
```

---

## Task 18: Real-user E2E against gettaily.app (manual proof)

**Files:**
- Create: `tests/E2E.md`

- [ ] **Step 1: Document the manual E2E**

`tests/E2E.md`: step-by-step to run the real skill against the real app:
1. Ensure `yt-dlp`, `ffmpeg`, (`whisper`) installed.
2. Run: `python -m gverify --url "https://gettaily.app" --scopes "https://www.googleapis.com/auth/calendar,https://www.googleapis.com/auth/calendar.readonly,https://www.googleapis.com/auth/calendar.events,https://www.googleapis.com/auth/calendar.events.readonly" --video "<the real Taily demo video URL>" --app-name "Taily" --project-id "taily-60f4a"`
3. Open the printed output dir; confirm `report.json` populated and video frames exist.
4. Have Claude run the full skill flow and produce `verification-report.md`.
5. **Acceptance:** the report must (a) correctly PASS the homepage/privacy/domain
   for gettaily.app, and (b) surface the Demo Video as the highest-risk item with a
   concrete finding about whether the consent-screen workflow is shown — the exact
   issue that bounced Taily. Record the actual output verdicts in this file.

- [ ] **Step 2: Run the manual E2E and record results**

Run the steps above. Paste the resulting `overall` verdict and the Demo Video
finding into `tests/E2E.md` under a "Results (2026-06-04)" heading.

- [ ] **Step 3: Commit**

```bash
git add tests/E2E.md
git commit -m "test: add real-user E2E procedure and recorded results for gettaily.app"
```

---

## Self-review

**Spec coverage check:**

| Spec requirement | Implemented by |
|---|---|
| App Homepage (det. + judged) | Task 5 (`check_homepage`, `needs_judgment=True`) |
| Privacy Policy (det. + judged) | Task 6 (`check_privacy`) |
| App Identity & Branding | Task 7 (`check_branding`) |
| Domain Verification | Task 8 (`check_domain`) |
| Demo Video (watch) | Task 10 (`video.py`) + Task 11 (DEMO_VIDEO result) + SKILL Step 5/6 |
| Requesting Minimum Scopes | Task 3 + Task 11 (`check_scopes`) |
| Application Use Cases | Task 11 (USE_CASES MANUAL + judgment) |
| In-app Testing | Task 11/SKILL (advisory) — *see gap note* |
| Cloud Abuse / CASA / Data Portability / AI-ML | Task 11 (`_conditional`, CLOUD_ABUSE) |
| Supporting pages (privacy/terms present) | Task 9 (`check_required_pages`) |
| Scope registry source of truth | Task 3 (`data/scopes.json`) |
| Rules reference (Claude's source of truth) | Task 14 |
| report.json / evidence.json | Task 12 + Task 13 |
| verification-report.md | SKILL Task 15 Step 7 |
| Interactive OAuth input | SKILL Task 15 Step 2 |
| Error isolation (WARN, never crash) | Tasks 5/6/10 (failure paths) |
| TDD unit + integration + E2E | Tasks 2-13 (unit), 17 (integration), 18 (E2E) |
| 80% coverage gate | Task 13 Step 5 |
| Packaging (plugin.json/marketplace.json) | Task 1 |

**Gap found & fixed:** *In-app Testing* had no explicit result in `check_scopes`.
**Resolution:** add it to `check_scopes` output. Append to Task 11's
implementation (Step 3), before the `return results` line:
```python
    results.append(CheckResult(
        Requirement.IN_APP_TESTING, Verdict.MANUAL,
        "Provide Google a working test account (and any setup steps) so reviewers "
        "can exercise every requested scope in the app.", needs_judgment=False))
```
And add to `tests/test_check_scopes.py`:
```python
def test_in_app_testing_present():
    results = check_scopes(["openid"], REG)
    assert any(r.requirement == Requirement.IN_APP_TESTING for r in results)
```

**Placeholder scan:** Task 9 originally contained a muddled enum discussion in its
test commentary; resolved by introducing `Requirement.SUPPORT_PAGES` (Task 9
Step 2) and asserting it in both tests. No remaining TBD/TODO/"handle edge cases"
placeholders. The reference doc (Task 14) and README (Task 16) are content
deliverables with explicit required-content checklists, not code placeholders.

**Type consistency:** `CheckResult(requirement, verdict, message, evidence,
needs_judgment)`, `FetchedPage(url, status, final_url, html, headers, error)`,
`VideoResult(ok, frames, transcript, message)`, `fetch()`, `discover_links()`,
`classify()`, `applicable_requirements()` keys (`demo_video, casa,
privacy_policy, data_portability, aiml_disclosure`), `check_*` signatures, and
`build_report(**kwargs)` are used identically across Tasks 2-13 and the tests.
`Requirement` members referenced (HOMEPAGE, PRIVACY_POLICY, BRANDING,
DOMAIN_VERIFICATION, DEMO_VIDEO, MINIMUM_SCOPES, USE_CASES, IN_APP_TESTING,
CLOUD_ABUSE, CASA, DATA_PORTABILITY, AIML_DISCLOSURE, SUPPORT_PAGES) are all
defined in Task 2 + Task 9 Step 2.
