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
| **GET** | `/tasks/{task_id}` | Retrieve a Specific Task |
| **POST** | `/tasks` | Create a New Task |
| **PUT** | `/tasks/{task_id}` | Partially Update a Task |
| **DELETE**| `/tasks/{task_id}` | Delete a Task |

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