"""Shared constants, data cleaning and preprocessing for the IPL score model."""
from __future__ import annotations

import logging
import os
from collections import deque
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler

log = logging.getLogger("ml")

ROOT = Path(os.getenv("PROJECT_ROOT", Path(__file__).resolve().parents[1]))


def _path(env_name: str, default: str) -> Path:
    p = Path(os.getenv(env_name, default))
    return p if p.is_absolute() else ROOT / p


DATA_CSV = _path("IPL_DATA_CSV", "data/ipl_data.csv")
MODEL_PATH = _path("MODEL_PATH", "models/ipl_score_model.pkl")
PREPROCESSOR_PATH = _path("PREPROCESSOR_PATH", "models/preprocessor.pkl")
METRICS_PATH = _path("METRICS_PATH", "models/metrics.json")
PLOTS_DIR = _path("PLOTS_DIR", "models/plots")

TEAMS = [
    "Chennai Super Kings",
    "Delhi Daredevils",
    "Kings XI Punjab",
    "Kolkata Knight Riders",
    "Mumbai Indians",
    "Rajasthan Royals",
    "Royal Challengers Bangalore",
    "Sunrisers Hyderabad",
]

TEAM_ALIASES = {
    "delhi capitals": "Delhi Daredevils",
    "punjab kings": "Kings XI Punjab",
    "royal challengers bengaluru": "Royal Challengers Bangalore",
    "rcb": "Royal Challengers Bangalore",
    "csk": "Chennai Super Kings",
    "mi": "Mumbai Indians",
    "kkr": "Kolkata Knight Riders",
    "rr": "Rajasthan Royals",
    "srh": "Sunrisers Hyderabad",
    "dd": "Delhi Daredevils",
    "dc": "Delhi Daredevils",
    "kxip": "Kings XI Punjab",
    "pbks": "Kings XI Punjab",
}
_TEAM_LOOKUP = {team.lower(): team for team in TEAMS} | TEAM_ALIASES

CATEGORICAL = ["batting_team", "bowling_team"]
NUMERIC = ["runs", "wickets", "overs", "runs_last_5", "wickets_last_5"]
FEATURES = CATEGORICAL + NUMERIC
TARGET = "total"
GROUP = "mid"

# Columns required in the raw ball-by-ball file you pasted.
RAW_REQUIRED = {
    "match_id",
    "batting_team",
    "bowling_team",
    "innings",
    "runs_of_bat",
    "wicket_type",
}


class DatasetError(Exception):
    """Raised when the training CSV is missing or malformed."""


def normalize_team(name) -> str | None:
    """Map a team name or abbreviation to the model's canonical team name."""
    if name is None or (isinstance(name, float) and np.isnan(name)):
        return None
    return _TEAM_LOOKUP.get(" ".join(str(name).split()).lower())


def overs_to_balls(overs: float) -> int:
    """Convert cricket notation such as 12.3 to 75 legal balls."""
    whole = int(overs)
    balls = int(round((overs - whole) * 10))
    if not 0 <= balls <= 5:
        raise ValueError(f"Invalid cricket over notation: {overs}")
    return whole * 6 + balls


def _normalise_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [
        str(col).strip().lower().replace("-", "_").replace(" ", "_")
        for col in df.columns
    ]
    return df


def _numeric_column(df: pd.DataFrame, name: str, default: float = 0) -> pd.Series:
    if name not in df.columns:
        return pd.Series(default, index=df.index, dtype="float64")
    return pd.to_numeric(df[name], errors="coerce").fillna(default)


def _is_wicket(value) -> int:
    """Return 1 for a dismissal and 0 for an empty/non-dismissal marker."""
    if pd.isna(value):
        return 0
    text = str(value).strip().lower()
    if not text:
        return 0
    return int(text not in {"retired hurt"})


