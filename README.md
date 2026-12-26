# Unstuck

**Turn a stalled internship application into a draft you can review.**

A reminder can tell you when to apply. Unstuck reads the job description, asks for the project or qualification missing from your application, and uses your answer to prepare an email draft. You can leave a task unfinished and reopen it from **Task history**.

Built by **byte_me** for the Sarvam AI Year-End Hackathon 2026 · Stop Procrastinating track.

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

<img align="right" width="215" src="docs/reply.png" alt="Mobile task conversation asking which project to include">

1. Choose **Load internship example**. Review the fictional Northstar Labs brief and its deadline seven days from today. You can remove the brief to attach your own.
2. Press **Enter** or click the arrow to start. Use **Shift+Enter** for a new line.
3. When Unstuck asks which project to include, enter “I built a Python API that helped my lab clean survey data.” Select **Answer & resume**.
4. Open the execution plan. Check the separate mock calendar and draft receipts, then select **Download email draft**. Check that your project is mentioned.
5. Open **Task history** from either screen to revisit a task. Press **Esc** to close the sidebar.

The demo verifies a draft in the mock store. **No email is sent.** Use fictional details when testing.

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

## How a task moves through the system

~~~mermaid
flowchart TD
    A[Next.js chat] --> B[FastAPI intake and extraction]
    B --> C[Build a plan with dependencies]
    C --> D[Run ready steps and classify the blocker]
    D -->|Missing detail| E[Save progress and ask a question]
    E -->|User replies| D
    D -->|Real Google action| F[Review and approve]
    F -->|Approved| G[Create draft or calendar event]
    D -->|Demo mode| G
    G --> H[Read back the result and record a receipt]
    H -->|Verified| I[Show result and completion briefing]
    D <--> J[(SQLite task history)]
~~~

The [planner](backend/app/agent/planner.py) builds an application-specific plan. The [execution loop](backend/app/agent/loop.py) uses [stored state](backend/app/db/store.py) to resume work. An extracted deadline can add a calendar step. See the [interactive API reference](http://127.0.0.1:8000/docs) for request formats.

## Configuration and limits

| Setting | Purpose |
| --- | --- |
| `DEMO_MODE` | Defaults to `true`. With no Sarvam key, use text, TXT or Markdown. |
| `SARVAM_API_KEY` | Backend only. Required for live models, voice, PDF and image intake. |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REFRESH_TOKEN` | Required for real Google actions with `DEMO_MODE=false`. OAuth scopes are `gmail.compose` and `calendar.events`. |
| `DATABASE_URL` | Defaults to `sqlite:///./unstuck.db` relative to the backend process working directory. |
| `NEXT_PUBLIC_API_URL` | Browser API base. Defaults to `http://127.0.0.1:8000`. Set before starting or building Next.js. |
| `UNSTUCK_API_ORIGIN` | Next.js proxy target when the browser base is `/api/backend`. Defaults to the local backend on port 8000. |

Keep secrets out of Git and all `NEXT_PUBLIC_*` variables. See [.env.example](.env.example) for backend settings.

This is a single-instance prototype. Task history and saved facts are shared. Use a private environment until authentication and per-user isolation are in place. Real Google mode can create drafts and calendar events after approval. Email sending is unsupported. No public deployment is verified.

## Tests and delivery

Run the backend regression suite from the activated environment.

~~~sh
cd backend
python -m unittest tests.test_workflow tests.test_workflow_safety -v
~~~

| Local check | Result |
| --- | --- |
| Backend workflow and safety suite | 26 tests passed |
| Next.js production build and type checks | Passed |
| [Chromium workflow](frontend/tests/workflow.cjs) at 390 and 1280 pixels | Passed microphone simulation, file intake, blocker recovery, draft download and history navigation |
| Live Saaras smoke test | Chromium recorded synthetic speech and the task displayed “Help me apply for a Python internship.” |

The [GitHub Actions workflow](.github/workflows/verify.yml) runs without provider credentials. It also exercises the [review screen](frontend/tests/golden-path.cjs) five times. Successful main builds package the source and compiled frontend as a commit-specific artifact. Packaging does not deploy the app.

To run an extracted artifact, start FastAPI as above, then run `npm ci` and `npm run start -- --hostname 127.0.0.1 --port 3000` in the extracted frontend directory. The packaged UI proxies requests to port 8000.
