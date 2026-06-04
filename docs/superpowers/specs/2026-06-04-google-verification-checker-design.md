# google-verification-checker — Design

**Date:** 2026-06-04
**Status:** Approved (design), pending implementation plan
**Owner:** ROSCODE TECH (roscoe@roscodetech.com)

## Summary

A Claude Code plugin (sibling of `social-media-watcher`) that takes an app's
public URL plus its OAuth-side details, checks them against every Google OAuth
verification requirement, watches the submitted demo video, and emits a
submission-ready report stating exactly what will fail **before** the user
submits to Google. Goal: pass Google OAuth App Verification on the first try.

Motivating case: `gettaily.app` (the Taily app, hosted at gettaily.app with
`/pricing`, `/terms`, `/privacy`, `/about` pages) went through multiple Google
rejection cycles — the final one over a demo video that did not show the OAuth
consent-screen workflow. This tool is designed to catch exactly that class of
issue ahead of submission.

## Form factor & decisions

- **Form factor:** Claude Code plugin — a `google-verification-checker` skill that
  drives a Python engine (`python -m gverify`), same pattern as
  `social-media-watcher` (engine emits structured JSON + artifacts; Claude reads
  them and writes the human report).
- **Scope (layered, one product):** website crawl + OAuth-config checks + guided
  checklist + submission-ready report.
- **AI depth:** read-and-judge page content **and** watch the demo video (reuse
  the social-media-watcher yt-dlp/ffmpeg/whisper stack, self-contained here).
- **OAuth input:** Claude asks interactively for the non-crawlable details
  (requested scopes, demo-video URL, project ID, declared app name); no config
  file required.
- **Architecture split:** Hybrid — Python does objectively-checkable items
  deterministically; Claude judges qualitative items against a bundled rules
  reference.
- **"Apps" clarification:** the OAuth client is an app, but its verification
  surface is the website (`gettaily.app` + its pages) + consent config + demo
  video. Google **Play Data Safety** is a separate process and explicitly out of
  scope (possible future package).

## Requirement coverage

Every Google OAuth Quick Reference Guide item, split by who checks it.
Statuses: **PASS · FAIL · WARN · MANUAL** (needs human/account action) ·
**N/A** (conditional, derived from scope classification).

| Requirement | Python (deterministic) | Claude (judges qualitatively) |
|---|---|---|
| **App Homepage** | URL live, HTTPS, same registrable domain, not a pure login wall, reachable | Clearly explains what the app does and who the developer is |
| **Privacy Policy** | URL live, HTTPS, same domain, linked from homepage, distinct from ToS | Discloses access / use / storage / sharing / **deletion** of Google user data; covers the *requested scopes*; Limited Use language when restricted scopes are present |
| **App Identity & Branding** | App name string-matches across homepage / consent / page title; logo present | Not impersonating another product; consistent, accurate branding |
| **Domain Verification** | Homepage + policy on the same registrable domain; `google-site-verification` meta-tag heuristic | Flags any off-domain homepage/policy URLs |
| **Demo Video** | Video URL reachable; keyframes + transcript extracted | **Shows the OAuth consent-screen workflow**; demonstrates each requested scope being used in-app; intelligible (English/subtitled) — *the exact item that bounced Taily* |
| **Requesting Minimum Scopes** | Requested scopes diffed against bundled scope registry (non-sensitive / sensitive / restricted) | Whether narrower scopes would cover the stated use case |
| **Application Use Cases** | — | Each requested scope has a clear justification that matches what the app does |
| **In-app Testing** | Homepage reachable | Advisory: confirm test credentials were provided and the app is reachable behind login |
| **Cloud Abuse Project History** | — | Advisory (account-level; cannot be crawled) |
| **CASA Security Assessment** | Derived *applicable / N/A* from scope classification (restricted ⇒ applicable) | Advisory guidance when triggered |
| **Data Portability Apps** | Derived *applicable / N/A* from scope classification | Advisory when Data Portability scopes present |
| **AI/ML Training Disclosure (Workspace APIs)** | Derived *applicable / N/A* from scope classification | Policy must disclose no-training / Limited Use when Workspace scopes + AI/ML |

**Sources of truth (bundled in the repo):**
- `references/google-oauth-requirements.md` — the rules distilled from Google's
  OAuth Quick Reference Guides; Claude's reference for all qualitative judgments.
- `gverify/data/scopes.json` — Google's published OAuth scope list, each
  classified (non-sensitive / sensitive / restricted) with flags for which extra
  requirements it triggers (demo video, CASA, AI/ML disclosure, data portability).

## Components

All under `skills/google-verification-checker/gverify/` (run from the skill
directory, mirroring social-media-watcher's `python -m` convention). Each file is
small and single-purpose (<400 lines), pure functions where possible.

- `__main__.py` — CLI argument parsing + orchestration; prints the output dir as
  the final stdout line.
- `crawl.py` — fetch the homepage, discover & fetch linked pages
  (privacy / terms / about / pricing), collect status codes, headers, and HTML.
- `checks/homepage.py`, `checks/privacy.py`, `checks/branding.py`,
  `checks/domain.py`, `checks/links.py` — one deterministic check per file; each
  a pure function taking gathered evidence and returning a `CheckResult`.
- `scopes.py` — load the registry, classify requested scopes, derive which
  conditional requirements apply.
- `video.py` — download the demo video and extract keyframes + transcript
  (yt-dlp + ffmpeg + whisper); self-contained, no cross-plugin import.
- `evidence.py` — assemble `evidence.json` (raw gathered data for Claude).
- `report.py` — assemble `report.json` (deterministic verdicts + a
  `pending_judgment` list of items Claude must judge, each with its evidence).
- `models.py` — `CheckResult`, `Requirement`, `Verdict` dataclasses/enums
  (immutable).
- `data/scopes.json` — bundled scope registry.

## Data flow

1. Claude collects interactively (only what isn't already in the user's message):
   requested scopes, demo-video URL, project ID, declared app name.
2. Claude runs:
   `python -m gverify --url <homepage> --scopes "<a,b,c>" --video <url>
   --app-name "<name>" --project-id <id> --out <dir>`.
3. Engine: crawl site → run deterministic checks → classify scopes & derive
   applicable requirements → download video keyframes + transcript → write
   `evidence.json` + `report.json` → print the output-dir path.
4. Claude reads `report.json` and `evidence.json`, **Reads every video keyframe**
   (so it genuinely sees whether the consent screen appears), reads
   `references/google-oauth-requirements.md`, and judges each qualitative
   requirement → verdict + reasoning + a specific fix.
5. Claude writes `<out>/verification-report.md`: a per-requirement table (status,
   evidence, exact fix), an overall **READY / NOT READY** verdict, and a
   prioritized fix list. Prints the summary in chat with the artifact path.

## Error handling

- Each check is isolated: a failed page fetch → that check becomes **WARN** with
  the reason; the run never crashes on one bad page.
- Video download/transcription failure → video items become **MANUAL** with a
  note explaining what to verify by hand.
- Non-zero exit only on fatal errors (invalid arguments, homepage completely
  unreachable). On non-zero, Claude reports the error verbatim and stops.

## Testing (TDD, 80%+ coverage)

- **Unit:** each check as a pure function over fixture HTML (homepage
  present/missing, privacy linked vs not, ToS-vs-privacy distinction, app-name
  match/mismatch); scope classification against the registry. No network.
- **Integration:** run the engine against a local fixture site (served from a
  temp dir or mocked responses) → assert `report.json` shape and per-requirement
  verdicts. yt-dlp / whisper mocked.
- **Real-user E2E (the proof):** run the full skill against **gettaily.app** plus
  the real demo-video URL and confirm it reproduces Google's known findings — in
  particular, it must flag the demo video as not showing the consent-screen
  workflow. Headed/visible option where the underlying tooling supports it;
  capture artifacts (frames, transcript, report) on completion.
- **Mocking policy:** external download/transcription mocked in unit/integration;
  hit real services only in the manual E2E.

## Repo layout

Mirrors `social-media-watcher`:

```
google-verification-checker/
  .claude-plugin/
    plugin.json
    marketplace.json
  skills/google-verification-checker/
    SKILL.md
    requirements.txt
    gverify/                 # the engine package (run via python -m gverify)
      __main__.py
      crawl.py
      scopes.py
      video.py
      evidence.py
      report.py
      models.py
      checks/
        homepage.py privacy.py branding.py domain.py links.py
      data/scopes.json
    references/
      google-oauth-requirements.md
  tests/
  docs/superpowers/specs/2026-06-04-google-verification-checker-design.md
  README.md
  LICENSE            # MIT
  pytest.ini
  conftest.py
  requirements-dev.txt
  .gitignore
```

## Dependencies

- Python: `requests` (or `httpx`), `beautifulsoup4`, `yt-dlp`, `openai-whisper`.
- System: `ffmpeg` (for video keyframes/audio), plus `python` and `yt-dlp` on PATH.
- SKILL.md does a prerequisites check and tells the user how to install anything
  missing (mirrors social-media-watcher).

## Out of scope (YAGNI / future)

- Google Play Data Safety verification (separate process, separate package).
- A config file / `gverify.yaml` (decided: interactive input only for now).
- Flask dashboard or standalone CLI distribution (plugin-only for v1).
- Auto-fixing the site or auto-editing the consent screen (report only).
