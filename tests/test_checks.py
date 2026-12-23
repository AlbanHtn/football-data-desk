from datetime import date

import made_up_match as made_up
import polars as pl
import pytest

from football_desk.build import combine, write_tables
from football_desk.checks import connect, run_checks
from football_desk.config import Competition, MissingMatch
from football_desk.indicators import write_indicators
from football_desk.matches import write_matches
from football_desk.parse import parse_match
from football_desk.probabilities import SCHEMA, write_probabilities
from football_desk.rounds import write_rounds
from football_desk.stability import write_stability
from football_desk.styles import write_styles
from football_desk.teams import write_teams

RETURN_LEG = MissingMatch("T2", "T1", 1, "2016-01-10", "0-0")
INVENTED = Competition("invented", "Invented", 0, 0, 1, 2, missing=(RETURN_LEG,), division="L")

NO_RESULTS = pl.DataFrame(schema=SCHEMA)


@pytest.fixture
def tables():
    rows = parse_match(made_up.match(), made_up.lineups(), made_up.events())
    return combine([{name: pl.DataFrame(r, infer_schema_length=None) for name, r in rows.items()}])


def failed(tables, folder, past=NO_RESULTS):
    write_tables(tables, folder)
    write_indicators(connect(folder), folder)
    write_stability(connect(folder), folder, draws=2)
    write_styles(connect(folder), folder, draws=2)
    write_teams(connect(folder), folder, INVENTED.missing)
    write_matches(connect(folder), folder)
    write_probabilities(connect(folder), folder, past, INVENTED)
    write_rounds(connect(folder), folder)
    return [result.name for result in run_checks(folder, INVENTED) if result.failures]


def test_the_invented_match_passes_every_check(tables, tmp_path):
    assert failed(tables, tmp_path) == []


def test_a_wrong_score_is_caught(tables, tmp_path):
    tables["matches"] = tables["matches"].with_columns(home_score=pl.lit(3))
    assert failed(tables, tmp_path) == ["Goals counted in the events equal the official score"]


def test_wrong_minutes_are_caught(tables, tmp_path):
    tables["appearances"] = tables["appearances"].with_columns(
        minutes=pl.when(pl.col("player_id") == 112).then(95.0).otherwise("minutes")
    )
    assert "Team minutes equal eleven times the match, less the players lost" in failed(
        tables, tmp_path
    )


def test_a_repeated_event_is_caught(tables, tmp_path):
    tables["events"] = pl.concat([tables["events"], tables["events"].tail(1)])
    assert failed(tables, tmp_path) == ["No duplicated key in any table"]


def test_only_the_sent_off_player_differs_from_the_team_sheet(tables):
    gap = (
        tables["squads"]
        .join(tables["appearances"], on=["match_id", "player_id"])
        .filter((pl.col("listed_minutes") - pl.col("minutes")).abs() > 0.05)
    )
    assert gap["player_id"].to_list() == [206]


def test_another_score_in_the_past_results_is_caught(tables, tmp_path):
    (day,) = tables["matches"]["match_date"]
    before = date(2015, 1, 1)
    rows = [
        ("L", before, "T1", "T2", 1, 0, None, None, None),
        ("L", date(2016, 1, 10), "T2", "T1", 0, 0, None, None, None),
        ("L", day, "T1", "T2", 0, 5, None, None, None),
    ]
    past = pl.DataFrame(rows, schema=SCHEMA, orient="row")
    assert failed(tables, tmp_path, past) == [
        "The past results give every match of the season the same date and score"
    ]
