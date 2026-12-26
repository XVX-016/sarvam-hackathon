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
- Backend suite: 25 tests in `tests/test_workflow.py` and `tests/test_workflow_safety.py` (Hindi/Hinglish, prompt injection, missing deadline, Gmail failure, duplicate upload/cache). Run from `backend/`: `DEMO_MODE=true python -m unittest tests.test_workflow tests.test_workflow_safety -v`.
- Golden path: `cd backend && DEMO_MODE=true python tests/test_golden_path.py` prints `GOLDEN PATH OK`. Calendar event is created while the task is blocked (`depends_on: []`).
- Frontend: `cd frontend && npm ci && npm run build` passes. Proxy defaults to `http://127.0.0.1:8000` when `UNSTUCK_API_ORIGIN` is unset.
- Playwright: `frontend/tests/workflow.cjs` (390 and 1280 px) and `frontend/tests/golden-path.cjs` (5 runs) pass locally and in CI.
- Live demo: frontend `https://unstuck-beta.vercel.app/`, backend `https://unstuck-ai-668w.onrender.com`. Both report `demo_mode: true` on `/health`.
- Demo video: `demo/unstuck-demo.mp4` (about 87 seconds, 1280x720, captions). Raw recording removed; only the final mp4 is committed.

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

## Not done / needs the user

1. Render keeps `SARVAM_API_KEY` set so the live demo can use live Sarvam models while `DEMO_MODE=true`. Decision: keep the key for live Sarvam evidence.
2. Live Google OAuth acceptance is complete. A real Gmail draft (`r-7080265217855917038`) and a real Calendar event (`ipir5apam5qb3s2i8po4bu8894`) were created and verified with `DEMO_MODE=false`. `google_auth` loads `.env` like the Sarvam modules.
3. Deployments were done manually by the user through the dashboards. No provider tokens are stored in the repo.
4. Optional P1 features are now implemented: GitHub tools, task debt ranking, meeting recording transcription, security audit, workflow compilation, and inbox-wide triage.
5. Full multilingual end-to-end workflows in Hindi, Tamil, Telugu, Kannada, and Malayalam were run live with Sarvam. Each returned a plan in native script.
6. Product feedback note to Sarvam is drafted in `docs/submission-checklist.md` and is ready for the user to submit. The app cannot send it automatically.