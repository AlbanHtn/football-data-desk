"""Blocking checks. Each query returns the rows that break a rule; none may come back."""

from dataclasses import dataclass
from pathlib import Path

import duckdb

from football_desk.config import Competition

KEYS = {
    "matches": "match_id",
    "teams": "team_id",
    "players": "player_id",
    "squads": "match_id, player_id",
    "appearances": "match_id, player_id",
    "stints": "match_id, player_id, start",
    "events": "event_id",
    "shots": "event_id",
    "passes": "event_id",
    "player_seasons": "player_id",
    "indicators": "player_id, indicator",
    "rank_stability": "family, indicator",
    "player_styles": "player_id, measure",
    "similar_players": "player_id, other_id",
    "team_seasons": "team_id",
    "team_indicators": "team_id, indicator",
    "results": "home_team_id, away_team_id",
    "team_matches": "match_id, team_id",
    "match_indicators": "match_id, team_id, indicator",
    "before_matches": "match_id, team_id",
    "before_indicators": "match_id, team_id, indicator",
    "past_results": "division, match_date, home, away",
    "probabilities": "home_team_id, away_team_id, source",
    "rounds": "match_week",
    "round_matches": "home_team_id, away_team_id",
    "round_tables": "match_week, team_id",
    "round_facts": "match_week, spot",
    "round_players": "match_week, domain, match_id, player_id",
}

