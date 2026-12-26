from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.services import analytics_service as svc
from backend.services import player_service

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/overview")
def overview():
    return {**svc.overview(), "model": svc.summary_for_dashboard()}


@router.get("/teams")
def teams():
    return svc.teams()


@router.get("/models")
def models():
    return svc.models()


@router.get("/players")
def players(db: Session = Depends(get_db)):
    return player_service.player_analytics(db)
