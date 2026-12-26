from __future__ import annotations

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from backend.models.entities import PredictionHistory as H
from backend.utils.errors import NotFound


def create(db: Session, data: dict) -> H:
    row = H(**data); db.add(row); db.commit(); db.refresh(row); return row


def list_history(db: Session, search: str | None = None, team: str | None = None, limit: int = 200) -> list[H]:
    q = select(H)
    if team: q = q.where(or_(H.batting_team == team, H.bowling_team == team))
    if search:
        s = search.strip()
        like = "%" + s.replace("%", "\\%").replace("_", "\\_") + "%"
        conds = [H.batting_team.ilike(like, escape="\\"), H.bowling_team.ilike(like, escape="\\")]
        if s.isdigit(): conds += [H.id == int(s), H.predicted_score == int(s)]
        q = q.where(or_(*conds))
    return list(db.scalars(q.order_by(H.created_at.desc(), H.id.desc()).limit(limit)).all())


def delete_one(db: Session, hid: int) -> None:
    row = db.get(H, hid)
    if not row: raise NotFound(f"Prediction #{hid} not found")
    db.delete(row); db.commit()


def clear(db: Session) -> int:
    n = db.execute(delete(H)).rowcount; db.commit(); return n or 0
