"""Queries behind the app. They only read the ready tables.

Connections are closed after each call: on Windows an open file would block the next build.
"""

from dataclasses import dataclass
from pathlib import Path

import duckdb

from football_desk.checks import connect


@dataclass(frozen=True)
class PlayerSheet:
    season: dict
    indicators: dict[str, dict]
    positions: list[tuple[str, float]]
    team_matches: int


@dataclass(frozen=True)
class TeamSheet:
    season: dict
    indicators: dict[str, dict]
    players: list[dict]


def fetch(connection: duckdb.DuckDBPyConnection, sql: str, *parameters) -> list[dict]:
    cursor = connection.execute(sql, list(parameters))
    names = [column[0] for column in cursor.description]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def player_names(folder: Path) -> list[str]:
    with connect(folder) as connection:
        rows = fetch(
            connection,
            "SELECT known_as FROM players SEMI JOIN player_seasons USING (player_id) ORDER BY 1",
        )
        return [row["known_as"] for row in rows]


def ranking(folder: Path, family: str, indicator: str) -> list[dict]:
    """Every player of the group with enough minutes; those without a rank come last."""
    with connect(folder) as connection:
        return fetch(
            connection,
            """
            SELECT i.rank, i.value, i.attempts, p.known_as, t.team, s.*
            FROM indicators i
            JOIN player_seasons s USING (player_id)
            JOIN players p USING (player_id)
            JOIN teams t USING (team_id)
            WHERE i.family = ? AND i.indicator = ? AND s.ranked
            ORDER BY i.rank NULLS LAST, p.known_as
            """,
            family,
            indicator,
        )


def player_sheet(folder: Path, name: str) -> PlayerSheet | None:
    with connect(folder) as connection:
        found = fetch(
            connection,
            """
            SELECT s.*, p.known_as, t.team
            FROM player_seasons s
            JOIN players p USING (player_id)
            JOIN teams t USING (team_id)
            WHERE p.known_as = ?
            """,
            name,
        )
        if not found:
            return None
        (season,) = found
        indicators = fetch(
            connection,
            """
            SELECT i.*, (
                SELECT median(value) FROM indicators j
                WHERE j.indicator = i.indicator AND j.family = i.family AND j.rank IS NOT NULL
            ) AS median
            FROM indicators i WHERE player_id = ?
            """,
            season["player_id"],
        )
        positions = fetch(
            connection,
            """
            SELECT position, sum(minutes) AS minutes FROM stints
            WHERE player_id = ? GROUP BY position ORDER BY minutes DESC, position
            """,
            season["player_id"],
        )
        (team,) = fetch(
            connection,
            "SELECT count(*) AS matches FROM matches WHERE ? IN (home_team_id, away_team_id)",
            season["team_id"],
        )
        return PlayerSheet(
            season=season,
            indicators={row["indicator"]: row for row in indicators},
            positions=[(row["position"], row["minutes"]) for row in positions],
            team_matches=team["matches"],
        )


def teams(folder: Path) -> list[dict]:
    """One row per team in league order, with every indicator as a column."""
    with connect(folder) as connection:
        rows = fetch(
            connection,
            """
            SELECT t.team, s.place, s.points, i.indicator, i.value
            FROM team_seasons s
            JOIN teams t USING (team_id)
            JOIN team_indicators i USING (team_id)
            ORDER BY s.place, t.team
            """,
        )
    table: dict[str, dict] = {}
    for row in rows:
        team = table.setdefault(row["team"], {k: row[k] for k in ("team", "place", "points")})
        team[row["indicator"]] = row["value"]
    return list(table.values())


def team_sheet(folder: Path, name: str) -> TeamSheet | None:
    with connect(folder) as connection:
        found = fetch(
            connection,
            "SELECT t.team, s.* FROM team_seasons s JOIN teams t USING (team_id) WHERE t.team = ?",
            name,
        )
        if not found:
            return None
        (season,) = found
        indicators = fetch(
            connection,
            """
            WITH league AS (
                SELECT *, count(value) OVER same AS teams, median(value) OVER same AS median,
                       min(value) OVER same AS lowest, max(value) OVER same AS highest,
                       rank() OVER (PARTITION BY indicator ORDER BY value DESC) AS from_highest
                FROM team_indicators WINDOW same AS (PARTITION BY indicator)
            )
            SELECT * FROM league WHERE team_id = ?
            """,
            season["team_id"],
        )
        players = fetch(
            connection,
            """
            SELECT p.known_as, s.family, s.minutes, s.matches
            FROM player_seasons s JOIN players p USING (player_id)
            WHERE s.team_id = ? AND s.ranked
            ORDER BY s.minutes DESC, p.known_as
            """,
            season["team_id"],
        )
    return TeamSheet(
        season=season,
        indicators={row["indicator"]: row for row in indicators},
        players=players,
    )
