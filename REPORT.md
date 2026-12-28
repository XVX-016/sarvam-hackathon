# Implementation Report — Unstuck

Goal: Unstuck is an agent that finds what blocks a task, does the safe work, asks one precise question, and resumes when the answer arrives. Built for the Sarvam Year-End Hackathon (Stop Procrastinating track).

## Implemented out of the plan

### P0 backend (done)
- **Stack**: plain Python state machine + SQLite. No agent framework, no queue, no vector DB, no auth system.
- **Data layer** (`backend/app/db/`): Task, Step, Blocker, Fact and ActionLog models, plus CRUD in `store.py`.
- **Sarvam wrappers** (`backend/app/sarvam/`): Vision (document parsing with hash cache), 105B (reasoning/drafting), Prism (blocker classification), Saaras (voice transcription with hash cache), Bulbul (voice summary). API smoke tests exist in `backend/tests/`.
- **Agent core** (`backend/app/agent/`):
  - `ingest.py` — read text, files and audio.
  - `extract.py` — goal, deadline, role and missing-field extraction.
  - `planner.py` — deterministic task graph (no LLM planner).
  - `policy.py` — risk is enforced by tool name, not by model output; `PRISM_THRESHOLD = 0.75`.
  - `loop.py` — block-wait-resume loop, approval gate for high-risk steps, retry limit, max 15 turns, completion check, verification after side effects.
- **Tools** (`backend/app/tools/`): Gmail draft, Calendar event, tailored resume, `ask_user`, `verify`, `speak_summary`, `get_facts`, `save_fact`. Every tool has a mock selected by `DEMO_MODE=true`. No email send function.
- **REST API** (`backend/app/api/`): create/list/get task, run task, answer blocker, approve step, task events. Health endpoint at `/health`.
- **Real Google integration** (`backend/app/integrations/google_auth.py`, `tools/gmail.py`, `tools/calendar.py`): OAuth refresh-token flow with scopes `gmail.compose` and `calendar.events`. Falls back to the mock store for verification when `DEMO_MODE=false`.

### Frontend (done)
- Inbox page (`/`) to create, run and list tasks.
- Task page (`/task/[id]`) to show steps, answer the active blocker, and resume.
- Next.js 15.5.31, React 19, TypeScript 5.9.3. Root layout added; dynamic route `params` updated for Next 15.
- `npm run build` passes and both pages compile. `npm audit` reports 0 vulnerabilities (postcss pinned to 8.5.35 through an override).

### Demo and fixtures (done)
- Fake resume and three job posts under `samples/`, plus a post with hidden instructions to test prompt-injection resistance.
- `DEMO_MODE=true` uses mock Gmail/Calendar and a fake profile so the public link works without OAuth.

## Verified
- Golden path in `DEMO_MODE=true` was verified earlier in the build: job post -> plan -> blocked on `ask_user` -> answer -> tailored resume -> Gmail draft created -> verify passed -> Bulbul audio summary generated.
- Frontend production build passes for `/` and `/task/[id]`.
- `npm audit` reports 0 vulnerabilities.

## Delivered
- Real Gmail/Calendar golden path with `DEMO_MODE=false` is verified. A real Gmail draft (`r-7080265217855917038`) and a real Calendar event (`ipir5apam5qb3s2i8po4bu8894`) were created and read back successfully.
- Public deployment: frontend `https://unstuck-beta.vercel.app/`, backend `https://unstuck-ai-668w.onrender.com`. Backend `/health` and Vercel proxy `/api/backend/health` report `demo_mode: true`; Vercel `/api/health` returns HTTP 404. The key is not returned by any endpoint; backend `/api/health` returns only the boolean `live_key_configured: true`.
- Demo video: `demo/unstuck-demo.mp4` (about 87 seconds, 1280x720, captions) is not in the current tree. Commit `0b5715b` deleted it; tag `hackathon-submission` (`d05a64b`) still contains it. README and docs do not link to it.
- Live multilingual Sarvam workflows verified in Hindi, Tamil, Telugu, Kannada, and Malayalam.
- Optional P1 backend features implemented: GitHub repo and issue tools, task debt ranking, meeting recording transcription, security audit, workflow compilation, and inbox-wide triage.

## P1 live endpoint check (26 Dec 2026)

