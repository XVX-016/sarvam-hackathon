from fastapi import APIRouter, HTTPException, Form, Depends
from app.auth import current_user
from app.db import store
from app.agent import loop

router = APIRouter()


@router.post("/steps/{step_id}/approve")
def approve_step(step_id: str, approved: bool = True, user: str = Depends(current_user)):
    from app.db.store import SessionLocal
    from app.db.models import Step, Task

    with SessionLocal() as session:
        row = session.query(Step.task_id).join(Task, Task.id == Step.task_id).filter(
            Step.id == step_id, Task.user_id == user).first()
        if row is None:
            raise HTTPException(404, "Step not found")
        task_id = row[0]

    target = "approved" if approved else "rejected"
    if not store.transition_step(step_id, "awaiting_approval", target, user_id=user):
        raise HTTPException(409, "Step is no longer awaiting approval")
    if not approved:
        store.update_task_status(task_id, user, "blocked")
        return {"status": "rejected"}

    result = loop.run_task(task_id, user)
    return {"status": "approved", "task": result}


@router.post("/blockers/{blocker_id}/answer")
def answer_blocker(blocker_id: str, answer: str = Form(...), user: str = Depends(current_user)):
    if not answer.strip() or len(answer) > 4000:
        raise HTTPException(422, "Enter a reply of up to 4,000 characters")
    from datetime import datetime, timezone
    from app.db.models import Blocker, Step, Task
    from app.tools.calendar import event_times

    with store.SessionLocal() as session:
        blocker = session.get(Blocker, blocker_id)
        if not blocker:
            raise HTTPException(404, "Blocker not found")
        # ownership check: the blocker's task must belong to this user
        task = session.query(Task).filter(Task.id == blocker.task_id, Task.user_id == user).first()
        if not task:
            raise HTTPException(404, "Blocker not found")
        if blocker.type == "event_time":
            try:
                start, _ = event_times(answer.strip())
                if "dateTime" not in start:
                    raise ValueError
            except ValueError:
                raise HTTPException(422, "Include a date, time and UTC offset, e.g. 2027-01-12T15:00:00+05:30.")
        task_id = blocker.task_id
        changed = session.query(Step).filter_by(id=blocker.step_id, status="blocked").update(
            {"status": "done", "result": {"answer": answer}})
        if not changed or blocker.resolved_at:
            raise HTTPException(409, "This question has already been answered.")
        blocker.answer = answer
        blocker.resolved_at = datetime.now(timezone.utc)
        session.commit()

    result = loop.run_task(task_id, user)
    return {"status": "resumed", "task": result}


@router.post("/tasks/{task_id}/run")
def run_task(task_id: str, user: str = Depends(current_user)):
    if not store.get_task(task_id, user):
        raise HTTPException(404, "Task not found")
    result = loop.run_task(task_id, user)
    return result


@router.get("/tasks/{task_id}/events")
def task_events(task_id: str, user: str = Depends(current_user)):
    task = store.get_task(task_id, user)
    if not task:
        raise HTTPException(404, "Task not found")
    return task
