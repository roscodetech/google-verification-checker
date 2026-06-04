---
name: google-verification-checker
description: Use when the user wants to check whether a web app will pass Google OAuth app verification — before submitting. Give it the app URL (e.g. gettaily.app) and Claude collects the OAuth details (requested scopes, demo-video URL, project ID, app name), crawls the site, classifies scopes, watches the demo video, and produces a submission-ready pass/fail report with a prioritized fix list. Triggers on "check my Google OAuth verification", "will my app pass Google verification", "audit my consent screen / privacy policy for Google", or a Cloud Console verification URL.
---

# Google Verification Checker

Audit a web app against Google's OAuth verification requirements before submission.
The engine crawls the app homepage, inspects the privacy policy, classifies every
requested OAuth scope, and — if a demo video is provided — watches the recording and
checks that the consent screen appears. The result is a machine-generated pass/fail
verdict per requirement, plus a qualitative judgment layer where human-in-the-loop
review is needed. Output is a prioritized fix list and a `verification-report.md`
artifact ready to share with the team.

## Prerequisites

The engine needs these tools on PATH before it can run:

| Tool | Role | Install |
|------|------|---------|
| `python` | Runs the engine | — |
| `yt-dlp` | Downloads the demo video | `pip install -r requirements.txt` (skill dir) |
| `ffmpeg` | Extracts keyframes | `winget install Gyan.FFmpeg` (Windows) / OS package manager |
| `whisper` | Transcribes the demo video | `pip install -r requirements.txt` (skill dir) — **optional** |

Install Python dependencies first:

```
pip install -r requirements.txt
```

Run this from the skill directory (`skills/google-verification-checker/`).

If `whisper` is not installed, the transcript step is skipped and the Demo Video
judgment relies on keyframes only — note this in the report.

If `python` is missing, stop and tell the user to install it before continuing.

## Steps

### 1. Collect inputs

Take the app URL from the user's message. For anything not already provided, ask
once — in a single message — before running the engine:

- **Requested OAuth scopes** — comma-separated (e.g. `openid,email,https://www.googleapis.com/auth/drive.readonly`)
- **Demo video URL** — YouTube, Drive link, or any yt-dlp-supported URL
- **GCP project ID** — shown in Cloud Console (e.g. `my-project-123456`)
- **Declared consent-screen app name** — the name displayed on the OAuth consent screen

If the user has no demo video yet, proceed without `--video`. The Demo Video
requirement will be marked **MANUAL** in the report — tell the user they will need
to resolve it before submitting to Google.

### 2. Run the engine

From the skill directory, run:

```
python -m gverify --url "<URL>" --scopes "<a,b,c>" --video "<video-url>" --app-name "<name>" --project-id "<id>"
```

Omit `--video`, `--app-name`, or `--project-id` if the user didn't supply them.

The engine prints the output directory as its **final stdout line**. Capture it —
all subsequent reads use that path.

If the engine exits non-zero, report the error verbatim and stop. Do not attempt
to re-interpret or paper over the failure.

### 3. Read the machine output

Read both output files:

- `<out>/report.json` — the full verdict
- `<out>/evidence.json` — raw evidence collected during the crawl

From `report.json`, note:

- `overall` — `"READY"` or `"NOT READY"`
- `counts` — how many requirements passed, failed, warned, or need manual review
- `results` — the full list of `{requirement, verdict, message, evidence, needs_judgment}` entries
- `pending_judgment` — the subset where `needs_judgment` is `true` (these need your assessment)
- `video` — `{ok, frames, transcript, message}`

### 4. Watch the demo video

If `report.video.ok` is `true`:

- Use the **Read tool on every frame path** listed in `report.video.frames` so you
  actually see what is in the recording.
- Read the transcript at the path in `report.video.transcript`.
- Verify the OAuth consent screen is visible — it must appear, showing the app name,
  requested scopes, and the Google consent UI. This is the item Google most
  frequently rejects for.

If `report.video.ok` is `false`:

- Mark the Demo Video item **MANUAL**.
- Quote `report.video.message` verbatim when telling the user why it could not be
  processed (e.g. private video, unsupported URL, download failure).

### 5. Judge the qualitative items

Read `references/google-oauth-requirements.md`.

For every entry in `pending_judgment` (i.e. results where `needs_judgment` is
`true`), apply the requirement's PASS criteria against the `evidence` field and —
for anything Demo Video related — against the frames and transcript you just viewed.

For each item produce:

- **Verdict** — `PASS`, `FAIL`, or `WARN`
- **Finding** — one sentence summarising what you observed
- **Fix** — one specific, actionable instruction (FAIL/WARN items only)

### 6. Write `verification-report.md`

Write this file to `<out>/verification-report.md`.

Structure:

```
# Google OAuth Verification Report
App: <app name> (<URL>)
Project: <project ID>
Run date: <today>

## Results

| Requirement | Status | Finding | Fix |
|-------------|--------|---------|-----|
| ...         | PASS/FAIL/WARN/MANUAL | ... | ... |

## Overall: READY / NOT READY

## Prioritized Fix List

### Must Fix (FAIL)
1. ...

### Should Fix (WARN)
1. ...

### Manual Review Required
1. ...
```

List FAILs first, then WARNs, then MANUALs. Omit a section if it has no entries.

### 7. Report back

Print the full results table and the **Overall** verdict in chat.

Call out the Demo Video verdict explicitly — it is the requirement Google most
often cites when rejecting apps. If it is MANUAL, tell the user exactly what they
need to record and where it needs to appear.

Give the full path to `verification-report.md` so the user can share or attach it.

## Notes

- This tool is a heuristic pre-flight check, not a guarantee of Google approval.
  Google's reviewers apply additional judgment that cannot be fully automated.
- Not affiliated with or endorsed by Google.
- Re-run after fixing issues — counts and verdicts update with each run.
- The `references/google-oauth-requirements.md` file contains the authoritative
  criteria this skill judges against. If requirements change, update that file.
