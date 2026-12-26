# Unstuck handover

Unstuck helps people move stalled administrative work forward. The current demo reads a synthetic internship brief, identifies a practical blocker, asks for the missing detail, prepares application material, and exposes a verified draft and completion briefing.

## Start here

| Area | Entry point |
| --- | --- |
| Next.js workspace | [Inbox](frontend/app/page.tsx) and [task view](frontend/app/task/%5Bid%5D/page.tsx) |
| FastAPI | [App and routers](backend/app/main.py) |
| Workflow | [Intake](backend/app/api/tasks.py), [planner](backend/app/agent/planner.py), [executor](backend/app/agent/loop.py), and [approvals](backend/app/api/approvals.py) |
| State | [SQLite models](backend/app/db/models.py) and [store](backend/app/db/store.py) |
| Provider tools | [Sarvam adapters](backend/app/sarvam/) and [tool registry](backend/app/tools/__init__.py) |
| Delivery | [GitHub Actions](.github/workflows/verify.yml), [setup](README.md), and [implementation report](REPORT.md) |

Use the Next.js and FastAPI paths above for new work. The earlier single-page prototype merged in [PR #1](https://github.com/XVX-016/sarvam-hackathon/pull/1) remains in the tree as reference code. [PR #2](https://github.com/XVX-016/sarvam-hackathon/pull/2) integrated the active workflow and CI. [PR #3](https://github.com/XVX-016/sarvam-hackathon/pull/3) carries the reviewed UI and this handover.

## What runs today

1. Intake accepts text, documents, and voice files. The browser can record up to 25 seconds. Native text uses local parsing. Vision reads scanned documents and preserves page references. Saaras transcribes voice.
2. 105B extracts schema-validated task data and drafts from the saved evidence and task replies. Prism classifies the blocker. The deterministic planner and tool policy control dependencies and approval.
3. Task progress, replies, and receipts are stored in SQLite. The task page displays the conversation, evidence, pending approvals, and completed steps.
4. The Google adapters support Gmail drafts and Calendar events. Live writes require approval and verification through the provider. The demo uses mocked Google writes. There is no Gmail send action.
5. A verified draft can be downloaded as an email file. Bulbul produces the live voice briefing. Offline mode without a Sarvam key uses text and Markdown, a deterministic blocker, a mock receipt, and a text summary.

## Verification and delivery

- Upstream [CI run 51951789612](https://github.com/XVX-016/sarvam-hackathon/actions/runs/51951789612) passed backend regressions, production frontend build, desktop and mobile Chromium acceptance, and delivery of the main-branch artifact at `ed1aa34`.
- The current focused suite has 10 backend tests. From `backend/`, run `python -m unittest tests.test_workflow_safety -v`. Run `npm ci` and `npm run build` from `frontend/`.
- Live synthetic acceptance exercised all five Sarvam products, including a Bulbul WAV uploaded back through Saaras. Google was mocked. Five Indian languages returned valid 105B extraction results. Kannada needed a second sample to verify native-script output. This was smoke coverage rather than five complete live workflows.
- CI requires no provider secrets. A successful main run publishes a commit-addressed bundle with backend source and the compiled frontend. Follow the README to start or roll back a bundle.

## Checkpoint 2 and next owner actions

- Submit the checkpoint write-up and the 15-second recording of live Vision extraction. Both files are on the review workstation under `Unstuck-Checkpoint-2/`. The recording uses a synthetic brief and can be shared with organizers.
- The write-up explains the problem, the Sarvam product, what it does, and how FastAPI connects the extraction to the Next.js evidence view. Checkpoint submission and awarded points have not been verified.
- Public deployment is pending. Render access was unavailable. Use an authorized host with an access gate for task data and durable storage if persistence is required. Render free service storage can reset on restart. Keep all provider keys in the host secret store and rotate any key previously shared in chat.
- Run live Google OAuth acceptance with a test account before claiming real email or Calendar verification. Reusable workflows, GitHub actions, full multilingual acceptance, and final submission are still open.
