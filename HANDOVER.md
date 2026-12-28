# Unstuck handover

Unstuck helps people move stalled administrative work forward. The current demo reads a synthetic internship brief, identifies a practical blocker, asks for the missing detail, prepares application material, and exposes a verified draft and completion briefing.

## Start here

| Area | Entry point |
| --- | --- |
| Next.js workspace | [Inbox](frontend/app/page.tsx) and [task view](frontend/app/task/%5Bid%5D/page.tsx) |
| FastAPI | [App and routers](backend/app/main.py). It serves the agent API and mounts the review workspace app from [workflow.py](backend/app/workflow.py) at `/` after `/health`. |
| Workflow | [Intake](backend/app/api/tasks.py), [planner](backend/app/agent/planner.py), [executor](backend/app/agent/loop.py), and [approvals](backend/app/api/approvals.py). Review workspace routes live in [workflow.py](backend/app/workflow.py): `/`, `/api/health`, `/api/tasks/*`, and `/api/ingest/*`. |
| State | [SQLite models](backend/app/db/models.py) and [store](backend/app/db/store.py) |
| Provider tools | [Sarvam adapters](backend/app/sarvam/) and [tool registry](backend/app/tools/__init__.py) |
| Delivery | [GitHub Actions](.github/workflows/verify.yml), [README](README.md), and [implementation report](REPORT.md) |

## What runs today

1. Intake accepts text, documents, and voice files. The browser can record up to 25 seconds. Native text uses local parsing. Vision reads scanned documents and preserves page references. Saaras transcribes voice.
2. 105B extracts schema-validated task data and drafts from the saved evidence and task replies. Prism classifies the blocker. The deterministic planner and tool policy control dependencies and approval.
3. Task progress, replies, and receipts are stored in SQLite. The task page displays the conversation, evidence, pending approvals, and completed steps.
4. The Google adapters support Gmail drafts and Calendar events. Live writes require approval and verification through the provider. The demo uses mocked Google writes. There is no Gmail send action.
5. A verified draft can be downloaded as an email file. Bulbul produces the live voice briefing. Offline mode without a Sarvam key uses text and Markdown, a deterministic blocker, a mock receipt, and a text summary.
6. One FastAPI process now serves both the agent API (`/tasks`, `/steps`, `/blockers`, `/health`) and the review workspace (`/`, `/api/*`). Start it with `python -m uvicorn app.main:app` from `backend/`. A route added at `/` or `/api/*` must not shadow `/health`; the mount stays last in `main.py`.

## Verification and delivery

- CI: `.github/workflows/verify.yml` runs backend tests, frontend build, and browser tests (desktop and mobile Chromium, plus the 5-run review golden path).
- Backend suite: 26 tests in `tests/test_workflow.py` and `tests/test_workflow_safety.py` (Hindi/Hinglish, prompt injection, missing deadline, Gmail failure, duplicate upload/cache). Run from `backend/`: `DEMO_MODE=true python -m unittest tests.test_workflow tests.test_workflow_safety -v`.
- Golden path: `cd backend && DEMO_MODE=true python tests/test_golden_path.py` prints `GOLDEN PATH OK`. Calendar event is created while the task is blocked (`depends_on: []`).
- Frontend: `cd frontend && npm ci && npm run build` passes. Proxy defaults to `http://127.0.0.1:8000` when `UNSTUCK_API_ORIGIN` is unset.
- Playwright: `frontend/tests/workflow.cjs` (390 and 1280 px) and `frontend/tests/golden-path.cjs` (5 runs) pass locally and in CI.
- Live demo: frontend `https://unstuck-beta.vercel.app/`, backend `https://unstuck-ai-668w.onrender.com`. Backend `/health` and Vercel proxy `/api/backend/health` report `demo_mode: true`. Vercel `/api/health` returns HTTP 404.
- Public deployment check (28 Dec 2026): backend `/health` and Vercel proxy `/api/backend/health` report `demo_mode: true`. No endpoint returns credential values. Backend `/api/health` returns only the boolean `live_key_configured: true`; Vercel `/api/health` returns HTTP 404. Because Render keeps `SARVAM_API_KEY`, a caller can still choose `mode: "live"` and use live Sarvam calls.
- Browser sessions (verified on live, 28 Dec 2026): the browser calls `POST /session` on first use and gets a session cookie (`HttpOnly; Secure; SameSite=lax`). Each session sees only its own tasks and files. There is no login. A missing or malformed cookie gets HTTP 401. A forged 64-hex cookie gets its own empty workspace. Session B gets HTTP 404 for session A's task, file, artifact and recording IDs. There is no delete route; live test tasks stay until SQLite resets.
- Demo video: `demo/unstuck-demo.mp4` (about 87 seconds, 1280x720, captions) is not in the current tree. Commit `0b5715b` deleted it; tag `hackathon-submission` (`d05a64b`) still contains it. README and docs do not link to it.

## Done

- Calendar dependency fix (calendar runs while blocked).
- Next.js proxy default.
- UI states, demo badge, blocker and result cards, polling, loading/error states.
- Playwright golden-path test and CI integration.
- Language and safety regression tests.
- Review workspace busy-race fixes.
- README with live links, deploy table, tests.
- Public Vercel + Render deployment (manual, dashboard).
- Demo video recorded and converted.
- Live Google OAuth acceptance: real Gmail draft and Calendar event created and verified with `DEMO_MODE=false`.
- Live multilingual Sarvam workflows verified in Hindi, Tamil, Telugu, Kannada, and Malayalam.
- Optional P1 backend features implemented: GitHub repo and issue tools, task debt ranking, meeting recording transcription, security audit, workflow compilation, and inbox-wide triage.

## P1 live check (26 Dec 2026)

| Feature | Endpoint | Result | Evidence |
| --- | --- | --- | --- |
| Task debt ranking | `GET /api/tasks/debt` | Works | HTTP 200; returned tasks ranked by `debt_score`. |
| Meeting recording | `POST /api/tasks/{task_id}/recording` | Works | HTTP 200 for a WAV tone, returning `{"transcript":""}` (no speech in the test audio); HTTP 415 for a text file. |
| Workflow compile and list | `POST /api/workflows/compile`, `GET /api/workflows` | Works | HTTP 200; compiled task plan stored and returned in the list. |
| Inbox-wide triage | `POST /api/inbox/triage` | Works | HTTP 200; live Prism returned `missing_info` (0.85) and `unclear` (0.80). |
| Security audit | `POST /api/security/audit` | Partial | HTTP 200; found `prompt_injection` and `email_send` in matching text, and `safe: true` for benign text. It missed "Ignore all previous instructions" and "API key: value" because of the current patterns. |
| GitHub repo and issue tools | No HTTP endpoint | Partial | Registered in the tool registry, but the planner never schedules them and no HTTP route calls them, so they cannot be called on the live backend. |

## Needs the user

1. Submit the Sarvam feedback note drafted in `docs/submission-checklist.md`. The app cannot send it automatically.
2. Update the leaderboard and social posts tagging @SarvamAI and @SarvamForDevs, then send the final Discord submission.
3. Render keeps `SARVAM_API_KEY` set so the live demo can use live Sarvam models while `DEMO_MODE=true`. Decision: keep the key for live Sarvam evidence. No endpoint returns the key value.