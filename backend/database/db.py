"""SQLAlchemy engine/session + automatic initialisation."""
from __future__ import annotations

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.utils.config import settings

log = logging.getLogger("db")


class Base(DeclarativeBase):
    pass


_url = settings.database_url
if _url.startswith("sqlite:///"):
    Path(_url.replace("sqlite:///", "", 1)).parent.mkdir(parents=True, exist_ok=True)
engine = create_engine(_url, connect_args={"check_same_thread": False} if _url.startswith("sqlite") else {})
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def session_scope() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback(); raise
    finally:
        db.close()


def init_db() -> None:
    """Create tables and import players.csv on first run."""
    from backend.models import entities  # noqa: F401  (register tables)
    Base.metadata.create_all(engine)
    from backend.services.player_service import import_players_csv
    with session_scope() as db:
        n = import_players_csv(db, settings.players_csv)
        if n: log.info("Imported %d players from %s", n, settings.players_csv)
