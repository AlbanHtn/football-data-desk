"""Same invented match as for the players; expected values worked out by hand."""

import polars as pl
import pytest
from made_up_season import AWAY, HOME, write_season


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    folder = tmp_path_factory.mktemp("season")
    write_season(folder)
    return folder


def row(folder, team, indicator):
    return pl.read_parquet(folder / "team_indicators.parquet").row(
        by_predicate=(pl.col("team_id") == team) & (pl.col("indicator") == indicator), named=True
    )


@pytest.mark.parametrize(
    ("team", "indicator", "expected"),
    [
        (HOME, "pass_share", 100 * 7 / 9),
        # Two passes of the away keeper, three home actions outside the own 40%.
        (HOME, "ppda", 2 / 3),
        (AWAY, "ppda", None),
        (HOME, "long_pass_share", 0),
        (AWAY, "long_pass_share", 100),
        (HOME, "cross_share", 100 * 1 / 2),
        (HOME, "np_xg", (0.4 + 0.2 + 0.1 + 0.3) * 90 / 95),
        (AWAY, "np_xg_against", (0.4 + 0.2 + 0.1 + 0.3) * 90 / 95),
        (HOME, "np_shots", 4 * 90 / 95),
        (HOME, "np_shots_against", 1 * 90 / 95),
        (HOME, "xg_per_shot", 1.0 / 4),
        # The penalty and the own goal count for neither side.
        (HOME, "goals_minus_xg", 1 - 1.0),
        (HOME, "xg_minus_conceded", 0.1 - 1),
        (HOME, "set_piece_xg", 0.3 * 90 / 95),
        (AWAY, "set_piece_xg_against", 0.3 * 90 / 95),
    ],
)
def test_team_indicator_matches_the_hand_count(folder, team, indicator, expected):
    assert row(folder, team, indicator)["value"] == pytest.approx(expected)


def test_only_quality_is_ranked_and_conceding_less_ranks_higher(folder):
    assert row(folder, HOME, "np_xg_against")["rank"] == 1
    assert row(folder, AWAY, "np_xg_against")["rank"] == 2
    assert row(folder, HOME, "pass_share")["rank"] is None
    assert row(folder, HOME, "goals_minus_xg")["rank"] is None


def test_league_table_adds_the_match_without_events(folder):
    home, away = pl.read_parquet(folder / "team_seasons.parquet").rows(named=True)
    assert (home["matches"], home["measured_matches"]) == (2, 1)
    assert (home["points"], home["place"]) == (4, 1)
    assert (away["points"], away["goals"], away["goals_against"]) == (1, 1, 2)
