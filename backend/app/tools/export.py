from email.message import EmailMessage
from email.policy import SMTP


def export_bytes(draft: str, subject: str | None) -> bytes:
    if subject is None:
        return draft.encode("utf-8")
    message = EmailMessage(policy=SMTP)
    message["Subject"] = subject
    message.set_content(draft)
    return message.as_bytes()
