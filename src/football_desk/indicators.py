"""Player indicators over the season, and ranks inside each position group.

Distances are in yards on the source pitch, 120 by 80, every team attacking towards x = 120.
"""

from dataclasses import dataclass
from pathlib import Path

import duckdb

MIN_MINUTES = 900
MIN_ATTEMPTS = 30
PROGRESS_YARDS = 10
OWN_40_PERCENT = 48
LONG_PASS_YARDS = 35


@dataclass(frozen=True)
class Indicator:
    key: str
    label: str
    theme: str
    numerator: str
    # None means "per 90 minutes"; otherwise a rate per 100 attempts.
    denominator: str | None = None
    goalkeeper: bool = False
    higher_is_better: bool = True


INDICATORS = (
    Indicator("np_xg", "Non-penalty xG", "Shooting", "np_xg"),
    Indicator("xg_assisted", "xG assisted, open play", "Creation", "xg_assisted"),
    Indicator("passes_into_box", "Passes into the box", "Creation", "passes_into_box"),
    Indicator("progressive_passes", "Progressive passes", "Progression", "progressive_passes"),
    Indicator("progressive_carries", "Progressive carries", "Progression", "progressive_carries"),
    Indicator(
        "pressured_pass_rate",
        "Passes completed under pressure",
        "Progression",
        "pressured_passes_completed",
        "pressured_passes",
    ),
    Indicator("dribbles", "Dribbles completed", "On the ball", "dribbles_completed"),
    Indicator(
        "losses",
        "Losses per 100 balls received",
        "On the ball",
        "losses",
        "receipts",
        higher_is_better=False,
    ),
    Indicator("pressures", "Pressures", "Defending", "pressures"),
    Indicator("ball_wins", "Tackles and interceptions won", "Defending", "ball_wins"),
    Indicator(
        "dribblers_stopped", "Dribblers stopped", "Defending", "tackles", "tackles_and_beaten"
    ),
    Indicator("aerials_won", "Aerial duels won", "Aerial", "aerials_won", "aerials"),
    Indicator("save_rate", "Shots saved", "Goalkeeping", "saves", "shots_on_target", True),
    Indicator("claims", "Actions off the line", "Goalkeeping", "claims", goalkeeper=True),
    Indicator(
        "long_pass_rate", "Long passes completed", "Goalkeeping", "long_completed", "long", True
    ),
)

RESTARTS = "('Corner', 'Free Kick', 'Throw-in', 'Goal Kick', 'Kick Off')"
WON = "('Won', 'Success', 'Success In Play', 'Success Out')"


def in_box(x: str, y: str) -> str:
    return f"({x} >= 102 AND {y} BETWEEN 18 AND 62)"


def progressive(event: str) -> str:
    def to_goal(x: str, y: str) -> str:
        return f"sqrt((120 - {event}.{x}) ** 2 + (40 - {event}.{y}) ** 2)"

    gain = f"{to_goal('x', 'y')} - {to_goal('end_x', 'end_y')}"
    return f"({event}.end_x >= {OWN_40_PERCENT} AND {gain} >= {PROGRESS_YARDS})"


def player_counts(keys: str) -> str:
    """Actions of every player, per season or per match depending on the keys."""
    return f"""
WITH actions AS (
    SELECT e.*, s.xg, s.shot_type, p.length, a.xg AS assisted_xg,
           e.type = 'Pass' AND coalesce(p.pass_type, '') NOT IN {RESTARTS} AS open_pass,
           p.outcome = 'Complete' AS completed
    FROM events e
    LEFT JOIN shots s USING (event_id)
    LEFT JOIN passes p USING (event_id)
    LEFT JOIN shots a ON a.event_id = p.assisted_shot_id
    WHERE e.player_id IS NOT NULL
)
SELECT {keys},
    sum(xg) FILTER (shot_type <> 'Penalty') AS np_xg,
    count(*) FILTER (shot_type <> 'Penalty') AS np_shots,
    count(*) FILTER (type = 'Shot' AND outcome = 'Goal' AND shot_type <> 'Penalty') AS np_goals,
    count(*) FILTER (type = 'Shot' AND outcome = 'Goal' AND shot_type = 'Penalty') AS penalty_goals,
    sum(assisted_xg) FILTER (open_pass) AS xg_assisted,
    sum(assisted_xg) FILTER (NOT open_pass) AS xg_assisted_restarts,
    count(*) FILTER (open_pass AND completed AND {in_box("end_x", "end_y")}
                     AND NOT {in_box("x", "y")}) AS passes_into_box,
    count(*) FILTER (open_pass AND completed AND {progressive("actions")}) AS progressive_passes,
    count(*) FILTER (type = 'Carry' AND {progressive("actions")}) AS progressive_carries,
    count(*) FILTER (open_pass AND under_pressure) AS pressured_passes,
    count(*) FILTER (open_pass AND under_pressure AND completed) AS pressured_passes_completed,
    count(*) FILTER (type = 'Dribble') AS dribbles_tried,
    count(*) FILTER (type = 'Dribble' AND outcome = 'Complete') AS dribbles_completed,
    count(*) FILTER (type IN ('Miscontrol', 'Dispossessed')
                     OR (type = 'Dribble' AND outcome = 'Incomplete')) AS losses,
    count(*) FILTER (type = 'Ball Receipt' AND outcome IS NULL) AS receipts,
    count(*) FILTER (type = 'Pressure') AS pressures,
    count(*) FILTER (type = 'Duel' AND sub_type = 'Tackle') AS tackles,
    count(*) FILTER (type = 'Dribbled Past' OR (type = 'Duel' AND sub_type = 'Tackle'))
        AS tackles_and_beaten,
    count(*) FILTER (outcome IN {WON} AND (type = 'Interception'
                     OR (type = 'Duel' AND sub_type = 'Tackle'))) AS ball_wins,
    count(*) FILTER (aerial_won) AS aerials_won,
    count(*) FILTER (aerial_won OR (type = 'Duel' AND sub_type = 'Aerial Lost')) AS aerials,
    count(*) FILTER (type = 'Goal Keeper'
                     AND sub_type IN ('Collected', 'Punch', 'Keeper Sweeper', 'Smother')) AS claims,
    count(*) FILTER (type = 'Pass' AND length >= {LONG_PASS_YARDS}) AS long,
    count(*) FILTER (type = 'Pass' AND length >= {LONG_PASS_YARDS} AND completed) AS long_completed
FROM actions GROUP BY {keys}
"""


