import os, base64, mimetypes
from email.message import EmailMessage
from app.tools import mock_store
from app.integrations.google_auth import get_credentials


def _demo():
    return os.environ.get("DEMO_MODE", "true").lower() == "true"


def create_draft(to, subject, body, attachment_path=None):
    if _demo():
        draft = {"to": to, "subject": subject, "body": body, "attachment_path": attachment_path}
        did = mock_store.add_gmail_draft(draft)
        return {"draft_id": did, "status": "created (demo)"}

    creds = get_credentials()
    if creds is None:
        raise RuntimeError("Google OAuth not configured; set DEMO_MODE=true or provide GOOGLE_* env vars")

    from googleapiclient.discovery import build
    service = build("gmail", "v1", credentials=creds)

    msg = EmailMessage()
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    if attachment_path and os.path.exists(attachment_path):
        ctype, _ = mimetypes.guess_type(attachment_path)
        if ctype is None:
            ctype = "application/octet-stream"
        maintype, subtype = ctype.split("/", 1)
        with open(attachment_path, "rb") as f:
            msg.add_attachment(f.read(), maintype=maintype, subtype=subtype, filename=os.path.basename(attachment_path))

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    created = service.users().drafts().create(userId="me", body={"message": {"raw": raw}}).execute()
    did = created.get("id")
    # store in mock_store too for unified verification
    mock_store.gmail_drafts[did] = {"to": to, "subject": subject, "body": body, "attachment_path": attachment_path}
    return {"draft_id": did, "status": "created"}


def get_draft(draft_id):
    if _demo():
        return mock_store.get_gmail_draft(draft_id)
    creds = get_credentials()
    if creds is None:
        return mock_store.get_gmail_draft(draft_id)
    from googleapiclient.discovery import build
    service = build("gmail", "v1", credentials=creds)
    try:
        d = service.users().drafts().get(userId="me", id=draft_id).execute()
        return d
    except Exception:
        return mock_store.get_gmail_draft(draft_id)
