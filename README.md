# google-verification-checker

A Claude Code plugin that audits a web app's site, OAuth config, and demo video against Google's OAuth app-verification requirements and produces a submission-ready pass/fail report, so you pass on the first try.

## What It Checks

Requirement coverage — split by what the engine checks deterministically (Python) and what Claude judges qualitatively:

| Requirement | Python (deterministic) | Claude (judges qualitatively) |
|---|---|---|
| **App Homepage** | URL live, HTTPS, same registrable domain, not a pure login wall, reachable | Clearly explains what the app does and who the developer is |
| **Privacy Policy** | URL live, HTTPS, same domain, linked from homepage, distinct from ToS | Discloses access / use / storage / sharing / **deletion** of Google user data; covers the *requested scopes*; Limited Use language when restricted scopes are present |
| **App Identity & Branding** | App name string-matches across homepage / consent / page title; logo present | Not impersonating another product; consistent, accurate branding |
| **Domain Verification** | Homepage + policy on the same registrable domain; `google-site-verification` meta-tag heuristic | Flags any off-domain homepage/policy URLs |
| **Demo Video** | Video URL reachable; keyframes + transcript extracted | **Shows the OAuth consent-screen workflow**; demonstrates each requested scope being used in-app; intelligible (English/subtitled) |
| **Requesting Minimum Scopes** | Requested scopes diffed against bundled scope registry (non-sensitive / sensitive / restricted) | Whether narrower scopes would cover the stated use case |
| **Application Use Cases** | — | Each requested scope has a clear justification that matches what the app does |
| **In-app Testing** | Homepage reachable | Advisory: confirm test credentials were provided and the app is reachable behind login |
| **Cloud Abuse Project History** | — | Advisory (account-level; cannot be crawled) |
| **CASA Security Assessment** | Derived *applicable / N/A* from scope classification (restricted ⇒ applicable) | Advisory guidance when triggered |
| **Data Portability Apps** | Derived *applicable / N/A* from scope classification | Advisory when Data Portability scopes present |
| **AI/ML Training Disclosure** | Derived *applicable / N/A* from scope classification | Policy must disclose no-training / Limited Use when Workspace scopes + AI/ML |

## Install

```bash
pip install -r skills/google-verification-checker/requirements.txt
```

### System Dependencies

- **ffmpeg** (for video frame extraction and audio conversion):
  - **Windows (via Chocolatey):** `choco install ffmpeg`
  - **Windows (via winget):** `winget install Gyan.FFmpeg`
  - **macOS:** `brew install ffmpeg`
  - **Linux:** `apt-get install ffmpeg` or equivalent

- **whisper** (optional, for automatic video transcript extraction):
  - Installed via `openai-whisper` in `requirements.txt`
  - If absent, video transcript step is skipped and reported as MANUAL

## Usage as a Claude Code Plugin

Ask Claude Code to "check my Google OAuth verification" and provide:

1. Your app's homepage URL (e.g., `https://gettaily.app`)
2. The OAuth scopes you request (comma-separated, as full scope URLs)
3. The demo video URL (YouTube link, direct video URL, or file path)
4. Your declared app name (from the OAuth consent screen)
5. Your GCP project ID

Claude will:

1. Collect any missing details interactively
2. Run the verification engine
3. Watch the demo video (extract keyframes and transcript)
4. Analyze evidence against the Google requirements reference
5. Write `verification-report.md` with:
   - Per-requirement verdict (PASS/FAIL/WARN/MANUAL/N/A)
   - Evidence supporting each verdict
   - Exact, prioritized fixes for any failures
   - Overall **READY / NOT READY** verdict

## Engine CLI Usage

Run directly from the skills directory:

```bash
python -m gverify --help
```

### Arguments

```
--url URL                 (required) App homepage URL (e.g. https://gettaily.app)
--scopes SCOPES          Comma-separated requested OAuth scopes
--video VIDEO            Demo video URL
--app-name APP_NAME      Declared OAuth consent-screen app name
--project-id PROJECT_ID  GCP project ID
--out OUT                Output directory root (defaults to current dir)
```

### Example

```bash
python -m gverify \
  --url "https://gettaily.app" \
  --scopes "https://www.googleapis.com/auth/calendar.readonly,openid" \
  --video "https://youtu.be/xxxx" \
  --app-name "Taily" \
  --project-id "taily-60f4a"
```

The engine prints the output directory path to stdout on success.

## Output Artifacts

The engine generates three files in the output directory:

