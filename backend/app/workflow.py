from pathlib import Path
import sqlite3, json, uuid, os, hashlib
from contextlib import contextmanager
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException, UploadFile, File, Depends
from fastapi.responses import FileResponse, Response
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from .auth import current_user
from .sarvam import adapters as sarvam
from .sarvam.retry import retry_once
from .tools.export import export_bytes

BASE=Path(__file__).resolve().parent
DATA=Path(os.getenv("UNSTUCK_DATA_DIR",str(BASE.parent/"data")))
DATA.mkdir(parents=True,exist_ok=True)
APP=FastAPI(title="Unstuck | Byte_me")
LEGACY_USER = "legacy"


def _add_user_column(conn, table):
    columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
    if "user_id" not in columns:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN user_id TEXT NOT NULL DEFAULT '{LEGACY_USER}'")


@contextmanager
def db():
    conn=sqlite3.connect(DATA/"tasks.sqlite3")
    conn.row_factory=sqlite3.Row
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS tasks (id TEXT PRIMARY KEY, user_id TEXT NOT NULL, body TEXT NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS workflows (id TEXT PRIMARY KEY, user_id TEXT NOT NULL, body TEXT NOT NULL)")
        _add_user_column(conn, "tasks")
        _add_user_column(conn, "workflows")
        yield conn
        conn.commit()
    finally: conn.close()

def put(task):
    with db() as c: c.execute("INSERT OR REPLACE INTO tasks (id, user_id, body) VALUES (?,?,?)",(task["id"],task["user_id"],json.dumps(task,ensure_ascii=False)))
    return task

def get(task_id, user_id):
    with db() as c: row=c.execute("SELECT body FROM tasks WHERE id=? AND user_id=?",(task_id,user_id)).fetchone()
    if not row: raise HTTPException(404,"Task not found")
    return json.loads(row["body"])


def put_workflow(workflow):
    with db() as c: c.execute("INSERT OR REPLACE INTO workflows (id, user_id, body) VALUES (?,?,?)",(workflow["id"],workflow["user_id"],json.dumps(workflow,ensure_ascii=False)))
    return workflow


def workflows(user_id):
    with db() as c: return [json.loads(row["body"]) for row in c.execute("SELECT body FROM workflows WHERE user_id=? ORDER BY rowid DESC",(user_id,))]


def delete_workflow(workflow_id, user_id):
    with db() as c: return c.execute("DELETE FROM workflows WHERE id=? AND user_id=?",(workflow_id,user_id)).rowcount == 1

class TaskInput(BaseModel):
    text:str=Field(min_length=1,max_length=16000)
    language:str="en-IN"
    mode:str="demo"

class Approval(BaseModel):
    draft:str=Field(min_length=1,max_length=30000)
    email_subject: str | None = Field(default=None, max_length=200)


class SecurityAudit(BaseModel):
    text: str = Field(min_length=1, max_length=30000)


class WorkflowCompile(BaseModel):
    task_id: str


class InboxTriage(BaseModel):
    emails: list[str] = Field(min_length=1, max_length=20)


class TranslationRequest(BaseModel):
    language: str | None = None

def validate_plan(payload):
    plan = sarvam.Plan.model_validate(payload)
    if not plan.missing and not plan.draft.strip():
        raise ValueError("A reviewable task needs a nonempty draft")
    return plan.model_dump()


def service_error(operation: str, error: Exception) -> HTTPException:
    status = getattr(error, "status_code", None)
    if status == 429:
        return HTTPException(429, "Sarvam rate limit reached. Please try again later.")
    if status == 503:
        return HTTPException(503, "Sarvam is temporarily unavailable. Please try again later.")
    if status in (500, 502, 504):
        return HTTPException(502, f"{operation} failed. Please try again.")
    return HTTPException(502, f"{operation} failed ({type(error).__name__}).")


@APP.get("/")
def index(): return FileResponse(BASE/"static"/"index.html")

@APP.get("/api/health")
def health(): return {"status":"ok","live_key_configured":bool(os.getenv("SARVAM_API_KEY"))}

@APP.get("/api/tasks")
def tasks(user: str = Depends(current_user)):
    with db() as c: return [json.loads(row["body"]) for row in c.execute("SELECT body FROM tasks WHERE user_id=? ORDER BY rowid DESC",(user,))]


@APP.get("/api/tasks/debt")
def task_debt(user: str = Depends(current_user)):
    now = datetime.now(timezone.utc)
    ranked = []
    for task in tasks(user):
        try:
            created = datetime.fromisoformat(task.get("created_at", now.isoformat()))
        except ValueError:
            created = now
        age_days = max(0, (now - created).days)
        score = age_days
        if task.get("status") == "blocked":
            score += 10
        if task.get("status") == "awaiting_approval":
            score += 3
        score += len(task.get("plan", {}).get("missing", [])) * 2
        ranked.append({
            "id": task["id"],
            "title": task.get("plan", {}).get("title", "Untitled task"),
            "status": task.get("status"),
            "debt_score": score,
        })
    ranked.sort(key=lambda item: item["debt_score"], reverse=True)
    return ranked

@APP.post("/api/tasks")
def create(task:TaskInput, user: str = Depends(current_user)):
    if not task.text.strip():
        raise HTTPException(422, "Enter a task")
    if task.language not in sarvam.LANGUAGES or task.mode not in ("demo","live"):
        raise HTTPException(400,"Unsupported language or mode")
    if task.mode == "live" and not os.getenv("SARVAM_API_KEY"):
        raise HTTPException(503, "Live mode requires SARVAM_API_KEY.")
    try:
        if task.mode=="live":
            b=retry_once(lambda: sarvam.blocker(task.text))
            p=validate_plan(retry_once(lambda: sarvam.plan(task.text,b,task.language)))
        else:
            b={"label":"unclear","probability":None}
            p={"title":"Example task preparation","steps":["Capture the task","Identify missing details","Review a first draft","Export approved draft"],"draft":"Example first draft — not AI generated.\n\nTask: "+task.text+"\n\nPlease review and replace this text with the actual deliverable.","missing":[]}
        if task.mode == "demo" and task.text.strip().partition("\n")[0].strip() == "I need to apply for this internship, but I keep putting it off.":
            p = {
                "title": "Prepare internship application",
                "steps": ["Collect role requirements and confirmed qualifications", "Prepare application draft", "Review and export approved draft"],
                "draft": "",
                "missing": ["Paste the internship requirements and the qualifications you want to include."],
            }
        now = datetime.now(timezone.utc).isoformat()
        return put({"created_at":now,"updated_at":now,"history":[],"id":str(uuid.uuid4()),"user_id":user,"mode":task.mode,"language":task.language,"input":task.text,"blocker":b,"plan":p,"status":"blocked" if p["missing"] else "awaiting_approval"})
    except Exception as e:
        raise service_error("Planning", e) from e

@APP.post("/api/tasks/{task_id}/approve")
def approve(task_id:str, approval:Approval, user: str = Depends(current_user)):
    if not approval.draft.strip():
        raise HTTPException(422, "Enter a draft to approve")
    subject = approval.email_subject
    if subject is not None and (not subject.strip() or any(ord(char) < 32 or ord(char) == 127 for char in subject)):
        raise HTTPException(422, "Enter a subject on one line.")
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        task = get(task_id, user)
        if task["status"] == "done":
            return task
        if task["status"] != "awaiting_approval":
            raise HTTPException(409, "Resolve missing details before approval")
        path = DATA / (task_id + ".txt")
        pending = path.with_suffix(".tmp")
        expected = export_bytes(approval.draft, subject)
        pending.write_bytes(expected)
        actual = pending.read_bytes()
        if actual != expected:
            raise HTTPException(500, "Draft verification failed")
        pending.replace(path)
        now = datetime.now(timezone.utc).isoformat()
        task.update(
            status="done", updated_at=now, approved_draft=approval.draft,
            receipt={"type": "local_email_draft" if subject is not None else "local_draft_export", "sha256": hashlib.sha256(actual).hexdigest(), "bytes": len(actual)},
        )
        task.setdefault("history", []).append({"event": "approved_export_verified", "at": now})
        conn.execute("UPDATE tasks SET body=? WHERE id=? AND user_id=?", (json.dumps(task, ensure_ascii=False), task_id, user))
    return task

@APP.post("/api/tasks/{task_id}/resume")
def resume(task_id:str, details:TaskInput, user: str = Depends(current_user)):
    task=get(task_id, user)
    if task["status"]!="blocked":raise HTTPException(409,"Only blocked tasks can resume")
    if not details.text.strip():
        raise HTTPException(422, "Enter the missing information")
    try:
        combined = task["input"] + "\nAdditional information:\n" + details.text
        if len(combined) > 30000:
            raise HTTPException(413, "Task context exceeds 30,000 characters")
        if task["mode"] == "demo":
            p = {
                **task["plan"],
                "missing": [],
                "draft": (
                    "Subject: Internship application\n\n"
                    "Dear Hiring Team,\n\nI would like to apply for the internship. "
                    "Please consider my application.\n\n"
                    "Application notes for review:\n" + details.text +
                    "\n\nThank you for your consideration."
                ),
            }
        else:
            p = validate_plan(retry_once(lambda: sarvam.plan(combined, task["blocker"], task["language"], task.get("plan", {}).get("missing"))))
        previous = task.get("updated_at")
        now = datetime.now(timezone.utc).isoformat()
        task.update(input=combined, plan=p, updated_at=now,
                    status="blocked" if p["missing"] else "awaiting_approval")
        task.setdefault("history", []).append({"event": "resumed", "at": now})
        with db() as conn:
            update = conn.execute(
                "UPDATE tasks SET body=? WHERE id=? AND user_id=? AND json_extract(body, '$.updated_at') IS ?",
                (json.dumps(task, ensure_ascii=False), task_id, user, previous),
            )
            if not update.rowcount:
                raise HTTPException(409, "Task changed. Reopen it and try again.")
        return task
    except HTTPException:
        raise
    except Exception as e:
        raise service_error("Resume", e) from e

def verified_artifact(task):
    if task["status"] != "done":
        raise HTTPException(409, "Approve the draft before retrieving the export.")
    try:
        data = (DATA / (task["id"] + ".txt")).read_bytes()
    except OSError as error:
        raise HTTPException(409, "The approved export is unavailable.") from error
    if hashlib.sha256(data).hexdigest() != task["receipt"]["sha256"]:
        raise HTTPException(409, "The export no longer matches its approval receipt.")
    return data


@APP.get("/api/tasks/{task_id}")
def task_details(task_id: str, user: str = Depends(current_user)):
    task = get(task_id, user)
    if task["status"] == "done":
        try:
            verified_artifact(task)
            task["export_available"] = True
        except HTTPException:
            task["export_available"] = False
    return task


@APP.get("/api/tasks/{task_id}/artifact")
def artifact(task_id: str, user: str = Depends(current_user)):
    task = get(task_id, user)
    data = verified_artifact(task)
    email = task["receipt"]["type"] == "local_email_draft"
    filename = "unstuck-draft.eml" if email else "unstuck-draft.txt"
    return Response(
        data, media_type="message/rfc822" if email else "text/plain",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


UPLOAD_LIMIT = 10 * 1024 * 1024
DOCUMENT_SIGNATURES = {
    "application/pdf": b"%PDF-",
    "image/png": b"\x89PNG\r\n\x1a\n",
    "image/jpeg": b"\xff\xd8\xff",
}


async def bounded(file: UploadFile):
    data = await file.read(UPLOAD_LIMIT + 1)
    if len(data) > UPLOAD_LIMIT:
        raise HTTPException(413, "10 MB maximum")
    if not data:
        raise HTTPException(422, "The file is empty")
    return data


@APP.post("/api/ingest/document")
async def doc(file: UploadFile = File(...), user: str = Depends(current_user)):
    filename = (file.filename or "document").replace("\\", "/").rsplit("/", 1)[-1]
    data = await bounded(file)
    if Path(filename).suffix.lower() in {".txt", ".md", ".eml"}:
        try:
            content = data.decode("utf-8-sig")
        except UnicodeError:
            raise HTTPException(415, "Text and email attachments must be UTF-8") from None
        if "\x00" in content or not content.strip():
            raise HTTPException(422, "The attachment must contain readable text")
        if len(content) > 15000:
            raise HTTPException(413, "Text attachments can contain up to 15,000 characters")
        return {"text": f"[{filename}]\n{content}"}

    signature = DOCUMENT_SIGNATURES.get(file.content_type)
    if signature is None:
        raise HTTPException(415, "PDF, PNG, JPEG, UTF-8 text, Markdown or email required")
    if not data.startswith(signature):
        raise HTTPException(415, "File content does not match the document format")
    try:
        text = await run_in_threadpool(lambda: retry_once(lambda: sarvam.document(filename, data, file.content_type)))
        return {"text": text}
    except Exception as e:
        raise service_error("Document ingestion", e) from e


@APP.post("/api/ingest/voice")
async def voice(file: UploadFile = File(...), user: str = Depends(current_user)):
    data = await bounded(file)
    # shortcut: identify supported containers by header, probe codecs if intake expands.
    if data.startswith(b"RIFF") and data[8:12] == b"WAVE":
        filename = "voice.wav"
    elif data.startswith(b"fLaC"):
        filename = "voice.flac"
    elif data.startswith(b"OggS") and b"OpusHead" in data[:256]:
        filename = "voice.opus"
    else:
        raise HTTPException(415, "WAV, FLAC or Ogg Opus required")
    try:
        return {"text": await run_in_threadpool(lambda: retry_once(lambda: sarvam.transcribe(filename, data)))}
    except Exception as e:
        raise service_error("Voice ingestion", e) from e


@APP.post("/api/tasks/{task_id}/recording")
async def recording(task_id: str, file: UploadFile = File(...), user: str = Depends(current_user)):
    task = get(task_id, user)
    data = await bounded(file)
    if data.startswith(b"RIFF") and data[8:12] == b"WAVE":
        filename = "meeting.wav"
    elif data.startswith(b"fLaC"):
        filename = "meeting.flac"
    elif data.startswith(b"OggS") and b"OpusHead" in data[:256]:
        filename = "meeting.opus"
    else:
        raise HTTPException(415, "WAV, FLAC or Ogg Opus required")
    try:
        transcript = await run_in_threadpool(lambda: retry_once(lambda: sarvam.transcribe(filename, data)))
    except Exception as e:
        raise service_error("Meeting recording", e) from e
    now = datetime.now(timezone.utc).isoformat()
    task["recording_transcript"] = transcript
    task["updated_at"] = now
    task.setdefault("history", []).append({"event": "recording_transcribed", "at": now})
    put(task)
    return {"transcript": transcript}


@APP.get("/api/workflows")
def list_workflows(user: str = Depends(current_user)):
    return workflows(user)


@APP.post("/api/workflows/compile")
def compile_workflow(request: WorkflowCompile, user: str = Depends(current_user)):
    task = get(request.task_id, user)
    plan = task.get("plan", {})
    compiled = {
        "id": str(uuid.uuid4()),
        "user_id": user,
        "source_task": request.task_id,
        "title": plan.get("title", "Compiled workflow"),
        "steps": plan.get("steps", []),
        "missing": plan.get("missing", []),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    return put_workflow(compiled)


@APP.post("/api/inbox/triage")
def inbox_triage(request: InboxTriage, user: str = Depends(current_user)):
    results = []
    for email in request.emails:
        if not email.strip():
            results.append({"email": email, "blocker": "unclear_goal", "probability": None})
            continue
        try:
            blocker = sarvam.blocker(email)
            results.append({"email": email, "blocker": blocker["label"], "probability": blocker["probability"]})
        except Exception as e:
            results.append({"email": email, "blocker": "missing_info", "probability": None, "error": type(e).__name__})
    return {"results": results}


@APP.post("/api/security/audit")
def security_audit(request: SecurityAudit, user: str = Depends(current_user)):
    from app.tools import audit
    return audit.audit_text(request.text)


@APP.post("/api/tasks/{task_id}/speak")
def speak(task_id:str, user: str = Depends(current_user)):
    task=get(task_id, user)
    verified_artifact(task)
    try:
        summary={"en-IN":"Your approved draft has been exported.","hi-IN":"आपका स्वीकृत मसौदा तैयार है।","bn-IN":"আপনার অনুমোদিত খসড়া রপ্তানি করা হয়েছে।","mr-IN":"तुमचा मंजूर मसुदा निर्यात झाला आहे.","gu-IN":"તમારો મંજૂર કરેલો ડ્રાફ્ટ નિકાસ થયો છે.","pa-IN":"ਤੁਹਾਡਾ ਮਨਜ਼ੂਰਸ਼ੁਦਾ ਡਰਾਫਟ ਨਿਰਯਾਤ ਕੀਤਾ ਗਿਆ ਹੈ।","od-IN":"ତୁମର ଅନୁମୋଦିତ ଡ୍ରାଫ୍ଟ ରପ୍ତାନି ହୋଇଛି।","ta-IN":"நீங்கள் ஒப்புதல் அளித்த வரைவு தயாராக உள்ளது.","te-IN":"మీరు ఆమోదించిన ముసాయిదా సిద్ధంగా ఉంది.","kn-IN":"ನೀವು ಅನುಮೋದಿಸಿದ ಕರಡು ಸಿದ್ಧವಾಗಿದೆ.","ml-IN":"നിങ്ങൾ അംഗീകരിച്ച കരട് തയ്യാറാണ്."}[task["language"]]
        return {"audio":sarvam.speak(summary,task["language"])}
    except Exception as e:
        raise service_error("Voice summary", e) from e

def task_summary_text(task):
    steps = task.get("plan", {}).get("steps", [])
    title = task.get("plan", {}).get("title", "Untitled task")
    return (
        f"Task: {title}. Status: completed. "
        f"{len(steps)} of {len(steps)} steps finished. "
        "The approved draft was verified and exported. Nothing was sent externally."
    )


@APP.post("/api/tasks/{task_id}/translate")
def translate_summary(task_id: str, request: TranslationRequest, user: str = Depends(current_user)):
    task = get(task_id, user)
    if task["status"] != "done":
        raise HTTPException(409, "Finish the task before translating its summary.")
    target = request.language or task.get("language") or "en-IN"
    if target not in sarvam.LANGUAGES:
        raise HTTPException(400, "Unsupported language")
    source_text = task_summary_text(task)
    if target == "en-IN" or not os.getenv("SARVAM_API_KEY"):
        if not os.getenv("SARVAM_API_KEY"):
            raise HTTPException(503, "Translation requires SARVAM_API_KEY.")
        return {"language": target, "translated_text": source_text, "source": "english"}
    try:
        translated = retry_once(lambda: sarvam.translate(source_text, target))
    except Exception as e:
        raise service_error("Translation", e) from e
    return {"language": target, "translated_text": translated, "source": "sarvam"}

