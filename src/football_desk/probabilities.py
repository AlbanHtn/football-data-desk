"""Win, draw and loss probabilities before each match, from the goals of the past matches.

Each team has an attack and a defence rate. A match gets two expected goals and, from two Poisson
distributions, the probability of every score. Only matches of an earlier date are used.
"""

from datetime import date
from itertools import groupby
from pathlib import Path

import duckdb
import numpy as np
import polars as pl

from football_desk.config import Competition
from football_desk.teams import save

# Chosen on the seasons 2010-11 to 2014-15, before looking at 2015-16.
HALF_LIFE = 365
WINDOW = 5 * 365
# Goals added to both sides of every rate, so a team without history starts at the average.
PRIOR_GOALS = 1.5
MOST_GOALS = 10

SCHEMA = {
    "division": pl.String,
    "match_date": pl.Date,
    "home": pl.String,
    "away": pl.String,
    "home_goals": pl.Int32,
    "away_goals": pl.Int32,
    "odds_home": pl.Float64,
    "odds_draw": pl.Float64,
    "odds_away": pl.Float64,
}
COLUMNS = ("Div", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "B365H", "B365D", "B365A")


def read_past_results(folder: Path, names: dict[str, str]) -> pl.DataFrame:
    """All the football-data.co.uk files of a folder, with the team names of the base."""
    parts = [
        pl.read_csv(
            file, infer_schema=False, encoding="utf8-lossy", truncate_ragged_lines=True
        ).select(pl.col(old).alias(new) for old, new in zip(COLUMNS, SCHEMA, strict=True))
        for file in sorted(folder.glob("*.csv"))
    ]
    if not parts:
        return pl.DataFrame(schema=SCHEMA)
    day = pl.col("match_date")
    return (
        pl.concat(parts)
        .filter(pl.col("home").is_not_null())
        # The files write the year with two or four digits.
        .with_columns(
            pl.when(day.str.len_chars() == 8)
            .then(day.str.to_date("%d/%m/%y", strict=False))
            .otherwise(day.str.to_date("%d/%m/%Y", strict=False)),
            pl.col("home", "away").replace(names),
        )
        .cast(SCHEMA)
        .unique()
        .sort("match_date", "division", "home")
    )


class Rates:
    """Attack and defence of every team, kept from one date to the next to converge faster."""

    def __init__(self, teams: int):
        self.attack = np.ones(teams)
        self.defence = np.ones(teams)
        self.home_goals = self.away_goals = 1.0

    def fit(self, home, away, home_goals, away_goals, weight) -> None:
        teams = len(self.attack)

        def total(team, values):
            return np.bincount(team, weight * values, teams)

        scored = total(home, home_goals) + total(away, away_goals) + PRIOR_GOALS
        conceded = total(away, home_goals) + total(home, away_goals) + PRIOR_GOALS
        for _ in range(500):
            previous = np.concatenate([self.attack, self.defence])
            self.home_goals = (weight @ home_goals) / (
                weight @ (self.attack[home] * self.defence[away])
            )
            self.away_goals = (weight @ away_goals) / (
                weight @ (self.attack[away] * self.defence[home])
            )
            self.attack = scored / (
                total(home, self.home_goals * self.defence[away])
                + total(away, self.away_goals * self.defence[home])
                + PRIOR_GOALS
            )
            self.defence = conceded / (
                total(away, self.home_goals * self.attack[home])
                + total(home, self.away_goals * self.attack[away])
                + PRIOR_GOALS
            )
            # Only the products count. The prior puts both averages at one, so going there directly
            # leaves the solution unchanged and settles much faster.
            self.attack /= self.attack.mean()
            self.defence /= self.defence.mean()
            if np.abs(np.concatenate([self.attack, self.defence]) - previous).max() < 1e-9:
                return
        raise RuntimeError("The attack and defence rates did not settle")

    def expected(self, home: int, away: int) -> tuple[float, float]:
        return (
            float(self.home_goals * self.attack[home] * self.defence[away]),
            float(self.away_goals * self.attack[away] * self.defence[home]),
        )


