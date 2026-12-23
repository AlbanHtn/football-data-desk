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
    styles: dict[str, dict]
    similar: list[dict]


@dataclass(frozen=True)
class TeamSheet:
    season: dict
    indicators: dict[str, dict]
    players: list[dict]


@dataclass(frozen=True)
class MatchSide:
    """One team in one match: what was known before, what the match showed."""

    team: str
    before: dict | None
    known: dict[str, dict]
    last: list[dict]
    shown: dict[str, float]
    totals: dict


@dataclass(frozen=True)
class MatchSheet:
    match: dict
    home: MatchSide
    away: MatchSide
    first_leg: dict | None
    shots: list[dict]
    own_goals: list[dict]
    sent_off: list[dict]
    probabilities: dict[str, dict]


@dataclass(frozen=True)
class RoundSheet:
    week: dict
    facts: list[dict]
    matches: list[dict]
    not_played: list[dict]
    table: list[dict]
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
            SELECT i.rank, i.value, i.attempts, p.known_as, t.team, r.fragile, s.*
            FROM indicators i
            LEFT JOIN rank_stability r USING (family, indicator)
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
            SELECT i.*, r.fragile, (
                SELECT median(value) FROM indicators j
                WHERE j.indicator = i.indicator AND j.family = i.family AND j.rank IS NOT NULL
            ) AS median
            FROM indicators i LEFT JOIN rank_stability r USING (family, indicator)
            WHERE player_id = ? ORDER BY i.indicator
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
        styles = fetch(
            connection, "SELECT * FROM player_styles WHERE player_id = ?", season["player_id"]
        )
        similar = fetch(
            connection,
            """
            SELECT p.known_as, t.team, s.closeness, s.returns, s.reliable
            FROM similar_players s
            JOIN players p ON p.player_id = s.other_id
            JOIN player_seasons o ON o.player_id = s.other_id
            JOIN teams t USING (team_id)
            WHERE s.player_id = ? ORDER BY s.closeness
            """,
            season["player_id"],
        )
        return PlayerSheet(
            season=season,
            indicators={row["indicator"]: row for row in indicators},
            positions=[(row["position"], row["minutes"]) for row in positions],
            team_matches=team["matches"],
            styles={row["measure"]: row for row in styles},
            similar=similar,
        )


def rank_stability(folder: Path) -> list[dict]:
    with connect(folder) as connection:
        return fetch(connection, "SELECT * FROM rank_stability")


def ranked_players(folder: Path) -> dict[str, str]:
    """Position group of every player with enough minutes."""
    with connect(folder) as connection:
        rows = fetch(
            connection,
            """
            SELECT known_as, family FROM player_seasons JOIN players USING (player_id)
            WHERE ranked ORDER BY known_as
            """,
        )
        return {row["known_as"]: row["family"] for row in rows}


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


RESULTS = """
    SELECT r.match_id, r.match_date, r.match_week, h.team AS home, a.team AS away,
           r.home_score, r.away_score, r.home_team_id, r.away_team_id
    FROM results r
    JOIN teams h ON h.team_id = r.home_team_id
    JOIN teams a ON a.team_id = r.away_team_id
"""


def matches(folder: Path) -> list[dict]:
    """The matches with events, latest first."""
    with connect(folder) as connection:
        return fetch(
            connection,
            f"""
            SELECT r.*, h.np_xg AS home_xg, h.opp_np_xg AS away_xg
            FROM ({RESULTS}) r
            JOIN team_matches h ON h.match_id = r.match_id AND h.team_id = r.home_team_id
            ORDER BY r.match_date DESC, r.home
            """,
        )


