"""Team indicators over the season.

Style describes a team without saying good or bad. Quality is ranked over the league. Facts are
shown without a rank, because they hardly repeat from one half of the season to the other.
Shots and goals leave penalties and own goals out. Every team attacks towards x = 120.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import duckdb

from football_desk.config import MissingMatch
from football_desk.indicators import LONG_PASS_YARDS, RESTARTS, in_box

# Pressing is measured outside the pressing team's own 40%, where the opponent builds up.
BUILD_UP_END = 72
OWN_40_PERCENT = 48


@dataclass(frozen=True)
class TeamIndicator:
    key: str
    kind: str
    value: str
    higher_is_better: bool = True


PER_90 = "/ (seconds / 5400)"

TEAM_INDICATORS = (
    TeamIndicator("pass_share", "style", "100.0 * passes / (passes + opp_passes)"),
    TeamIndicator("ppda", "style", "1.0 * opp_build_up_passes / nullif(defensive_actions, 0)"),
    TeamIndicator("long_pass_share", "style", "100.0 * long_passes / nullif(open_passes, 0)"),
    TeamIndicator("cross_share", "style", "100.0 * crosses / nullif(passes_to_box, 0)"),
    TeamIndicator("np_xg", "quality", f"np_xg {PER_90}"),
    TeamIndicator("np_xg_against", "quality", f"opp_np_xg {PER_90}", False),
    TeamIndicator("np_shots", "quality", f"np_shots {PER_90}"),
    TeamIndicator("np_shots_against", "quality", f"opp_np_shots {PER_90}", False),
    TeamIndicator("xg_per_shot", "quality", "np_xg / nullif(np_shots, 0)"),
    TeamIndicator("goals_minus_xg", "fact", "np_goals - np_xg"),
    TeamIndicator("xg_minus_conceded", "fact", "opp_np_xg - opp_np_goals"),
    TeamIndicator("set_piece_xg", "fact", f"set_piece_xg {PER_90}"),
    TeamIndicator("set_piece_xg_against", "fact", f"opp_set_piece_xg {PER_90}"),
)

COUNTED = (
    "passes",
    "open_passes",
    "long_passes",
    "build_up_passes",
    "defensive_actions",
    "passes_to_box",
    "crosses",
    "np_shots",
    "np_goals",
)
ADDED_UP = ("np_xg", "set_piece_xg")
SUMS = ", ".join(
    f"sum({prefix}{column}){cast} AS {prefix}{column}"
    for columns, cast in ((COUNTED, "::INT"), (ADDED_UP, ""))
    for column in columns
    for prefix in ("", "opp_")
)

COUNTS = f"""
CREATE TEMP TABLE team_counts AS
WITH actions AS (
    SELECT e.*, p.length, p."cross" AS is_cross,
           e.type = 'Pass' AND coalesce(p.pass_type, '') NOT IN {RESTARTS} AS open_pass,
           s.xg, s.shot_type <> 'Penalty' AS np_shot
    FROM events e
    LEFT JOIN passes p USING (event_id)
    LEFT JOIN shots s USING (event_id)
), marked AS (
    SELECT *, open_pass AND {in_box("end_x", "end_y")} AND NOT {in_box("x", "y")} AS to_box
    FROM actions
)
SELECT match_id, team_id,
    count(*) FILTER (type = 'Pass') AS passes,
    count(*) FILTER (open_pass) AS open_passes,
    count(*) FILTER (open_pass AND length >= {LONG_PASS_YARDS}) AS long_passes,
    count(*) FILTER (type = 'Pass' AND x < {BUILD_UP_END}) AS build_up_passes,
    count(*) FILTER (x >= {OWN_40_PERCENT} AND (
        type IN ('Interception', 'Foul Committed', 'Dribbled Past')
        OR (type = 'Duel' AND sub_type = 'Tackle'))) AS defensive_actions,
    count(*) FILTER (to_box) AS passes_to_box,
    count(*) FILTER (to_box AND is_cross) AS crosses,
    coalesce(sum(xg) FILTER (np_shot), 0) AS np_xg,
    count(*) FILTER (np_shot) AS np_shots,
    count(*) FILTER (np_shot AND outcome = 'Goal') AS np_goals,
    coalesce(sum(xg) FILTER (np_shot AND play_pattern IN ('From Corner', 'From Free Kick')), 0)
        AS set_piece_xg
FROM marked GROUP BY match_id, team_id
"""

TEAM_MATCHES = f"""
CREATE TEMP TABLE team_matches AS
WITH sides AS (
    SELECT match_id, match_date, duration, home_team_id AS team_id, away_team_id AS opponent_id
    FROM matches
    UNION ALL
    SELECT match_id, match_date, duration, away_team_id, home_team_id FROM matches
)
SELECT s.match_id, s.match_date, s.team_id, s.opponent_id, s.duration AS seconds,
       {", ".join(f"own.{c}, opp.{c} AS opp_{c}" for c in COUNTED + ADDED_UP)}
