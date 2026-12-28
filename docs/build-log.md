# Build log

## December 25, 2026

- Imported the supplied starter into the empty checkout. The remote advertised no refs.
- Added a local internship recovery example with an editable draft and a verified export. Recorded resume and export events in SQLite.
- Serialized approval writes and added a conditional resume update to guard against stale requests.
- Verified installed Sarvam SDK 0.1.52 adapter entry points without making remote calls. Selected the documented multilingual Bulbul v3 speaker.
- Ran three local tests successfully. No Sarvam credits were used.

## Planner validation milestone

- Added strict validation for live plan fields and bounded 105B output. A blocked plan can omit draft content while it waits for details.
- Added token counters to the planner logger and disabled automatic retries for the 105B request.
- Four local tests passed, including mocked language forwarding and rejection of unexpected model output. Live language quality still requires credentialed testing.

## Checklist

- [x] Import starter and verify local intake, recovery, review and export.
- [x] Smoke-test 105B and Prism and record available request usage.
- [ ] Verify account balance and remaining credit reserve.
- [ ] Verify Vision, Saaras and Bulbul across the five requested Indian languages.
- [ ] Implement approved Gmail, GitHub and Calendar actions with receipts.
- [ ] Add authentication and per-user isolation before deployment.
- [ ] Capture actual app screenshots and demo video, then prepare verified submission evidence.

## Live smoke evidence

- Prism classified a synthetic internship task as missing information with an estimated probability of 0.673. Prism token usage was unavailable in this check.
- The first Hindi 105B response failed local validation in JSON mode. The schema-constrained retry validated with four steps, two missing items, and Devanagari text.
- The two 105B calls reported 321 input and 247 output tokens combined. Account balance, audio, document ingestion, and full multilingual workflows remain unverified.

## Upload validation milestone

- Added format checks for PDF, PNG and JPEG documents and for WAV, FLAC and Ogg Opus voice notes. Empty files, mismatched document headers and files above 10 MB are rejected before any provider call.
- Moved blocking OCR and transcription SDK calls off the web event loop.
- Five local tests passed, including rejected uploads and successful routing to mocked providers.

## Local text intake

- Added UTF-8 text, Markdown, and plain-text email intake with filename provenance and no OCR calls. Six local tests passed.

## Live multimodal checks

- Sarvam Vision found the Python requirement and returned a page reference from an original synthetic internship brief.
- Bulbul produced valid WAV audio in all five requested languages. Saaras returned a transcript containing the requested script in each case. These are synthetic speech smoke checks.
- The Hindi, Telugu and Kannada transcript-to-105B checks produced schema-valid plans with their requested scripts. Tamil and Malayalam initially missed the script check. Both passed a follow-up text-to-plan check after the prompt explicitly requested native script in each user-facing field.
- The seven 105B requests for these checks reported 2,123 tokens in total. Account credits and human review of transcript quality are pending.
- Six local tests passed after the prompt change. GitHub reports zero refs and the signed-in account has read access only. PR publication requires an initialized base branch.

## Draft readiness

- Verified seven workflow tests through the integrated FastAPI entry point, including missing credentials, provider throttling, and temporary unavailability.
- Updated setup instructions for the backend dependencies and optional Uvicorn environment file.

## Workspace polish

- Updated the built-in workspace typography, responsive layout, focus indicators, task status labels, and history selection. Guarded against overlapping UI actions and oversized combined input.
- Seven FastAPI tests passed. Chromium checks at 1280 px and 390 px passed task intake, page reload, resume, draft editing, approval, and download with a matching SHA-256 receipt. Neither viewport overflowed horizontally.

## Export integrity and activity

- Reopening a task now fetches fresh state and checks the current export against the saved receipt. Downloads serve the same bytes that passed verification. Voice briefings require a verified export.
- Seven backend tests passed, including tampered export rejection. Chromium passed the full local workflow again at 1280 px and 390 px.

## Scheduled verification

- Reproduced a demo blocker where adding a brief after loading the internship example skipped the missing-information workflow. Matched the example on the first line so appended evidence remains available.
- All seven focused workflow tests passed after the fix. The scheduled environment had no Sarvam key.

## Email draft automation

- Added approval-gated MIME email draft export through the existing task review. Rejected header control characters and verified the downloaded message against its receipt.
- Eight backend tests passed. Chromium at 1280 px and 390 px passed the existing plain-text workflow after the change.

## 2026-12-27 - Browser sessions and release checks

- Reproduced the ownership merge failure in Actions logs. The frontend sent a local test identity and task creation returned 401.
- Added demo browser sessions on both interfaces, removed local identity parameters from download links and included ownership checks in CI.
- Local verification passed 37 backend tests, a production build, Chromium at 390 and 1280 pixels and five review/export runs.
- Added contributor, release, private reporting and usability checkpoint guidance. Human tester details and consented recording remain unconfirmed.

## 2026-12-28 - Submission evidence

- Rechecked the deployed task API with five synthetic native-script checklist prompts. All five persisted three distinct items containing the requested script and reported Sarvam as the source.
- Added count validation for the tested phrases, negative regression checks and an opt-in Actions workflow. All 38 backend tests passed locally. No personal inputs, cookies or task identifiers were saved as evidence.
- Updated the submission checklist with IST commit evidence and open verification items. No points or external submissions are assumed.
