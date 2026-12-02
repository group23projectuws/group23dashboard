from fastapi import FastAPI

from . import models  # noqa: F401  (registers tables)
from .routers import auth, importer, predictions, projects, reports, scenarios, summary

app = FastAPI(title="Group 23 Project Analytics API", version="0.1.0")

# Schema is managed by Alembic: run `alembic upgrade head` before starting the app.

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(importer.router)
app.include_router(summary.router)
app.include_router(reports.router)
app.include_router(predictions.router)
app.include_router(scenarios.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
