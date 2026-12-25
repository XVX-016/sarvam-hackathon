import os
from app.tools import mock_store


def _demo():
    return os.environ.get("DEMO_MODE", "true").lower() == "true"


def create_event(title, start, description="", end=None):
    if _demo():
        ev = {"title": title, "start": start, "end": end, "description": description}
        eid = mock_store.add_calendar_event(ev)
        return {"event_id": eid, "status": "created (demo)"}
    raise RuntimeError("Real Calendar not configured; set DEMO_MODE=true")


def get_event(event_id):
    if _demo():
        return mock_store.get_calendar_event(event_id)
    raise RuntimeError("Real Calendar not configured")