FROM sides s
JOIN team_counts own ON own.match_id = s.match_id AND own.team_id = s.team_id
JOIN team_counts opp ON opp.match_id = s.match_id AND opp.team_id = s.opponent_id
"""

RESULTS = """
CREATE TEMP TABLE results AS
SELECT match_id, match_week, match_date, home_team_id, away_team_id, home_score, away_score
FROM matches
UNION ALL
SELECT NULL, m.match_week, m.match_date, h.team_id, a.team_id, m.home_score, m.away_score
FROM missing_matches m
JOIN teams h ON h.team = m.home
JOIN teams a ON a.team = m.away
"""

# One row per cutoff and team, from the matches played strictly before the cutoff. The season is
# the case of a cutoff after the last match, so both views rest on the same query.
STANDINGS = f"""
WITH sides AS (
    SELECT match_date, home_team_id AS team_id, home_score AS scored, away_score AS conceded
    FROM results
    UNION ALL
    SELECT match_date, away_team_id, away_score, home_score FROM results
), league AS (
    SELECT cutoff, team_id, count(*)::INT AS matches,
           count(*) FILTER (scored > conceded)::INT AS wins,
           count(*) FILTER (scored = conceded)::INT AS draws,
           count(*) FILTER (scored < conceded)::INT AS defeats,
           sum(scored)::INT AS goals, sum(conceded)::INT AS goals_against
    FROM cutoffs JOIN sides ON match_date < cutoff
    GROUP BY cutoff, team_id
), totals AS (
    SELECT cutoff, team_id, count(*)::INT AS measured_matches, sum(seconds) AS seconds, {SUMS}
    FROM cutoffs JOIN team_matches ON match_date < cutoff
    GROUP BY cutoff, team_id
)
SELECT league.*, 3 * wins + draws AS points,
       rank() OVER (
           PARTITION BY cutoff
           ORDER BY 3 * wins + draws DESC, goals - goals_against DESC, goals DESC
       ) AS place,
       totals.* EXCLUDE (cutoff, team_id)
FROM league LEFT JOIN totals USING (cutoff, team_id)
"""


def indicator_values(table: str, *keys: str) -> str:
    """One row per indicator, from any table holding the summed counts."""
    return " UNION ALL ".join(
        f"SELECT {', '.join(keys)}, '{i.key}' AS indicator, '{i.kind}' AS kind, {i.value} AS value,"
        f" {1 if i.higher_is_better else -1} AS direction FROM {table}"
        for i in TEAM_INDICATORS
    )


def save(connection: duckdb.DuckDBPyConnection, folder: Path, table: str, order: str) -> None:
    target = (folder / f"{table}.parquet").as_posix()
    connection.execute(
        f"COPY (SELECT * FROM {table} ORDER BY {order}) TO '{target}' (FORMAT parquet)"
    )


def write_teams(
    connection: duckdb.DuckDBPyConnection, folder: Path, missing: Sequence[MissingMatch] = ()
) -> None:
    """Add the results, the counts per match and the season of each team to a folder.

    The league table includes the matches whose events are missing; nothing else can.
    """
    connection.execute(COUNTS)
    connection.execute(TEAM_MATCHES)
    connection.execute(
        "CREATE TEMP TABLE missing_matches (home VARCHAR, away VARCHAR, match_week INT,"
        " match_date DATE, home_score INT, away_score INT)"
    )
    for m in missing:
        connection.execute(
            "INSERT INTO missing_matches VALUES (?, ?, ?, ?, ?, ?)",
            [m.home, m.away, m.week, m.date, *(int(goals) for goals in m.score.split("-"))],
        )
    connection.execute(RESULTS)
    connection.execute("CREATE TEMP TABLE cutoffs AS SELECT DATE '9999-12-31' AS cutoff")
    connection.execute(
        f"CREATE TEMP TABLE team_seasons AS SELECT * EXCLUDE (cutoff) FROM ({STANDINGS})"
    )
    connection.execute(f"""
        CREATE TEMP TABLE team_indicators AS
        SELECT team_id, indicator, kind, value,
            CASE WHEN kind = 'quality' THEN rank() OVER (
                PARTITION BY indicator ORDER BY value * direction DESC
            ) END AS rank
        FROM ({indicator_values("team_seasons", "team_id")})
    """)
    save(connection, folder, "results", "match_date, home_team_id")
    save(connection, folder, "team_matches", "match_id, team_id")
    save(connection, folder, "team_seasons", "team_id")
    save(connection, folder, "team_indicators", "indicator, team_id")