def _build_from_ball_by_ball(raw: pd.DataFrame) -> pd.DataFrame:
    """Build one training snapshot after each legal ball in each first innings.

    Runs and wickets in the previous-five-overs features cover the current legal
    ball and the preceding 29 legal balls. Runs from wides/no-balls are included.
    """
    missing = sorted(RAW_REQUIRED - set(raw.columns))
    if missing:
        raise DatasetError(
            "Raw ball-by-ball dataset is missing required columns: "
            f"{missing}"
        )

    # This model predicts the completed first-innings score.
    innings_num = pd.to_numeric(raw["innings"], errors="coerce")
    raw = raw.loc[innings_num == 1].copy()
    if raw.empty:
        raise DatasetError("No first-innings rows found in the ball-by-ball dataset.")

    raw["innings"] = 1
    raw["mid"] = raw["match_id"].astype(str)
    raw["batting_team"] = raw["batting_team"].map(normalize_team)
    raw["bowling_team"] = raw["bowling_team"].map(normalize_team)

    raw["runs_of_bat"] = _numeric_column(raw, "runs_of_bat")
    if "extras" in raw.columns:
        raw["extras"] = _numeric_column(raw, "extras")
    else:
        extra_cols = ["wide", "legbyes", "byes", "noballs", "penalty"]
        raw["extras"] = sum(
            (_numeric_column(raw, col) for col in extra_cols),
            start=pd.Series(0.0, index=raw.index),
        )

    raw["event_runs"] = raw["runs_of_bat"] + raw["extras"]
    raw["event_wicket"] = raw["wicket_type"].map(_is_wicket)

    # A wide or no-ball does not count as a legal ball. Missing columns mean zero.
    raw["wide"] = _numeric_column(raw, "wide")
    raw["noballs"] = _numeric_column(raw, "noballs")
    raw["legal_ball"] = (raw["wide"] == 0) & (raw["noballs"] == 0)

    # Keep source order within each innings. Stable sort uses the supplied over
    # value when available and preserves file order for repeated over values.
    raw["_source_order"] = np.arange(len(raw))
    if "over" in raw.columns:
        raw["_over_sort"] = pd.to_numeric(raw["over"], errors="coerce")
        raw = raw.sort_values(
            ["mid", "_over_sort", "_source_order"], kind="stable"
        )
    else:
        raw = raw.sort_values(["mid", "_source_order"], kind="stable")

    snapshots: list[dict] = []

    for mid, group in raw.groupby("mid", sort=False):
        group = group.reset_index(drop=True)
        batting_team = group["batting_team"].iloc[0]
        bowling_team = group["bowling_team"].iloc[0]

        # Events are assigned to the legal ball they precede or represent.
        # Thus a wide/no-ball before a legal ball is included in that snapshot.
        recent_events: deque[tuple[int, float, int]] = deque()
        total_runs = 0.0
        total_wickets = 0
        legal_balls = 0

        for row in group.itertuples(index=False):
            event_runs = float(row.event_runs)
            event_wicket = int(row.event_wicket)
            total_runs += event_runs
            total_wickets += event_wicket

            event_legal = bool(row.legal_ball)
            event_ball_number = legal_balls + 1
            recent_events.append((event_ball_number, event_runs, event_wicket))

            if not event_legal:
                continue

            legal_balls += 1
            while recent_events and recent_events[0][0] <= legal_balls - 30:
                recent_events.popleft()

            last_5_runs = sum(event[1] for event in recent_events)
            last_5_wickets = sum(event[2] for event in recent_events)

            snapshots.append(
                {
                    "mid": mid,
                    "batting_team": batting_team,
                    "bowling_team": bowling_team,
                    "runs": total_runs,
                    "wickets": total_wickets,
                    "overs": legal_balls / 6.0,
                    "runs_last_5": last_5_runs,
                    "wickets_last_5": last_5_wickets,
                }
            )

        # The final total is the sum of all runs in the innings, including
        # extras. Attach it to every snapshot from this match.
        if legal_balls:
            final_total = total_runs
            for snapshot in reversed(snapshots):
                if snapshot["mid"] != mid:
                    break
                snapshot[TARGET] = final_total

    result = pd.DataFrame(snapshots)
    if result.empty:
        raise DatasetError("Could not build training rows from the first innings.")

    return result