RULES = {
    "Goals counted in the events equal the official score": """
        WITH goals AS (
            SELECT match_id, team_id, count(*) AS goals FROM events
            WHERE (type = 'Shot' AND outcome = 'Goal') OR type = 'Own Goal For'
            GROUP BY ALL
        )
        SELECT m.match_id, home_score, away_score, h.goals, a.goals
        FROM matches m
        LEFT JOIN goals h ON h.match_id = m.match_id AND h.team_id = home_team_id
        LEFT JOIN goals a ON a.match_id = m.match_id AND a.team_id = away_team_id
        WHERE coalesce(h.goals, 0) <> home_score OR coalesce(a.goals, 0) <> away_score
    """,
    "Eleven starters per team": """
        SELECT match_id, team_id, count(*) FILTER (started) AS starters
        FROM appearances GROUP BY ALL HAVING starters <> 11
    """,
    "Two teams per match, both from the fixture": """
        SELECT m.match_id, count(DISTINCT a.team_id) AS teams
        FROM matches m LEFT JOIN appearances a
          ON a.match_id = m.match_id AND a.team_id IN (home_team_id, away_team_id)
        GROUP BY ALL HAVING teams <> 2
    """,
    "Every player with an event is on the team sheet": """
        SELECT DISTINCT match_id, team_id, player_id FROM events
        WHERE player_id IS NOT NULL
        EXCEPT SELECT match_id, team_id, player_id FROM squads
    """,
    "Team minutes equal eleven times the match, less the players lost": """
        SELECT a.match_id, a.team_id, sum(minutes) AS total,
               11 * any_value(duration) / 60 AS full_team,
               sum(CASE WHEN exit_reason IN ('sent_off', 'injured_not_replaced')
                        THEN (duration - "end") / 60 ELSE 0 END) AS lost
        FROM appearances a JOIN matches m USING (match_id)
        GROUP BY ALL HAVING abs(total - (full_team - lost)) > 0.01
    """,
    "Spells by position add up to the minutes played": """
        SELECT match_id, player_id, any_value(a.minutes) AS minutes, sum(s.minutes) AS spells
        FROM appearances a LEFT JOIN stints s USING (match_id, player_id)
        GROUP BY ALL HAVING spells IS NULL OR abs(any_value(a.minutes) - spells) > 0.01
    """,
    "No player acts before coming on or after going off": """
        SELECT e.match_id, e.player_id, e.type, e.elapsed, a.start, a."end"
        FROM events e LEFT JOIN appearances a USING (match_id, player_id)
        WHERE e.player_id IS NOT NULL AND e.type <> 'Bad Behaviour'
          AND (a.player_id IS NULL OR e.elapsed < a.start - 1 OR e.elapsed > a."end" + 1)
    """,
    "Every assisted shot points back to its pass": """
        SELECT s.event_id FROM shots s LEFT JOIN passes p ON p.event_id = s.key_pass_id
        WHERE s.key_pass_id IS NOT NULL
          AND (p.event_id IS NULL OR p.assisted_shot_id <> s.event_id)
    """,
    "Season totals per player add up to the shots and passes of the base": """
        SELECT * FROM (
            SELECT (SELECT sum(np_xg) FROM player_seasons) AS players_xg,
                   (SELECT sum(xg) FROM shots WHERE shot_type <> 'Penalty') AS shots_xg,
                   (SELECT sum(shots_on_target) FROM player_seasons) AS faced,
                   (SELECT count(*) FROM shots WHERE shot_type <> 'Penalty'
                    AND outcome IN ('Goal', 'Saved', 'Saved to Post')) AS on_target
        ) WHERE abs(players_xg - shots_xg) > 0.001 OR faced <> on_target
    """,
    "Season totals per team add up to the shots and passes of the base": """
        SELECT * FROM (
            SELECT sum(np_xg) AS xg, sum(opp_np_xg) AS xg_against, sum(passes) AS passes,
                   (SELECT sum(xg) FROM shots WHERE shot_type <> 'Penalty') AS shots_xg,
                   (SELECT count(*) FROM passes) AS all_passes
            FROM team_seasons
        ) WHERE abs(xg - shots_xg) > 0.001 OR abs(xg_against - shots_xg) > 0.001
             OR passes <> all_passes
    """,
    "The league table holds every scheduled match of every team": """
        SELECT team_id, matches FROM team_seasons
        WHERE matches <> 2 * (SELECT count(*) - 1 FROM teams)
    """,
    "Every ranking of players says whether it repeats": """
        SELECT i.family, i.indicator, count(*) AS players, any_value(r.agreement)
        FROM indicators i LEFT JOIN rank_stability r USING (family, indicator)
        WHERE i.rank IS NOT NULL
        GROUP BY ALL HAVING any_value(r.agreement) IS NULL AND count(*) >= 15
    """,
    "Every ranked outfield player is compared with the rest of the position": """
        WITH ranked AS (
            SELECT player_id, count(*) OVER (PARTITION BY family) - 1 AS others
            FROM player_seasons WHERE ranked AND family <> 'goalkeeper'
        )
        SELECT player_id, others, count(DISTINCT s.other_id), count(DISTINCT t.measure)
        FROM ranked
        LEFT JOIN similar_players s USING (player_id)
        LEFT JOIN player_styles t USING (player_id)
        GROUP BY ALL
        HAVING count(DISTINCT s.other_id) <> others
            OR count(DISTINCT t.measure) <> (SELECT count(DISTINCT measure) FROM player_styles)
    """,
    "The past results give every match of the season the same date and score": """
        SELECT r.match_date, h.team, a.team, p.match_date, p.home_goals, p.away_goals
        FROM results r
        JOIN teams h ON h.team_id = r.home_team_id
        JOIN teams a ON a.team_id = r.away_team_id
        LEFT JOIN past_results p
          ON p.home = h.team AND p.away = a.team AND p.match_date = r.match_date
        WHERE (SELECT count(*) FROM past_results) > 0
          AND (p.home_goals, p.away_goals) IS DISTINCT FROM (r.home_score, r.away_score)
    """,
    "Every match has a probability from the model, and each source adds up to one": """
        SELECT r.home_team_id, r.away_team_id, p.source, p.p_home, p.p_draw, p.p_away
        FROM results r LEFT JOIN probabilities p USING (home_team_id, away_team_id)
        WHERE (SELECT count(*) FROM past_results) > 0
        QUALIFY count(*) FILTER (source = 'model') OVER (PARTITION BY home_team_id, away_team_id)
                <> 1
             OR abs(p_home + p_draw + p_away - 1) > 1e-9
             OR least(p_home, p_draw, p_away) < 0
    """,
    "What is known before a match stops the day before": """
        WITH sides AS (
            SELECT match_id, match_date, home_team_id AS team_id FROM matches
            UNION ALL SELECT match_id, match_date, away_team_id FROM matches
        ), played AS (
            SELECT s.match_id, s.team_id, count(r.match_date) AS matches,
                   coalesce(sum(CASE WHEN r.home_team_id = s.team_id THEN r.home_score
                                     ELSE r.away_score END), 0) AS goals
            FROM sides s LEFT JOIN results r
              ON r.match_date < s.match_date AND s.team_id IN (r.home_team_id, r.away_team_id)
            GROUP BY ALL
        ), chances AS (
            SELECT s.match_id, s.team_id, sum(x.xg) AS np_xg
            FROM sides s
            JOIN matches m ON m.match_date < s.match_date
            JOIN shots x ON x.match_id = m.match_id AND x.team_id = s.team_id
            WHERE x.shot_type <> 'Penalty' GROUP BY ALL
        )
        SELECT p.match_id, p.team_id, p.matches, b.matches
        FROM played p
        LEFT JOIN chances c USING (match_id, team_id)
        LEFT JOIN before_matches b USING (match_id, team_id)
        WHERE coalesce(b.matches, 0) <> p.matches OR coalesce(b.goals, 0) <> p.goals
           OR abs(coalesce(b.np_xg, 0) - coalesce(c.np_xg, 0)) > 0.001
    """,
    "The report of a match week holds the matches played by its last evening, and no other": """
        WITH sides AS (
            SELECT match_date, home_team_id AS team_id, home_score - away_score AS difference
            FROM results
            UNION ALL SELECT match_date, away_team_id, away_score - home_score FROM results
        ), played AS (
            SELECT w.match_week, s.team_id, count(*) AS matches, sum(difference) AS difference,
                   sum(CASE WHEN difference > 0 THEN 3 WHEN difference = 0 THEN 1 ELSE 0 END)
                       AS points
            FROM rounds w JOIN sides s ON s.match_date <= w.last_day GROUP BY ALL
        ), told AS (
            SELECT report_week, count(*) AS matches FROM round_matches GROUP BY report_week
        )
        SELECT match_week, team_id, p.points, t.points
        FROM played p FULL JOIN round_tables t USING (match_week, team_id)
        WHERE (p.matches, p.points, p.difference)
              IS DISTINCT FROM (t.matches, t.points, t.goals - t.goals_against)
        UNION ALL
        SELECT w.match_week, NULL, sum(told.matches),
               (SELECT count(*) FROM results r WHERE r.match_date <= w.last_day)
        FROM rounds w JOIN told ON told.report_week <= w.match_week
        GROUP BY w.match_week, w.last_day
        HAVING sum(told.matches)
               <> (SELECT count(*) FROM results r WHERE r.match_date <= w.last_day)
    """,
}