### `report.json`

Machine-readable structured verdict:

```json
{
  "app": {
    "url": "https://gettaily.app",
    "app_name": "Taily",
    "project_id": "taily-60f4a",
    "scopes": [
      "https://www.googleapis.com/auth/calendar.readonly",
      "openid"
    ]
  },
  "overall": "NOT READY",
  "counts": { "PASS": 8, "FAIL": 1, "WARN": 2, "MANUAL": 2, "N/A": 1 },
  "results": [
    {
      "requirement": "App Homepage",
      "verdict": "PASS",
      "message": "Homepage is live over HTTPS with visible content.",
      "evidence": { "final_url": "https://gettaily.app/", "text_len": 812 },
      "needs_judgment": true
    }
  ],
  "pending_judgment": [
    {
      "requirement": "App Homepage",
      "verdict": "PASS",
      "message": "Homepage is live over HTTPS with visible content.",
      "evidence": { "final_url": "https://gettaily.app/", "text_len": 812 },
      "needs_judgment": true
    }
  ],
  "video": {
    "ok": true,
    "frames": ["output/20260604-123456/frames/frame-01.jpg"],
    "transcript": "Welcome to Taily. Here we tap Sign in with Google...",
    "message": "Downloaded and processed demo video."
  }
}
```

### `evidence.json`

Raw gathered data (site crawl results, scope details, video metadata):

```json
{
  "homepage": {
    "final_url": "https://gettaily.app/",
    "status": 200,
    "html_len": 12345,
    "discovered": {
      "privacy": "https://gettaily.app/privacy",
      "terms": "https://gettaily.app/terms"
    }
  },
  "privacy": {
    "final_url": "https://gettaily.app/privacy",
    "status": 200,
    "html_len": 6789
  },
  "video": {
    "ok": true,
    "frames": ["output/20260604-123456/frames/frame-01.jpg"],
    "transcript": "Welcome to Taily. Here we tap Sign in with Google...",
    "message": "Downloaded and processed demo video."
  }
}
```

(`privacy` is `null` when no privacy page was discovered.)

### `verification-report.md`

Human-readable artifact (written by Claude). Example:

```markdown
# Google OAuth Verification Report
## Taily (taily-60f4a)

**Overall verdict: NOT READY — 1 failure to fix**

### Verdicts

| Requirement | Status | Finding | Fix |
|---|---|---|---|
| App Homepage | ✓ PASS | Live, HTTPS, clearly describes the app | — |
| Privacy Policy | ✗ FAIL | Missing deletion policy language | Add "Users may request data deletion via their Google Account settings" |
| Demo Video | ⚠ MANUAL | Keyframes extracted, but no automatic transcript | Watch frames 5–8: does the OAuth consent screen appear? Update if not. |
| ... | ... | ... | ... |

### Prioritized Fixes

1. **[CRITICAL]** Privacy Policy: Add deletion language (5 min)
2. **[HIGH]** Demo Video: Verify consent screen appears in frames 5–8 (manual review)
3. ...

### Notes

- Cloud Abuse and CASA assessments require account-level review; not checked here.
- All verdicts assume the scopes and branding in the request are accurate.
```

## Statuses

The engine assigns one of five statuses to each requirement:

| Status | Meaning |
|--------|---------|
| **PASS** | Requirement met; no action needed. |
| **FAIL** | Requirement not met; will cause Google rejection. Must fix before submission. |
| **WARN** | Requirement partially met or data unavailable (e.g., page fetch failed); human review recommended. |
| **MANUAL** | Requirement cannot be checked automatically (e.g., account-level history, or video needs manual review); manual verification step required. |
| **N/A** | Requirement does not apply to your scopes (e.g., CASA only applies if you request restricted scopes). |

## References

- **Design spec:** [`docs/superpowers/specs/2026-06-04-google-verification-checker-design.md`](docs/superpowers/specs/2026-06-04-google-verification-checker-design.md)
- **Google OAuth requirements:** [`skills/google-verification-checker/references/google-oauth-requirements.md`](skills/google-verification-checker/references/google-oauth-requirements.md) — distilled from [Google's OAuth App Verification Quick Reference Guide](https://support.google.com/cloud/topic/13841839)

## Disclaimer

This tool is a **heuristic aid only**. It is not affiliated with Google and does not guarantee approval. Google's reviewers make the final determination on your OAuth app's compliance. Use this report to catch common issues *before* submission, not as a substitute for Google's own review process.

## License

MIT
