"""Ownership tests: user B must not read, change or delete user A's data.

Uses the local stub sign-in (X-User-Id header) with test-user-a and test-user-b.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import auth
from app.db import store
from app.db.models import Base
from app.main import app
from app import workflow

USER_A = "test-user-a"
USER_B = "test-user-b"
A_HEADERS = {"X-User-Id": USER_A}
B_HEADERS = {"X-User-Id": USER_B}


class OwnershipTests(unittest.TestCase):
    def setUp(self):
        self.local_auth = patch.dict(os.environ, {
            "UNSTUCK_LOCAL_AUTH": "true",
            "DEMO_MODE": "true",
            "SARVAM_API_KEY": "",
        })
        self.local_auth.start()
        self.addCleanup(self.local_auth.stop)

        self.engine = create_engine("sqlite://", poolclass=StaticPool,
                                    connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.engine)
        sessions = patch.object(store, "SessionLocal", sessionmaker(bind=self.engine))
        sessions.start()
        self.addCleanup(sessions.stop)
        self.addCleanup(self.engine.dispose)

        self.data_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.data_dir.cleanup)
        data = Path(self.data_dir.name)
        for patcher in (patch.object(workflow, "DATA", data),
                        patch("app.api.tasks.UPLOAD_DIR", data / "uploads")):
            patcher.start()
            self.addCleanup(patcher.stop)
        (data / "uploads").mkdir()

        self.a = TestClient(app, headers=A_HEADERS)
        self.b = TestClient(app, headers=B_HEADERS)

    def _blocked_task(self, client):
        with patch("app.agent.extract.extract", return_value={"goal": "Apply", "deadline": None, "missing": ["Date"]}):
            created = client.post("/tasks", data={"text": "Apply for a Python internship"},
                                  files={"file": ("brief.md", b"Python required.", "text/markdown")})
        self.assertEqual(created.status_code, 200)
        task_id = created.json()["task_id"]
        task = client.post(f"/tasks/{task_id}/run").json()
        self.assertEqual(task["status"], "blocked")
        blocker = next(b for b in task["blockers"] if not b["resolved_at"])
        return task_id, blocker["id"]

    def test_routes_reject_missing_flag_or_unknown_user(self):
        # No local flag: even a valid test user is rejected.
        with patch.dict(os.environ, {"UNSTUCK_LOCAL_AUTH": "false"}):
            for method, path in (("get", "/tasks"), ("get", "/api/tasks"), ("post", "/api/security/audit")):
                with self.subTest(path=path):
                    r = getattr(self.a, method)(path, **({"json": {"text": "x"}} if method == "post" else {}))
                    self.assertEqual(r.status_code, 401)
        for headers in ({}, {"X-User-Id": "someone-else"}):
            with self.subTest(headers=headers):
                self.assertEqual(TestClient(app, headers=headers).get("/tasks").status_code, 401)
                self.assertEqual(TestClient(app, headers=headers).get("/api/tasks").status_code, 401)

    def test_demo_browser_sessions_are_separate(self):
        with patch.dict(os.environ, {"UNSTUCK_LOCAL_AUTH": "false"}):
            first, second = (TestClient(app, base_url="https://testserver") for _ in range(2))
            for client in (first, second):
                response = client.post("/session")
                self.assertIn("HttpOnly", response.headers["set-cookie"])
                self.assertEqual(response.headers["cache-control"], "no-store")
            created = first.post("/tasks", data={"text": "Plan my student assignment."}).json()
            path = "/tasks/" + created["task_id"]
            first.post("/session")
            self.assertEqual(first.get(path).status_code, 200)
            self.assertEqual(second.get(path, headers=A_HEADERS).status_code, 404)
            self.assertEqual(second.post(path + "/run").status_code, 404)
            self.assertEqual(second.get("/tasks").json(), [])
            with patch.dict(os.environ, {"DEMO_MODE": "false"}):
                self.assertEqual(first.post("/session").status_code, 401)
                self.assertEqual(first.get(path).status_code, 401)

    def test_other_user_cannot_read_or_change_task(self):
        task_id, blocker_id = self._blocked_task(self.a)
        path = f"/tasks/{task_id}"

        # B cannot list or read A's task, its files or its events.
        self.assertNotIn(task_id, [t["id"] for t in self.b.get("/tasks").json()])
        self.assertIn(task_id, [t["id"] for t in self.a.get("/tasks").json()])
        for suffix in ("", "/draft", "/summary", "/events"):
            with self.subTest(suffix=suffix):
                self.assertEqual(self.b.get(path + suffix).status_code, 404)

        # B cannot run A's task, answer A's blocker or delete anything.
        self.assertEqual(self.b.post(path + "/run").status_code, 404)
        self.assertEqual(self.b.post(f"/blockers/{blocker_id}/answer",
                                     data={"answer": "I built a Python project."}).status_code, 404)
        still_blocked = self.a.get(path).json()
        blocker = next(b for b in still_blocked["blockers"] if b["id"] == blocker_id)
        self.assertIsNone(blocker["resolved_at"])
        self.assertEqual(still_blocked["status"], "blocked")

        # B cannot delete A's task or fact at the store layer.
        self.assertFalse(store.delete_task(task_id, USER_B))
        self.assertTrue(store.get_task(task_id, USER_A))
        self.assertTrue(Path(still_blocked["source_file"]).is_file())

        # A can still read and delete its own task, and the uploaded file goes with it.
        self.assertIsNotNone(self.a.get(path).json()["blockers"])
        self.assertTrue(store.delete_task(task_id, USER_A))
        self.assertIsNone(store.get_task(task_id, USER_A))
        self.assertFalse(Path(still_blocked["source_file"]).exists())

    def test_other_user_cannot_approve_step(self):
        task_id = store.create_task("Calendar review", USER_A, deadline="2027-01-02")
        store.add_step(task_id, tool="create_calendar_event", args={}, depends_on=[], risk="high")
        step_id = store.get_task(task_id, USER_A)["steps"][0]["id"]
        self.assertEqual(self.a.post(f"/tasks/{task_id}/run").json()["status"], "awaiting_approval")

        with patch("app.agent.loop.execute", return_value={"event_id": "demo"}) as execute:
            self.assertEqual(self.b.post(f"/steps/{step_id}/approve").status_code, 404)
            execute.assert_not_called()
            self.assertEqual(self.a.get(f"/tasks/{task_id}").json()["steps"][0]["status"], "awaiting_approval")
            approved = self.a.post(f"/steps/{step_id}/approve")
            self.assertEqual(approved.status_code, 200)
            self.assertEqual(approved.json()["task"]["status"], "done")

    def test_facts_are_per_user_and_drafts_use_owner_facts(self):
        store.save_fact("email", "a@example.com", "resume", USER_A)
        store.save_fact("email", "b@example.com", "resume", USER_B)
        self.assertEqual(store.get_facts(USER_A)["email"]["value"], "a@example.com")
        self.assertEqual(store.get_facts(USER_B)["email"]["value"], "b@example.com")
        self.assertTrue(store.delete_fact("email", USER_B))
        self.assertEqual(store.get_facts(USER_B), {})
        self.assertEqual(store.get_facts(USER_A)["email"]["value"], "a@example.com")
        store.save_fact("email", "b@example.com", "resume", USER_B)

        with patch.dict(os.environ, {"DEMO_MODE": "true", "SARVAM_API_KEY": ""}):
            created = self.b.post("/tasks", data={"text": "Apply for a Python internship"}).json()
            task_id = created["task_id"]
            blocked = self.b.post(f"/tasks/{task_id}/run").json()
            blocker_id = blocked["blockers"][0]["id"]
            task = self.b.post(f"/blockers/{blocker_id}/answer", data={"answer": "I built a Python project."}).json()["task"]
            draft = next(step for step in task["steps"] if step["tool"] == "create_gmail_draft")
            self.assertEqual(draft["args"]["to"], "b@example.com")
            self.assertNotEqual(draft["args"]["to"], "a@example.com")

    def test_other_user_cannot_read_audio_summary(self):
        task_id = store.create_task("Voice briefing", USER_A)
        step_id = store.add_step(task_id, tool="speak_summary")
        audio = Path(self.data_dir.name) / "audio"
        audio.mkdir()
        (audio / f"summary_{task_id}.wav").write_bytes(b"RIFF-test-audio")
        store.update_step(step_id, status="done", result={"audio_path": "ignored"})
        self.assertEqual(self.a.get(f"/tasks/{task_id}/summary").content, b"RIFF-test-audio")
        self.assertEqual(self.b.get(f"/tasks/{task_id}/summary").status_code, 404)

    def test_workflow_routes_are_owned(self):
        with patch.dict(os.environ, {"DEMO_MODE": "true", "SARVAM_API_KEY": ""}):
            created = self.a.post("/api/tasks", json={"text": "Prepare internship application"})
            self.assertEqual(created.status_code, 200)
            task = created.json()
            task_id = task["id"]
            self.assertEqual(task["user_id"], USER_A)

            self.assertNotIn(task_id, [t["id"] for t in self.b.get("/api/tasks").json()])
            self.assertNotIn(task_id, [t["id"] for t in self.b.get("/api/tasks/debt").json()])
            self.assertIn(task_id, [t["id"] for t in self.a.get("/api/tasks").json()])
            self.assertEqual(self.b.get(f"/api/tasks/{task_id}").status_code, 404)
            self.assertEqual(self.b.post(f"/api/tasks/{task_id}/approve",
                                         json={"draft": "Injected draft"}).status_code, 404)
            self.assertEqual(self.b.post(f"/api/tasks/{task_id}/resume",
                                         json={"text": "Injected details"}).status_code, 404)
            self.assertEqual(self.b.get(f"/api/tasks/{task_id}/artifact").status_code, 404)
            self.assertEqual(self.b.post(f"/api/tasks/{task_id}/speak").status_code, 404)
            self.assertEqual(self.b.post(f"/api/tasks/{task_id}/recording",
                                         files={"file": ("m.wav", b"RIFF\x24\x00\x00\x00WAVE", "audio/wav")}).status_code, 404)
            self.assertEqual(self.b.post("/api/workflows/compile", json={"task_id": task_id}).status_code, 404)
            self.assertEqual(self.a.get(f"/api/tasks/{task_id}").json()["status"], "awaiting_approval")

            compiled = self.a.post("/api/workflows/compile", json={"task_id": task_id})
            self.assertEqual(compiled.status_code, 200)
            workflow_id = compiled.json()["id"]
            self.assertNotIn(workflow_id, [w["id"] for w in self.b.get("/api/workflows").json()])
            self.assertIn(workflow_id, [w["id"] for w in self.a.get("/api/workflows").json()])
            self.assertFalse(workflow.delete_workflow(workflow_id, USER_B))
            self.assertEqual(len(self.a.get("/api/workflows").json()), 1)
            self.assertTrue(workflow.delete_workflow(workflow_id, USER_A))

            done = self.a.post(f"/api/tasks/{task_id}/approve", json={"draft": "Final draft"})
            self.assertEqual(done.status_code, 200)
            self.assertEqual(done.json()["status"], "done")
            self.assertEqual(self.a.get(f"/api/tasks/{task_id}/artifact").text, "Final draft")
            self.assertEqual(self.b.get(f"/api/tasks/{task_id}/artifact").status_code, 404)

    def test_old_database_rows_become_legacy_owned(self):
        import sqlite3
        db_path = Path(self.data_dir.name) / "old.db"
        conn = sqlite3.connect(db_path)
        conn.executescript("""
            CREATE TABLE tasks (id VARCHAR PRIMARY KEY, goal TEXT NOT NULL, deadline VARCHAR, status VARCHAR,
                consequence INTEGER, source_file VARCHAR, created_at DATETIME, updated_at DATETIME);
            CREATE TABLE blockers (id VARCHAR PRIMARY KEY, task_id VARCHAR NOT NULL, step_id VARCHAR, type VARCHAR NOT NULL,
                question TEXT NOT NULL, answer TEXT, resolved_at DATETIME, created_at DATETIME);
            CREATE TABLE facts (key VARCHAR PRIMARY KEY, value TEXT NOT NULL, source TEXT NOT NULL, created_at DATETIME);
            INSERT INTO tasks (id, goal, status) VALUES ('old-task', 'Old goal', 'new');
            INSERT INTO blockers (id, task_id, type, question) VALUES ('old-blocker', 'old-task', 'missing_info', 'Q?');
            INSERT INTO facts (key, value, source) VALUES ('email', 'old@example.com', 'resume');
        """)
        conn.commit()
        conn.close()

        old_engine = create_engine(f"sqlite:///{db_path.as_posix()}")
        with old_engine.begin() as sql:
            store.migrate(sql)
            self.assertIn("user_id", {c["name"] for c in inspect(sql).get_columns("facts")})
            self.assertEqual(sql.execute(text("SELECT user_id FROM tasks WHERE id='old-task'")).scalar(), "legacy")
            self.assertEqual(sql.execute(text("SELECT user_id FROM blockers WHERE id='old-blocker'")).scalar(), "legacy")
            self.assertEqual(sql.execute(text("SELECT user_id FROM facts WHERE key='email'")).scalar(), "legacy")
            # A real user can now keep the same fact key.
            sql.execute(text("INSERT INTO facts (user_id, key, value, source) VALUES (:u, 'email', 'new@example.com', 'resume')"),
                        {"u": USER_A})
            self.assertEqual(sql.execute(text("SELECT count(*) FROM facts WHERE key='email'")).scalar(), 2)
        old_engine.dispose()


if __name__ == "__main__":
    unittest.main()
