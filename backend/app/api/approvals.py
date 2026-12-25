from fastapi import APIRouter, HTTPException, Form
from app.db import store
from app.agent import loop

router = APIRouter()


@router.post("/steps/{step_id}/approve")
def approve_step(step_id: str, approved: bool = True):
    # find task containing step
    from sqlalchemy import text
    # search tasks
    all_tasks = None
    # iterate via store not available; query directly
    from app.db.store import SessionLocal
    from app.db.models import Step
    s = SessionLocal()
    st = s.query(Step).filter(Step.id == step_id).first()
    if not st:
        s.close()
        raise HTTPException(404, "step not found")
    task_id = st.task_id
    s.close()

    if not approved:
        store.update_step(step_id, status="rejected")
        store.update_task_status(task_id, "blocked")
        return {"status": "rejected"}

    # mark pending and run
    store.update_step(step_id, status="pending")
    result = loop.run_task(task_id)
    return {"status": "approved", "task": result}


@router.post("/blockers/{blocker_id}/answer")
def answer_blocker(blocker_id: str, answer: str = Form(...)):
    store.resolve_blocker(blocker_id, answer)
    # find task via blocker
    from app.db.store import SessionLocal
    from app.db.models import Blocker
    s = SessionLocal()
    b = s.query(Blocker).filter(Blocker.id == blocker_id).first()
    if not b:
        s.close()
        raise HTTPException(404, "blocker not found")
    task_id = b.task_id
    step_id = b.step_id
    s.close()

    # save fact from answer if step is ask_user
    # also unblock the step
    if step_id:
        store.update_step(step_id, status="done", result={"answer": answer})
    # save as fact (generic key)
    store.save_fact(f"answer_{blocker_id}", answer, "user reply")

    result = loop.run_task(task_id)
    return {"status": "resumed", "task": result}


@router.post("/tasks/{task_id}/run")
def run_task(task_id: str):
    result = loop.run_task(task_id)
    return result


@router.get("/tasks/{task_id}/events")
def task_events(task_id: str):
    return store.get_task(task_id)