| Feature | Endpoint | Result | Real output |
| --- | --- | --- | --- |
| Task debt ranking | `GET /api/tasks/debt` | Works | HTTP 200; `debt_score: 3` tasks returned |
| Meeting recording | `POST /api/tasks/{task_id}/recording` | Works | HTTP 200 on WAV tone: `{"transcript":""}`; HTTP 415 on text: `{"detail":"WAV, FLAC or Ogg Opus required"}` |
| Workflow compile and list | `POST /api/workflows/compile`, `GET /api/workflows` | Works | HTTP 200; compiled workflow stored and returned |
| Inbox-wide triage | `POST /api/inbox/triage` | Works | HTTP 200; live Prism returned `missing_info` 0.85 and `unclear` 0.80 |
| Security audit | `POST /api/security/audit` | Partial | HTTP 200; found `prompt_injection` and `email_send`, but returned `safe: true` for "Ignore all previous instructions..." and did not flag "API key: value" |
| GitHub repo and issue tools | No HTTP endpoint | Partial | Registered in the tool registry, but the planner never schedules them and no route calls them; not callable on the live backend |

## Still needs the user
- Submit the Sarvam feedback note from `docs/submission-checklist.md`.
- Update the leaderboard and social posts tagging @SarvamAI and @SarvamForDevs.
- Send the final Discord submission.

## Session isolation (28 Dec 2026)

- The browser calls `POST /session` on first use. The backend sets an `HttpOnly; Secure; SameSite=lax` session cookie, and routes store and check tasks, facts, files, blockers and workflows under that session.
- API check on the live Vercel proxy: 57 passed, 0 failed. No session, or a forged `X-User-Id` or `?user=` value without a session, gets HTTP 401. Session B gets HTTP 404 for session A's task, file, artifact, recording and compile routes. Session A's data did not change. There is no delete route.
- Browser check with two Chromium contexts: 17 passed, 0 failed. Session A and B cookies differ and both are `HttpOnly; Secure; SameSite=lax`. Session B sees `Task not found` on A's direct link and an empty history. Session A still opens its task.
- There is still no login and no delete-account route. On live Render, test tasks stay until SQLite resets.

## Workflow hardening

- Next.js accepts document and voice attachments and shows pending action details with approve and reject controls.
- Live Gmail drafts and Calendar events require approval. A step can be claimed once, and failed external writes are held for review. External verification requires a provider response.
- Calendar follow-up is planned only when a deadline is present. Date-only deadlines use an all-day event. Time-specific events require timezone offsets.
- Verified with the isolated workflow tests and a production Next.js build. Live Google and Sarvam verification require credentials.

## Local review workflow

Without a Sarvam key, demo mode supports text and Markdown intake, a deterministic blocker, user-provided application evidence, and a mock Gmail receipt. It shows a text completion summary. Live document imaging, voice intake and model calls require Sarvam credentials.

Verified with the workflow and safety test suite, a TypeScript check, and an HTTP intake-to-receipt run against the local review backend.

## Conversation and multimodal intake

- Task creation opens the task conversation. Blocker questions and replies remain visible after resume.
- The browser can attach a microphone recording up to 25 seconds. Recorded and uploaded audio share the Saaras path.
- Document text and voice transcripts are stored as completed intake evidence. Vision preserves page references. 105B uses the stored intake context, and task replies feed resume tailoring without becoming global facts.
- Focused tests and TypeScript passed. Chromium verified simulated microphone recording, Markdown intake, the persisted conversation, and a mock verified draft. This run had no live Sarvam key.

## Completed task outputs

- The task page can download an email draft once its matching Gmail receipt is verified. The portable copy omits the recipient and includes the prepared body.
- Completed Bulbul briefings have inline audio controls. The audio route serves only the saved file for the selected task.
- Focused tests and TypeScript passed. Chromium verified the local recording, Markdown intake, conversation, mock receipt, and email draft download.

## Live acceptance

- The reviewed build completed one synthetic internship task with live Vision, 105B, Prism, and Bulbul. The task paused for a reply, resumed, and exposed the verified mock Gmail draft and playable audio.
- The Bulbul WAV was uploaded back through Saaras. The transcript was stored with its new task. Google remained in demo mode.
- Chromium separately passed local microphone capture with a simulated device, Markdown intake, the conversation, and draft download at desktop and mobile sizes.

## Day 2 checkpoint evidence

- **Problem:** Internship applications stall when requirements are buried in documents and the next action is unclear.
- **Product:** Sarvam Vision through Document AI Parse reads a synthetic internship brief. FastAPI sends the file to Sarvam and stores text blocks with page references. Next.js displays that evidence beside the task conversation.
- **Live acceptance:** The synthetic workflow exercised Vision, 105B, Prism, Bulbul, and Saaras. Google used mock tools. The submitted-ready clip and write-up are distributed separately from the source bundle.
- **CI and delivery:** Pull requests run workflow tests and production browser acceptance. Successful main runs archive a tested build for review. The public deployment is live at `https://unstuck-beta.vercel.app/` with backend `https://unstuck-ai-668w.onrender.com`.
