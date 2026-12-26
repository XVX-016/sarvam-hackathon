import uuid
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from app.db import store
from app.agent import ingest, extract, planner
from app.agent.policy import offline_demo, risk_for

router = APIRouter()
UPLOAD_DIR = Path(__file__).resolve().parents[2] / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


UPLOAD_LIMIT = 10 * 1024 * 1024
DOCUMENT_TYPES = {".txt", ".md", ".pdf", ".png", ".jpg", ".jpeg"}
AUDIO_TYPES = {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac"}


def save_upload(upload: UploadFile, allowed_types: set[str]):
    suffix = Path(upload.filename or "").suffix.lower()
    if suffix not in allowed_types:
        raise HTTPException(415, "Unsupported attachment format")
    data = upload.file.read(UPLOAD_LIMIT + 1)
    if len(data) > UPLOAD_LIMIT:
        raise HTTPException(413, "Attachments can be at most 10 MB")
    if not data:
        raise HTTPException(422, "Attachment is empty")
    dest = UPLOAD_DIR / f"{uuid.uuid4()}{suffix}"
    dest.write_bytes(data)
    return str(dest)


@router.post("/tasks")
def create_task(text: str = Form(None), file: UploadFile = File(None), audio: UploadFile = File(None)):
    if not (text and text.strip()) and file is None and audio is None:
        raise HTTPException(422, "Enter a task or attach a file")
    if offline_demo() and (audio is not None or (file is not None and Path(file.filename or "").suffix.lower() in {".pdf", ".png", ".jpg", ".jpeg"})):
        raise HTTPException(503, "PDF, image and voice intake require SARVAM_API_KEY. The local demo accepts text and Markdown.")
    paths = []
    ingested_texts = []
    source_file = None
    if file is not None:
        p = save_upload(file, DOCUMENT_TYPES)
        paths.append(p)
        source_file = p
        ingested_texts.append(ingest.ingest_file(p)["text"])
    if audio is not None:
        p = save_upload(audio, AUDIO_TYPES)
        paths.append(p)
        ingested_texts.append(ingest.ingest_file(p)["text"])
    if text:
        ingested_texts.append(text)

    combined = "\n\n".join(ingested_texts)
    extracted = extract.extract(combined) if combined.strip() else {"goal": "Untitled task", "missing": []}
    goal = extracted.get("goal") or (combined[:80] if combined else "Untitled task")
    deadline = extracted.get("deadline")
    facts = store.get_facts()
    file_path = source_file
    audio_path = None
    # detect audio path
    for p in paths:
        if Path(p).suffix.lower() in {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac"}:
            audio_path = p
    steps = planner.plan(goal, extracted, facts, file_path=file_path, audio_path=audio_path)

    task_id = store.create_task(goal=goal, deadline=deadline, source_file=source_file, status="planned")
    for st in steps:
        store.add_step(task_id, tool=st.get("tool", "unknown"), args=st.get("args", {}),
                       depends_on=st.get("depends_on", []), risk=risk_for(st.get("tool", "unknown")))
    return {"task_id": task_id, "goal": goal, "deadline": deadline, "extracted": extracted,
            "steps": steps}


@router.get("/tasks")
def list_tasks():
    from app.db.store import SessionLocal
    from app.db.models import Task
    s = SessionLocal()
    rows = s.query(Task).order_by(Task.created_at.desc()).all()
    out = [{"id": t.id, "goal": t.goal, "status": t.status, "deadline": t.deadline,
            "created_at": str(t.created_at)} for t in rows]
    s.close()
    return out


@router.get("/tasks/{task_id}")
def get_task(task_id: str):
    t = store.get_task(task_id)
    if not t:
        return {"error": "not found"}
    return t
