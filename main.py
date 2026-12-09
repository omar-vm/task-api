import logging
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError

from core import lifespan
from exceptions import custom_http_exception_handler, validation_exception_handler

from src.routes.enrich import router as enrich_router
from src.routes.tasks import router as tasks_router

logger = logging.getLogger(__name__)

# ====================================
# App Init & Exception Registration
# ====================================
app = FastAPI(lifespan=lifespan)

app.add_exception_handler(HTTPException, custom_http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)


# ====================================
# Routers
# ====================================
app.include_router(enrich_router, tags=["AI Enrichment"])
app.include_router(tasks_router, tags=["Tasks"])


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


