from fastapi import FastAPI, Path, HTTPException, status
from fastapi.responses import JSONResponse
from typing import Any, List, Dict
import logging

from schemas import TaskCreate, TaskUpdate

app = FastAPI()

@app.exception_handler(HTTPException)
async def custom_http_exception_handler(request, exc: HTTPException):
    logging.warning(f"Error {exc.status_code} en {request.url.path}: {exc.detail}")
    
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail},
    )


tasks: List[Dict[str, Any]] = [
    {"id": 1, "title": "Install your lane's tools", "done": True },
    {"id": 2, "title": "Add your first endpoints", "done": True },
    {"id": 3, "title": "Make sure your endpoints are working", "done": False }
]

@app.get("/", summary="Get API Metadata")
def root():
    return {
        "name": "Task API",
        "version": "1.0",
        "endpoints": ["/tasks"]
    }


@app.get("/health", summary="Server Health Check")
def health():
    return {"status": "ok"}


@app.get("/tasks/{task_id}", summary="Retrieve a Specific Task")
def get_task(task_id: int = Path(..., gt=0)) -> Dict[str, Any]:
    task = next((t for t in tasks if t["id"] == task_id), None)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail=f"Task {task_id} not found"
        )
    return task


@app.post("/tasks", summary="Create New Task", status_code=status.HTTP_201_CREATED)
def create_task(task: TaskCreate) -> Dict[str, Any]:
    new_id = max((t["id"] for t in tasks), default=0) + 1

    new_task = {
        "id": new_id,
        "title": task.title,
        "done": False
    }

    return new_task

@app.put("/tasks/{task_id}", summary="Update a Task")
def update_task(
    task_in: TaskUpdate, 
    task_id: int = Path(..., gt=0)
    ) -> Dict[str, Any]:

    task = next((t for t in tasks if t["id"] == task_id), None)

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task not found"
        )

    update_data = task_in.model_dump(exclude_unset=True)
    task.update(update_data)

    return task


@app.delete("/tasks/{task_id}", summary="Delete a Task", status_code=status.HTTP_204_NO_CONTENT)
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