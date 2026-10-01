import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from sqlmodel import Session, select, func

from database import create_db_and_tables, engine
from models import Task

logger = logging.getLogger(__name__)

DEFAULT_TASKS: list[Task] = [
    Task(title="Install your lane's tools", done=True),
    Task(title="Add your first endpoints", done=True),
    Task(title="Make sure your endpoints are working", done=False),
]

def seed_default_tasks() -> None:
    with Session(engine) as session:
        count = session.exec(select(func.count(Task.id))).one()

        if count > 0:
            return

        session.add_all([Task(title=t.title, done=t.done) for t in DEFAULT_TASKS])
        session.commit()
        logger.info("Seeded %d default tasks", len(DEFAULT_TASKS))

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    seed_default_tasks()
    yield