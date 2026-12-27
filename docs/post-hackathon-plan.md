# Unstuck: Post-Hackathon Stretch Plan

Prepared 27 December 2026 · assumes one person, about 10 to 12 hours a week, starting 4 January 2027

## Goal

By 28 February 2027, ten students use Unstuck on their own applications, safely, and it resumes stalled tasks by itself when the missing item arrives.

Not in scope: a general assistant, automatic email sending, a mobile app, training models.

## Phases

| Phase | Dates | Build | Exit gate |
| --- | --- | --- | --- |
| 0. Stabilise | 4–10 Jan | Note judge feedback, list bugs, tag the hackathon release, write a privacy note | Submitted version tagged and known bugs listed |
| 1. Safe for real users | 11–31 Jan | Sign-in, per-user data, Postgres, private file storage, rate limits, delete my data | One user cannot read or change another's tasks, proven by tests |
| 2. Resume by itself | 1–14 Feb | Forwarding by Telegram, match the new item to the blocked task, continue, notify | 8 of 10 test items resume the right task; unsure matches ask first |
| 3. Pilot | 15–28 Feb | Ten students, fix the top problems, write up results | Results and a case study published |

Scholarship and college forms come after the pilot, and only if users ask for them.

## Phase 1: safe for real users

- [ ] Google sign-in for identity only, with no Gmail permission
- [ ] A user ID on tasks, facts, files, blockers and workflows, checked on every route
- [ ] Move from SQLite to hosted Postgres with migrations
- [ ] Per-user limits on live Sarvam calls and upload size
- [ ] Delete account and data, with uploaded files removed
- [ ] Fix the security audit gaps or remove the endpoint
- [ ] Privacy note saying what is sent to Sarvam and how long it is kept

## Phase 2: resume by itself

1. The user forwards a screenshot, file or voice note to a Telegram bot linked to their account.
2. The agent compares it with their blocked tasks.
3. A confident match resumes the task. Otherwise it asks which task this belongs to.
4. It does the safe steps, then reports what is done and what still needs approval.

Forwarding avoids reading the user's inbox.

## Gmail access

During the pilot, let users download the email draft, which the app already supports. This avoids asking for Gmail access.

- In testing mode, Google allows up to 100 listed test users, and their authorisations expire after seven days.
- The Gmail compose permission is restricted, so public use needs verification plus a security assessment. Google estimates about six weeks for restricted-scope verification.

Start that only if pilot users say a downloaded draft is not enough.

## Pilot measures

| Measure | Target |
| --- | --- |
| Tasks started that reach a finished draft | 60% or more |
| Questions asked per task | 2 or fewer |
| Drafts used with only small edits | 50% or more |
| Invented facts in drafts | 0 |
| Data seen by the wrong user | 0 |
| Users who come back for a second task | 4 of 10 |

Recruit students through classmates and clubs. Get clear consent, and collect counts and ratings rather than their documents.

## Coding agent rules

One phase at a time. Do not start the next until the exit gate passes.

Every new route needs an ownership check and a test with a second user.

No real personal data in tests, logs or the repo.

Never print or commit secrets. Ask before migrations that delete data.

No email send function.

Show real test output. Say what was not checked.

## Risks

| Risk | Response |
| --- | --- |
| Exams take the time | Cut Telegram first; keep safety and a smaller pilot |
| Sarvam costs grow | Per-user limits and caching; check spend weekly |
| Free hosting sleeps or loses files | Use persistent database and storage before inviting users |
| Too few pilot users | Start recruiting during Phase 1 |

## First week

1. Tag the submitted version.
2. Write down judge feedback and current bugs.
3. Ask five students where their last application stalled.
4. Choose the sign-in, database and file storage services.

## Phase 0 working notes (27 December 2026)

These notes cover first-week items 2 and 4. App code is frozen until the submission is complete, so no code changed.

### Known bugs and gaps

Checked against `README.md`, `HANDOVER.md`, `REPORT.md` and the backend code on 27 December 2026.

| # | Area | Problem | Where |
| --- | --- | --- | --- |
| 1 | Shared data | Task history and facts are shared by all visitors. There is no login and no per-user isolation. | `README.md` limitations; `frontend/app/layout.tsx` warning banner |
| 2 | Ownership | Tasks, facts, files, blockers and workflows have no user ID. Routes do not check who owns a task. | `backend/app/db/models.py`, `backend/app/api/`, `backend/app/workflow.py` |
| 3 | Uploaded files | Uploads are saved to local disk at `backend/data/uploads`, and audio at `backend/data/audio`. Render free disk is not persistent. | `backend/app/api/tasks.py` line 14, line 131 |
| 4 | Database | SQLite on Render. A free service sleep or restart can reset tasks and uploads. | `README.md` limitations; `.env.example` |
| 5 | Live Sarvam calls | If `SARVAM_API_KEY` is set on Render, any caller can send `mode: "live"` and use credits. There is no per-user limit. | `backend/app/workflow.py` line 124; `HANDOVER.md` public deployment check |
| 6 | Upload limits | There is a 10 MB limit per file, but no per-user limit. | `backend/app/api/tasks.py` line 18; `backend/app/workflow.py` line 254 |
| 7 | Delete my data | There is no route or tool to delete an account or its data and files. | No match in backend routes |
| 8 | Security audit | The experimental audit misses "Ignore all previous instructions" and "API key: value". | `HANDOVER.md`, `REPORT.md`, `README.md` |
| 9 | GitHub tools | The repo and issue tools are registered, but no route or planner step calls them. | `HANDOVER.md`, `REPORT.md`, `README.md` |
| 10 | Privacy note | No note says what is sent to Sarvam and how long it is kept. | Not found in repo |

### Service choices (first-week item 4)

Proposal: use Supabase Free for sign-in, database and private file storage. Limits checked on 26–27 December 2026 from vendor pricing and docs pages.

| Need | Choice | Why | Limit to watch |
| --- | --- | --- | --- |
| Sign-in | Supabase Auth with the Google provider, scopes `openid`, `email`, `profile` only | Identity only, so Gmail permission is never requested. No hand-built session code. | 50,000 monthly active users on the free plan |
| Database | Supabase Postgres | One provider and one dashboard. The current data is small. Row level security can add a second ownership check. FastAPI routes still check ownership themselves. | 500 MB database; project pauses after 7 days without activity |
| File storage | Supabase Storage, private bucket, signed links | Files are private by default. Row level security keeps each user to their own folder. Files can be deleted with the account data. | 1 GB storage; 50 MB maximum per file |

Fallback if the 7-day pause is a problem: Neon Free for Postgres (1 GB, 100 compute hours a month, no end date) and Cloudflare R2 for files (10 GB-month, private buckets, signed links, S3-compatible API). This needs a separate sign-in choice, such as Supabase Auth alone or Google OAuth with a server-side session.

Next step for this item: create the chosen accounts and keep the keys in the host secret store, never in the repo.

### Done on 26 December 2026

- The submission is sent. Tag `hackathon-submission` points at commit `d05a64b` and is pushed to `origin`.
- This plan doc is commit `eb81d0c`. It stays local until the public demo is taken down or the gaps in the table above are fixed. Do not push it before then.

### Still needs the user

- Write down judge feedback after it arrives.
- Ask five students where their last application stalled, and record the answers.
- Create the service accounts and keys for first-week item 4.
