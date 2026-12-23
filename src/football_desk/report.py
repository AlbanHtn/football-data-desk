"""One-page quality report, rebuilt from the tables at every build."""

import json
from pathlib import Path

import duckdb

from football_desk.checks import Result, connect
from football_desk.config import RAW_DIR, REPORTS_DIR, SOURCE_COMMIT, SOURCE_REPO, Competition
from football_desk.positions import FAMILIES

RANKING_MINUTES = 900
SMALLEST_RANKED_FAMILY = 15

# Gap left between the team sheet and our minutes once treatment off the pitch is added back.
SHEET_GAPS = """
    SELECT a.exit_reason, count(*)
    FROM appearances a JOIN squads s USING (match_id, player_id)
    WHERE abs(listed_minutes + treatment_minutes - minutes) > 0.05
    GROUP BY ALL
"""

POOL = f"""
    WITH spells AS (
        SELECT player_id, family, sum(minutes) AS minutes FROM stints GROUP BY ALL
    ), players AS (
        SELECT player_id, sum(minutes) AS total, max(minutes) / sum(minutes) AS share,
               arg_max(family, minutes) AS family
        FROM spells GROUP BY ALL
    )
    SELECT family, count(*), count(*) FILTER (share < 0.6)
    FROM players WHERE total >= {RANKING_MINUTES} GROUP BY ALL
"""

SHORT_TEAMS = """
    SELECT team, count(*) AS played
    FROM teams JOIN matches ON team_id IN (home_team_id, away_team_id)
    GROUP BY ALL HAVING played < 2 * (SELECT count(*) - 1 FROM teams)
    ORDER BY team
"""

# A match is out of sequence when it is played after the next match week has started.
LATE_WEEKS = """
    WITH starts AS (
        SELECT match_week, median(match_date) AS usual FROM matches GROUP BY ALL
    )
    SELECT m.match_week, count(*) FROM matches m
    JOIN starts next_week ON next_week.match_week = m.match_week + 1
    WHERE match_date >= next_week.usual
    GROUP BY ALL ORDER BY ALL
"""


def fetch_dates(raw_dir: Path) -> tuple[str, str]:
    lines = (raw_dir / "manifest.jsonl").read_text(encoding="utf-8").splitlines()
    dates = sorted(json.loads(line)["fetched_at"][:10] for line in lines)
    return dates[0], dates[-1]


def one(connection: duckdb.DuckDBPyConnection, sql: str):
    return connection.execute(sql).fetchone()


def render(results: list[Result], competition: Competition, raw_dir: Path = RAW_DIR) -> str:
    db = connect(competition.base_dir)
    events = one(db, "SELECT count(*) FROM events")[0]
    players = one(db, "SELECT count(DISTINCT player_id) FROM appearances")[0]
    shortest, average, longest = one(
        db, "SELECT min(duration) / 60, avg(duration) / 60, max(duration) / 60 FROM matches"
    )
    exits = dict(db.execute("SELECT exit_reason, count(*) FROM appearances GROUP BY 1").fetchall())
    treated, treated_minutes = one(
        db,
        "SELECT count(*), sum(treatment_minutes) FROM appearances WHERE treatment_minutes > 0",
    )
    total_minutes = one(db, "SELECT sum(minutes) FROM appearances")[0]
    gaps = dict(db.execute(SHEET_GAPS).fetchall())
    pool = {family: (n, mixed) for family, n, mixed in db.execute(POOL).fetchall()}
    short = db.execute(SHORT_TEAMS).fetchall()
    late = db.execute(LATE_WEEKS).fetchall()
    unversioned = one(db, "SELECT count(*) FROM matches WHERE data_version IS NULL")[0]
    first, last = fetch_dates(raw_dir)
    fetched = first if first == last else f"{first} to {last}"

    checks = "\n".join(f"| {r.name} | {'fail' if r.failures else 'pass'} |" for r in results)
    missing = "\n".join(
        f"- {home} – {away}, match week {week}, {score}"
        for home, away, week, score in competition.missing
    )
    families = "\n".join(
        f"| {family.replace('_', ' ')} | {pool.get(family, (0, 0))[0]} "
        f"| {pool.get(family, (0, 0))[1]} |"
        for family in FAMILIES
    )
    small = [
        family.replace("_", " ")
        for family in FAMILIES
        if pool.get(family, (0, 0))[0] < SMALLEST_RANKED_FAMILY
    ]
    small_note = (
        f"Fewer than {SMALLEST_RANKED_FAMILY} players: {', '.join(small)}. No rank is shown there."
        if small
        else f"Every group holds at least {SMALLEST_RANKED_FAMILY} players."
    )
    return f"""# Data quality: {competition.name}

Source: StatsBomb open data, `{SOURCE_REPO}` at commit `{SOURCE_COMMIT[:12]}`, fetched {fetched}.
The base holds {events:,} events and {players} players who took part in at least one match.
This page is written by `football-desk build`.

## What passes

The build stops, and keeps the previous base, if any of these fails.

| Check | Result |
|---|---|
{checks}

## What is missing

{len(competition.missing)} of the {competition.scheduled_matches} scheduled matches \
are not in the source:

{missing}

{len(short)} teams therefore have one match fewer: {", ".join(team for team, _ in short)}.
{unversioned} match carries no data version. Its events pass the same checks as the others.

## Minutes

Time is real playing time, stoppage included: {shortest:.1f} to {longest:.1f} minutes per match, \
{average:.1f} on average.

- Minutes come from the events, because the team sheet of the source keeps players on the pitch \
after they left: {gaps.get("sent_off", 0)} of the {exits.get("sent_off", 0)} players sent off, \
{gaps.get("substituted", 0)} substituted right after treatment and \
{gaps.get("injured_not_replaced", 0)} injured for good.
- Everywhere else the two agree within three seconds, once treatment is set aside. \
Exceptions: {gaps.get("final_whistle", 0)}.
- {exits.get("injured_not_replaced", 0)} players left injured without being replaced.
- Treatment off the pitch is not deducted: {treated} cases, {treated_minutes:.0f} minutes, \
{treated_minutes / total_minutes:.2%} of the total.

## Players with at least {RANKING_MINUTES} minutes

"Mixed" players spent less than 60% of their time in their main group.

| Position group | Players | Mixed |
|---|---|---|
{families}

{small_note}

## What this rules out

- Season totals of the {len(short)} teams above, and of their players, are not the official totals.
- "After match week N" and "on that date" differ. Matches played after the usual date of the \
next week: {", ".join(f"week {week} ({n})" for week, n in late)}. Anything computed "as of" \
a moment must filter on the date.
- Position labels follow the formation, not the role, so defensive and central midfielders \
share one group.
- The open data has no post-shot expected goals, so goals prevented by a goalkeeper cannot be \
measured.
"""


def write_report(results: list[Result], competition: Competition) -> Path:
    REPORTS_DIR.mkdir(exist_ok=True)
    path = REPORTS_DIR / "quality.md"
    path.write_text(render(results, competition), encoding="utf-8", newline="\n")
    return path
