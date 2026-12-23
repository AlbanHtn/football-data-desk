"""Player queries behind the app. They only read the ready tables.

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
