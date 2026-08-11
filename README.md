# Task Management API

## What This Is
A RESTful API built with FastAPI and Python, persisted with SQLite via SQLModel. Designed with a clean architecture approach, this microservice enforces data validation via Pydantic V2 and features centralized exception handling. It provides a reliable foundation for task tracking, ready for frontend integration.

## How to Install & Run
One command installs dependencies and starts the server with live reloading:

`uv sync && uvicorn main:app --reload`

*(Or, if you prefer `pip`: `pip install fastapi[standard] sqlmodel && uvicorn main:app --reload`.)*

The server starts instantly at `http://localhost:8000`. The SQLite database `tasks.db` and its `tasks` table are created automatically on startup, and the 3 default example tasks are seeded the first time it runs — no manual setup required.

**Checkpoint:** on a clean clone (or after deleting `tasks.db` and restarting), that one command starts the server, creates `tasks.db` automatically, and `GET /tasks` returns the three example tasks.

## API Endpoints

| Method | Endpoint | Summary |
| :--- | :--- | :--- |
| **GET** | `/` | Get API Metadata |
| **GET** | `/health` | Server Health Check |
| **GET** | `/tasks` | List Tasks (filters: `done`, `search`; pagination: `limit`, `offset`) |
| **GET** | `/tasks/{task_id}` | Retrieve a Specific Task |
| **POST** | `/tasks` | Create a New Task |
| **PUT** | `/tasks/{task_id}` | Partially Update a Task |
| **DELETE**| `/tasks/{task_id}` | Delete a Task |
| **GET** | `/stats` | Get Task Statistics (`total`, `done`, `open`) |
| **POST** | `/reset` | Restore the 3 Default Example Tasks |

## Updates & Changes

### Search & Filtering
`GET /tasks` now supports combined filtering and word search (case-insensitive) on the task `title`:

```bash
curl 'http://localhost:8000/tasks?search=endpoint'
curl 'http://localhost:8000/tasks?done=true'
curl 'http://localhost:8000/tasks?search=your&done=true'
```

### Pagination
`GET /tasks` accepts `limit` (default 10, max 100) and `offset` (default 0):

```bash
curl 'http://localhost:8000/tasks?limit=2&offset=2'
```

### Statistics
`GET /stats` returns counts computed from the SQLite database:

```json
{"total": 7, "done": 3, "open": 4}
```

### Reset
`POST /reset` wipes the SQLite database and restores the 3 default example tasks:

```bash
curl -X 'POST' 'http://localhost:8000/reset'
```

### Why SQLite?
- **Single file**: the entire database lives in one portable file (`tasks.db`) — no server daemon to install or configure.
- **Zero setup**: the table is created automatically on startup, so a fresh clone runs with no manual provisioning.
- **Survives restarts**: unlike an in-memory store, data persists across server restarts.

### API Improvements
- **Response models**: endpoints now declare Pydantic response models (`Task`), so the OpenAPI schema (`/docs`) documents the exact response shape.
- **Consistent error format**: all errors (including 422 validation errors) now return `{"error": "..."}` via centralized exception handlers.
- **`Location` header**: `POST /tasks` returns `201 Created` with a `Location: /tasks/{id}` header pointing to the new resource.
- **Input validation**: task titles enforce `min_length=1` and `max_length=100`; unknown body fields are rejected (`extra='forbid'`).
- **Typed annotations**: all handlers use explicit return types and modern `str | None` syntax.
- **Module logger**: centralized logging uses a module-level logger instead of the root logger.

### Project Layout
- `main.py` — FastAPI app, routes, exception handlers
- `models.py` — SQLModel `Task` table definition
- `database.py` — SQLite engine, session dependency, table creation
- `schemas.py` — Pydantic request/response DTOs (`TaskCreate`, `TaskUpdate`)

### Persistence
Data is stored in the SQLite database `tasks.db` in the project root, in a single table named **`tasks`** (the model sets `__tablename__ = "tasks"` explicitly). The file is created automatically on startup via `create_all()`, and the 3 default example tasks are seeded if the table is empty.

Because `tasks.db` is git-ignored (`*.db`), it is never committed — every clone starts fresh and regenerates its own database the first time it runs. Unlike a previous in-memory-list version, created/edited tasks survive server restarts. Reset the data anytime with `POST /reset`.

> Note: `create_all()` only creates missing tables — it never drops or renames old ones. If you previously ran a version without the explicit `__tablename__`, an orphaned `task` table may exist in your database; it is unused and can be removed with `DROP TABLE task;`.

### Example SQL
The API runs plain SQL via SQLAlchemy's `text()`. A simple query that lists all tasks in the database:

```sql
SELECT id, title, done FROM tasks ORDER BY id;
```

Running it in DB Browser for SQLite shows the three seeded tasks:

```
1 | Install your lane's tools       | 1
2 | Add your first endpoints        | 1
3 | Make sure your endpoints work   | 0
```



## Example Request & Output
Creating a new task featuring strict whitespace sanitization and validation.

**Command:**
```bash
curl -i -X 'POST' \
  'http://localhost:8000/tasks' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "title": "Design microservices architecture"
}
```

Output:

```HTTP
HTTP/1.1 201 Created
server: uvicorn
content-length: 66
content-type: application/json

{"id":4,"title":"Design microservices architecture","done":false}
```

## Troubleshooting

### Changes made in DB Browser for SQLite don't show up in the API
SQLite allows only one writer at a time. If you edit or delete a row in DB Browser's **Browse Data** tab and the change doesn't appear when you query the API, the change was most likely **not committed**:

- In DB Browser, click **Write Changes** (the green checkmark) or press **F9** to commit.
- Until it's committed, DB Browser holds the transaction open (you'll see a `tasks.db-journal` file appear next to `tasks.db`), which also blocks the server and any other tool from writing to the database (`database is locked` errors).
- A common sign: the row looks deleted in DB Browser, but the API still returns it.

## Interactive Documentation
Navigate to `/docs` in your browser to interact with the endpoints via the OpenAPI schema.

![Swagger Docs](<./assets/swagger_screenshot.png>)