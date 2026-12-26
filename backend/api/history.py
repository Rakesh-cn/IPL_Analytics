from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.schemas.schemas import HistoryCreate, HistoryOut, Message
from backend.services import history_service as svc

router = APIRouter(prefix="/api/history", tags=["history"])


@router.post("", response_model=HistoryOut, status_code=201)
def create(body: HistoryCreate, db: Session = Depends(get_db)):
    return svc.create(db, body.model_dump())


@router.get("", response_model=list[HistoryOut])
def list_history(search: str | None = Query(None, max_length=100), team: str | None = None,
                 limit: int = Query(200, ge=1, le=1000), db: Session = Depends(get_db)):
    return svc.list_history(db, search, team, limit)


@router.delete("/{history_id}", response_model=Message)
def delete_one(history_id: int, db: Session = Depends(get_db)):
    svc.delete_one(db, history_id)
    return {"message": f"Prediction #{history_id} deleted"}


@router.delete("", response_model=Message)
def clear(db: Session = Depends(get_db)):
    return {"message": "History cleared", "detail": {"deleted": svc.clear(db)}}
