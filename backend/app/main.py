import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.db.store import init_db
from app.api.tasks import router as tasks_router
from app.api.approvals import router as approvals_router
from app import workflow

app = FastAPI(title="Unstuck", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.on_event("startup")
def startup():
    init_db()


app.include_router(tasks_router)
app.include_router(approvals_router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "unstuck", "demo_mode": os.getenv("DEMO_MODE", "true").lower() == "true"}


# Review workspace routes (/api/tasks, /api/ingest, /api/health, /) from workflow.py.
# Mount last so the /health route above is matched first.
app.mount("/", workflow.APP)