def match_side(
    connection: duckdb.DuckDBPyConnection, match: dict, team_id: int, team: str
) -> MatchSide:
    match_id = match["match_id"]
    before = fetch(
        connection,
        "SELECT * FROM before_matches WHERE match_id = ? AND team_id = ?",
        match_id,
        team_id,
    )
    known = fetch(
        connection,
        "SELECT * FROM before_indicators WHERE match_id = ? AND team_id = ?",
        match_id,
        team_id,
    )
    shown = fetch(
        connection,
        "SELECT indicator, value FROM match_indicators WHERE match_id = ? AND team_id = ?",
        match_id,
        team_id,
    )
    (totals,) = fetch(
        connection,
        "SELECT * FROM team_matches WHERE match_id = ? AND team_id = ?",
        match_id,
        team_id,
    )
    last = fetch(
        connection,
        f"""
        SELECT r.*, t.np_xg AS xg, t.opp_np_xg AS xg_against
        FROM ({RESULTS}) r
        LEFT JOIN team_matches t ON t.match_id = r.match_id AND t.team_id = ?
        WHERE r.match_date < ? AND ? IN (r.home_team_id, r.away_team_id)
        ORDER BY r.match_date DESC LIMIT 5
        """,
        team_id,
        match["match_date"],
        team_id,
    )
    return MatchSide(
        team=team,
        before=before[0] if before else None,
        known={row["indicator"]: row for row in known},
        last=last,
        shown={row["indicator"]: row["value"] for row in shown},
        totals=totals,
    )


def match_sheet(folder: Path, home: str, away: str) -> MatchSheet | None:
    with connect(folder) as connection:
        found = fetch(
            connection,
            f"""
            SELECT r.*, m.first_half, m.duration
            FROM ({RESULTS}) r JOIN matches m USING (match_id)
            WHERE r.home = ? AND r.away = ?
            """,
            home,
            away,
        )
        if not found:
            return None
        (match,) = found
        first_leg = fetch(
            connection,
            f"SELECT * FROM ({RESULTS}) WHERE home = ? AND away = ? AND match_date < ?",
            away,
            home,
            match["match_date"],
        )
        shots = fetch(
            connection,
            """
            SELECT e.period, e.minute, e.elapsed, e.team_id, e.x, e.y, p.known_as AS player,
                   s.xg, s.outcome, s.shot_type = 'Penalty' AS penalty
            FROM shots s JOIN events e USING (event_id) JOIN players p ON p.player_id = e.player_id
            WHERE e.match_id = ? ORDER BY e.elapsed, e.event_index
            """,
            match["match_id"],
        )
        # Credited to the team that scores, with the name of the player who conceded it.
        own_goals = fetch(
            connection,
            """
            SELECT e.period, e.minute, e.elapsed, p.known_as AS player,
                   CASE WHEN e.team_id = m.home_team_id THEN m.away_team_id
                        ELSE m.home_team_id END AS team_id
            FROM events e JOIN matches m USING (match_id) JOIN players p USING (player_id)
            WHERE e.match_id = ? AND e.type = 'Own Goal Against' ORDER BY e.elapsed
            """,
            match["match_id"],
        )
        sent_off = fetch(
            connection,
            """
            SELECT e.period, e.minute, e.team_id, p.known_as AS player
            FROM events e JOIN players p USING (player_id)
            WHERE e.match_id = ? AND e.card IN ('Red Card', 'Second Yellow') ORDER BY e.elapsed
            """,
            match["match_id"],
        )
        probabilities = fetch(
            connection, "SELECT * FROM probabilities WHERE match_id = ?", match["match_id"]
        )
        return MatchSheet(
            match=match,
            home=match_side(connection, match, match["home_team_id"], home),
            away=match_side(connection, match, match["away_team_id"], away),
            first_leg=first_leg[0] if first_leg else None,
            shots=shots,
            own_goals=own_goals,
            sent_off=sent_off,
            probabilities={row["source"]: row for row in probabilities},
        )


def match_weeks(folder: Path) -> list[int]:
    with connect(folder) as connection:
        return [w["match_week"] for w in fetch(connection, "FROM rounds ORDER BY match_week")]


ROUND_MATCHES = """
    SELECT m.*, h.team AS home, a.team AS away, p.p_home, p.p_draw, p.p_away
    FROM round_matches m
    JOIN teams h ON h.team_id = m.home_team_id
    JOIN teams a ON a.team_id = m.away_team_id
    LEFT JOIN probabilities p ON p.home_team_id = m.home_team_id
                             AND p.away_team_id = m.away_team_id AND p.source = 'model'
"""


