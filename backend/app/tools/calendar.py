import os
from datetime import date, datetime, timedelta
from app.tools import mock_store
from app.integrations.google_auth import get_credentials


def _demo():
    return os.environ.get("DEMO_MODE", "true").lower() == "true"


def event_times(start, end=None):
    if not start:
        raise ValueError("An event requires a start date")
    try:
        start_date = date.fromisoformat(start)
    except ValueError:
        # Accept ISO-8601 with a trailing 'Z' (UTC) on Python < 3.11, where
        # datetime.fromisoformat does not parse 'Z'.
        normalized = start.replace("Z", "+00:00") if isinstance(start, str) else start
        start_time = datetime.fromisoformat(normalized)
        normalized_end = end
        if isinstance(end, str):
            normalized_end = end.replace("Z", "+00:00")
        end_time = datetime.fromisoformat(normalized_end) if end else start_time + timedelta(minutes=30)
        if start_time.utcoffset() is None or end_time.utcoffset() is None or end_time <= start_time:
            raise ValueError("Event times require a timezone and an end after the start")
        return {"dateTime": start_time.isoformat()}, {"dateTime": end_time.isoformat()}

    end_date = date.fromisoformat(end) if end else start_date + timedelta(days=1)
    if end_date <= start_date:
        raise ValueError("All-day event end must follow its start")
    return {"date": start_date.isoformat()}, {"date": end_date.isoformat()}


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
    start_time, end_time = event_times(start, end)
    event = {
        "summary": title,
        "description": description,
        "start": start_time,
        "end": end_time,
    }
    created = service.events().insert(calendarId="primary", body=event).execute()
    eid = created.get("id")
    return {"event_id": eid, "status": "created"}


def get_event(event_id):
    if _demo():
        return mock_store.get_calendar_event(event_id)
    creds = get_credentials()
    if creds is None:
        raise RuntimeError("Google OAuth is required to verify a live event")
    from googleapiclient.discovery import build
    service = build("calendar", "v3", credentials=creds)
    return service.events().get(calendarId="primary", eventId=event_id).execute()
