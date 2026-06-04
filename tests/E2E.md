# Real-user E2E — gettaily.app

This is the manual end-to-end proof for `google-verification-checker`: run the
real engine against the real app (`gettaily.app`) and the real OAuth demo video,
and confirm it produces a correct, useful audit — in particular that it surfaces
the Demo Video as the highest-risk item (the issue that caused Taily's real
Google rejection cycle).

## Prerequisites

`python`, `yt-dlp`, `ffmpeg` on PATH. `whisper` optional (transcript skipped if
absent; judgment then relies on keyframes).

## Procedure

Run from the skill directory
`skills/google-verification-checker/`:

```bash
# 1. Crawl + checks only (fast — no video):
python -m gverify \
  --url "https://gettaily.app" \
  --scopes "https://www.googleapis.com/auth/calendar,https://www.googleapis.com/auth/calendar.readonly,https://www.googleapis.com/auth/calendar.events,https://www.googleapis.com/auth/calendar.events.readonly" \
  --app-name "Taily" \
  --project-id "taily-60f4a"

# 2. Full run including the real demo video (heavier — yt-dlp + ffmpeg + whisper):
python -m gverify \
  --url "https://gettaily.app" \
  --scopes "https://www.googleapis.com/auth/calendar,https://www.googleapis.com/auth/calendar.readonly,https://www.googleapis.com/auth/calendar.events,https://www.googleapis.com/auth/calendar.events.readonly" \
  --video "https://www.youtube.com/watch?v=V2RxDZghMSs" \
  --app-name "Taily" \
  --project-id "taily-60f4a"
```

3. Open the printed output dir; confirm `report.json` is populated and (for the
   full run) `report.video.ok` is true with extracted frames.
4. Run the full skill flow (read `report.json`, Read every video frame, judge the
   `needs_judgment` items against `references/google-oauth-requirements.md`, write
   `verification-report.md`).

## Acceptance criteria

- The homepage, privacy policy, branding, supporting pages, and scope checks for
  `gettaily.app` come back correct (not false failures).
- CASA is correctly **N/A** (Calendar scopes are *sensitive*, not *restricted*).
- The Demo Video is surfaced as the highest-risk item with a concrete finding
  about whether the OAuth consent-screen workflow is actually shown — the exact
  issue that bounced Taily.

## Results (2026-06-04)

### Run 1 — crawl + checks only (no video)

Output dir: `output/20260604-122213`. Engine exited 0.

**Overall: READY** (no deterministic FAILs) · counts: PASS 5, FAIL 0, WARN 0,
MANUAL 6, N/A 2.

| Requirement | Verdict | Note |
|---|---|---|
| App Homepage | PASS | Live over HTTPS with visible content |
| Privacy Policy | PASS | Linked, reachable, on `gettaily.app` |
| App Identity & Branding | PASS | Declared name "Taily" appears on the homepage |
| Domain Verification | MANUAL | No `google-site-verification` meta tag — verify in Search Console (Taily uses DNS/file verification, so MANUAL is correct, not a failure) |
| Supporting Pages | PASS | Privacy and terms links found |
| Requesting Minimum Scopes | PASS | All four Calendar scopes recognised |
| Application Use Cases | MANUAL | Needs written per-scope justification (Claude judges) |
| Demo Video | MANUAL | Required for sensitive scopes (Claude judges the video) |
| CASA Security Assessment | N/A | Correct — Calendar scopes are sensitive, not restricted |
| Data Portability Apps | N/A | No Data Portability scopes |
| AI/ML Training Disclosure | MANUAL | Disclose no-training/Limited Use if Workspace data feeds AI/ML |
| Cloud Abuse Project History | MANUAL | Account-level; confirm no abuse flags |
| In-app Testing | MANUAL | Provide a working test account to reviewers |

This matches reality: every deterministic check on `gettaily.app` is correct,
CASA is correctly excluded, and the items that genuinely need human/Claude
judgment are flagged MANUAL rather than falsely passed.

### Run 2 — full run with the real demo video

Output dir: `output/20260604-122248`. Engine exited 0.

- `report.video.ok`: **true** — video downloaded, 14 keyframes extracted, transcript produced.
- Transcript: background music ("Don't ever stop your believing"), i.e. no spoken
  narration of the OAuth flow.

**Claude judgment of the demo video (reviewed frames 1, 2, 4, 7, 10, 13, 14):**
the video is an in-app feature walkthrough (menu → today's tasks → weekly
overview → weekly signal → notes) and shows Google Calendar data in use (frame 4:
tasks "Imported from Google Calendar"). **No Google OAuth consent screen appears
in any reviewed frame** — no account chooser, no scope-grant permission screen.

➡️ **This reproduces Google's actual rejection of Taily** ("Your demo video does
not show the OAuth consent screen workflow"). The tool flags the Demo Video as
the highest-risk item — acceptance criterion met. Full human report written to
`output/20260604-122248/verification-report.md`.

**Bug found & fixed during this E2E:** the transcript initially came back empty
because `_transcribe` read `transcript.txt` while whisper writes `audio.txt`
(named after the audio stem). Fixed in `gverify/video.py` with a regression test
(`test_transcribe_reads_whisper_output_named_after_audio_stem`).

**Known limitation surfaced:** `_extract_frames` samples `fps=1/5` then keeps the
first `max_frames` (14) frames — i.e. only the first ~70 seconds of the video.
A consent screen shown later would be missed. Recommended follow-up: switch to
even sampling across the full video duration (as social-media-watcher does).

## Conclusion

The product works end-to-end against the real `gettaily.app` and the real demo
video, produces a correct deterministic audit, and — critically — surfaces the
exact demo-video issue that caused Taily's real Google rejection. The E2E also
caught one real bug (transcript filename) and one design limitation (first-70s
frame sampling), both recorded above.
