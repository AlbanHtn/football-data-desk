"""What was known before each match, and what the match itself showed.

"Before" only uses matches played on an earlier date. Match weeks are no help: some matches were
played weeks after the usual date of theirs.
"""

from pathlib import Path

import duckdb

from football_desk.teams import STANDINGS, indicator_values, save

MIN_MATCHES = 10


def write_matches(
    connection: duckdb.DuckDBPyConnection, folder: Path, min_matches: int = MIN_MATCHES
) -> None:
    """Add `before_matches`, `before_indicators` and `match_indicators` to a folder.

    Ranks before a match need `min_matches` measured matches on both sides.
    """
    connection.execute(
        "CREATE TEMP TABLE cutoffs AS SELECT DISTINCT match_date AS cutoff FROM matches"
    )
    connection.execute(f"CREATE TEMP TABLE standings AS {STANDINGS}")
    connection.execute("""
        CREATE TEMP TABLE before_matches AS
        SELECT m.match_id, s.* EXCLUDE (cutoff)
        FROM matches m
        JOIN standings s ON s.cutoff = m.match_date
                        AND s.team_id IN (m.home_team_id, m.away_team_id)
    """)
    connection.execute(f"""
        CREATE TEMP TABLE before_indicators AS
        WITH placed AS (
            SELECT cutoff, team_id, indicator, kind, value,
                   rank() OVER (same ORDER BY value * direction DESC NULLS LAST) AS rank,
                   rank() OVER (same ORDER BY value DESC NULLS LAST) AS from_highest,
                   count(value) OVER same AS teams
            FROM ({indicator_values("standings", "cutoff", "team_id")})
            WINDOW same AS (PARTITION BY cutoff, indicator)
        ), enough AS (
            SELECT match_id, count(*) = 2 AND min(measured_matches) >= {min_matches} AS enough
            FROM before_matches GROUP BY match_id
        )
        SELECT b.match_id, b.team_id, p.indicator, p.kind, p.value,
               CASE WHEN enough AND kind = 'quality' AND value IS NOT NULL THEN rank END AS rank,
               CASE WHEN enough AND value IS NOT NULL THEN from_highest END AS from_highest,
               p.teams
        FROM before_matches b
        JOIN matches m USING (match_id)
        JOIN enough USING (match_id)
        JOIN placed p ON p.cutoff = m.match_date AND p.team_id = b.team_id
    """)
    connection.execute(f"""
        CREATE TEMP TABLE match_indicators AS
        SELECT match_id, team_id, indicator, kind, value
        FROM ({indicator_values("team_matches", "match_id", "team_id")})
    """)
    save(connection, folder, "before_matches", "match_id, team_id")
    save(connection, folder, "before_indicators", "match_id, team_id, indicator")
    save(connection, folder, "match_indicators", "match_id, team_id, indicator")
