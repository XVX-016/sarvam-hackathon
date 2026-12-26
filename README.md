# Unstuck

Drop in something you have been avoiding. Unstuck finds what is blocking it, does the work it can, and asks you only for what it cannot decide.

Hackathon: Sarvam Year-End Hackathon, Stop Procrastinating track. Deadline 29 Dec 2026.

## Status
The local task intake, recovery, approval and verified export workflow is available through the FastAPI app.

## Structure
See the plan document. Backend: FastAPI + SQLite. Frontend: Next.js.

## Setup
Install backend dependencies with `python -m pip install -r backend/requirements.txt`.

## Local workflow demo

From the repository root, start `backend/app/main.py` through Uvicorn:

```sh
python -m uvicorn app.main:app --app-dir backend
```

Open http://127.0.0.1:8000 and choose **Load internship example**. Start the task, add the missing details, review the draft and approve the verified local export. The built-in workspace serves the workflow while the Next.js scaffold remains available for frontend development.

Set `SARVAM_API_KEY` in the server environment for live mode, or copy `.env.example` to `.env`, populate the key and add `--env-file .env` to the Uvicorn command. Set `UNSTUCK_DATA_DIR` to choose where task records and exports are stored. Use synthetic input and keep this unauthenticated workspace on localhost.

```sh
cd backend
python -m unittest tests.test_workflow -v
```

See the [build log](docs/build-log.md) for live Sarvam checks and the [submission checklist](docs/submission-checklist.md) for evidence still needed.

## Approval-gated email draft

Enter an optional email subject during review to export an `.eml` file. Leave it blank for a plain-text draft. Both formats require approval and return a receipt for the exact saved bytes. The email draft omits recipients and stays local.
