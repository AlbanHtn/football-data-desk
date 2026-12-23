"""Every expected value below was worked out by hand from the script of the match."""

import made_up_match as made_up
import polars as pl
import pytest

from football_desk.build import combine, write_tables
from football_desk.checks import connect
from football_desk.indicators import write_indicators
from football_desk.parse import parse_match

HOME, AWAY = made_up.HOME, made_up.AWAY
MIDFIELDER, STRIKER, KEEPER = 106, 110, 201


def ball(start, end, **details):
    return {
        "location": list(start),
        "pass": {"length": 1.0, "end_location": list(end), **details},
    }


def shot(xg, outcome, kind="Open Play", **details):
    extra = made_up.goal(xg)
    extra["shot"] |= {
        "type": made_up.named(0, kind),
        "outcome": made_up.named(0, outcome),
        **details,
    }
    return extra


def kind(name):
    return made_up.named(0, name)


def script():
    s = made_up.Script()
    s.events = made_up.events()  # striker 110 scores with 0.4 xG in 95 minutes

    def add(event, player, **extra):
        team = player // 100
        return s.add(event, 1, "30:00", team, player, **extra)

    # Shots of the striker: one saved, one off target, one penalty that must not count.
    saved = add("Shot", STRIKER, **shot(0.2, "Saved"))
    add("Shot", STRIKER, **shot(0.1, "Off T"))
    add("Shot", STRIKER, **shot(0.78, "Goal", "Penalty"))
    from_corner = add("Shot", STRIKER, **shot(0.3, "Blocked"))

    # Passes of the midfielder.
    add("Pass", MIDFIELDER, **ball((90, 40), (105, 40), assisted_shot_id=saved))  # box, +15
    add(
        "Pass",
        MIDFIELDER,
        **ball((120, 0), (110, 40), type=kind("Corner"), assisted_shot_id=from_corner),
    )
    add("Pass", MIDFIELDER, under_pressure=True, **ball((50, 40), (59, 40)))  # +9: not enough
    add("Pass", MIDFIELDER, under_pressure=True, **ball((50, 40), (60, 40)))  # +10: counts
    add("Pass", MIDFIELDER, **ball((20, 40), (47, 40)))  # +27, but still in the own 40%
    add(
        "Pass",
        MIDFIELDER,
        under_pressure=True,
        **ball((60, 40), (110, 40), outcome=kind("Incomplete")),
    )

    # Carries, dribbles, losses and receipts of the midfielder.
    add("Carry", MIDFIELDER, location=[60.0, 40.0], carry={"end_location": [75.0, 40.0]})
    add("Carry", MIDFIELDER, location=[75.0, 40.0], carry={"end_location": [60.0, 40.0]})
    add("Dribble", MIDFIELDER, dribble={"outcome": kind("Complete")})
    add("Dribble", MIDFIELDER, dribble={"outcome": kind("Incomplete")})
    add("Miscontrol", MIDFIELDER)
    for _ in range(4):
        add("Ball Receipt*", MIDFIELDER)
    add("Ball Receipt*", MIDFIELDER, ball_receipt={"outcome": kind("Incomplete")})

    # Defending: two tackles, one of them won, beaten once, one interception won, one lost.
    add("Duel", MIDFIELDER, duel={"type": kind("Tackle"), "outcome": kind("Success In Play")})
    add("Duel", MIDFIELDER, duel={"type": kind("Tackle"), "outcome": kind("Lost Out")})
    add("Dribbled Past", MIDFIELDER)
    add("Interception", MIDFIELDER, interception={"outcome": kind("Won")})
    add("Interception", MIDFIELDER, interception={"outcome": kind("Lost In Play")})
    add("Pressure", MIDFIELDER)

    # Aerials: one won through a clearance, two lost.
    add("Clearance", MIDFIELDER, clearance={"aerial_won": True})
    add("Duel", MIDFIELDER, duel={"type": kind("Aerial Lost")})
    add("Duel", MIDFIELDER, duel={"type": kind("Aerial Lost")})

    # Away keeper: one claim, one long pass out of two.
    add("Goal Keeper", KEEPER, goalkeeper={"type": kind("Collected"), "outcome": kind("Success")})
    add("Goal Keeper", KEEPER, goalkeeper={"type": kind("Shot Faced")})
    add("Pass", KEEPER, **(ball((5, 40), (60, 40)) | {}))
    add("Pass", KEEPER, **ball((5, 40), (60, 40), outcome=kind("Out")))
    for event in s.events[-2:]:
        event["pass"]["length"] = 55.0
    return s.events


@pytest.fixture(scope="module")
def season(tmp_path_factory):
    folder = tmp_path_factory.mktemp("season")
    rows = parse_match(made_up.match(), made_up.lineups(), script())
    write_tables(
        combine([{name: pl.DataFrame(r, infer_schema_length=None) for name, r in rows.items()}]),
        folder,
    )
    write_indicators(connect(folder), folder, min_minutes=90, min_attempts=3)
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
