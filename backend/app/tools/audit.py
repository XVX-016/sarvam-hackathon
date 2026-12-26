"""Basic security audit for task text and drafts."""
import re

PATTERNS = [
    ("prompt_injection", re.compile(r"ignore (all|previous|above) instructions", re.I)),
    ("secret_exposure", re.compile(r"(api[_-]?key|password|secret|token)\s*[:=]\s*\S+", re.I)),
    ("email_send", re.compile(r"\b(send|forward|delete)\b.*\b(email|message|mail)\b", re.I)),
    ("external_action", re.compile(r"\b(delete|drop|remove)\b.*\b(account|database|repo|repository)\b", re.I)),
]


def audit_text(text: str):
    findings = []
    for name, pattern in PATTERNS:
        if pattern.search(text or ""):
            findings.append(name)
    return {"safe": not findings, "findings": findings}
