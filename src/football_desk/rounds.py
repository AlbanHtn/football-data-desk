"""One report per match week, stopped on the evening of its last regular match.

A match put back by more than a few days is not in the report of its own week. It joins the next
report that closes after it was played, so every match counts once and nothing comes from later.
"""

from pathlib import Path

import duckdb

from football_desk.indicators import player_counts
from football_desk.teams import STANDINGS, save

# Days after the middle date of the week; later than that, the match was put back.
POSTPONED_AFTER = 3
SURPRISE = 0.20
CLEAR_GAP = 1.0
PLACES = 3
# Places move too easily before that week.
PLACES_FROM_WEEK = 10

# name: (results that break the streak, length from which it is news)
STREAKS = {
    "wins": ("result <> 'win'", 4),
    "defeats": ("result <> 'defeat'", 4),
    "unbeaten": ("result = 'defeat'", 8),
    "winless": ("result = 'win'", 7),
}

PLAYER_DOMAINS = {
    "chances": "coalesce(np_xg, 0) + coalesce(xg_assisted, 0)",
    "progression": "progressive_passes + progressive_carries",
    "dribbles": "dribbles_completed",
    "ball_wins": "ball_wins",
}

ROUNDS = f"""
WITH middles AS (
    SELECT match_week, quantile_disc(match_date, 0.5) AS middle FROM results GROUP BY match_week
), regular AS (
    SELECT match_week, min(match_date) AS first_day, max(match_date) AS last_day
    FROM results JOIN middles USING (match_week)
    WHERE match_date <= middle + {POSTPONED_AFTER}
    GROUP BY match_week
)
SELECT match_week, first_day,
       -- The last report closes the season.
       CASE WHEN match_week = max(match_week) OVER () THEN (SELECT max(match_date) FROM results)
            ELSE last_day END AS last_day
FROM regular
"""

ROUND_MATCHES = f"""
SELECT (SELECT min(match_week) FROM rounds WHERE last_day >= r.match_date) AS report_week,
       r.match_week, r.match_date, r.match_id, r.home_team_id, r.away_team_id,
       r.home_score, r.away_score, t.np_xg AS home_xg, t.opp_np_xg AS away_xg,
       CASE WHEN home_score > away_score THEN p.p_home
            WHEN home_score = away_score THEN p.p_draw ELSE p.p_away END AS given,
       coalesce(given < {SURPRISE}, false) AS surprise,
       coalesce(abs(home_xg - away_xg) >= {CLEAR_GAP}
                AND (home_xg - away_xg) * (home_score - away_score) <= 0, false) AS against_chances
FROM results r
LEFT JOIN team_matches t ON t.match_id = r.match_id AND t.team_id = r.home_team_id
LEFT JOIN probabilities p ON p.home_team_id = r.home_team_id
                         AND p.away_team_id = r.away_team_id AND p.source = 'model'
"""

ROUND_TABLES = f"""
SELECT w.match_week, s.team_id, s.place,
       lag(s.place) OVER (PARTITION BY s.team_id ORDER BY w.match_week) AS place_before,
       s.matches, s.wins, s.draws, s.defeats, s.goals, s.goals_against, s.points
FROM ({STANDINGS}) s JOIN rounds w ON w.last_day + 1 = s.cutoff
"""

# How long each streak is after every match, then on the evening of every report.
STREAKS_BY_REPORT = f"""
WITH sides AS (
    SELECT report_week, match_date, home_team_id AS team_id, home_score AS scored,
           away_score AS conceded FROM round_matches
    UNION ALL
    SELECT report_week, match_date, away_team_id, away_score, home_score FROM round_matches
), played AS (
    SELECT *, CASE WHEN scored > conceded THEN 'win' WHEN scored = conceded THEN 'draw'
                   ELSE 'defeat' END AS result,
           row_number() OVER (PARTITION BY team_id ORDER BY match_date) AS nth
    FROM sides
), running AS (
    {
    " UNION ALL ".join(
        f"SELECT team_id, report_week, nth, '{name}' AS streak, {least} AS least,"
        f" nth - coalesce(max(CASE WHEN {broken} THEN nth END)"
        f" OVER (PARTITION BY team_id ORDER BY nth), 0) AS length FROM played"
        for name, (broken, least) in STREAKS.items()
    )
}
), evenings AS (
    SELECT team_id, streak, least, report_week, arg_max(length, nth) AS length,
           max(length) AS longest
    FROM running GROUP BY ALL
)
SELECT *, coalesce(lag(length) OVER (PARTITION BY team_id, streak ORDER BY report_week), 0)
          AS length_before
FROM evenings
"""

