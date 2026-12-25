import os
from app.tools import mock_store


def _demo():
    return os.environ.get("DEMO_MODE", "true").lower() == "true"


def create_draft(to, subject, body, attachment_path=None):
    if _demo():
        draft = {"to": to, "subject": subject, "body": body, "attachment_path": attachment_path}
        did = mock_store.add_gmail_draft(draft)
        return {"draft_id": did, "status": "created (demo)"}
    # Real Gmail API path (requires OAuth creds) - placeholder
    raise RuntimeError("Real Gmail not configured; set DEMO_MODE=true or provide OAuth creds")


def get_draft(draft_id):
    if _demo():
        return mock_store.get_gmail_draft(draft_id)
    raise RuntimeError("Real Gmail not configured")
