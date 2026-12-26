import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from .models import Base

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./unstuck.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def init_db():
    Base.metadata.create_all(bind=engine)


def get_session() -> Session:
    return SessionLocal()


def create_task(goal, deadline=None, consequence=3, source_file=None, status="new"):
    from .models import Task
    s = SessionLocal()
    t = Task(goal=goal, deadline=deadline, consequence=consequence, source_file=source_file, status=status)
    s.add(t)
    s.commit()
    s.refresh(t)
    s.close()
    return t.id


def get_task(task_id):
    from .models import Task, Step, Blocker
    s = SessionLocal()
    t = s.query(Task).filter(Task.id == task_id).first()
    if not t:
        s.close()
        return None
    data = {
        "id": t.id, "goal": t.goal, "deadline": t.deadline, "status": t.status,
        "consequence": t.consequence, "source_file": t.source_file,
        "steps": [{"id": st.id, "tool": st.tool, "args": st.args, "depends_on": st.depends_on,
                   "risk": st.risk, "status": st.status, "attempts": st.attempts, "result": st.result}
                  for st in t.steps],
        "blockers": [{"id": b.id, "step_id": b.step_id, "type": b.type, "question": b.question,
                      "answer": b.answer, "resolved_at": b.resolved_at} for b in t.blockers],
    }
    s.close()
    return data


def update_task_status(task_id, status):
    from .models import Task
    s = SessionLocal()
    t = s.query(Task).filter(Task.id == task_id).first()
    if t:
        t.status = status
        s.commit()
    s.close()


def add_step(task_id, tool, args=None, depends_on=None, risk="low"):
    from .models import Step
    s = SessionLocal()
    st = Step(task_id=task_id, tool=tool, args=args or {}, depends_on=depends_on or [], risk=risk)
    s.add(st)
    s.commit()
    s.refresh(st)
    sid = st.id
    s.close()
    return sid


def update_step(step_id, **fields):
    from .models import Step
    s = SessionLocal()
    st = s.query(Step).filter(Step.id == step_id).first()
    if st:
        for k, v in fields.items():
            setattr(st, k, v)
        s.commit()
    s.close()


def add_blocker(task_id, step_id, btype, question):
    from .models import Blocker
    s = SessionLocal()
    b = Blocker(task_id=task_id, step_id=step_id, type=btype, question=question)
    s.add(b)
    s.commit()
    s.refresh(b)
    bid = b.id
    s.close()
    return bid


def resolve_blocker(blocker_id, answer):
    from .models import Blocker
    from datetime import datetime
    s = SessionLocal()
    b = s.query(Blocker).filter(Blocker.id == blocker_id).first()
    if b:
        b.answer = answer
        b.resolved_at = datetime.utcnow()
        s.commit()
    s.close()


def save_fact(key, value, source):
    from .models import Fact
    s = SessionLocal()
    f = s.query(Fact).filter(Fact.key == key).first()
    if f:
        f.value = value
        f.source = source
    else:
        f = Fact(key=key, value=value, source=source)
        s.add(f)
    s.commit()
    s.close()


def get_facts():
    from .models import Fact
    s = SessionLocal()
    rows = s.query(Fact).all()
    out = {r.key: {"value": r.value, "source": r.source} for r in rows}
    s.close()
    return out


def log_action(step_id, request, result, verified=False):
    from .models import ActionLog
    s = SessionLocal()
    a = ActionLog(step_id=step_id, request=request, result=result, verified=1 if verified else 0)
    s.add(a)
    s.commit()
    s.close()


def transition_step(step_id, current, target, **values):
    from .models import Step
    with SessionLocal.begin() as session:
        changed = session.query(Step).filter_by(id=step_id, status=current).update(
            {"status": target, **values}, synchronize_session=False
        )
    return changed == 1
