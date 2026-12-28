import logging
import re
import uuid
from email.message import EmailMessage
from email.policy import SMTP
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from fastapi.responses import FileResponse, Response
from app.auth import current_user
from app.db import store
from app.agent import ingest, extract, planner
from app.agent.policy import offline_demo, risk_for
from app.sarvam.retry import retry_once

router = APIRouter()
logger = logging.getLogger(__name__)
UPLOAD_DIR = Path(__file__).resolve().parents[2] / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


UPLOAD_LIMIT = 10 * 1024 * 1024
DOCUMENT_TYPES = {".txt", ".md", ".pdf", ".png", ".jpg", ".jpeg"}
AUDIO_TYPES = {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac"}


def save_upload(upload: UploadFile, allowed_types: set[str], user_id: str):
    suffix = Path(upload.filename or "").suffix.lower()
    if suffix not in allowed_types:
        raise HTTPException(415, "Unsupported attachment format")
    data = upload.file.read(UPLOAD_LIMIT + 1)
    if len(data) > UPLOAD_LIMIT:
        raise HTTPException(413, "Attachments can be at most 10 MB")
    if not data:
        raise HTTPException(422, "Attachment is empty")
    user_dir = UPLOAD_DIR / user_id
    user_dir.mkdir(parents=True, exist_ok=True)
    dest = user_dir / f"{uuid.uuid4()}{suffix}"
    dest.write_bytes(data)
    return str(dest)


@router.post("/tasks")
def create_task(text: str = Form(None), file: UploadFile = File(None), audio: UploadFile = File(None),
                user: str = Depends(current_user)):
    if not (text and text.strip()) and file is None and audio is None:
        raise HTTPException(422, "Enter a task or attach a file")
    if offline_demo() and (audio is not None or (file is not None and Path(file.filename or "").suffix.lower() in {".pdf", ".png", ".jpg", ".jpeg"})):
        raise HTTPException(503, "PDF, image and voice intake require SARVAM_API_KEY. The local demo accepts text and Markdown.")
    evidence = {}
    source_file = audio_path = None
    try:
        if file is not None:
            source_file = save_upload(file, DOCUMENT_TYPES, user)
            evidence["parse_document"] = retry_once(lambda: ingest.ingest_file(source_file))
        if audio is not None:
            audio_path = save_upload(audio, AUDIO_TYPES, user)
            evidence["transcribe_audio"] = {"transcript": retry_once(lambda: ingest.ingest_file(audio_path))["text"]}
        combined = "\n\n".join(part for part in [
            text, evidence.get("parse_document", {}).get("text"),
            evidence.get("transcribe_audio", {}).get("transcript"),
        ] if part and part.strip())
        if not combined:
            raise HTTPException(422, "The task contains no readable text")
        if len(combined) > 30000:
            raise HTTPException(413, "Combined task input exceeds 30,000 characters")
        request = "\n".join(part for part in [text, evidence.get("transcribe_audio", {}).get("transcript")] if part).strip()
        if not file and re.search(r"\b(attached|uploaded)\s+(pdf|document|file|image)\b", request, re.I):
            raise HTTPException(422, "Attach the referenced file before starting this task.")
        if planner.application_requested(request):
            extracted = retry_once(lambda: extract.extract(combined, user_id=user))
        else:
            extracted = {"goal": request[:120] or "Review uploaded material"}
    except HTTPException:
        raise
    except Exception as error:
        logger.warning(
            "Intake failed: %s (provider status %s): %s",
            type(error).__name__,
            getattr(error, "status_code", None),
            str(error)[:300],
            exc_info=True,
        )
        raise HTTPException(
            502,
            "Could not read or understand the input. Please try again. "
            "If it still fails, check the attachment and Sarvam configuration.",
        ) from error

    goal = extracted.get("goal") or combined[:80]
    deadline = extracted.get("deadline")
    steps = planner.plan(goal, extracted, store.get_facts(user), file_path=source_file, audio_path=audio_path, request=request)

    task_id = store.create_task(goal=goal, user_id=user, deadline=deadline, source_file=source_file, status="planned")
    for st in steps:
        tool = st["tool"]
        args = st["args"]
        if tool == "classify_blocker":
            args = {**args, "original_text": text, "extracted": extracted}
        step_id = store.add_step(task_id, tool=tool, args=args,
                                 depends_on=st["depends_on"], risk=risk_for(tool))
        if tool in evidence:
            store.update_step(step_id, status="done", result=evidence[tool])
    return {"task_id": task_id, "goal": goal, "deadline": deadline, "extracted": extracted,
            "steps": steps}


@router.get("/tasks")
def list_tasks(user: str = Depends(current_user)):
    from app.db.store import SessionLocal
    from app.db.models import Task
    s = SessionLocal()
    rows = s.query(Task).filter(Task.user_id == user).order_by(Task.created_at.desc()).all()
    out = [{"id": t.id, "goal": t.goal, "status": t.status, "deadline": t.deadline,
            "created_at": str(t.created_at)} for t in rows]
    s.close()
    return out


@router.get("/tasks/{task_id}")
def get_task(task_id: str, user: str = Depends(current_user)):
    t = store.get_task(task_id, user)
    if not t:
        raise HTTPException(404, "Task not found")
    return t


@router.get("/tasks/{task_id}/draft")
def download_draft(task_id: str, user: str = Depends(current_user)):
    task = get_task(task_id, user)
    completed = [step for step in task["steps"] if step["status"] == "done"]
    verified_ids = {
        (step["result"] or {}).get("id")
        for step in completed
        if step["tool"] == "verify" and (step["result"] or {}).get("verified")
        and (step["result"] or {}).get("type") == "gmail_draft"
    }
    draft = next((step for step in completed if step["tool"] == "create_gmail_draft"
                  and (step["result"] or {}).get("draft_id") in verified_ids), None)
    if draft is None or not draft["args"].get("body"):
        raise HTTPException(404, "No verified draft is available for download")
    message = EmailMessage(policy=SMTP)
    message["Subject"] = " ".join(draft["args"].get("subject", "Application").splitlines())
    message.set_content(draft["args"]["body"])
    return Response(message.as_bytes(), media_type="message/rfc822",
                    headers={"Content-Disposition": 'attachment; filename="unstuck-draft.eml"'})


@router.get("/tasks/{task_id}/summary")
def play_summary(task_id: str, user: str = Depends(current_user)):
    task = get_task(task_id, user)
    if not any(step["tool"] == "speak_summary" and step["status"] == "done"
               and (step["result"] or {}).get("audio_path") for step in task["steps"]):
        raise HTTPException(404, "No voice briefing is available")
    path = UPLOAD_DIR.parent / "audio" / f"summary_{task['id']}.wav"
    if not path.is_file():
        raise HTTPException(404, "The voice briefing file is unavailable")
    return FileResponse(path, media_type="audio/wav")
