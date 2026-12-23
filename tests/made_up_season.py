"""A fuller invented match, counted by hand, and the tables built from it."""

from pathlib import Path

import made_up_match as made_up
import polars as pl

from football_desk.build import combine, write_tables
from football_desk.checks import connect
from football_desk.config import Competition, MissingMatch
from football_desk.indicators import write_indicators
from football_desk.matches import write_matches
from football_desk.parse import parse_match
from football_desk.probabilities import SCHEMA, write_probabilities
from football_desk.rounds import write_rounds
from football_desk.stability import write_stability
from football_desk.styles import write_styles
from football_desk.teams import write_teams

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
    from_corner = add("Shot", STRIKER, play_pattern=kind("From Corner"), **shot(0.3, "Blocked"))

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
        **ball((60, 40), (110, 40), outcome=kind("Incomplete"), cross=True),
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
    # Only three of these five are outside the own 40%.
    high, low = {"location": [48.0, 40.0]}, {"location": [47.9, 40.0]}
    tackle = {"type": kind("Tackle"), "outcome": kind("Success In Play")}
    add("Duel", MIDFIELDER, duel=tackle, **high)
    add("Duel", MIDFIELDER, duel=tackle | {"outcome": kind("Lost Out")}, **high)
    add("Dribbled Past", MIDFIELDER, **low)
    add("Interception", MIDFIELDER, interception={"outcome": kind("Won")}, **high)
    add("Interception", MIDFIELDER, interception={"outcome": kind("Lost In Play")}, **low)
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


LEAGUE = Competition("invented", "Invented", 0, 0, 1, 2, division="L")
RETURN_LEG = MissingMatch("T2", "T1", 1, "2016-01-10", "0-0")


def frames(match_id=1, date="2016-02-27", home_score=2, away_score=1):
    """The tables of one match; copies only differ by their identifiers, date and score."""
    match = made_up.match() | {
        "match_id": match_id,
        "match_date": date,
        "home_score": home_score,
        "away_score": away_score,
    }
    rows = parse_match(match, made_up.lineups(), script())
    tables = {name: pl.DataFrame(r, infer_schema_length=None) for name, r in rows.items()}
    for name in ("events", "shots", "passes"):
        tables[name] = tables[name].with_columns(
            pl.col("event_id", "^(key_pass|assisted_shot)_id$") + f"-{match_id}"
        )
    return tables


def past_results(*rows):
    """Date, home, away, goals and odds of matches of the invented league."""
    return pl.DataFrame([("L", *row) for row in rows], schema=SCHEMA, orient="row")


def write_season(folder: Path, matches=None, missing=(RETURN_LEG,), past=None) -> None:
    write_tables(combine(matches or [frames()]), folder)
    write_indicators(connect(folder), folder, min_minutes=90, min_attempts=3)
    write_stability(connect(folder), folder, draws=10)
    write_styles(connect(folder), folder, draws=10)
    write_teams(connect(folder), folder, missing)
    write_matches(connect(folder), folder, min_matches=2)
    past = past_results() if past is None else past
    write_probabilities(connect(folder), folder, past, LEAGUE)
    write_rounds(connect(folder), folder)
