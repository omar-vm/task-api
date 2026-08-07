import logging
from typing import Any

from fastapi import FastAPI, HTTPException, Path, Query, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from schemas import Task, TaskCreate, TaskUpdate

logger = logging.getLogger(__name__)

app = FastAPI()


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
# In Memory DB
# ====================================
DEFAULT_TASKS: list[dict[str, Any]] = [
    {"id": 1, "title": "Install your lane's tools", "done": True },
    {"id": 2, "title": "Add your first endpoints", "done": True },
    {"id": 3, "title": "Make sure your endpoints are working", "done": False }
]

tasks: list[dict[str, Any]] = [dict(t) for t in DEFAULT_TASKS]


# ====================================
# Root
# ====================================
@app.get("/", summary="Get API Metadata")
def root() -> dict[str, Any]:
    return {
        "name": "Task API",
        "version": "1.0",
        "endpoints": ["/tasks"]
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
def get_task(task_id: int = Path(..., gt=0)) -> dict[str, Any]:
    task = next((t for t in tasks if t["id"] == task_id), None)

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found"
        )
    return task


@app.post("/tasks", summary="Create New Task", status_code=status.HTTP_201_CREATED, response_model=Task)
def create_task(task: TaskCreate, response: Response) -> dict[str, Any]:
    new_id = max((t["id"] for t in tasks), default=0) + 1

    new_task = {
        "id": new_id,
        "title": task.title,
        "done": False
    }
    tasks.append(new_task)

    response.headers["Location"] = f"/tasks/{new_id}"
    return new_task

@app.put("/tasks/{task_id}", summary="Update Task", response_model=Task)
def update_task(
    task_in: TaskUpdate, 
    task_id: int = Path(..., gt=0)
    ) -> dict[str, Any]:

    task = next((t for t in tasks if t["id"] == task_id), None)

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found"
        )

    update_data = task_in.model_dump(exclude_unset=True)
    task.update(update_data)

    return task


@app.delete("/tasks/{task_id}", summary="Delete Task", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int = Path(..., gt=0)
    ) -> None:
    
    task = next((t for t in tasks if t["id"] == task_id), None)
    
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} doesn't exist"
        )
        
    tasks.remove(task)
    return None


# ====================================
# Extra routes
# ====================================
@app.get("/tasks", summary="List Tasks with optional filtering and search", response_model=list[Task])
def list_tasks(
    done: bool | None = None,
    search: str | None = Query(None, min_length=1),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0)
    ) -> list[dict[str, Any]]:

    filtered_tasks = tasks

    if done is not None:
        filtered_tasks = [t for t in filtered_tasks if t["done"] == done]

    if search is not None:
        search_term = search.lower()
        filtered_tasks = [t for t in filtered_tasks if search_term in t["title"].lower()]

    return filtered_tasks[offset : offset + limit]


@app.get("/stats", summary="Get Task Statistics")
def get_stats() -> dict[str, int]:
    total = len(tasks)
    done = sum(1 for t in tasks if t["done"])
    return {"total": total, "done": done, "open": total - done}

@app.post("/reset", summary="Restore Default Tasks", response_model=list[Task])
def reset_tasks() -> list[dict[str, Any]]:
    tasks.clear()
    tasks.extend(dict(t) for t in DEFAULT_TASKS)
    return tasks
