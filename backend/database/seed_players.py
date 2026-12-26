"""Manually (re)import players: python -m backend.database.seed_players [--reset]"""
from __future__ import annotations

import sys

from backend.database.db import Base, engine, session_scope
from backend.models import entities  # noqa: F401
from backend.models.entities import Player
from backend.services.player_service import import_players_csv
from backend.utils.config import settings


def main() -> int:
    Base.metadata.create_all(engine)
    with session_scope() as db:
        if "--reset" in sys.argv:
            db.query(Player).delete()
        n = import_players_csv(db, settings.players_csv)
        print(f"Imported {n} players. Total in DB: {db.query(Player).count()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