def outcomes(home_goals: float, away_goals: float) -> tuple[float, float, float]:
    """Probability of a home win, a draw and an away win, from two independent Poisson laws."""
    goals = np.arange(MOST_GOALS + 1)
    factorials = np.cumprod(np.maximum(goals, 1), dtype=float)
    scores = np.outer(home_goals**goals / factorials, away_goals**goals / factorials)
    scores /= scores.sum()
    return (
        float(np.tril(scores, -1).sum()),
        float(np.trace(scores)),
        float(np.triu(scores, 1).sum()),
    )


def forecast(past: pl.DataFrame, division: str, start: date) -> list[tuple]:
    """Teams, expected goals and probabilities of the matches of a division from a date on."""
    teams = {t: i for i, t in enumerate(sorted({*past["home"], *past["away"]}))}
    home = np.array([teams[t] for t in past["home"]])
    away = np.array([teams[t] for t in past["away"]])
    home_goals, away_goals = past["home_goals"].to_numpy(), past["away_goals"].to_numpy()
    days = past["match_date"].to_numpy().astype("datetime64[D]").astype(int)
    rates, rows = Rates(len(teams)), []
    coming = past.filter(pl.col("division") == division, pl.col("match_date") >= start)
    for day, matches in groupby(coming.iter_rows(named=True), lambda m: m["match_date"]):
        today = (day - date(1970, 1, 1)).days
        known = (days < today) & (days >= today - WINDOW)
        if not known.any():
            continue
        rates.fit(
            home[known],
            away[known],
            home_goals[known],
            away_goals[known],
            0.5 ** ((today - days[known]) / HALF_LIFE),
        )
        for match in matches:
            goals = rates.expected(teams[match["home"]], teams[match["away"]])
            rows.append((match["home"], match["away"], *goals, *outcomes(*goals)))
    return rows


# The bookmaker's margin is taken off by scaling the three inverse odds to a total of one.
PROBABILITIES = """
CREATE TEMP TABLE probabilities AS
WITH season AS (
    SELECT r.home_team_id, r.away_team_id, r.match_id, h.team AS home, a.team AS away
    FROM results r
    JOIN teams h ON h.team_id = r.home_team_id
    JOIN teams a ON a.team_id = r.away_team_id
), usual AS (
    SELECT avg((home_goals > away_goals)::INT) AS p_home,
           avg((home_goals = away_goals)::INT) AS p_draw,
           avg((home_goals < away_goals)::INT) AS p_away
    FROM past_results WHERE division = $division AND match_date < $start
), market AS (
    SELECT home, away, 1 / odds_home AS h, 1 / odds_draw AS d, 1 / odds_away AS a
    FROM past_results WHERE division = $division AND match_date >= $start
), sources AS (
    SELECT home, away, 'model' AS source, * EXCLUDE (home, away) FROM forecast
    UNION ALL
    SELECT home, away, 'odds', NULL, NULL, h / (h + d + a), d / (h + d + a), a / (h + d + a)
    FROM market WHERE h + d + a IS NOT NULL
    UNION ALL
    SELECT home, away, 'naive', NULL, NULL, usual.* FROM market, usual WHERE p_home IS NOT NULL
)
SELECT home_team_id, away_team_id, match_id, sources.* EXCLUDE (home, away)
FROM season JOIN sources USING (home, away)
"""


def write_probabilities(
    connection: duckdb.DuckDBPyConnection,
    folder: Path,
    past: pl.DataFrame,
    competition: Competition,
) -> None:
    """Add `past_results` and `probabilities` to a folder; both are empty without past results."""
    (start,) = connection.execute("SELECT min(match_date) FROM results").fetchone()
    past.write_parquet(folder / "past_results.parquet")
    connection.execute(
        "CREATE OR REPLACE TEMP VIEW past_results AS"
        f" SELECT * FROM '{(folder / 'past_results.parquet').as_posix()}'"
    )
    connection.execute(
        "CREATE TEMP TABLE forecast (home VARCHAR, away VARCHAR, expected_home DOUBLE,"
        " expected_away DOUBLE, p_home DOUBLE, p_draw DOUBLE, p_away DOUBLE)"
    )
    rows = forecast(past, competition.division, start)
    if rows:
        connection.executemany("INSERT INTO forecast VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
    connection.execute(PROBABILITIES, {"division": competition.division, "start": start})
    save(connection, folder, "probabilities", "home_team_id, away_team_id, source")
