# Unstuck

**Turn a stalled internship application into a draft you can review.**

A reminder can tell you when to apply. Unstuck reads the job description, asks for the project or qualification missing from your application, and uses your answer to prepare an email draft. You can leave a task unfinished and reopen it from **Task history**.

Built by **byte_me** for the Sarvam AI Year-End Hackathon 2026 · Stop Procrastinating track.

**Live demo (main):** [unstuck-beta.vercel.app](https://unstuck-beta.vercel.app/) · **Use fictional details only.** · **Backend health:** [unstuck-ai-668w.onrender.com/health](https://unstuck-ai-668w.onrender.com/health)

[Run locally](#run-locally) · [Try the demo](#try-the-demo) · [Sarvam integrations](#sarvam-integrations) · [Tests](#tests-and-delivery) · [Engineering handover](HANDOVER.md)

![Unstuck logo](docs/unstuck.svg)

## Run locally

Use Python 3.12 and Node.js 24 to match CI. The default demo uses local text processing, SQLite and simulated Google services. Start with no Sarvam key and no Google credentials.

**Terminal 1 — FastAPI**

~~~sh
git clone https://github.com/XVX-016/sarvam-hackathon.git
cd sarvam-hackathon
python -m venv .venv
~~~

Activate the environment with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS and Linux. From the repository root, run

~~~sh
python -m pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
~~~

**Terminal 2 — Next.js**

From the repository root, run

~~~sh
cd frontend
npm ci
npm run dev
~~~

Open **[the chat workspace](http://127.0.0.1:3000)**. Check [backend health](http://127.0.0.1:8000/health) if requests fail. Port 8000 also serves a [separate review screen](http://127.0.0.1:8000/) for editing, approving and exporting a local draft with a SHA-256 receipt.

## Try the demo

The main demo is the live app at **[unstuck-beta.vercel.app](https://unstuck-beta.vercel.app/)**. **History belongs to the current browser session. Use fictional details only.** The frontend runs on Vercel. The backend runs on Render with `DEMO_MODE=true`, so Gmail and Calendar are mocked and no real account is touched.

<img align="right" width="215" src="docs/reply.png" alt="Mobile task conversation asking which project to include">

1. Choose **Internship application**. Review the fictional Northstar Labs brief and its deadline seven days from today. You can remove the brief to attach your own.
2. Press **Enter** or click the arrow to start. Use **Shift+Enter** for a new line.
3. When Unstuck asks which project to include, enter “I built a Python API that helped my lab clean survey data.” Select **Answer & resume**.
4. Open the execution plan. Check the separate mock calendar and draft receipts, then select **Download email draft**. Check that your project is mentioned.
5. Open **Task history** from either screen to revisit a task. Press **Esc** to close the sidebar.

The demo verifies a draft in the mock store. **No email is sent.** Use fictional details when testing.

The [live golden path script](frontend/tests/live-golden-path.cjs) runs this flow five times against the live demo with fictional data.

**Verified Indian languages (approved-draft flow):** Hindi, Tamil, Telugu, Kannada, Malayalam, Bengali and Gujarati. Marathi, Punjabi and Odia produce a native draft but may keep asking for missing details, so they are not yet verified end to end.

<br clear="right">

## Sarvam integrations

To enable live processing, set `SARVAM_API_KEY` in the backend environment and restart FastAPI. Keep `DEMO_MODE=true` to use real Sarvam models with simulated Gmail and Calendar. Live calls can consume credits and send your inputs to Sarvam.

| Product | Role in the workflow |
| --- | --- |
| [Vision](backend/app/sarvam/vision.py) | Extracts text from PDFs, screenshots and photos. Plain text and Markdown are read locally. |
| [Saaras](backend/app/sarvam/stt.py) | Transcribes a recorded or uploaded voice note for task intake. |
| [105B](backend/app/sarvam/llm.py) | Extracts structured requirements and helps prepare application material. |
| [Prism](backend/app/sarvam/prism.py) | Classifies the practical blocker. Python code controls execution and approval rules. |
| [Bulbul](backend/app/sarvam/tts.py) | Generates a spoken completion briefing. Offline mode shows a text summary. |

**Voice input** requires a live key. On localhost or HTTPS, select **Record voice note**, allow microphone access, speak for up to 25 seconds and stop. Preview the clip, then press the arrow to submit it. Recording alone does not start transcription. You can also upload WAV, MP3, M4A, OGG, WebM or FLAC. The attachment limit is 10 MB per file.

If recording works but submission fails, check [the backend key status](http://127.0.0.1:8000/api/health). The **Demo mode** badge describes Google services and can appear while Sarvam is active.

## Other tasks to try

Choose an example below the empty composer, edit the request, then press the arrow to start. Use demo mode without a key for repeatable results.

| Request | Expected result |
| --- | --- |
| Give me exactly three steps to prepare for a team demo. No external actions. | Three items in the Result section, with no connected tools |
| Draft a polite email requesting an assignment extension. Do not send it. | Draft text, with no Gmail operation |
| Schedule a project meeting tomorrow at 3 PM. | Confirm the date and time in your local timezone, then inspect the simulated event receipt |
| Summarize the attached PDF. | Without a file, intake asks for the attachment |

### Use your results

The task page shows progress while the agent works. Search **Task history** by task name or status to return later. Check off individual steps in a generated checklist. Checkmarks stay in this browser on this device. **Copy result** and **Download text** include the current checkmarks. The execution plan tracks agent work separately.

## How a task moves through the system

~~~mermaid
flowchart TD
    A[Next.js chat] --> B[FastAPI intake and extraction]
    B --> C[Build a plan with dependencies]
    C -->|Text only| T[Compose and validate the result]
    C -->|Meeting| M[Confirm time and offset]
    M --> F
    C -->|Application| D[Run ready steps and classify the blocker]
    D -->|Missing detail| E[Save progress and ask a question]
    E -->|User replies| D
    D -->|Real Google action| F[Review and approve]
    F -->|Approved| G[Create draft or calendar event]
    D -->|Demo mode| G
    G --> H[Read back the result and record a receipt]
    H -->|Verified| I[Show result and completion briefing]
    D <--> J[(SQLite task history)]
~~~

The [planner](backend/app/agent/planner.py) builds an application-specific plan. The [execution loop](backend/app/agent/loop.py) uses [stored state](backend/app/db/store.py) to resume work. An application deadline adds a calendar step when the request also mentions scheduling. See the [interactive API reference](http://127.0.0.1:8000/docs) for request formats.

### Audit follow-up

The original planner always built the application graph. The [intake route](backend/app/api/tasks.py) now separates user instructions from attached evidence for routing. The [planner](backend/app/agent/planner.py) selects a bounded tool set. The new [text composer](backend/app/agent/deliverable.py) uses structured Sarvam output in live mode and limited examples offline. The executor checks nonempty, distinct items and supported explicit counts. These checks cannot establish factual accuracy. The [reply endpoint](backend/app/api/approvals.py) commits the answer and step transition together and rejects duplicate replies.

Routing remains rule-based and can misunderstand unfamiliar phrasing or languages. Unsupported offline requests may stop without a result. Multiple file intake, cancellation, general semantic verification and account-based sign-in remain open. The separate review screen still uses its own application workflow.

## Configuration and limits

See [contribution and release procedures](CONTRIBUTING.md) and [security reporting](SECURITY.md). Both web clients open a demo session with `POST /session` before accessing protected routes. Keep the returned cookie in the same browser. Never enable `UNSTUCK_LOCAL_AUTH` on a hosted instance.

| Setting | Purpose |
| --- | --- |
| `DEMO_MODE` | Defaults to `true`. With no Sarvam key, use text, TXT or Markdown. |
| `SARVAM_API_KEY` | Backend only. Required for live models, voice, PDF and image intake. |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REFRESH_TOKEN` | Required for real Google actions with `DEMO_MODE=false`. OAuth scopes are `gmail.compose` and `calendar.events`. |
| `DATABASE_URL` | Defaults to `sqlite:///./unstuck.db` relative to the backend process working directory. |
| `NEXT_PUBLIC_API_URL` | Keep the same-origin default `/api/backend` so downloads and requests share the session cookie. |
| `UNSTUCK_API_ORIGIN` | Next.js proxy target when the browser base is `/api/backend`. Defaults to the local backend on port 8000. |

Keep secrets out of Git and all `NEXT_PUBLIC_*` variables. See [.env.example](.env.example) for backend settings. No endpoint returns credential values. `/api/health` returns only a boolean `live_key_configured` flag.

**Public demo deployment**

| Host | Directory | Build | Start | Environment |
| --- | --- | --- | --- | --- |
| Render (backend) | `backend` | `pip install -r requirements.txt` | `python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT` | `DEMO_MODE=true`, `DATABASE_URL=sqlite:///./unstuck.db`; optional `SARVAM_API_KEY` for live Sarvam models |
| Vercel (frontend) | `frontend` | `npm ci && npm run build` | Next.js default | `NEXT_PUBLIC_API_URL=/api/backend`, `UNSTUCK_API_ORIGIN=https://unstuck-ai-668w.onrender.com` |

Deploy Render first so the Vercel rewrite has the backend URL at build time. Keep both provider keys in the host secret store, never in the repo.

**Optional P1 backend features**

These routes are on the review backend at `https://unstuck-ai-668w.onrender.com`. They do not appear in the Next.js demo flow.

| Feature | Endpoint | Live check (26 Dec 2026) |
| --- | --- | --- |
| Task debt ranking | `GET /api/tasks/debt` | Works: HTTP 200, ranked by `debt_score` |
| Meeting recording | `POST /api/tasks/{task_id}/recording` | Works: HTTP 200 for a WAV file (empty transcript for a tone); HTTP 415 for a text file |
| Workflow compile and list | `POST /api/workflows/compile`, `GET /api/workflows` | Works: HTTP 200, stored and returned |
| Inbox-wide triage | `POST /api/inbox/triage` | Works: HTTP 200, live Prism labels returned |
| Security audit (experimental) | `POST /api/security/audit` | Partial: found standard phrases, but missed "Ignore all previous instructions" and "API key: value" |
| GitHub repo and issue tools (experimental) | No HTTP endpoint | Partial: registered as tools, but no planner step or route calls them |

**Experimental:** the security audit and GitHub tools are incomplete and are not part of the main demo.

**Limitations:** this is a single-instance prototype. The demo uses anonymous sessions. There is no account recovery. Clearing the cookie or switching browser profiles starts a separate workspace. The Render free service sleeps after idle time and can reset its SQLite tasks and uploads on restart. Anonymous sessions are disabled outside demo mode. Email sending is unsupported. If `SARVAM_API_KEY` is set on Render, demo mode still sends task text to Sarvam and can use credits; remove the key for a fully offline demo.

## Five-language demo

Try **कल की टीम प्रस्तुति की तैयारी के लिए तीन कदम हिंदी में लिखें।** in the chat. The [test inputs](backend/tests/live_languages.py) include Tamil, Telugu, Kannada and Malayalam as well. All five written requests passed an initial December 28 check. Repeat runs showed inconsistent counts and scripts, so the backend now validates the script and allows one format correction. Each saved result had three distinct items containing the expected script. This check does not assess fluency.

To repeat the check, run `python backend/tests/live_languages.py` from the repository root or manually dispatch **Live language check** in GitHub Actions. It uses the public deployment and can consume Sarvam credits. Regular CI tests the same prompts offline with a simulated invalid response. See [submission evidence](docs/submission-checklist.md).

## Tests and delivery

Run the backend regression suite from the activated environment.

~~~sh
cd backend
python -m unittest tests.test_workflow tests.test_workflow_safety tests.test_ownership -v
~~~

| Local check | Result |
| --- | --- |
| Backend workflow, safety and ownership suites | 40 tests passed |
| Next.js production build and type checks | Passed |
| [Chromium workflow](frontend/tests/workflow.cjs) at 390 and 1280 pixels | Passed microphone simulation, file intake, blocker recovery, draft download and history navigation |
| [Chromium golden path](frontend/tests/golden-path.cjs) | 5 of 5 runs passed on localhost and on the live Render review screen: upload, plan, blocked, answer, resume, approve, done |
| [Live demo golden path](frontend/tests/live-golden-path.cjs) on unstuck-beta.vercel.app | 5 of 5 runs passed with fictional data: example, plan, blocked, answer, resume, verified draft, download, history |
| Live demo checks | Backend `/health`, Vercel proxy `/api/backend/health`, and both Chromium flows passed on 26 Dec 2026 |
| GitHub Actions CI | Green on commit `46191ba` and the commits before it |
| Live Saaras smoke test | Chromium recorded synthetic speech and the task displayed “Help me apply for a Python internship.” |
| Public deployment check | Backend `/health`, Vercel proxy `/api/backend/health`, and `/api/health` report `demo_mode: true`; no credential values are returned |
| P1 live endpoint check | Debt, recording, workflow compile/list, and inbox triage returned HTTP 200; security audit and GitHub tools are partial as listed above |

The [GitHub Actions workflow](.github/workflows/verify.yml) runs without provider credentials. It also exercises the [review screen](frontend/tests/golden-path.cjs) five times. Successful main builds package the source and compiled frontend as a commit-specific artifact. Packaging does not deploy the app.

To run an extracted artifact, start FastAPI as above, then run `npm ci` and `npm run start -- --hostname 127.0.0.1 --port 3000` in the extracted frontend directory. The packaged UI proxies requests to port 8000.
