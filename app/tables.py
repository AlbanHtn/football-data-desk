"""Cached reads. The time of the last build is part of the key, so a new build shows at once."""

import streamlit as st

from football_desk import queries
from football_desk.config import LIGUE_1

FOLDER = LIGUE_1.base_dir


def built_at() -> int:
    return (FOLDER / "indicators.parquet").stat().st_mtime_ns


@st.cache_data(show_spinner=False, max_entries=200)
def _read(query: str, build: int, *parameters):
    return getattr(queries, query)(FOLDER, *parameters)


def player_names() -> list[str]:
    return _read("player_names", built_at())


def ranked_players() -> dict[str, str]:
    return _read("ranked_players", built_at())


def rank_stability() -> list[dict]:
    return _read("rank_stability", built_at())


def ranking(family: str, indicator: str) -> list[dict]:
    return _read("ranking", built_at(), family, indicator)


def player_sheet(name: str) -> queries.PlayerSheet | None:
    return _read("player_sheet", built_at(), name)


def teams() -> list[dict]:
    return _read("teams", built_at())


def team_sheet(name: str) -> queries.TeamSheet | None:
    return _read("team_sheet", built_at(), name)


def matches() -> list[dict]:
    return _read("matches", built_at())


def match_sheet(home: str, away: str) -> queries.MatchSheet | None:
    return _read("match_sheet", built_at(), home, away)


def match_weeks() -> list[int]:
    return _read("match_weeks", built_at())


def round_sheet(week: int) -> queries.RoundSheet:
    return _read("round_sheet", built_at(), week)


def probability_scores() -> list[dict]:
    return _read("probability_scores", built_at())


def calibration() -> list[dict]:
    return _read("calibration", built_at())
