import os
from pathlib import Path
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, Session
from .models import Base, LEGACY_USER

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./unstuck.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def _has_column(conn, table, column):
    return column in {col["name"] for col in inspect(conn).get_columns(table)}


def migrate(conn):
    """Add user_id to old SQLite tables. Existing rows become legacy-owned."""
    for table in ("tasks", "blockers"):
        if not _has_column(conn, table, "user_id"):
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN user_id VARCHAR NOT NULL DEFAULT '{LEGACY_USER}'"))
    if not _has_column(conn, "facts", "user_id"):
        conn.execute(text("ALTER TABLE facts RENAME TO facts_legacy"))
        Fact = Base.metadata.tables["facts"]
        Fact.create(conn)
        conn.execute(text(
            "INSERT INTO facts (user_id, key, value, source, created_at) "
            f"SELECT '{LEGACY_USER}', key, value, source, created_at FROM facts_legacy"
        ))
        conn.execute(text("DROP TABLE facts_legacy"))


def init_db():
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        migrate(conn)


def get_session() -> Session:
    return SessionLocal()


def _owned_task(session, task_id, user_id):
    from .models import Task
    if not user_id:
        return None
    return session.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()


def create_task(goal, user_id, deadline=None, consequence=3, source_file=None, status="new"):
    from .models import Task
    s = SessionLocal()
    t = Task(user_id=user_id, goal=goal, deadline=deadline, consequence=consequence,
             source_file=source_file, status=status)
    s.add(t)
    s.commit()
    s.refresh(t)
    s.close()
    return t.id


def get_task(task_id, user_id):
    from .models import Task, Step, Blocker
    s = SessionLocal()
    t = _owned_task(s, task_id, user_id)
    if not t:
        s.close()
        return None
    data = {
        "id": t.id, "user_id": t.user_id, "goal": t.goal, "deadline": t.deadline, "status": t.status,
        "consequence": t.consequence, "source_file": t.source_file,
        "steps": [{"id": st.id, "tool": st.tool, "args": st.args, "depends_on": st.depends_on,
                   "risk": st.risk, "status": st.status, "attempts": st.attempts, "result": st.result}
                  for st in t.steps],
        "blockers": [{"id": b.id, "step_id": b.step_id, "type": b.type, "question": b.question,
                      "answer": b.answer, "resolved_at": b.resolved_at} for b in t.blockers],
    }
    s.close()
    return data


def delete_task(task_id, user_id):
    """Delete a task, its steps and blockers, and its uploaded files. Only the owner can delete."""
    s = SessionLocal()
    t = _owned_task(s, task_id, user_id)
    if not t:
        s.close()
        return False
    source_file = t.source_file
    s.delete(t)
    s.commit()
    s.close()
    if source_file:
        _remove_upload(Path(source_file), user_id)
    return True


def _remove_upload(path: Path, user_id):
    """Remove a file only when it sits in the uploads folder of this user."""
    try:
        resolved = path.resolve()
    except OSError:
        return
    if resolved.parent.name == user_id and resolved.parent.parent.name == "uploads" and resolved.is_file():
        resolved.unlink(missing_ok=True)


def update_task_status(task_id, user_id, status):
    from .models import Task
    s = SessionLocal()
    t = _owned_task(s, task_id, user_id)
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


def add_blocker(task_id, user_id, step_id, btype, question):
    from .models import Blocker
    s = SessionLocal()
    b = Blocker(user_id=user_id, task_id=task_id, step_id=step_id, type=btype, question=question)
    s.add(b)
    s.commit()
    s.refresh(b)
    bid = b.id
    s.close()
    return bid


def get_blocker(blocker_id, user_id):
    from .models import Blocker
    s = SessionLocal()
    b = s.query(Blocker).filter(Blocker.id == blocker_id, Blocker.user_id == user_id).first()
    data = {"id": b.id, "user_id": b.user_id, "task_id": b.task_id, "step_id": b.step_id} if b else None
    s.close()
    return data


def resolve_blocker(blocker_id, user_id, answer):
    from .models import Blocker
    from datetime import datetime
    s = SessionLocal()
    b = s.query(Blocker).filter(Blocker.id == blocker_id, Blocker.user_id == user_id).first()
    if b:
        b.answer = answer
        b.resolved_at = datetime.utcnow()
        s.commit()
    s.close()


def save_fact(key, value, source, user_id):
    from .models import Fact
    s = SessionLocal()
    f = s.query(Fact).filter(Fact.user_id == user_id, Fact.key == key).first()
    if f:
        f.value = value
        f.source = source
    else:
        f = Fact(user_id=user_id, key=key, value=value, source=source)
        s.add(f)
    s.commit()
    s.close()


def get_facts(user_id):
    from .models import Fact
    if not user_id:
        return {}
    s = SessionLocal()
    rows = s.query(Fact).filter(Fact.user_id == user_id).all()
    out = {r.key: {"value": r.value, "source": r.source} for r in rows}
    s.close()
    return out


def delete_fact(key, user_id):
    from .models import Fact
    s = SessionLocal()
    deleted = s.query(Fact).filter(Fact.user_id == user_id, Fact.key == key).delete()
    s.commit()
    s.close()
    return deleted == 1


def log_action(step_id, request, result, verified=False):
    from .models import ActionLog
    s = SessionLocal()
    a = ActionLog(step_id=step_id, request=request, result=result, verified=1 if verified else 0)
    s.add(a)
    s.commit()
    s.close()


def transition_step(step_id, current, target, user_id=None, **values):
    from .models import Step, Task
    with SessionLocal.begin() as session:
        owned = session.query(Task.id).filter(Task.id == Step.task_id, Task.user_id == user_id) if user_id else None
        query = session.query(Step).filter_by(id=step_id, status=current)
        if owned is not None:
            query = query.filter(Step.task_id.in_(owned))
        changed = query.update({"status": target, **values}, synchronize_session=False)
    return changed == 1
