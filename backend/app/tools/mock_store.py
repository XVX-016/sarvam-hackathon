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


def add_github_repo(repo):
    rid = str(len(github_repos) + 1)
    github_repos[rid] = repo
    return rid


def get_github_repo(rid):
    return github_repos.get(str(rid))


def add_github_issue(issue):
    iid = str(len(github_issues) + 1)
    github_issues[iid] = issue
    return iid


def get_github_issue(iid):
    return github_issues.get(str(iid))
