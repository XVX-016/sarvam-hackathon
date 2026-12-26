from fastapi import APIRouter, HTTPException, Form
from app.db import store
from app.agent import loop

router = APIRouter()


@router.post("/steps/{step_id}/approve")
def approve_step(step_id: str, approved: bool = True):
    from app.db.store import SessionLocal
    from app.db.models import Step

    with SessionLocal() as session:
        step = session.get(Step, step_id)
        if step is None:
            raise HTTPException(404, "Step not found")
        task_id = step.task_id

    target = "approved" if approved else "rejected"
    if not store.transition_step(step_id, "awaiting_approval", target):
        raise HTTPException(409, "Step is no longer awaiting approval")
    if not approved:
        store.update_task_status(task_id, "blocked")
        return {"status": "rejected"}

    result = loop.run_task(task_id)
    return {"status": "approved", "task": result}


@router.post("/blockers/{blocker_id}/answer")
def answer_blocker(blocker_id: str, answer: str = Form(...)):
    if not answer.strip() or len(answer) > 4000:
        raise HTTPException(422, "Enter a reply of up to 4,000 characters")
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

    result = loop.run_task(task_id)
    return {"status": "resumed", "task": result}


@router.post("/tasks/{task_id}/run")
def run_task(task_id: str):
    result = loop.run_task(task_id)
    return result


@router.get("/tasks/{task_id}/events")
def task_events(task_id: str):
    return store.get_task(task_id)
