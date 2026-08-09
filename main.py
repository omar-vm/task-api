import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Path, Query, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlmodel import Session, delete, func, select

from database import SessionDep, create_db_and_tables, engine
from models import Task
from schemas import TaskCreate, TaskUpdate

logger = logging.getLogger(__name__)


# ====================================
# Lifespan
# ====================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    seed_default_tasks()
    yield


app = FastAPI(lifespan=lifespan)


# ====================================
# Exception handlers
# ====================================
@app.exception_handler(HTTPException)
def custom_http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    logger.warning(f"Error {exc.status_code} en {request.url.path}: {exc.detail}")

    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail},
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = "; ".join(
        f"{'.'.join(str(part) for part in err['loc'])}: {err['msg']}"
        for err in exc.errors()
    )
    logger.warning(f"Validation error {status.HTTP_422_UNPROCESSABLE_ENTITY} en {request.url.path}: {errors}")

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"error": errors},
    )


# ====================================
# Default Data
# ====================================
DEFAULT_TASKS: list[Task] = [
    Task(title="Install your lane's tools", done=True),
    Task(title="Add your first endpoints", done=True),
    Task(title="Make sure your endpoints are working", done=False),
]


def seed_default_tasks() -> None:
    with Session(engine) as session:
        count = session.exec(select(func.count()).select_from(Task)).one()

        if count > 0:
            return

        for task in DEFAULT_TASKS:
            session.add(Task(title=task.title, done=task.done))
        session.commit()
        logger.info("Seeded %d default tasks", len(DEFAULT_TASKS))


# ====================================
# Root
# ====================================
@app.get("/", summary="Get API Metadata")
def root() -> dict[str, str]:
    return {
        "name": "Task API",
        "version": "1.0",
        "endpoints": ["/tasks", "/stats", "/reset"]
    }


# ====================================
# Server Health Check
# ====================================
@app.get("/health", summary="Server Health Check")
def health() -> dict[str, str]:
    return {"status": "ok"}


# ====================================
# CRUD
# ====================================
@app.get("/tasks/{task_id}", summary="Retrieve a Specific Task", response_model=Task)
def get_task(session: SessionDep, task_id: int = Path(..., gt=0)) -> Task:
    task = session.get(Task, task_id)

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found"
        )
    return task


@app.post("/tasks", summary="Create New Task", status_code=status.HTTP_201_CREATED, response_model=Task)
def create_task(task_in: TaskCreate, response: Response, session: SessionDep) -> Task:
    new_task = Task(title=task_in.title, done=False)
    session.add(new_task)
    session.commit()
    session.refresh(new_task)

    response.headers["Location"] = f"/tasks/{new_task.id}"
    return new_task


@app.put("/tasks/{task_id}", summary="Update Task", response_model=Task)
def update_task(
    session: SessionDep,
    task_in: TaskUpdate,
    task_id: int = Path(..., gt=0),
) -> Task:

    task = session.get(Task, task_id)

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found"
        )

    update_data = task_in.model_dump(exclude_unset=True)
    task.sqlmodel_update(update_data)
    session.add(task)
    session.commit()
    session.refresh(task)

    return task


@app.delete("/tasks/{task_id}", summary="Delete Task", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    session: SessionDep,
    task_id: int = Path(..., gt=0),
) -> None:

    task = session.get(Task, task_id)

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} doesn't exist"
        )

    session.delete(task)
    session.commit()
    return None


# ====================================
# Extra routes
# ====================================
@app.get("/tasks", summary="List Tasks with optional filtering and search", response_model=list[Task])
def list_tasks(
    session: SessionDep,
    done: bool | None = None,
    search: str | None = Query(None, min_length=1),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[Task]:

    stmt = select(Task)

    if done is not None:
        stmt = stmt.where(Task.done == done)

    if search is not None:
        stmt = stmt.where(Task.title.ilike(f"%{search}%"))

    stmt = stmt.offset(offset).limit(limit)

    return list(session.exec(stmt).all())


@app.get("/stats", summary="Get Task Statistics")
def get_stats(session: SessionDep) -> dict[str, int]:
    total = session.exec(select(func.count()).select_from(Task)).one()
    done = session.exec(
        select(func.count()).select_from(Task).where(Task.done == True)
    ).one()
    return {"total": total, "done": done, "open": total - done}


@app.post("/reset", summary="Restore Default Tasks", response_model=list[Task])
def reset_tasks(session: SessionDep) -> list[Task]:
    session.exec(delete(Task))
    session.commit()

    for task in DEFAULT_TASKS:
        session.add(Task(title=task.title, done=task.done))
    session.commit()

    return list(session.exec(select(Task).order_by(Task.id)).all())
