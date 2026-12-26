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

## Not done yet
- Real Gmail/Calendar golden path with `DEMO_MODE=false` is verified. A real Gmail draft (`r-7080265217855917038`) and a real Calendar event (`ipir5apam5qb3s2i8po4bu8894`) were created and read back successfully.
- P1 items (optional): GitHub repo/issue tools, task debt ranking, meeting recordings, security audits, workflow compilation, inbox-wide triage.
- Deployment of backend and frontend to a public link.
- Demo video.
- Leaderboard update, social posts tagging @SarvamAI and @SarvamForDevs, and final Discord submission.

## Workflow hardening

- Next.js accepts document and voice attachments and shows pending action details with approve and reject controls.
- Live Gmail drafts and Calendar events require approval. A step can be claimed once, and failed external writes are held for review. External verification requires a provider response.
- Calendar follow-up is planned only when a deadline is present. Date-only deadlines use an all-day event. Time-specific events require timezone offsets.
- Verified with four isolated workflow tests and a production Next.js build. Live Google and Sarvam verification require credentials.

## Local review workflow

Without a Sarvam key, demo mode supports text and Markdown intake, a deterministic blocker, user-provided application evidence, and a mock Gmail receipt. It shows a text completion summary. Live document imaging, voice intake and model calls require Sarvam credentials.

Verified with five workflow tests, a TypeScript check, and an HTTP intake-to-receipt run against the local review backend.

## Conversation and multimodal intake

- Task creation opens the task conversation. Blocker questions and replies remain visible after resume.
- The browser can attach a microphone recording up to 25 seconds. Recorded and uploaded audio share the Saaras path.
- Document text and voice transcripts are stored as completed intake evidence. Vision preserves page references. 105B uses the stored intake context, and task replies feed resume tailoring without becoming global facts.
- Six focused tests and TypeScript passed. Chromium verified simulated microphone recording, Markdown intake, the persisted conversation, and a mock verified draft. This run had no live Sarvam key.

## Completed task outputs

- The task page can download an email draft once its matching Gmail receipt is verified. The portable copy omits the recipient and includes the prepared body.
- Completed Bulbul briefings have inline audio controls. The audio route serves only the saved file for the selected task.
- Eight focused tests and TypeScript passed. Chromium verified the local recording, Markdown intake, conversation, mock receipt, and email draft download.

## Live acceptance

- The reviewed build completed one synthetic internship task with live Vision, 105B, Prism, and Bulbul. The task paused for a reply, resumed, and exposed the verified mock Gmail draft and playable audio.
- The Bulbul WAV was uploaded back through Saaras. The transcript was stored with its new task. Google remained in demo mode.
- Chromium separately passed local microphone capture with a simulated device, Markdown intake, the conversation, and draft download at desktop and mobile sizes.

## Day 2 checkpoint evidence

- **Problem:** Internship applications stall when requirements are buried in documents and the next action is unclear.
- **Product:** Sarvam Vision through Document AI Parse reads a synthetic internship brief. FastAPI sends the file to Sarvam and stores text blocks with page references. Next.js displays that evidence beside the task conversation.
- **Live acceptance:** The synthetic workflow exercised Vision, 105B, Prism, Bulbul, and Saaras. Google used mock tools. The submitted-ready clip and write-up are distributed separately from the source bundle.
- **CI and delivery:** Pull requests run workflow tests and production browser acceptance. Successful main runs archive a tested build for review. Public deployment remains separate.
