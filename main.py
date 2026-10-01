import logging
from fastapi import FastAPI, HTTPException, Path, Query, Response, status, Depends
from fastapi.exceptions import RequestValidationError
from sqlmodel import select, func, delete 

from database import SessionDep, supabase
from models import Task
from schemas import TaskCreate, TaskUpdate, UserSignUp, UserLogIn

from core import lifespan, DEFAULT_TASKS
from exceptions import custom_http_exception_handler, validation_exception_handler
from security import get_current_user

from gotrue.errors import AuthApiError

logger = logging.getLogger(__name__)

# ====================================
# App Init & Exception Registration
# ====================================
app = FastAPI(lifespan=lifespan)

app.add_exception_handler(HTTPException, custom_http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)


# ====================================
# Root & Health Check
# ====================================
@app.get("/", summary="Get API Metadata")
def root() -> dict[str, str | list[str]]:
    return {
        "name": "Task API",
        "version": "1.0",
        "endpoints": ["/tasks", "/stats", "/reset", "/auth/login", "/auth/signup"]
    }

@app.get("/health", summary="Server Health Check")
def health() -> dict[str, str]:
    return {"status": "ok"}


# ====================================
# CRUD Endpoints
# ====================================
@app.get("/tasks/{task_id}", summary="Retrieve a Specific Task", response_model=Task)
def get_task(session: SessionDep, task_id: int = Path(..., gt=0)) -> Task:
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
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
    db_task = session.get(Task, task_id)
    if not db_task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")

    update_data = task_in.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_task, key, value)

    session.add(db_task)
    session.commit()
    session.refresh(db_task)
    return db_task  

@app.delete("/tasks/{task_id}", summary="Delete Task", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(session: SessionDep, task_id: int = Path(..., gt=0)) -> None:
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")

    session.delete(task)
    session.commit()


# ====================================
# Extra routes
# ====================================
@app.get("/tasks", summary="List Tasks with optional filtering and search", response_model=list[Task])
def list_tasks(
    session: SessionDep,
    done: bool | None = None,
    search: str | None = Query(None, min_length=1),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0)
) -> list[Task]:

    query = select(Task)
    if done is not None:
        query = query.where(Task.done == done)
    if search is not None:
        query = query.where(Task.title.icontains(search))

    query = query.limit(limit).offset(offset)
    return session.exec(query).all()

@app.get("/stats", summary="Get Task Statistics")
def get_stats(session: SessionDep) -> dict[str, int]:
    total = session.exec(select(func.count(Task.id))).one()
    done = session.exec(select(func.count(Task.id)).where(Task.done == True)).one()
    return {"total": total, "done": done, "open": total - done}

@app.post("/reset", summary="Restore Default Tasks", response_model=list[Task])
def reset_tasks(session: SessionDep) -> list[Task]:
    session.exec(delete(Task))
    
    def_tasks = [Task(title=t.title, done=t.done) for t in DEFAULT_TASKS]
    session.add_all(def_tasks)
    session.commit()

    return session.exec(select(Task).order_by(Task.id)).all()


# ====================================
# Auth Endpoints
# ====================================
@app.post("/auth/signup", summary="Create new user account", status_code=status.HTTP_201_CREATED)
def signup(user_in: UserSignUp):
    try:
        response = supabase.auth.sign_up({
            "email": user_in.email,
            "password": user_in.password
        })
        return response.user

    except AuthApiError as e:
        logger.warning(f"Error de Supabase Auth: {e.message}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)
    except Exception as e:
        logger.error(f"Error inesperado en signup: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor al procesar el registro."
        )

@app.post("/auth/login", summary="LogIn", status_code=status.HTTP_200_OK)
def login(user_credentials: UserLogIn):
    try:
        response = supabase.auth.sign_in_with_password({
            "email": user_credentials.email,
            "password": user_credentials.password
        })
        
        return {
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token
        }

    except AuthApiError as e:
        logger.warning(f"Error de Supabase Auth: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid login credentials."
        )

@app.get("/protected/profile", summary="Read private profile data", status_code=status.HTTP_200_OK)
def protected_profile(user = Depends(get_current_user)):
    return {"user": user}

@app.post("/auth/logout", summary="LogOut", status_code=status.HTTP_204_NO_CONTENT)
def logout(user = Depends(get_current_user)):
    supabase.auth.sign_out()
    return None

@app.get("/protected/dashboard", summary="User Dashboard", status_code=status.HTTP_200_OK)
def protected_dashboard(user = Depends(get_current_user)):
    return {
        "message": "Welcome to your secret dashboard",
        "user_email": user.email,
        "user_id": user.id
    }