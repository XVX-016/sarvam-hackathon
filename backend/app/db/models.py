import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, Integer, Float, ForeignKey, DateTime, JSON
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

# Owner ID for rows created before sign-in existed. No user can read these rows.
LEGACY_USER = "legacy"


def new_id():
    return str(uuid.uuid4())


class Task(Base):
    __tablename__ = "tasks"
    id = Column(String, primary_key=True, default=new_id)
    user_id = Column(String, nullable=False, default=LEGACY_USER, index=True)
    goal = Column(Text, nullable=False)
    deadline = Column(String, nullable=True)
    status = Column(String, default="new")
    consequence = Column(Integer, default=3)
    source_file = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    steps = relationship("Step", back_populates="task", cascade="all, delete-orphan")
    blockers = relationship("Blocker", back_populates="task", cascade="all, delete-orphan")


class Step(Base):
    __tablename__ = "steps"
    id = Column(String, primary_key=True, default=new_id)
    task_id = Column(String, ForeignKey("tasks.id"), nullable=False)
    tool = Column(String, nullable=False)
    args = Column(JSON, default=dict)
    depends_on = Column(JSON, default=list)
    risk = Column(String, default="low")
    status = Column(String, default="pending")
    attempts = Column(Integer, default=0)
    result = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    task = relationship("Task", back_populates="steps")


class Blocker(Base):
    __tablename__ = "blockers"
    id = Column(String, primary_key=True, default=new_id)
    user_id = Column(String, nullable=False, default=LEGACY_USER, index=True)
    task_id = Column(String, ForeignKey("tasks.id"), nullable=False)
    step_id = Column(String, ForeignKey("steps.id"), nullable=True)
    type = Column(String, nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    task = relationship("Task", back_populates="blockers")


class Fact(Base):
    __tablename__ = "facts"
    user_id = Column(String, primary_key=True, default=LEGACY_USER)
    key = Column(String, primary_key=True)
    value = Column(Text, nullable=False)
    source = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class ActionLog(Base):
    __tablename__ = "action_logs"
    id = Column(String, primary_key=True, default=new_id)
    step_id = Column(String, ForeignKey("steps.id"), nullable=True)
    request = Column(JSON, nullable=True)
    result = Column(JSON, nullable=True)
    verified = Column(Integer, default=0)
    timestamp = Column(DateTime, default=datetime.utcnow)