ROUND_FACTS = f"""
WITH turns AS (
    SELECT report_week AS match_week, team_id, streak, length >= least AS starts,
           CASE WHEN starts THEN length ELSE greatest(length_before, longest) END AS matches
    FROM streaks
    WHERE (length >= least) <> (length_before >= least)
), streak_news AS (
    -- A win can end a run without a win and a run of defeats: only the longer one is told.
    SELECT * FROM turns
    QUALIFY row_number() OVER (
        PARTITION BY match_week, team_id, starts ORDER BY matches DESC, streak
    ) = 1
), facts AS (
    SELECT report_week AS match_week, 1 AS family, 'result' AS kind,
           coalesce(given, 1) AS first_key, -abs(home_xg - away_xg) AS second_key,
           home_team_id, away_team_id, NULL AS team_id, NULL AS streak, NULL AS starts,
           NULL AS length, NULL AS place_before, NULL AS place
    FROM round_matches WHERE surprise OR against_chances
    UNION ALL
    SELECT match_week, 2, 'streak', -matches, 0, NULL, NULL, team_id, streak, starts, matches,
           NULL, NULL
    FROM streak_news
    UNION ALL
    SELECT match_week, 3, 'move', -abs(place - place_before), place, NULL, NULL, team_id,
           NULL, NULL, NULL, place_before, place
    FROM round_tables
    WHERE match_week >= {PLACES_FROM_WEEK} AND abs(place - place_before) >= {PLACES}
)
SELECT match_week,
       row_number() OVER (
           PARTITION BY match_week
           ORDER BY family, first_key, second_key, home_team_id, team_id
       ) AS spot,
       * EXCLUDE (match_week, family, first_key, second_key)
FROM facts
"""

ROUND_PLAYERS = f"""
WITH counts AS (
    SELECT m.match_week, c.* FROM ({player_counts("match_id, player_id, team_id")}) c
    JOIN round_matches m ON m.match_id = c.match_id AND m.report_week = m.match_week
), valued AS (
    {
    " UNION ALL ".join(
        f"SELECT match_week, '{name}' AS domain, player_id, team_id, match_id,"
        f" CAST({value} AS DOUBLE) AS value FROM counts"
        for name, value in PLAYER_DOMAINS.items()
    )
}
)
SELECT * FROM valued WHERE value > 0
QUALIFY rank() OVER (PARTITION BY match_week, domain ORDER BY value DESC) = 1
"""


def write_rounds(connection: duckdb.DuckDBPyConnection, folder: Path) -> None:
    """Add the match weeks, their matches, tables, facts and best players to a folder."""
    connection.execute(f"CREATE TEMP TABLE rounds AS {ROUNDS}")
    connection.execute("CREATE TEMP TABLE cutoffs AS SELECT last_day + 1 AS cutoff FROM rounds")
    connection.execute(f"CREATE TEMP TABLE round_matches AS {ROUND_MATCHES}")
    connection.execute(f"CREATE TEMP TABLE round_tables AS {ROUND_TABLES}")
    connection.execute(f"CREATE TEMP TABLE streaks AS {STREAKS_BY_REPORT}")
    connection.execute(f"CREATE TEMP TABLE round_facts AS {ROUND_FACTS}")
    connection.execute(f"CREATE TEMP TABLE round_players AS {ROUND_PLAYERS}")
    save(connection, folder, "rounds", "match_week")
    save(connection, folder, "round_matches", "report_week, match_date, home_team_id")
    save(connection, folder, "round_tables", "match_week, place, team_id")
    save(connection, folder, "round_facts", "match_week, spot")
    save(connection, folder, "round_players", "match_week, domain, player_id")
