RISK_BY_TOOL = {
    "parse_document": "low",
    "transcribe_audio": "low",
    "get_facts": "low",
    "save_fact": "low",
    "classify_blocker": "low",
    "tailor_resume": "low",
    "create_gmail_draft": "medium",
    "create_calendar_event": "medium",
    "ask_user": "low",
    "verify": "low",
    "speak_summary": "low",
    "create_github_repo": "high",
    "create_github_issues": "medium",
}

MAX_TURNS = 15
PRISM_THRESHOLD = 0.75


def risk_for(tool):
    return RISK_BY_TOOL.get(tool, "low")
