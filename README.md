# Task Management API

## What This Is
An in-memory RESTful API built with FastAPI and Python. Designed with a clean architecture approach, this microservice enforces data validation via Pydantic V2 and features centralized exception handling. It provides a reliable foundation for task tracking, ready for frontend integration.

## How to Install & Run
Run the following compound command in your terminal to install the necessary dependencies and spin up the ASGI server with live reloading:

`pip install fastapi uvicorn pydantic && uvicorn main:app --reload`

*(The server will start instantly at `http://localhost:8000`)*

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
`GET /stats` returns counts computed from the in-memory database:

```json
{"total": 7, "done": 3, "open": 4}
```

### Reset
`POST /reset` wipes the in-memory database and restores the 3 default example tasks:

```bash
curl -X 'POST' 'http://localhost:8000/reset'
```

### Bug Fixes
- **Duplicate route removed**: there were two `GET /tasks` handlers and the first one shadowed the search endpoint, causing search to return all tasks. They are now merged into a single endpoint.
- **`POST /tasks` now persists**: newly created tasks are appended to the in-memory database (previously they were returned but never stored).
- **Create is fixed after reset**: `POST /tasks` correctly reuses `max(id) + 1`, so no ID collisions after a reset.

### API Improvements
- **Response models**: endpoints now declare Pydantic response models (`Task`), so the OpenAPI schema (`/docs`) documents the exact response shape.
- **Consistent error format**: all errors (including 422 validation errors) now return `{"error": "..."}` via centralized exception handlers.
- **`Location` header**: `POST /tasks` returns `201 Created` with a `Location: /tasks/{id}` header pointing to the new resource.
- **Input validation**: task titles enforce `min_length=1` and `max_length=100`; unknown body fields are rejected (`extra='forbid'`).
- **Typed annotations**: all handlers use explicit return types and modern `str | None` syntax.
- **Module logger**: centralized logging uses a module-level logger instead of the root logger.

> **Note:** Data is stored **in memory only**. Any tasks created/edited/deleted are lost when the server restarts; `tasks` is re-initialized from the default example data.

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
## Interactive Documentation

### OpenAPI schema.
### Navigate to '/docs' in your browser to interact with the endpoints.

![Swagger Docs](<./assets/swagger_screenshot.png>)