def load_raw(csv_path: Path | str = DATA_CSV) -> pd.DataFrame:
    """Load either a prepared training CSV or raw ball-by-ball data."""
    path = Path(csv_path)
    if not path.exists():
        raise DatasetError(
            f"Dataset not found at '{path}'. Put the CSV there or pass its path "
            "with --data."
        )

    try:
        df = pd.read_csv(path)
    except Exception as exc:  # noqa: BLE001
        raise DatasetError(f"Could not read '{path}': {exc}") from exc

    df = _normalise_columns(df)

    # Accept an already prepared dataset as well as the raw ball-by-ball file.
    if set(FEATURES + [TARGET]).issubset(df.columns):
        if GROUP not in df.columns and "match_id" in df.columns:
            df = df.rename(columns={"match_id": GROUP})
        return df

    return _build_from_ball_by_ball(df)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize teams, validate features and keep usable training snapshots."""
    df = _normalise_columns(df)

    if GROUP not in df.columns and "match_id" in df.columns:
        df = df.rename(columns={"match_id": GROUP})

    missing = [col for col in FEATURES + [TARGET] if col not in df.columns]
    if missing:
        raise DatasetError(f"Dataset is missing required columns: {missing}")

    keep = [col for col in [GROUP] + FEATURES + [TARGET] if col in df.columns]
    df = df[keep].copy()
    original_count = len(df)

    df["batting_team"] = df["batting_team"].map(normalize_team)
    df["bowling_team"] = df["bowling_team"].map(normalize_team)
    df = df.dropna(subset=CATEGORICAL)

    for col in NUMERIC + [TARGET]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=NUMERIC + [TARGET])

    # Keep rows after the first five overs, matching the original training setup.
    df = df[df["overs"] >= 5.0]
    df = df[
        (df["overs"] <= 20.0)
        & df["wickets"].between(0, 10)
        & df["wickets_last_5"].between(0, 10)
    ]
    df = df[
        (df["runs"] >= 0)
        & (df["runs_last_5"] >= 0)
        & (df[TARGET] >= df["runs"])
    ]
    df = df[df["batting_team"] != df["bowling_team"]].drop_duplicates()

    log.info("Cleaning: %d -> %d rows", original_count, len(df))
    if len(df) < 50:
        raise DatasetError(
            f"Only {len(df)} usable rows after cleaning - not enough to train."
        )
    return df.reset_index(drop=True)


def load_and_clean(csv_path: Path | str = DATA_CSV) -> pd.DataFrame:
    return clean(load_raw(csv_path))


def split_data(df: pd.DataFrame, test_size: float = 0.2, seed: int = 42):
    """Split by match where possible to avoid match-level leakage."""
    if GROUP in df.columns:
        gss = GroupShuffleSplit(
            n_splits=1, test_size=test_size, random_state=seed
        )
        train_indices, test_indices = next(
            gss.split(df, groups=df[GROUP])
        )
        strategy = "group-by-match"
    else:
        log.warning(
            "No 'mid' column: falling back to a random row split "
            "(optimistic scores)."
        )
        train_indices, test_indices = train_test_split(
            np.arange(len(df)),
            test_size=test_size,
            random_state=seed,
        )
        strategy = "random-rows"

    return df.iloc[train_indices], df.iloc[test_indices], strategy


def make_preprocessor(scale_numeric: bool = False) -> ColumnTransformer:
    """One-hot encode teams and optionally scale numeric features."""
    return ColumnTransformer(
        [
            (
                "teams",
                OneHotEncoder(
                    categories=[TEAMS, TEAMS],
                    handle_unknown="error",
                    sparse_output=False,
                ),
                CATEGORICAL,
            ),
            (
                "num",
                StandardScaler() if scale_numeric else "passthrough",
                NUMERIC,
            ),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )