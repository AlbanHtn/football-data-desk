"""Cached reads. The time of the last build is part of the key, so a new build shows at once."""

import streamlit as st

from football_desk import players
from football_desk.config import LIGUE_1

FOLDER = LIGUE_1.base_dir


def built_at() -> int:
    return (FOLDER / "indicators.parquet").stat().st_mtime_ns


@st.cache_data(show_spinner=False, max_entries=200)
def _read(query: str, build: int, *parameters):
    return getattr(players, query)(FOLDER, *parameters)


def player_names() -> list[str]:
    return _read("player_names", built_at())


def ranking(family: str, indicator: str) -> list[dict]:
    return _read("ranking", built_at(), family, indicator)


def player_sheet(name: str) -> players.PlayerSheet | None:
    return _read("player_sheet", built_at(), name)
