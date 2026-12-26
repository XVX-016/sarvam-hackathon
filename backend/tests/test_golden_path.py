#!/usr/bin/env python3
"""Repeatable DEMO_MODE=true golden-path check.

Runs: job post -> blocked on one question -> answer -> Gmail draft -> verify -> audio summary.

Run from the repo root or backend/:
    python backend/tests/test_golden_path.py
    cd backend && python tests/test_golden_path.py
"""

import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

if not os.environ.get("SARVAM_API_KEY"):
    raise SystemExit("SARVAM_API_KEY is missing. Add it to .env first.")

# Force demo tools (mock Gmail/Calendar) and an isolated database for this run.
os.environ["DEMO_MODE"] = "true"
os.environ["UNSTUCK_LOCAL_AUTH"] = "true"
TEST_USER = "test-user-a"
TMP_DIR = tempfile.mkdtemp(prefix="unstuck_golden_")
os.environ["DATABASE_URL"] = "sqlite:///" + (Path(TMP_DIR) / "golden.db").as_posix()

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402
from app.db import store  # noqa: E402
from app.tools import mock_store  # noqa: E402

FACTS = {
    "name": ("Priya Sharma", "resume"),
    "email": ("priya.sharma@example.com", "resume"),
    "phone": ("+91 98765 43210", "resume"),
    "location": ("Bengaluru, India", "resume"),
    "skills": ("Python, JavaScript, SQL, FastAPI, React, Flask, Git, Docker, Linux, scikit-learn, PyTorch", "resume"),
    "projects": ("Campus Events API, Hindi Sentiment Classifier, Expense Tracker CLI", "resume"),
    "availability": ("Available from July 2027, 20 hrs/week during semester", "resume"),
}

JOB_POST = ROOT / "samples" / "job1_backend_intern.md"
ANSWER = "https://github.com/priya-sharma-example/campus-events. Available 20 hrs/week from July 2027."


def _check(condition, label):
    if not condition:
        raise AssertionError(label)
    print("PASS:", label)


def main():
    mock_store.gmail_drafts.clear()
    mock_store.calendar_events.clear()
    created_files = []
    try:
        with TestClient(app, headers={"X-User-Id": TEST_USER}) as client:
            health = client.get("/health")
            _check(health.status_code == 200 and health.json().get("status") == "ok", "/health is ok")
            for key, (value, source) in FACTS.items():
                store.save_fact(key, value, source, TEST_USER)

            resp = client.post("/tasks", data={"text": JOB_POST.read_text(encoding="utf-8")})
            _check(resp.status_code == 200, "POST /tasks accepts the job post")
            body = resp.json()
            task_id = body.get("task_id")
            _check(bool(task_id), "task id returned")
            print("TASK:", task_id)

            first = client.post(f"/tasks/{task_id}/run")
            _check(first.status_code == 200, "run endpoint returns 200")
            task = first.json()
            _check(task.get("status") == "blocked", f"task is blocked on a question (got {task.get('status')})")
            blocker = next((b for b in task.get("blockers", []) if not b.get("resolved_at")), None)
            _check(blocker is not None, "one open blocker exists")
            print("QUESTION:", blocker.get("question"))
            steps = {s["tool"]: s for s in task.get("steps", [])}
            _check(steps["ask_user"]["status"] == "blocked", "ask_user step is blocked")
            _check(steps["create_gmail_draft"]["status"] == "pending", "Gmail draft waits for the answer")
            _check(steps["create_calendar_event"]["status"] == "done", "calendar event is created while blocked")

            resumed = client.post(f"/blockers/{blocker['id']}/answer", data={"answer": ANSWER})
            _check(resumed.status_code == 200, "answer endpoint returns 200")
            rbody = resumed.json()
            _check(rbody.get("status") == "resumed", "blocker answer resumes the task")
            task = rbody.get("task") or {}
            _check(task.get("status") == "done", f"task finishes after the answer (got {task.get('status')})")
            steps = {s["tool"]: s for s in task.get("steps", [])}

            draft_step = steps.get("create_gmail_draft", {})
            _check(draft_step.get("status") == "done", "create_gmail_draft step is done")
            draft_id = (draft_step.get("result") or {}).get("draft_id")
            _check(bool(draft_id), "Gmail draft id returned")
            draft = mock_store.get_gmail_draft(draft_id)
            _check(draft is not None, "mock Gmail holds the draft")
            _check(draft.get("to") == FACTS["email"][0], "draft uses the stored email")
            attachment_str = draft.get("attachment_path") or ""
            _check(bool(attachment_str), "tailored resume path recorded")
            attachment = Path(attachment_str)
            _check(attachment.exists() and attachment.stat().st_size > 0, "tailored resume is attached")
            created_files.append(attachment)

            verify_step = steps.get("verify", {})
            _check(verify_step.get("status") == "done", "verify step is done")
            _check((verify_step.get("result") or {}).get("verified") is True, "verify read the draft back")

            speak_step = steps.get("speak_summary", {})
            _check(speak_step.get("status") == "done", "speak_summary step is done")
            audio_str = (speak_step.get("result") or {}).get("audio_path") or ""
            _check(bool(audio_str), "audio summary path recorded")
            audio_path = Path(audio_str)
            _check(audio_path.exists() and audio_path.stat().st_size > 0, "audio summary file exists")
            created_files.append(audio_path)

            _check((steps.get("create_calendar_event") or {}).get("status") == "done", "calendar event step is done")

        print("GOLDEN PATH OK")
    finally:
        for path in created_files:
            try:
                path.unlink()
            except OSError:
                pass
        store.engine.dispose()
        shutil.rmtree(TMP_DIR, ignore_errors=True)


def test_golden_path():
    main()


if __name__ == "__main__":
    try:
        main()
    except AssertionError as exc:
        print("FAIL:", exc, file=sys.stderr)
        raise SystemExit(1)