@dataclass(frozen=True)
class Result:
    name: str
    failures: list[tuple]


def connect(folder: Path) -> duckdb.DuckDBPyConnection:
    connection = duckdb.connect()
    for file in sorted(folder.glob("*.parquet")):
        connection.execute(
            f"CREATE VIEW {file.stem} AS SELECT * FROM read_parquet('{file.as_posix()}')"
        )
    return connection


def missing_fixtures(connection: duckdb.DuckDBPyConnection) -> set[tuple[str, str]]:
    """Every team meets every other at home once; return the fixtures without a match."""
    return set(
        connection.execute("""
            SELECT h.team, a.team FROM teams h JOIN teams a ON h.team_id <> a.team_id
            ANTI JOIN matches m ON m.home_team_id = h.team_id AND m.away_team_id = a.team_id
        """).fetchall()
    )


def run_checks(folder: Path, competition: Competition) -> list[Result]:
    connection = connect(folder)
    (matches,) = connection.execute("SELECT count(*) FROM matches").fetchone()
    expected_missing = {(m.home, m.away) for m in competition.missing}
    results = [
        Result(
            f"{competition.expected_matches} matches",
            [] if matches == competition.expected_matches else [(matches,)],
        ),
        Result(
            "The fixtures without a match are the ones named in the settings",
            sorted(missing_fixtures(connection) ^ expected_missing),
        ),
    ]
    duplicates = [
        (table, *row)
        for table, key in KEYS.items()
        for row in connection.execute(
            f"SELECT {key}, count(*) FROM {table} GROUP BY ALL HAVING count(*) > 1"
        ).fetchall()
    ]
    results.append(Result("No duplicated key in any table", duplicates))
    results += [Result(name, connection.execute(sql).fetchall()) for name, sql in RULES.items()]
    return results
