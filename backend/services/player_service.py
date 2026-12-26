"""Player data: CSV import (normalising inconsistent values), search, filters, compare."""
from __future__ import annotations

import csv
import logging
from collections import Counter
from datetime import date
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models.entities import Player
from backend.utils.errors import NotFound

log = logging.getLogger("players")
MISSING = {"", "null", "none", "nan", "n/a", "na", "-"}


def _clean(v) -> str | None:
    if v is None: return None
    v = " ".join(str(v).split())
    return None if v.lower() in MISSING else v


def normalize_hand(v) -> str | None:
    v = _clean(v)
    if not v: return None
    low = v.lower().replace("_", " ").replace("-", " ")
    if low.startswith("right"): return "Right Hand"
    if low.startswith("left"): return "Left Hand"
    return None


def normalize_skill(v) -> str | None:
    v = _clean(v)
    if not v: return None
    v = v.lower()
    return v[0].upper() + v[1:]


def bowling_category(skill: str | None) -> str | None:
    """Derived grouping of the skill text (Pace vs Spin) - no external data used."""
    if not skill: return None
    s = skill.lower()
    if any(k in s for k in ("fast", "medium")): return "Pace"
    if any(k in s for k in ("offbreak", "legbreak", "orthodox", "chinaman")): return "Spin"
    return "Other"


def parse_dob(v) -> date | None:
    v = _clean(v)
    if not v: return None
    try: return date.fromisoformat(v)
    except ValueError: return None


def import_players_csv(db: Session, path: Path) -> int:
    """Import players.csv if the table is empty. Duplicates (case-insensitive name) are merged."""
    if db.scalar(select(func.count(Player.id))): return 0
    if not Path(path).exists():
        log.warning("players.csv not found at %s - run: python scripts/parse_players_pdf.py", path); return 0
    best: dict[str, dict] = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            name = _clean(r.get("Player_Name"))
            if not name: continue
            rec = {"name": name, "dob": parse_dob(r.get("DOB")), "batting_hand": normalize_hand(r.get("Batting_Hand")),
                   "bowling_skill": normalize_skill(r.get("Bowling_Skill")), "country": _clean(r.get("Country"))}
            key = name.lower()
            if key not in best or sum(v is not None for v in rec.values()) > sum(v is not None for v in best[key].values()):
                best[key] = rec
    db.add_all(Player(**r) for r in best.values())
    db.flush()
    return len(best)


def age_of(dob: date | None, today: date | None = None) -> int | None:
    if not dob: return None
    t = today or date.today()
    return t.year - dob.year - ((t.month, t.day) < (dob.month, dob.day))


def to_out(p: Player) -> dict:
    missing = [lbl for lbl, v in (("dob", p.dob), ("batting_hand", p.batting_hand),
                                  ("bowling_skill", p.bowling_skill), ("country", p.country)) if not v]
    return {"id": p.id, "name": p.name, "dob": p.dob, "age": age_of(p.dob), "batting_hand": p.batting_hand,
            "bowling_skill": p.bowling_skill, "bowling_category": bowling_category(p.bowling_skill),
            "country": p.country, "missing_fields": missing}


def _like(s: str) -> str:
    return "%" + s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def _eq(q, col, value):
    """Equality filter; the literal value 'Unknown' selects rows where the field is missing."""
    return q.where(col.is_(None)) if value == "Unknown" else q.where(col == value)


def list_players(db: Session, search=None, country=None, batting_hand=None, bowling_skill=None,
                 page: int = 1, page_size: int = 25) -> dict:
    q = select(Player)
    if search: q = q.where(Player.name.ilike(_like(search.strip()), escape="\\"))
    if country: q = _eq(q, Player.country, country)
    if batting_hand: q = _eq(q, Player.batting_hand, batting_hand)
    if bowling_skill: q = _eq(q, Player.bowling_skill, bowling_skill)
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    rows = db.scalars(q.order_by(Player.name).offset((page - 1) * page_size).limit(page_size)).all()
    return {"total": total, "page": page, "page_size": page_size, "items": [to_out(p) for p in rows]}


def suggest(db: Session, q: str, limit: int = 10) -> list[dict]:
    rows = db.scalars(select(Player).where(Player.name.ilike(_like(q.strip()), escape="\\")).order_by(Player.name).limit(limit)).all()
    return [to_out(p) for p in rows]


def get_player(db: Session, name: str) -> dict:
    p = db.scalar(select(Player).where(func.lower(Player.name) == name.strip().lower()))
    if not p: raise NotFound(f"Player '{name}' not found")
    return to_out(p)


def compare(db: Session, names: list[str]) -> list[dict]:
    return [get_player(db, n) for n in names]


def filter_options(db: Session) -> dict:
    def distinct(col): return sorted(db.scalars(select(col).where(col.is_not(None)).distinct()).all())
    return {"countries": distinct(Player.country), "batting_hands": distinct(Player.batting_hand),
            "bowling_skills": distinct(Player.bowling_skill)}


def player_analytics(db: Session) -> dict:
    players = db.scalars(select(Player)).all()

    def dist(vals):
        c = Counter(v or "Unknown" for v in vals)
        return [{"name": k, "count": v} for k, v in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))]
    ages = [a for a in (age_of(p.dob) for p in players) if a is not None]
    return {
        "total_players": len(players),
        "by_country": dist(p.country for p in players),
        "by_batting_hand": dist(p.batting_hand for p in players),
        "by_bowling_skill": dist(p.bowling_skill for p in players),
        "by_bowling_category": dist(bowling_category(p.bowling_skill) for p in players),
        "missing": {"dob": sum(p.dob is None for p in players), "batting_hand": sum(p.batting_hand is None for p in players),
                    "bowling_skill": sum(p.bowling_skill is None for p in players), "country": sum(p.country is None for p in players)},
        "average_age": round(sum(ages) / len(ages), 1) if ages else None,
        "players_with_dob": len(ages),
    }
