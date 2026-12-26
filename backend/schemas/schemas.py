from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ml.preprocessing import TEAMS, normalize_team


class PredictionInput(BaseModel):
    batting_team: str
    bowling_team: str
    overs: float = Field(..., ge=5, le=20, description="Cricket notation, e.g. 12.3 = 12 overs 3 balls")
    runs: int = Field(..., ge=0, le=500)
    wickets: int = Field(..., ge=0, le=10)
    runs_last_5: int = Field(..., ge=0, le=300)
    wickets_last_5: int = Field(..., ge=0, le=10)

    @field_validator("batting_team", "bowling_team")
    @classmethod
    def _team(cls, v: str) -> str:
        t = normalize_team(v)
        if t is None:
            raise ValueError(f"Unknown team '{v}'. Valid teams: {', '.join(TEAMS)}")
        return t

    @field_validator("overs")
    @classmethod
    def _overs(cls, v: float) -> float:
        balls = round((v - int(v)) * 10)
        if abs((v - int(v)) * 10 - balls) > 1e-6 or balls > 6:
            raise ValueError("Overs use cricket notation: the digit after the point is balls (0-6), e.g. 12.3")
        if v >= 20 and balls:
            raise ValueError("Overs cannot exceed 20.0")
        return round(v, 1)

    @model_validator(mode="after")
    def _cross(self):
        if self.batting_team == self.bowling_team:
            raise ValueError("Batting and bowling teams cannot be the same")
        if self.wickets_last_5 > self.wickets:
            raise ValueError("Wickets in last 5 overs cannot exceed current wickets")
        if self.runs_last_5 > self.runs:
            raise ValueError("Runs in last 5 overs cannot exceed current runs")
        return self


class PredictionResult(BaseModel):
    predicted_score: int
    range_low: int
    range_high: int
    range_basis: str
    current_score: str
    current_overs: float
    current_run_rate: float
    projected_run_rate: float
    expected_remaining_runs: int
    required_rate_from_now: float | None
    naive_run_rate_projection: int
    model_name: str
    disclaimer: str


class CompareInput(BaseModel):
    scenario_a: PredictionInput
    scenario_b: PredictionInput


class HistoryCreate(PredictionInput):
    predicted_score: int = Field(..., ge=0, le=600)


class HistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime | None
    batting_team: str
    bowling_team: str
    overs: float
    runs: int
    wickets: int
    runs_last_5: int
    wickets_last_5: int
    predicted_score: int


class PlayerOut(BaseModel):
    id: int | None = None
    name: str
    dob: date | None = None
    age: int | None = None
    batting_hand: str | None = None
    bowling_skill: str | None = None
    bowling_category: str | None = None
    country: str | None = None
    missing_fields: list[str] = []


class PlayerPage(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[PlayerOut]


class Message(BaseModel):
    message: str
    detail: Any | None = None
