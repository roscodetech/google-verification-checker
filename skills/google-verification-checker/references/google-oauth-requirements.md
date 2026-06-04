# Google OAuth App Verification — Requirements Reference

> **Heuristic aid only.** This document is distilled from Google's OAuth App Verification
> Quick Reference Guides (https://support.google.com/cloud/topic/13841839) as of 2026.
> It is not an official Google document. Google's reviewers make the final determination;
> this reference is intended to help Claude judge qualitative checklist items consistently.

---

## 1. App Homepage

**What Google requires:** A public, developer-owned page that accurately describes what the app does and links to the privacy policy.

Reference: https://support.google.com/cloud/answer/13463073

**PASS criteria:**
- Page is publicly accessible without login or sign-up.
- The page clearly describes the app's primary purpose and key functionality — a generic landing page or placeholder is not sufficient.
- The developer or company name is visible on the page (header, footer, or About section).
- The page is hosted on a domain the developer controls (not a shared sub-path on a third-party platform that the developer cannot verify in Search Console).
- A direct link to the privacy policy is present and clickable (not buried or missing).
- The app name/branding on the homepage matches the name shown on the OAuth consent screen.
- The page contains no material misrepresentation of the app's scope or capabilities.

---

## 2. App Privacy Policy

**What Google requires:** A standalone privacy policy that discloses all Google user data collection, use, storage, sharing, and deletion practices, and references the Google API Services User Data Policy when restricted scopes are used.

Reference: https://support.google.com/cloud/answer/13463074

**PASS criteria:**
- The policy explicitly names which categories of Google user data are accessed (e.g., Gmail messages, Calendar events, Drive files).
- The policy explains the purpose for which each data type is used (e.g., "to display your upcoming events").
- The policy states how data is stored, including whether it is retained server-side and for how long.
- The policy states how data is shared with third parties (or explicitly that it is not shared).
- The policy explains how users can request deletion of their data.
- The policy is hosted on the developer's own domain (same domain as the homepage, or a closely related domain) — not on a generic document-hosting URL such as a plain Google Doc.
- The policy is a separate document from Terms of Service (may be linked from ToS, but must be distinct).
- If any restricted or sensitive scopes are requested, the policy includes explicit language consistent with the Google API Services User Data Policy and the Limited Use requirements: data is not used to serve ads, is not sold, and is not used for purposes beyond the stated functionality.

---

## 3. App Identity & Branding

**What Google requires:** The consent-screen name and logo are consistent with the public app identity and do not impersonate Google or any other entity.

Reference: https://support.google.com/cloud/answer/13463076

**PASS criteria:**
- The app name on the consent screen matches (or is a recognisable abbreviation of) the name on the homepage and in the privacy policy.
- The logo displayed on the consent screen matches the logo/branding on the homepage.
- The app name does not contain "Google", "Gmail", "Drive", or other Google product names in a way that implies Google affiliation or endorsement.
- The branding does not imitate the name, logo, or visual style of any other established service.
- The logo image meets Google's technical requirements: square aspect ratio, no excessive whitespace, legible at small sizes (Google accepts PNG/JPG, typically 120×120 px minimum).
- The app name is descriptive and not generic (e.g., "Email App" alone is insufficient).

---

## 4. Cloud Abuse Project History

**What Google requires:** The GCP project and the associated Google account must be in good standing with no unresolved policy violations or abuse flags.

Reference: https://support.google.com/cloud/answer/13463077

**PASS criteria (advisory — these are account-level signals Claude cannot fully verify from app artifacts alone):**
- The project has not been previously suspended by Google for Terms of Service or abuse violations.
- Any prior suspension has been resolved and the project reinstated before submitting for verification.
- The billing account and the Google account owning the project are not flagged for abuse.
- The OAuth client has not been previously disabled due to policy violations.

> Note: Claude can only flag this as a risk if the submitter explicitly reports a prior suspension. Otherwise this item is advisory and should be noted as "unverifiable from submitted materials."

---

## 5. Demo Video

**What Google requires:** A publicly accessible video demonstrating the full end-to-end OAuth flow, showing each requested scope in active use within the app.

Reference: https://support.google.com/cloud/answer/13463078

**PASS criteria:**
- The OAuth consent screen is shown on screen during the video — the viewer can read the app name, the scopes listed, and the Google consent UI chrome.
- The app name (and ideally the OAuth client ID visible in the browser URL bar on the consent screen) matches the project being submitted for verification.
- Every scope listed in the OAuth client configuration is shown being granted AND demonstrably used within the app during the video (not just mentioned verbally).
- The video is publicly accessible or set to unlisted on YouTube (or equivalent); a private video that Google reviewers cannot open is an automatic fail.
- The video is intelligible: narrated in English, or subtitled in English, with sufficient screen resolution to read UI text.
- The video shows the complete user flow from initiating OAuth to using the feature that requires the granted scope — not a marketing clip, screen grab of a logo, or pre-rendered animation.
- Runtime is sufficient to cover all scopes; a 30-second clip that skips straight to "access granted" without showing the consent screen is not acceptable.

---

## 6. Domain Verification

**What Google requires:** Every domain referenced in the OAuth client configuration (homepage, privacy policy URL, authorised redirect URIs) must be verified in Google Search Console under the same Google account or organisation that owns the Cloud project.

Reference: https://support.google.com/cloud/answer/13463079

**PASS criteria:**
- The homepage domain is verified in Google Search Console.
- The privacy policy domain is verified (if it differs from the homepage domain, it must be separately verified).
- Every authorised redirect URI domain is verified; wildcard or localhost URIs for production apps are not acceptable.
- Verification is under the same Google account (or a Workspace organisation) as the Cloud project owner — verification by a different account does not transfer.
- Search Console verification is current (not expired or revoked).
- Subdomains: if the app uses `app.example.com`, verification of `example.com` via DNS TXT record covers subdomains; HTML-file verification of `www.example.com` does not.

---

## 7. In-App Testing

**What Google requires:** Google reviewers must be able to exercise every requested scope end-to-end; the developer must supply a working test account and any setup instructions needed.

Reference: https://support.google.com/cloud/answer/13463080

**PASS criteria:**
- A dedicated test account (email + password, or instructions to create one) is provided in the verification submission notes.
- The app is live and reachable at the homepage URL — not behind a VPN, IP whitelist, or invite-only waitlist.
- Any required pre-conditions (e.g., data seeding, workspace configuration) are documented in the submission notes.
- The test account has sufficient permissions to trigger each OAuth scope (e.g., if the app reads Calendar events, the test account must have calendar events present).
- The app does not require payment to reach the OAuth flow or the features that use the granted scopes.
- If the app is multi-tenant (e.g., a Google Workspace add-on), the test domain or account is set up so reviewers can install and use it.

---

## 8. Application Use Cases

**What Google requires:** A clear, written justification for each requested scope explaining the specific user-facing feature it enables.

Reference: https://support.google.com/cloud/answer/13463081

**PASS criteria:**
- Each scope has its own distinct justification — a single generic paragraph covering all scopes is not sufficient.
- The justification names the specific feature (e.g., "We request `calendar.events` to display the user's upcoming events on the dashboard").
- The justification is consistent with what is shown on the homepage and in the demo video; reviewers will cross-check these.
- The justification does not describe a future or planned feature — only features the app currently implements.
- The justification does not use vague language such as "to improve the user experience" without specifying a concrete action.
- If a scope grants broad access (e.g., `drive` full access), the justification must explain why a narrower scope is insufficient.

---

## 9. Requesting Minimum Scopes

**What Google requires:** Request only the narrowest scopes that satisfy the app's current, demonstrated use case; do not request scopes speculatively or for future use.

Reference: https://support.google.com/cloud/answer/13463082

**PASS criteria:**
- Read-only variants are used wherever the app does not write data (e.g., `calendar.events.readonly` instead of `calendar.events` if the app only reads events).
- Granular scopes are used where available (e.g., `drive.file` instead of `drive` when the app only needs files it created; `gmail.send` instead of `gmail.modify` when the app only sends email).
- Each scope in the OAuth client configuration corresponds to a feature shown in the demo video and described in the use-case justification; unused scopes are a clear fail.
- The app does not bundle multiple unrelated use cases into a single OAuth client as a way to justify broader scopes.
- Profile/email scopes (`openid`, `profile`, `email`) are only included if the app uses them for authentication or personalisation — not just to identify the user incidentally.

---

## 10. Data Portability Apps

**What Google requires:** Apps requesting Data Portability API scopes are subject to additional eligibility and review conditions.

Reference: https://support.google.com/cloud/answer/13463083

**PASS criteria:**
- The app is a genuine data-portability product (enabling users to export their Google data to another service or format) — not a general-purpose app that incidentally requests portability scopes.
- The submission clearly describes the data portability use case and the destination service.
- The app complies with the additional Data Portability API terms of service and developer policies.
- If Data Portability scopes are requested alongside non-portability scopes, each group is justified separately.

> Note: Google's Data Portability API is a restricted program; eligibility requirements may change. Flag this section for manual review if portability scopes are detected.

---

## 11. Brand Approvals & Auto-Cancellations

**What Google requires:** The OAuth consent-screen configuration must remain stable after approval is granted; changes to it re-trigger verification, and failure to respond to Google's communications can cause auto-cancellation of a pending review.

Reference: https://support.google.com/cloud/answer/13463076

**PASS criteria (advisory — applies during and after the verification process):**
- The app name, logo, homepage URL, and privacy policy URL on the consent screen are finalised before submission — do not change them while review is in progress.
- The developer monitors the email address associated with the Cloud project owner and responds to any Google reviewer queries promptly (Google may auto-cancel reviews after a period of non-response, typically ~30 days — exact timeframe subject to change).
- After verification is granted, any change to the consent-screen name, logo, or scopes will reset verification status and require re-submission.
- If scopes are added post-approval, a new verification submission is required before those scopes can be used in production with external users.
- Brand changes (e.g., company rebrand) should be submitted as a new verification rather than edited in-place without notice.
