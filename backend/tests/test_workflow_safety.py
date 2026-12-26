import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.agent.extract import extract as extract_task
from app.db import store
from app.db.models import Base
from app.main import app


class WorkflowSafetyTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", poolclass=StaticPool,
                                    connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.engine)
        sessions = patch.object(store, "SessionLocal", sessionmaker(bind=self.engine))
        sessions.start()
        self.addCleanup(sessions.stop)
        self.addCleanup(self.engine.dispose)
        extraction = patch("app.agent.extract.extract", return_value={"goal": "Test"})
        extraction.start()
        self.addCleanup(extraction.stop)
        self.client = TestClient(app)

    def test_approval_executes_one_time(self):
        task_id = store.create_task("Calendar review", deadline="2027-01-02")
        store.add_step(task_id, tool="create_calendar_event", args={}, depends_on=[], risk="high")
        step_id = store.get_task(task_id)["steps"][0]["id"]
        with patch("app.agent.loop.execute", return_value={"event_id": "demo"}) as execute:
            waiting = self.client.post(f"/tasks/{task_id}/run").json()
            self.assertEqual(waiting["status"], "awaiting_approval")
            execute.assert_not_called()
            self.assertEqual(waiting["steps"][0]["args"]["start"], "2027-01-02")
            approved = self.client.post(f"/steps/{step_id}/approve")
            self.assertEqual(approved.status_code, 200)
            self.assertEqual(approved.json()["task"]["status"], "done")
            self.assertEqual(self.client.post(f"/steps/{step_id}/approve").status_code, 409)
            execute.assert_called_once()

    def test_failed_verification_does_not_complete_task(self):
        task_id = store.create_task("Verify export")
        store.add_step(task_id, tool="verify", args={}, depends_on=[], risk="low")
        with patch("app.agent.loop.execute", return_value={"verified": False}) as execute:
            task = self.client.post(f"/tasks/{task_id}/run").json()
            self.assertEqual(task["status"], "blocked")
            self.assertEqual(execute.call_count, 3)

    def test_uploads_rejected_before_provider_calls(self):
        with patch("app.agent.ingest.ingest_file") as ingest:
            self.assertEqual(self.client.post("/tasks", files={
                "file": ("unknown.exe", b"x", "application/octet-stream")
            }).status_code, 415)
            self.assertEqual(self.client.post("/tasks", files={
                "file": ("brief.md", b"", "text/plain")
            }).status_code, 422)
            ingest.assert_not_called()

    def test_calendar_dates_are_explicit_and_valid(self):
        from app.tools.calendar import event_times

        self.assertEqual(event_times("2027-01-02"),
                         ({"date": "2027-01-02"}, {"date": "2027-01-03"}))
        self.assertEqual(event_times("2027-01-02T10:00:00+05:30")[1],
                         {"dateTime": "2027-01-02T10:30:00+05:30"})
        for invalid in ("", "next week", "2027-01-02T10:00:00"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                event_times(invalid)

    def test_offline_demo_runs_through_verified_draft(self):
        with patch.dict("os.environ", {"DEMO_MODE": "true", "SARVAM_API_KEY": ""}):
            created = self.client.post("/tasks", data={"text": "Apply for a Python internship"})
            self.assertEqual(created.status_code, 200)
            task_id = created.json()["task_id"]
            task = self.client.post(f"/tasks/{task_id}/run").json()
            self.assertEqual(task["status"], "blocked")
            blocker = task["blockers"][0]["id"]
            resumed = self.client.post(f"/blockers/{blocker}/answer", data={
                "answer": "I built a Python course project."
            }).json()["task"]
            self.assertEqual(resumed["status"], "done")
            self.assertTrue(any(step["result"].get("verified") for step in resumed["steps"] if step["result"]))
            self.assertTrue(any("Python course project" in step["result"].get("resume_text", "")
                                for step in resumed["steps"] if step["result"]))

    def test_voice_and_document_evidence_persists_without_second_ingestion(self):
        with patch("app.api.tasks.offline_demo", return_value=False), \
                patch("app.agent.ingest.ingest_file", side_effect=[
                    {"type": "text", "text": "Python required."},
                    {"type": "audio", "text": "Please prepare my application."},
                ]) as ingest:
            response = self.client.post("/tasks", data={"text": "Internship application"}, files={
                "file": ("brief.md", b"Python required.", "text/plain"),
                "audio": ("voice.webm", b"synthetic audio", "audio/webm"),
            })
            self.assertEqual(response.status_code, 200)
            task = self.client.get("/tasks/" + response.json()["task_id"]).json()
            evidence = {step["tool"]: step for step in task["steps"]}
            self.assertEqual(evidence["parse_document"]["result"]["text"], "Python required.")
            self.assertEqual(evidence["transcribe_audio"]["result"]["transcript"], "Please prepare my application.")
            with patch.dict("os.environ", {"DEMO_MODE": "true", "SARVAM_API_KEY": ""}):
                self.client.post("/tasks/" + task["id"] + "/run")
            self.assertEqual(ingest.call_count, 2)

    def test_draft_download_is_available_only_after_verification(self):
        from email import policy
        from email.parser import BytesParser

        with patch.dict("os.environ", {"DEMO_MODE": "true", "SARVAM_API_KEY": ""}):
            created = self.client.post("/tasks", data={"text": "Apply for a Python internship"}).json()
            task_id = created["task_id"]
            download = f"/tasks/{task_id}/draft"
            self.assertEqual(self.client.get(download).status_code, 404)
            blocked = self.client.post(f"/tasks/{task_id}/run").json()
            blocker = blocked["blockers"][0]["id"]
            self.client.post(f"/blockers/{blocker}/answer", data={"answer": "I built a Python project."})
            response = self.client.get(download)
            self.assertEqual(response.status_code, 200)
            message = BytesParser(policy=policy.default).parsebytes(response.content)
            self.assertIn("I built a Python project.", message.get_content())
            self.assertIsNone(message["To"])
            self.assertEqual(self.client.get(f"/tasks/{task_id}/summary").status_code, 404)

    def test_voice_briefing_serves_task_owned_audio(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        task_id = store.create_task("Voice briefing")
        step_id = store.add_step(task_id, tool="speak_summary")
        endpoint = f"/tasks/{task_id}/summary"
        with TemporaryDirectory() as directory:
            root = Path(directory)
            audio = root / "audio"
            audio.mkdir()
            expected = b"RIFF-test-audio"
            (audio / f"summary_{task_id}.wav").write_bytes(expected)
            with patch("app.api.tasks.UPLOAD_DIR", root / "uploads"):
                self.assertEqual(self.client.get(endpoint).status_code, 404)
                store.update_step(step_id, status="done", result={"audio_path": "ignored"})
                response = self.client.get(endpoint)
                self.assertEqual(response.headers["content-type"], "audio/wav")
                self.assertEqual(response.content, expected)

    def test_vision_preserves_page_evidence_for_task_review(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace
        from app.agent.ingest import ingest_file

        with TemporaryDirectory() as directory, patch("app.sarvam.vision.client") as client, \
                patch("app.sarvam.vision.CACHE_DIR", Path(directory)):
            source = Path(directory) / "brief.png"
            source.write_bytes(b"synthetic fixture")
            provider = client.return_value.doc_ai
            provider.parse.return_value.job_id = "job-123"
            provider.get_status.return_value.status = "completed"
            provider.get_results.return_value.documents = [
                SimpleNamespace(pages=[SimpleNamespace(page_num=1,
                    blocks=[SimpleNamespace(text="Python is required.")])])
            ]
            output = ingest_file(source)
            self.assertEqual(output, {"type": "document", "text": "[Page 1]\nPython is required.",
                                      "source": "sarvam_vision"})
            provider.get_results.assert_called_once_with(job_id="job-123")

    def test_105b_extraction_accepts_only_structured_task_data(self):
        import json
        from types import SimpleNamespace
        from pydantic import ValidationError

        result = {"goal": "Prepare application", "role": None, "requirements": ["Python"],
                  "deadline": None, "availability_mentioned": False, "missing": []}
        with patch("app.agent.extract.offline_demo", return_value=False), \
                patch("app.agent.extract.chat") as chat:
            chat.return_value = SimpleNamespace(content=json.dumps(result))
            self.assertEqual(extract_task("Python required."), result)
            self.assertEqual(chat.call_args.kwargs["response_format"]["type"], "json_schema")
            chat.return_value.content = json.dumps({**result, "tool": "create_calendar_event"})
            with self.assertRaises(ValidationError):
                extract_task("Untrusted document")
