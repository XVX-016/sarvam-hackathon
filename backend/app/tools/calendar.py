import os
from datetime import datetime, timedelta
from app.tools import mock_store
from app.integrations.google_auth import get_credentials


def _demo():
    return os.environ.get("DEMO_MODE", "true").lower() == "true"


def _to_rfc3339(s):
    # best effort: if already iso, return; else now+1day
    if not s:
        return (datetime.utcnow() + timedelta(days=1)).isoformat() + "Z"
    try:
        # try parse common date
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt.isoformat()
    except Exception:
        return (datetime.utcnow() + timedelta(days=1)).isoformat() + "Z"


def create_event(title, start, description="", end=None):
    if _demo():
        ev = {"title": title, "start": start, "end": end, "description": description}
        eid = mock_store.add_calendar_event(ev)
        return {"event_id": eid, "status": "created (demo)"}

    creds = get_credentials()
    if creds is None:
        raise RuntimeError("Google OAuth not configured; set DEMO_MODE=true or provide GOOGLE_* env vars")

    from googleapiclient.discovery import build
    service = build("calendar", "v3", credentials=creds)
    start_dt = _to_rfc3339(start)
    end_dt = end or start_dt
    event = {
        "summary": title,
        "description": description,
        "start": {"dateTime": start_dt},
        "end": {"dateTime": end_dt},
    }
    created = service.events().insert(calendarId="primary", body=event).execute()
    eid = created.get("id")
    mock_store.calendar_events[eid] = {"title": title, "start": start, "end": end, "description": description}
    return {"event_id": eid, "status": "created"}


def get_event(event_id):
    if _demo():
        return mock_store.get_calendar_event(event_id)
    creds = get_credentials()
    if creds is None:
        return mock_store.get_calendar_event(event_id)
    from googleapiclient.discovery import build
    service = build("calendar", "v3", credentials=creds)
    try:
        ev = service.events().get(calendarId="primary", eventId=event_id).execute()
        return ev
    except Exception:
        return mock_store.get_calendar_event(event_id)