def shots_faced(keys: str) -> str:
    """The keeper facing a shot is the one on the pitch for the other team at that moment."""
    return f"""
SELECT {keys}, count(*) AS shots_on_target, count(*) FILTER (outcome <> 'Goal') AS saves
FROM (
    SELECT g.player_id, s.match_id, s.outcome
    FROM shots s
    JOIN events e USING (event_id)
    JOIN stints g ON g.match_id = s.match_id AND g.team_id <> s.team_id
                 AND g.family = 'goalkeeper' AND e.elapsed >= g.start AND e.elapsed < g."end"
    WHERE s.shot_type <> 'Penalty' AND s.outcome IN ('Goal', 'Saved', 'Saved to Post')
)
GROUP BY {keys}
"""


PLAYER_SEASONS = """
CREATE TEMP TABLE player_seasons AS
WITH time_by_family AS (
    SELECT player_id, family, sum(minutes) AS minutes FROM stints GROUP BY ALL
), main_family AS (
    SELECT player_id, arg_max(family, (minutes, family)) AS family,
           max(minutes) / sum(minutes) AS family_share
    FROM time_by_family GROUP BY ALL
), time_by_team AS (
    SELECT player_id, team_id, sum(minutes) AS minutes, count(*) AS matches,
           count(*) FILTER (started) AS starts
    FROM appearances GROUP BY ALL
), played AS (
    SELECT player_id, arg_max(team_id, (minutes, team_id)) AS team_id, count(*) AS teams,
           sum(minutes) AS minutes, sum(matches)::INT AS matches, sum(starts)::INT AS starts
    FROM time_by_team GROUP BY ALL
), pass_share AS (
    SELECT t.team_id, avg((p.team_id = t.team_id)::INT) AS team_pass_share
    FROM teams t
    JOIN matches m ON t.team_id IN (m.home_team_id, m.away_team_id)
    JOIN passes p USING (match_id)
    GROUP BY t.team_id
)
SELECT *, minutes >= {min_minutes} AS ranked
FROM played
JOIN main_family USING (player_id)
LEFT JOIN pass_share USING (team_id)
LEFT JOIN counts USING (player_id)
LEFT JOIN faced USING (player_id)
"""


def value_query(indicator: Indicator) -> str:
    attempts = indicator.denominator or indicator.numerator
    scale = (
        f"100.0 * coalesce({indicator.numerator}, 0) / nullif({indicator.denominator}, 0)"
        if indicator.denominator
        else f"90.0 * coalesce({indicator.numerator}, 0) / minutes"
    )
    return f"""
        SELECT player_id, family, ranked, '{indicator.key}' AS indicator, {scale} AS value,
               {attempts if indicator.denominator else "NULL"}::BIGINT AS attempts,
               {1 if indicator.higher_is_better else -1} AS direction
        FROM player_seasons
        WHERE (family = 'goalkeeper') = {indicator.goalkeeper}
    """


def write_indicators(
    connection: duckdb.DuckDBPyConnection,
    folder: Path,
    min_minutes: float = MIN_MINUTES,
    min_attempts: int = MIN_ATTEMPTS,
) -> None:
    """Add `player_seasons` and `indicators` to the tables found in a folder."""
    connection.execute(f"CREATE TEMP TABLE counts AS {player_counts('player_id')}")
    connection.execute(f"CREATE TEMP TABLE faced AS {shots_faced('player_id')}")
    connection.execute(PLAYER_SEASONS.format(min_minutes=min_minutes))
    values = " UNION ALL ".join(value_query(indicator) for indicator in INDICATORS)
    connection.execute(f"""
        CREATE TEMP TABLE indicators AS
        WITH vals AS ({values}), eligible AS (
            SELECT *, ranked AND value IS NOT NULL
                      AND coalesce(attempts, {min_attempts}) >= {min_attempts} AS in_ranking
            FROM vals
        )
        SELECT player_id, family, indicator, value, attempts,
            CASE WHEN in_ranking THEN rank() OVER (
                PARTITION BY family, indicator, in_ranking ORDER BY value * direction DESC
            ) END AS rank,
            CASE WHEN in_ranking THEN count(*) OVER (
                PARTITION BY family, indicator, in_ranking
            ) END AS ranked_players
        FROM eligible ORDER BY indicator, family, rank, player_id
    """)
    for table, order in (("player_seasons", "player_id"), ("indicators", "indicator, player_id")):
        target = (folder / f"{table}.parquet").as_posix()
        connection.execute(
            f"COPY (SELECT * FROM {table} ORDER BY {order}) TO '{target}' (FORMAT parquet)"
        )
