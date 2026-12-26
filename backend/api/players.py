from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.schemas.schemas import PlayerOut, PlayerPage
from backend.services import player_service as svc

router = APIRouter(prefix="/api/players", tags=["players"])


@router.get("", response_model=PlayerPage)
def list_players(search: str | None = Query(None, max_length=100), country: str | None = None,
                 batting_hand: str | None = None, bowling_skill: str | None = None,
                 page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100), db: Session = Depends(get_db)):
    return svc.list_players(db, search, country, batting_hand, bowling_skill, page, page_size)


@router.get("/filters")
def filters(db: Session = Depends(get_db)):
    return svc.filter_options(db)


@router.get("/search", response_model=list[PlayerOut])
def search(q: str = Query(..., min_length=1, max_length=100), limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db)):
    return svc.suggest(db, q, limit)


@router.get("/compare", response_model=list[PlayerOut])
def compare(names: list[str] = Query(..., min_length=2, max_length=4), db: Session = Depends(get_db)):
    return svc.compare(db, names)


@router.get("/{player_name}", response_model=PlayerOut)
def get_player(player_name: str, db: Session = Depends(get_db)):
    return svc.get_player(db, player_name)
