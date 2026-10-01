# Task Management API

## What This Is

A RESTful API built with FastAPI and Python, featuring secure authentication via Supabase (JWT) and data persistence with PostgreSQL via SQLModel. Designed with a strict clean architecture approach, this microservice separates concerns into dedicated modules (security, exceptions, core, etc.), enforces data validation via Pydantic V2, and provides a reliable, secure foundation for task tracking.

## Environment Variables

Copy the example file and fill in your Supabase credentials:

`cp .env.example .env`

| Variable       | Default (from `.env.example`) | Purpose                                             |
| :------------- | :---------------------------- | :-------------------------------------------------- |
| `SUPABASE_URL` | `""`                          | Your Supabase Project URL                           |
| `SUPABASE_KEY` | `""`                          | Your Supabase `anon` / public key                   |
| `DATABASE_URL` | `postgresql://postgres...`    | PostgreSQL connection string (Supabase DB or local) |

`.env` is git-ignored — never commit real credentials. The application uses `SUPABASE_URL` and `SUPABASE_KEY` for the Identity Provider (Auth) and `DATABASE_URL` for the ORM database connection.

## How to Install & Run

### 1. Configure Supabase (Cloud Database & Auth)

This project relies on Supabase for both PostgreSQL hosting and User Authentication.

1. Create a project on [Supabase](https://supabase.com).
2. Go to **Authentication > Providers > Email** and turn **Off** "Confirm email" to allow instant logins for testing.
3. Go to **Project Settings > Database** and copy your URI connection string.
4. Add your URL, Anon Key, and Database URI to your `.env` file.

### 2. Run the API

One command installs dependencies and starts the server with live reloading:

`uv sync && uvicorn main:app --reload`

_(Or, if you prefer `pip`: `pip install fastapi[standard] sqlmodel psycopg[binary] supabase && uvicorn main:app --reload`.)_

The app reads the credentials from `.env`. The server starts instantly at `http://localhost:8000`. On startup, the `tasks` table is automatically created if it doesn't exist, and the 3 default example tasks are seeded only if the table is empty.

## API Endpoints

### Public Routes

| Method  | Endpoint           | Summary                                                               |
| :------ | :----------------- | :-------------------------------------------------------------------- |
| **GET** | `/`                | Get API Metadata                                                      |
| **GET** | `/health`          | Server Health Check                                                   |
| **GET** | `/tasks`           | List Tasks (filters: `done`, `search`; pagination: `limit`, `offset`) |
| **GET** | `/tasks/{task_id}` | Retrieve a Specific Task                                              |
| **GET** | `/stats`           | Get Task Statistics (`total`, `done`, `open`)                         |

### Task Management (CRUD)

| Method     | Endpoint           | Summary                             |
| :--------- | :----------------- | :---------------------------------- |
| **POST**   | `/tasks`           | Create a New Task                   |
| **PUT**    | `/tasks/{task_id}` | Partially Update a Task             |
| **DELETE** | `/tasks/{task_id}` | Delete a Task                       |
| **POST**   | `/reset`           | Restore the 3 Default Example Tasks |

### Authentication & Security

| Method   | Endpoint               | Summary                                 | Protection    |
| :------- | :--------------------- | :-------------------------------------- | :------------ |
| **POST** | `/auth/signup`         | Create a new user account               | Public        |
| **POST** | `/auth/login`          | Authenticate and retrieve JWT tokens    | Public        |
| **POST** | `/auth/logout`         | Invalidate current session              | **Protected** |
| **GET**  | `/protected/profile`   | Read private profile data from Supabase | **Protected** |
| **GET**  | `/protected/dashboard` | Access user-specific dashboard data     | **Protected** |

## Updates & Changes

### Authentication & Authorization (New)

The API now features a robust authentication flow using Supabase Auth.

- **JWT Protection:** Protected routes require a valid JSON Web Token passed in the `Authorization: Bearer <token>` header.
- **Middleware:** A reusable dependency (`get_current_user` using `HTTPBearer`) intercepts requests, verifies tokens with Supabase, and automatically rejects unauthorized access with a `401 Unauthorized` status.

### Clean Architecture Modularization (New)

The codebase has been refactored from a monolithic `main.py` into a highly scalable, production-ready structure:

- `main.py` — Application router and endpoint assembly.
- `core.py` — Application lifecycle (`lifespan`) and database seeding logic.
- `security.py` — Centralized authentication logic and middleware guard.
- `exceptions.py` — Custom global exception handlers preventing data leakage and standardizing error formats.
- `database.py` — PostgreSQL engine and Supabase client singleton initialization.
- `models.py` / `schemas.py` — SQLModel table definitions and Pydantic validation DTOs.

### Search, Filtering & Pagination

`GET /tasks` supports combined filtering and word search (case-insensitive) on the task `title`:
`curl 'http://localhost:8000/tasks?search=endpoint&done=true&limit=5'`

### API Improvements

- **Consistent error format:** All errors (including 422 validation errors) return a predictable `{"error": "..."}` format via centralized exception handlers.
- **`Location` header:** `POST /tasks` returns `201 Created` with a `Location: /tasks/{id}` header pointing to the new resource.
- **Input validation:** Task titles enforce `min_length=1` and `max_length=100`; unknown body fields are rejected (`extra='forbid'`).

## Example Requests

**1. Create a New User:**
`curl -i -X POST http://localhost:8000/auth/signup -H "Content-Type: application/json" -d '{"email":"test@example.com","password": "password123"}'`

**2. Login to get Access Token:**
`curl -i -X POST http://localhost:8000/auth/login -H "Content-Type: application/json" -d '{"email":"test@example.com","password": "password123"}'`

**3. Access a Protected Route (Requires Token):**
`curl -i -X GET http://localhost:8000/protected/profile -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5c..."`

## Interactive Documentation (Swagger UI)

Navigate to `/docs` in your browser to interact with the endpoints via the OpenAPI schema.

**Security Padlocks:**
Because the API uses `HTTPBearer`, Swagger UI automatically provides an **"Authorize"** button at the top right.

1. Log in via the `/auth/login` endpoint and copy the `access_token`.
2. Click **Authorize** and paste the token.
3. All endpoints with a padlock icon (e.g., `/protected/dashboard`) are now unlocked and can be tested directly from the browser without manually adding headers.
