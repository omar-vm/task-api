# Task Management API

## What This Is
A RESTful API built with FastAPI and Python, persisted with PostgreSQL (running in Docker) via SQLModel. Designed with a clean architecture approach, this microservice enforces data validation via Pydantic V2 and features centralized exception handling. It provides a reliable foundation for task tracking, ready for frontend integration.

## Environment Variables
Copy the example file and adjust if needed:

```bash
cp .env.example .env
```

| Variable | Default (from `.env.example`) | Purpose |
| :--- | :--- | :--- |
| `DATABASE_URL` | `postgresql+psycopg://postgres:dev@localhost:5432/tasks` | PostgreSQL connection string |

`.env` is git-ignored — never commit real credentials. When running via Docker Compose you don't need to edit anything: compose injects `DATABASE_URL` pointing at the `db` service (`postgresql+psycopg://postgres:dev@db:5432/tasks`). The `.env` file matters when running the API locally outside Docker.

## How to Install & Run

### 1. Start PostgreSQL in Docker
The real database runs as its own program in a container. Run Postgres in one command, with a named volume so its data persists:

```bash
docker run --name taskdb -e POSTGRES_PASSWORD=dev -e POSTGRES_DB=tasks \
  -p 5432:5432 -v taskdata:/var/lib/postgresql/data -d postgres:17
```

This runs the official `postgres:17` image, names the container `taskdb`, sets the password (`dev`) and a database called `tasks`, maps port `5432` to your machine, and mounts a named volume (`taskdata`) for the data so it survives container restarts. The image is pinned to `17` because Postgres 18 changed its data directory layout and rejects this mount.

> The password `dev` is a local development-only secret — real secrets belong in `.env` (which is git-ignored), never in code or READMEs.

Look inside the container:

```bash
docker ps                       # confirm the container is running
docker exec -it taskdb psql -U postgres -d tasks   # open a SQL prompt inside the container
```

Inside `psql`, type `\dt` (list tables — none yet) and then `\q` to quit.

**Checkpoint:** `docker ps` shows a running Postgres container, and `docker exec -it taskdb psql -U postgres -d tasks` opens a SQL prompt. You now have a real database server on `localhost:5432`.

### 2. Run the API
One command installs dependencies and starts the server with live reloading:

`uv sync && uvicorn main:app --reload`

*(Or, if you prefer `pip`: `pip install fastapi[standard] sqlmodel psycopg[binary] && uvicorn main:app --reload`.)*

The app reads the database connection from the `DATABASE_URL` environment variable (defaults to `postgresql+psycopg://postgres:dev@localhost:5432/tasks`). The server starts instantly at `http://localhost:8000`. On startup the `tasks` table (`id serial primary key, title text, done boolean`) is created if it doesn't exist, and the 3 default example tasks are seeded only if the table is empty — the same first-run rule as before — no manual setup required.

### 3. Alternative: One Command for the Whole Stack
Build the API image and start both services (`api` + `db`) with Docker Compose:

```bash
docker compose up --build
```

- Inside the compose network the app reaches the database by the service name `db`, not `localhost`: `DATABASE_URL=postgresql+psycopg://postgres:dev@db:5432/tasks`.
- The `db` service uses a healthcheck (`pg_isready`), so the API waits until Postgres is ready before starting.
- Data persists in the named volume `taskdata` across `docker compose down` / `up`.
- If the hand-run container from Step 1 is still up, stop it first (`docker stop taskdb`) so port 5432 is free.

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
`GET /stats` returns counts computed from the PostgreSQL database:

```json
{"total": 7, "done": 3, "open": 4}
```

### Reset
`POST /reset` wipes the PostgreSQL database and restores the 3 default example tasks:

```bash
curl -X 'POST' 'http://localhost:8000/reset'
```

### Why PostgreSQL in Docker?
- **A real database server**: the data lives in Postgres running on `localhost:5432` (Docker container `taskdb`), not just a file.
- **Persists across restarts**: a named volume (`taskdata`) keeps the data even if the container is removed.
- **Same first-run rule**: the `tasks` table is created if missing and seeded with the 3 default tasks only when empty.
- **Zero manual provisioning**: `uv sync && uvicorn main:app --reload` + the Postgres container from Step 1 is all you need — no manual setup.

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
- `database.py` — PostgreSQL engine (from `DATABASE_URL`), session dependency, table creation
- `schemas.py` — Pydantic request/response DTOs (`TaskCreate`, `TaskUpdate`)
- `Dockerfile` — API image (python:3.12-slim + uvicorn on port 8000)
- `compose.yaml` — full stack in one command: `api` + `db` (postgres:17) with healthcheck and named volume
- `.dockerignore` — keeps secrets (`.env`) and local files out of the image

### Persistence
Data is stored in PostgreSQL in the `tasks` database, in a single table named **`tasks`** (`id serial primary key, title text, done boolean` — the model sets `__tablename__ = "tasks"` explicitly). The connection string comes from the `DATABASE_URL` env var. The table is created automatically on startup via `create_all()` (only if it doesn't exist), and the 3 default example tasks are seeded if the table is empty.

The Postgres data lives in the named Docker volume `taskdata`, so it survives container restarts. Reset the data anytime with `POST /reset`.

### The data in the database
`psql` inside the `db` container shows the table and its rows:

```bash
docker compose exec db psql -U postgres -d tasks -c '\dt' -c 'SELECT id, title, done FROM tasks ORDER BY id;'
```

![Tasks table in PostgreSQL](./assets/db_screenshot.png)

> Note: `create_all()` only creates missing tables — it never drops or renames old ones. If you previously ran a version without the explicit `__tablename__`, an orphaned `task` table may exist in your database; it is unused and can be removed with `DROP TABLE task;`.

### Example SQL
The API runs plain SQL via SQLAlchemy's `text()`. A simple query that lists all tasks in the database:

```sql
SELECT id, title, done FROM tasks ORDER BY id;
```

Running it inside the container shows the three seeded tasks (`t` = true, `f` = false):

```bash
docker exec taskdb psql -U postgres -d tasks -c 'SELECT id, title, done FROM tasks ORDER BY id;'
```

```
 id |             title              | done
----+--------------------------------+------
  1 | Install your lane's tools      | t
  2 | Add your first endpoints       | t
  3 | Make sure your endpoints work  | f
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

### Container is running but the API can't connect
You'll see a connection-refused error on startup. Check the container is up (`docker ps`) and the port is mapped:

```bash
docker ps
docker exec taskdb pg_isready -h localhost -p 5432
```

If `DATABASE_URL` is set in your environment (or `.env`), make sure the host, port, user, password and database name match the container (`postgres:dev@localhost:5432/tasks`).

### Reset PostgreSQL data
To wipe the database and start fresh, drop and recreate the container and its volume:

```bash
docker rm -f taskdb
docker volume rm taskdata
```

Then re-run the `docker run` command from Step 1. The API seeds the 3 default tasks again on its next startup (or reset anytime with `POST /reset`).

## Interactive Documentation
Navigate to `/docs` in your browser to interact with the endpoints via the OpenAPI schema.

![Swagger Docs](<./assets/swagger_screenshot.png>)