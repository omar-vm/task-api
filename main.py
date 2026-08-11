import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Path, Query, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlmodel import Session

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
        count = session.exec(text("SELECT COUNT(*) FROM tasks")).one()[0]

        if count > 0:
            return

        for task in DEFAULT_TASKS:
            session.exec(
                text("INSERT INTO tasks (title, done) VALUES (:title, :done)"),
                params={"title": task.title, "done": task.done},
            )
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
    row = session.exec(
        text("SELECT * FROM tasks WHERE id = :id"), params={"id": task_id}
    ).mappings().first()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found"
        )
    return Task(**{**row, "done": bool(row["done"])})


@app.post("/tasks", summary="Create New Task", status_code=status.HTTP_201_CREATED, response_model=Task)
def create_task(task_in: TaskCreate, response: Response, session: SessionDep) -> Task:
    new_id = session.exec(
        text("INSERT INTO tasks (title, done) VALUES (:title, :done) RETURNING id"),
        params={"title": task_in.title, "done": False},
    ).one()[0]
    session.commit()

    new_task = Task(id=new_id, title=task_in.title, done=False)

    response.headers["Location"] = f"/tasks/{new_task.id}"
    return new_task


@app.put("/tasks/{task_id}", summary="Update Task", response_model=Task)
def update_task(
    session: SessionDep,
    task_in: TaskUpdate,
    task_id: int = Path(..., gt=0),
) -> Task:

    update_data = task_in.model_dump(exclude_unset=True)

    set_clause = ", ".join(f"{column} = :{column}" for column in update_data)

    row = session.exec(
        text(f"UPDATE tasks SET {set_clause} WHERE id = :id RETURNING *"),
        params={**update_data, "id": task_id},
    ).mappings().first()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found"
        )

    session.commit()
    return Task(**{**row, "done": bool(row["done"])})


@app.delete("/tasks/{task_id}", summary="Delete Task", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    session: SessionDep,
    task_id: int = Path(..., gt=0),
) -> None:

    deleted = session.exec(
        text("DELETE FROM tasks WHERE id = :id RETURNING id"),
        params={"id": task_id},
    ).mappings().first()

    if deleted is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} doesn't exist"
        )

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

    sql = "SELECT * FROM tasks"
    params: dict[str, object] = {}

    if done is not None:
        sql += " WHERE done = :done"
        params["done"] = done

    if search is not None:
        sql += (" AND " if done is not None else " WHERE ") + "title LIKE :search"
        params["search"] = f"%{search}%"

    sql += " LIMIT :limit OFFSET :offset"
    params["limit"] = limit
    params["offset"] = offset

    rows = session.exec(text(sql), params=params).mappings().all()
    return [Task(**{**row, "done": bool(row["done"])}) for row in rows]



@app.get("/stats", summary="Get Task Statistics")
def get_stats(session: SessionDep) -> dict[str, int]:
    total = session.exec(text("SELECT COUNT(*) FROM tasks")).one()[0]
    done = session.exec(text("SELECT COUNT(*) FROM tasks WHERE done = 1")).one()[0]
    return {"total": total, "done": done, "open": total - done}


@app.post("/reset", summary="Restore Default Tasks", response_model=list[Task])
def reset_tasks(session: SessionDep) -> list[Task]:
    session.exec(text("DELETE FROM tasks"))

    for task in DEFAULT_TASKS:
        session.exec(
            text("INSERT INTO tasks (title, done) VALUES (:title, :done)"),
            params={"title": task.title, "done": task.done},
        )
    session.commit()

    rows = session.exec(text("SELECT * FROM tasks ORDER BY id")).mappings().all()
    return [Task(**{**row, "done": bool(row["done"])}) for row in rows]
