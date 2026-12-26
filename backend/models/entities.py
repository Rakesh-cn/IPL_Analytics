from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from backend.database.db import Base


class Player(Base):
    __tablename__ = "players"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    dob: Mapped[date | None] = mapped_column(Date, nullable=True)
    batting_hand: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    bowling_skill: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    country: Mapped[str | None] = mapped_column(String(60), nullable=True, index=True)


class PredictionHistory(Base):
    __tablename__ = "prediction_history"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    batting_team: Mapped[str] = mapped_column(String(60), index=True)
    bowling_team: Mapped[str] = mapped_column(String(60), index=True)
    overs: Mapped[float] = mapped_column(Float)
    runs: Mapped[int] = mapped_column(Integer)
    wickets: Mapped[int] = mapped_column(Integer)
    runs_last_5: Mapped[int] = mapped_column(Integer)
    wickets_last_5: Mapped[int] = mapped_column(Integer)
    predicted_score: Mapped[int] = mapped_column(Integer)
