import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import store
from app.db.models import Base
from app import workflow
from app.main import app as APP
class Tests(unittest.TestCase):
    def setUp(self):
        self._temp = tempfile.TemporaryDirectory()
        self.temp_path = Path(self._temp.name)
        (self.temp_path / "uploads").mkdir()
        self.engine = create_engine("sqlite://", poolclass=StaticPool,
                                    connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.engine)
        with self.engine.begin() as conn:
            store.migrate(conn)
        self._sessions = patch.object(store, "SessionLocal", sessionmaker(bind=self.engine))
        self._sessions.start()
        self.addCleanup(self._sessions.stop)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self._temp.cleanup)
        for patcher in (patch.object(workflow, "DATA", self.temp_path),
                        patch("app.api.tasks.UPLOAD_DIR", self.temp_path / "uploads")):
            patcher.start()
            self.addCleanup(patcher.stop)
        self._env = patch.dict(os.environ, {
            "UNSTUCK_DATA_DIR": str(self.temp_path),
            "DATABASE_URL": "sqlite:///" + (self.temp_path / "test.db").as_posix(),
            "DEMO_MODE": "true",
            "SARVAM_API_KEY": "",
            "UNSTUCK_LOCAL_AUTH": "true",
        })
        self._env.start()
        self.addCleanup(self._env.stop)
        store.DATABASE_URL = os.environ["DATABASE_URL"]
        store.engine = self.engine

    def test_local_demo_export_and_receipt(self):
        c=TestClient(APP, headers={"X-User-Id": "test-user-a"})
        r=c.post("/api/tasks",json={"text":"Prepare internship application","mode":"demo"}); self.assertEqual(r.status_code,200)
        task=r.json(); self.assertEqual(task["status"],"awaiting_approval")
        path="/api/tasks/"+task["id"]
        self.assertEqual(c.get(path+"/artifact").status_code,409)
        done=c.post(path+"/approve",json={"draft":"Approved draft"}).json()
        self.assertEqual(done["status"],"done")
        self.assertEqual(c.get(path+"/artifact").text,"Approved draft")
        self.assertEqual(c.post(path+"/approve",json={"draft":"Retry"}).json()["receipt"],done["receipt"])
        self.assertIn(task["id"],[t["id"] for t in c.get("/api/tasks").json()])
        self.assertEqual(c.post("/api/tasks",json={"text":"test","mode":"fake"}).status_code,400)
    def test_home_and_health(self):
        c=TestClient(APP, headers={"X-User-Id": "test-user-a"})
        self.assertEqual(c.get("/").status_code,200)
        self.assertEqual(c.get("/api/health").json()["status"],"ok")

    def test_internship_resumes_and_exports_unicode(self):
        import hashlib

        client = TestClient(APP, headers={"X-User-Id": "test-user-a"})
        task = client.post("/api/tasks", json={
            "text": "I need to apply for this internship, but I keep putting it off.\n[role.txt]\nPython required."
        }).json()
        path = "/api/tasks/" + task["id"]
        self.assertEqual(task["status"], "blocked")
        self.assertEqual(client.post(path + "/approve", json={"draft": "Early"}).status_code, 409)
        reopened = TestClient(APP, headers={"X-User-Id": "test-user-a"})
        self.assertEqual(reopened.post(path + "/resume", json={"text": " "}).status_code, 422)
        details = "Python internship. Completed a Python project. Name: अनया."
        ready = reopened.post(path + "/resume", json={"text": details}).json()
        self.assertEqual(ready["status"], "awaiting_approval")
        self.assertIn(details, ready["plan"]["draft"])
        done = reopened.post(path + "/approve", json={"draft": ready["plan"]["draft"]}).json()
        artifact = reopened.get(path + "/artifact").content
        self.assertEqual(artifact.decode("utf-8"), ready["plan"]["draft"])
        self.assertEqual(hashlib.sha256(artifact).hexdigest(), done["receipt"]["sha256"])
        self.assertEqual([entry["event"] for entry in done["history"]],
                         ["resumed", "approved_export_verified"])
        self.assertTrue(reopened.get(path).json()["export_available"])
        (workflow.DATA / (task["id"] + ".txt")).write_bytes(b"changed")
        self.assertFalse(reopened.get(path).json()["export_available"])
        self.assertEqual(reopened.post(path + "/speak").status_code, 409)
        self.assertEqual(reopened.get(path + "/artifact").status_code, 409)

    def test_live_plan_validation_and_language_forwarding(self):
        from unittest.mock import patch

        client = TestClient(APP, headers={"X-User-Id": "test-user-a"})
        draft = {"title": "Application", "steps": ["Review"], "draft": "",
                 "missing": ["Role requirements"]}
        with patch.dict(os.environ, {"SARVAM_API_KEY": "mock"}), \
                patch("app.workflow.sarvam.blocker", return_value={"label": "missing_info", "probability": 0.8}),                 patch("app.workflow.sarvam.plan", return_value=draft) as planner:
            for language in ("hi-IN", "bn-IN", "mr-IN", "gu-IN", "pa-IN", "od-IN", "ta-IN", "te-IN", "kn-IN", "ml-IN"):
                with self.subTest(language=language):
                    result = client.post("/api/tasks", json={
                        "text": "Prepare my application", "language": language, "mode": "live"
                    })
                    self.assertEqual(result.status_code, 200)
                    self.assertEqual(result.json()["status"], "blocked")
                    self.assertEqual(planner.call_args.args[-1], language)
            count = len(client.get("/api/tasks").json())
            planner.return_value = {**draft, "tool": "send_email"}
            result = client.post("/api/tasks", json={"text": "Test", "mode": "live"})
            self.assertEqual(result.status_code, 502)
            self.assertEqual(len(client.get("/api/tasks").json()), count)

    def test_uploads_validate_before_calling_sarvam(self):
        from unittest.mock import patch

        client = TestClient(APP, headers={"X-User-Id": "test-user-a"})
        doc = "/api/ingest/document"
        voice = "/api/ingest/voice"
        with patch("app.workflow.sarvam.document", return_value="Extracted") as document,                 patch("app.workflow.sarvam.transcribe", return_value="Spoken") as transcribe:
            self.assertEqual(client.post(doc, files={
                "file": ("fake.pdf", b"HTML", "application/pdf")
            }).status_code, 415)
            self.assertEqual(client.post(voice, files={
                "file": ("fake.wav", b"HTML", "audio/wav")
            }).status_code, 415)
            self.assertEqual(client.post(voice, files={
                "file": ("empty.wav", b"", "audio/wav")
            }).status_code, 422)
            with patch("app.workflow.UPLOAD_LIMIT", 8):
                self.assertEqual(client.post(doc, files={
                    "file": ("large.pdf", b"%PDF-1234", "application/pdf")
                }).status_code, 413)
            document.assert_not_called()
            transcribe.assert_not_called()

            pdf = b"%PDF-1.4"
            self.assertEqual(client.post(doc, files={
                "file": ("sample.pdf", pdf, "application/pdf")
            }).json(), {"text": "Extracted"})
            document.assert_called_once_with("sample.pdf", pdf, "application/pdf")
            wav = b"RIFF\x24\x00\x00\x00WAVE"
            self.assertEqual(client.post(voice, files={
                "file": ("note.wav", wav, "application/octet-stream")
            }).json(), {"text": "Spoken"})
            transcribe.assert_called_once_with("voice.wav", wav)

    def test_native_text_attachments_skip_ocr(self):
        from unittest.mock import patch

        with patch("app.workflow.sarvam.document") as document:
            client = TestClient(APP, headers={"X-User-Id": "test-user-a"})
            route = "/api/ingest/document"
            message = "Subject: Internship\n\nPython required. संपर्क उपलब्ध है।"
            result = client.post(route, files={
                "file": ("internship.eml", message.encode("utf-8"), "message/rfc822")
            })
            self.assertEqual(result.json(), {"text": "[internship.eml]\n" + message})
            invalid = client.post(route, files={
                "file": ("invalid.txt", b"\xff\xfe", "text/plain")
            })
            self.assertEqual(invalid.status_code, 415)
            document.assert_not_called()

    def test_retry_once_retries_temporary_failures_only(self):
        from app.sarvam.retry import retry_once

        calls = {"count": 0}

        def flaky():
            calls["count"] += 1
            if calls["count"] == 1:
                error = RuntimeError("temporary")
                error.status_code = 503
                raise error
            return "ok"

        self.assertEqual(retry_once(flaky), "ok")
        self.assertEqual(calls["count"], 2)

        calls["count"] = 0

        def permanent():
            calls["count"] += 1
            error = RuntimeError("bad")
            error.status_code = 400
            raise error

        with self.assertRaises(RuntimeError):
            retry_once(permanent)
        self.assertEqual(calls["count"], 1)

    def test_live_intake_retries_temporary_failure_and_reports_retry(self):
        from unittest.mock import patch

        client = TestClient(APP, headers={"X-User-Id": "test-user-a"})
        with patch.dict(os.environ, {"SARVAM_API_KEY": "mock"}), \
                patch("app.agent.ingest.ingest_file") as ingest, \
                patch("app.agent.extract.extract", return_value={"goal": "Test"}):
            error = RuntimeError("provider detail must stay private")
            error.status_code = 503
            ingest.side_effect = error
            result = client.post("/tasks", data={"text": "Apply for internship"}, files={
                "file": ("brief.pdf", b"%PDF-1.4", "application/pdf")
            })
            self.assertEqual(result.status_code, 502)
            self.assertIn("Please try again", result.text)
            self.assertNotIn("provider detail", result.text)
            self.assertEqual(ingest.call_count, 2)

    def test_live_unavailability_is_actionable_and_preserves_state(self):
        from unittest.mock import patch

        client = TestClient(APP, headers={"X-User-Id": "test-user-a"})
        request = {"text": "Prepare application", "mode": "live"}
        count = len(client.get("/api/tasks").json())
        with patch.dict(os.environ, {"SARVAM_API_KEY": ""}):
            self.assertEqual(client.post("/api/tasks", json=request).status_code, 503)
        with patch.dict(os.environ, {"SARVAM_API_KEY": "mock"}),                 patch("app.workflow.sarvam.blocker") as blocker:
            for status in (429, 503):
                error = RuntimeError("provider detail must stay private")
                error.status_code = status
                blocker.side_effect = error
                result = client.post("/api/tasks", json=request)
                self.assertEqual(result.status_code, status)
                self.assertNotIn("provider detail", result.text)
        self.assertEqual(len(client.get("/api/tasks").json()), count)

    def test_email_export_requires_approval_and_verifies_mime_bytes(self):
        from email import policy
        from email.parser import BytesParser
        import hashlib

        client = TestClient(APP, headers={"X-User-Id": "test-user-a"})
        task = client.post("/api/tasks", json={"text": "Prepare an email"}).json()
        path = "/api/tasks/" + task["id"]
        self.assertEqual(client.get(path + "/artifact").status_code, 409)
        draft = {"draft": "Thank you for your consideration.",
                 "email_subject": "Internship\r\nBcc: test@example.invalid"}
        self.assertEqual(client.post(path + "/approve", json=draft).status_code, 422)
        draft["email_subject"] = "Internship application"
        approved = client.post(path + "/approve", json=draft).json()
        response = client.get(path + "/artifact")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "message/rfc822")
        self.assertIn(".eml", response.headers["content-disposition"])
        self.assertEqual(hashlib.sha256(response.content).hexdigest(), approved["receipt"]["sha256"])
        message = BytesParser(policy=policy.default).parsebytes(response.content)
        self.assertEqual(message["Subject"], draft["email_subject"])
        self.assertIsNone(message["To"])
        self.assertEqual(message.get_content().strip(), draft["draft"])

    def test_hindi_and_hinglish_live_inputs_forward_original_text(self):
        from unittest.mock import patch

        client = TestClient(APP, headers={"X-User-Id": "test-user-a"})
        plan = {"title": "आवेदन", "steps": ["समीक्षा करें"], "draft": "", "missing": ["विवरण"]}
        with patch.dict(os.environ, {"SARVAM_API_KEY": "mock"}), \
                patch("app.workflow.sarvam.blocker", return_value={"label": "missing_info", "probability": 0.9}) as blocker, \
                patch("app.workflow.sarvam.plan", return_value=plan) as planner:
            for text in ("मुझे इंटर्नशिप के लिए आवेदन करना है।",
                         "Mujhe internship ke liye apply karna hai, but I keep delaying it."):
                with self.subTest(text=text):
                    result = client.post("/api/tasks", json={"text": text, "language": "hi-IN", "mode": "live"})
                    self.assertEqual(result.status_code, 200)
                    task = result.json()
                    self.assertEqual(task["status"], "blocked")
                    self.assertEqual(task["input"], text)
                    self.assertEqual(task["language"], "hi-IN")
                    self.assertEqual(blocker.call_args.args[0], text)
                    self.assertIn(text, planner.call_args.args[0])
                    self.assertEqual(planner.call_args.args[-1], "hi-IN")
