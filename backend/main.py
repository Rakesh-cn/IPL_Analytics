"""FastAPI entry point.  Run from the project root:  uvicorn backend.main:app --reload"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import func, select

from backend.api import analytics, history, players, prediction
from backend.database.db import SessionLocal, init_db
from backend.models.entities import Player
from backend.services import prediction_service
from backend.utils.config import settings
from backend.utils.errors import AppError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    st = prediction_service.model_status()
    if not st["model_loaded"]:
        log.warning("Model file missing - /api/predict will return 503 until you run: python -m ml.train_model")
    yield


app = FastAPI(title="IPL Score Prediction & Player Analytics API", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=False,
                   allow_methods=["GET", "POST", "DELETE", "OPTIONS"], allow_headers=["*"])


def _err(status: int, code: str, message: str, details=None):
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "details": details}})


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError):
    return _err(exc.status_code, exc.code, exc.message)


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError):
    details = [{"field": ".".join(str(p) for p in e["loc"] if p not in ("body", "query")),
                "message": str(e["msg"]).removeprefix("Value error, ")} for e in exc.errors()]
    msg = "; ".join(f"{d['field']}: {d['message']}" if d["field"] else d["message"] for d in details)
    return _err(422, "validation_error", msg, details)


@app.exception_handler(Exception)
async def unhandled(_: Request, exc: Exception):
    log.exception("Unhandled error")
    return _err(500, "internal_error", "Something went wrong on the server. Check the backend logs.")


@app.get("/api/health", tags=["system"])
def health():
    with SessionLocal() as db:
        n_players = db.scalar(select(func.count(Player.id)))
    return {"status": "ok", "database": "ok", "players_loaded": n_players, **prediction_service.model_status(),
            "dataset_present": settings.data_csv.exists()}


for r in (prediction.router, players.router, analytics.router, history.router):
    app.include_router(r)
