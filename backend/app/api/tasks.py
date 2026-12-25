import os, uuid, shutil
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Form
from app.db import store
from app.agent import ingest, extract, planner
from app.agent.policy import risk_for

router = APIRouter()
UPLOAD_DIR = Path(__file__).resolve().parents[2] / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def save_upload(f: UploadFile):
    dest = UPLOAD_DIR / f"{uuid.uuid4()}_{f.filename}"
    with open(dest, "wb") as out:
        shutil.copyfileobj(f.file, out)
    return str(dest)


@router.post("/tasks")
async def create_task(text: str = Form(None), file: UploadFile = File(None), audio: UploadFile = File(None)):
    paths = []
    ingested_texts = []
    source_file = None
    if file is not None:
        p = save_upload(file)
        paths.append(p)
        source_file = p
        ingested_texts.append(ingest.ingest_file(p)["text"])
    if audio is not None:
        p = save_upload(audio)
        paths.append(p)
        ingested_texts.append(ingest.ingest_file(p)["text"])
    if text:
        ingested_texts.append(text)

    combined = "\n\n".join(ingested_texts)
    extracted = extract.extract(combined) if combined.strip() else {"goal": "Untitled task", "missing": []}
    goal = extracted.get("goal") or (combined[:80] if combined else "Untitled task")
    deadline = extracted.get("deadline")
    facts = store.get_facts()
    file_path = paths[0] if paths and paths[0] else None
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