def round_sheet(folder: Path, week: int) -> RoundSheet:
    with connect(folder) as connection:
        (found,) = fetch(connection, "FROM rounds WHERE match_week = ?", week)
        return RoundSheet(
            week=found,
            facts=fetch(
                connection,
                f"""
                SELECT f.*, t.team, m.* EXCLUDE (match_week, home_team_id, away_team_id)
                FROM round_facts f
                LEFT JOIN teams t USING (team_id)
                LEFT JOIN ({ROUND_MATCHES}) m
                  ON m.home_team_id = f.home_team_id AND m.away_team_id = f.away_team_id
                WHERE f.match_week = ? ORDER BY f.spot
                """,
                week,
            ),
            matches=fetch(
                connection,
                f"{ROUND_MATCHES} WHERE report_week = ? ORDER BY match_date, home",
                week,
            ),
            not_played=fetch(
                connection,
                f"{ROUND_MATCHES} WHERE m.match_week = ? AND report_week > ? ORDER BY home",
                week,
                week,
            ),
            table=fetch(
                connection,
                """
                SELECT t.*, teams.team FROM round_tables t JOIN teams USING (team_id)
                WHERE match_week = ? ORDER BY place, team
                """,
                week,
            ),
            players=fetch(
                connection,
                """
                SELECT b.*, p.known_as AS player, t.team
                FROM round_players b JOIN players p USING (player_id) JOIN teams t USING (team_id)
                WHERE match_week = ? ORDER BY domain, player
                """,
                week,
            ),
        )


# One row per match and source, on the matches every source covers.
JUDGED = """
    SELECT p.*,
           CASE WHEN r.home_score > r.away_score THEN 'home'
                WHEN r.home_score = r.away_score THEN 'draw' ELSE 'away' END AS result,
           CASE result WHEN 'home' THEN p_home WHEN 'draw' THEN p_draw ELSE p_away END AS given
    FROM probabilities p JOIN results r USING (home_team_id, away_team_id)
    QUALIFY count(*) OVER (PARTITION BY home_team_id, away_team_id) = 3
"""


def probability_scores(folder: Path) -> list[dict]:
    """Log loss of each source, and its gap to the model with a 95% margin."""
    with connect(folder) as connection:
        return fetch(
            connection,
            f"""
            WITH judged AS ({JUDGED})
            SELECT s.source, count(*) AS matches, avg(-ln(s.given)) AS log_loss,
                   avg((s.given = greatest(s.p_home, s.p_draw, s.p_away))::INT) AS best_guess,
                   avg(ln(s.given) - ln(m.given)) AS model_minus_source,
                   1.96 * stddev_samp(ln(s.given) - ln(m.given)) / sqrt(count(*)) AS margin
            FROM judged s
            JOIN judged m ON m.source = 'model' AND m.home_team_id = s.home_team_id
                         AND m.away_team_id = s.away_team_id
            GROUP BY s.source ORDER BY log_loss DESC
            """,
        )


def calibration(folder: Path) -> list[dict]:
    """What the model announced against what happened, the three results of a match together."""
    with connect(folder) as connection:
        return fetch(
            connection,
            f"""
            WITH judged AS ({JUDGED}), announced AS (
                SELECT p_home AS p, result = 'home' AS came FROM judged WHERE source = 'model'
                UNION ALL SELECT p_draw, result = 'draw' FROM judged WHERE source = 'model'
                UNION ALL SELECT p_away, result = 'away' FROM judged WHERE source = 'model'
            )
            SELECT count(*) AS cases, avg(p) AS announced, avg(came::INT) AS happened,
                   1.96 * sqrt(avg(p * (1 - p)) / count(*)) AS margin
            FROM announced
            GROUP BY CASE WHEN p < 0.15 THEN 0 WHEN p < 0.25 THEN 1 WHEN p < 0.35 THEN 2
                          WHEN p < 0.45 THEN 3 WHEN p < 0.6 THEN 4 ELSE 5 END
            ORDER BY announced
            """,
        )
