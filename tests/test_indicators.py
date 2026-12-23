"""Every expected value below was worked out by hand from the script of the match."""

import polars as pl
import pytest
from made_up_season import KEEPER, MIDFIELDER, STRIKER, write_season


@pytest.fixture(scope="module")
def season(tmp_path_factory):
    folder = tmp_path_factory.mktemp("season")
    write_season(folder)
    return pl.read_parquet(folder / "indicators.parquet")


def row(season, player, indicator):
    return season.row(
        by_predicate=(pl.col("player_id") == player) & (pl.col("indicator") == indicator),
        named=True,
    )


@pytest.mark.parametrize(
    ("player", "indicator", "expected"),
    [
        (STRIKER, "np_xg", (0.4 + 0.2 + 0.1 + 0.3) * 90 / 95),
        (MIDFIELDER, "xg_assisted", 0.2 * 90 / 95),
        (MIDFIELDER, "passes_into_box", 1 * 90 / 95),
        (MIDFIELDER, "progressive_passes", 2 * 90 / 95),
        (MIDFIELDER, "progressive_carries", 1 * 90 / 95),
        (MIDFIELDER, "pressured_pass_rate", 100 * 2 / 3),
        (MIDFIELDER, "dribbles", 1 * 90 / 95),
        (MIDFIELDER, "losses", 100 * 2 / 4),
        (MIDFIELDER, "pressures", 1 * 90 / 95),
        (MIDFIELDER, "ball_wins", 2 * 90 / 95),
        (MIDFIELDER, "dribblers_stopped", 100 * 2 / 3),
        (MIDFIELDER, "aerials_won", 100 * 1 / 3),
        (KEEPER, "save_rate", 100 * 1 / 2),
        (KEEPER, "claims", 1 * 90 / 95),
        (KEEPER, "long_pass_rate", 100 * 1 / 2),
    ],
)
def test_indicator_matches_the_hand_count(season, player, indicator, expected):
    assert row(season, player, indicator)["value"] == pytest.approx(expected)


def test_ranks_leave_out_short_spells_and_small_samples(season):
    # 109 and 112 share a place on the wing and stay under 90 minutes; 206 is sent off.
    assert row(season, 109, "np_xg")["rank"] is None
    assert row(season, 206, "np_xg")["rank"] is None
    # Two shots on target faced, three needed.
    assert row(season, KEEPER, "save_rate")["rank"] is None
    # Ranked midfielders: three at home, two away.
    midfielder = row(season, MIDFIELDER, "ball_wins")
    assert (midfielder["rank"], midfielder["ranked_players"]) == (1, 5)


def test_fewer_losses_rank_higher(season):
    ranked = season.filter((pl.col("indicator") == "losses") & pl.col("rank").is_not_null())
    assert ranked["player_id"].to_list() == [MIDFIELDER]


def test_goalkeepers_and_outfield_players_have_separate_indicators(season):
    keeper = season.filter(pl.col("player_id") == KEEPER)["indicator"].to_list()
    assert sorted(keeper) == ["claims", "long_pass_rate", "save_rate"]
