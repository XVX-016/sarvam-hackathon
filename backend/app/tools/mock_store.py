"""In-memory mock stores for demo mode (Gmail drafts, Calendar events)."""
gmail_drafts = {}   # id -> {to, subject, body, attachment}
calendar_events = {}  # id -> {title, start, end, description}
github_repos = {}
github_issues = {}


def add_gmail_draft(draft):
    did = str(len(gmail_drafts) + 1)
    gmail_drafts[did] = draft
    return did


def get_gmail_draft(did):
    return gmail_drafts.get(did)


def add_calendar_event(ev):
    eid = str(len(calendar_events) + 1)
    calendar_events[eid] = ev
    return eid


def get_calendar_event(eid):
    return calendar_events.get(eid)
