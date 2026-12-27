import os

RISK_BY_TOOL = {
    "compose_result": "low",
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
    if tool in {"create_calendar_event", "create_gmail_draft"} and os.getenv("DEMO_MODE", "true").lower() != "true":
        return "high"
    return RISK_BY_TOOL.get(tool, "low")



def offline_demo():
    return os.getenv("DEMO_MODE", "true").lower() == "true" and not os.getenv("SARVAM_API_KEY")
