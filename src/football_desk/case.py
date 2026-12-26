"""The recruitment case: who could replace Djibril Sidibé at Lille on 1 July 2016.

Every figure of the published page comes from here. The page marks each one with a data-n attribute,
and `check_page` compares them with a fresh count.
"""

import re
from html import unescape
from pathlib import Path

from football_desk.checks import connect
from football_desk.queries import fetch

LEAVING = "Djibril Sidibé"
CLUB = "Lille"
# Moves made official before the date of the decision
GONE = ("Raphaël Guerreiro", "Arnold Bouka Moutou")
LEFT_SHARE = 0.6
SIZE = 3
# The solid rankings where the player who leaves is in the first third
STRENGTHS = ("ball_wins", "progressive_carries", "np_xg", "dribbles", "pressures")
SOLID = (*STRENGTHS, "losses", "progressive_passes")

MARKED = re.compile(r'data-n="([^"]+)"[^>]*>([^<]*)<')
TICKS = re.compile(r'data-ticks="([^"]+)"[^>]*>(.*?)</svg>', re.DOTALL)
PLACE = re.compile(r'x1="([\d.]+)%"')


def full_backs(folder: Path) -> list[dict]:
    """One row per ranked full back, with the ranks and values of every indicator."""
    with connect(folder) as connection:
        players = fetch(
            connection,
            """
            WITH sides AS (
                SELECT player_id, sum(minutes) FILTER (position LIKE 'Left%') AS on_the_left,
                    sum(minutes) AS total
                FROM stints WHERE family = 'full_back' GROUP BY player_id
            ), last_table AS (
                SELECT team_id, place FROM round_tables
                WHERE match_week = (SELECT max(match_week) FROM round_tables)
            )
            SELECT s.player_id, p.known_as AS name, t.team, l.place, s.minutes,
                coalesce(on_the_left, 0) / total AS left_share, c.closeness
            FROM player_seasons s
            JOIN players p USING (player_id)
            JOIN teams t USING (team_id)
            JOIN last_table l USING (team_id)
            JOIN sides USING (player_id)
            LEFT JOIN similar_players c ON c.other_id = s.player_id AND c.player_id = (
                SELECT player_id FROM players WHERE known_as = $1
            )
            WHERE s.family = 'full_back' AND s.ranked
            """,
            LEAVING,
        )
        figures = fetch(
            connection,
            "SELECT * FROM indicators WHERE family = 'full_back' AND rank IS NOT NULL",
        )
    by_id = {row["player_id"]: row | {"ranks": {}, "values": {}} for row in players}
    for row in figures:
        by_id[row["player_id"]]["ranks"][row["indicator"]] = row["rank"]
        by_id[row["player_id"]]["values"][row["indicator"]] = row["value"]
    return list(by_id.values())


def score(player: dict, marks: tuple[str, ...] = STRENGTHS) -> float:
    return sum(player["ranks"][mark] for mark in marks) / len(marks)


def on_the_left(players: list[dict], share: float = LEFT_SHARE) -> list[dict]:
    return [p for p in players if p["left_share"] >= share and p["name"] != LEAVING]


def within_reach(players: list[dict]) -> list[dict]:
    """Without the club itself and the clubs that finished above it."""
    own = next(p["place"] for p in players if p["team"] == CLUB)
    return [p for p in players if p["place"] > own]


def candidates(players: list[dict], share: float = LEFT_SHARE) -> list[dict]:
    reach = {p["name"] for p in within_reach(players)}
    return [p for p in on_the_left(players, share) if p["name"] in reach and p["name"] not in GONE]


def shortlists(players: list[dict]) -> list[list[str]]:
    """The rule of the page first, then the eight variants, in the order of its figure.

    Players level with the last place are all kept, so a list can be longer.
    """

    def first(pool: list[dict], key) -> list[str]:
        ordered = sorted(pool, key=key)
        last = key(ordered[:SIZE][-1])
        return [p["name"] for p in ordered if key(p) <= last]

    pool = candidates(players)
    return [
        first(pool, score),
        first(pool, lambda p: score(p, SOLID)),
        first(candidates(players, 0.8), score),
        first(pool, lambda p: p["closeness"]),
        *(
            first(pool, lambda p, out=out: score(p, tuple(m for m in STRENGTHS if m != out)))
            for out in STRENGTHS
        ),
    ]


def median(values: list[float]) -> float:
    ordered = sorted(values)
    middle = len(ordered) // 2
    return ordered[middle] if len(ordered) % 2 else (ordered[middle - 1] + ordered[middle]) / 2


def french(value: float, digits: int = 0) -> str:
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")


def place(rank: int) -> str:
    return "1er" if rank == 1 else f"{rank}e"


def digits(mark: str) -> int:
    return 2 if mark == "np_xg" else 0 if mark == "losses" else 1


def numbers(folder: Path) -> dict[str, str]:
    """Every figure of the page, written as the page writes it."""
    players = full_backs(folder)
    lists = shortlists(players)
    found = {
        "ranked": french(len(players)),
        "left": french(len(on_the_left(players))),
        "reach": french(len([p for p in on_the_left(players) if p in within_reach(players)])),
        "free": french(len(candidates(players))),
        "short": french(SIZE),
    }
    for mark in STRENGTHS:
        middle = median([p["values"][mark] for p in players])
        found[f"median.{mark}"] = french(middle, digits(mark))
    for p in players:
        name = p["name"]
        found[f"{name}.left"] = f"{french(100 * p['left_share'])} %"
        found[f"{name}.minutes"] = french(p["minutes"])
        found[f"{name}.score"] = french(score(p), 1)
        found[f"{name}.lists"] = f"{sum(name in names for names in lists)} sur {len(lists)}"
        found[f"{name}.first"] = f"{sum(name == names[0] for names in lists)} sur {len(lists)}"
        for mark in SOLID:
            found[f"{name}.rank.{mark}"] = place(p["ranks"][mark])
            found[f"{name}.value.{mark}"] = french(p["values"][mark], digits(mark))
    with connect(folder) as connection:
        for row in fetch(
            connection,
            """
            SELECT indicator, rank FROM team_indicators JOIN teams USING (team_id)
            WHERE team = ? AND rank IS NOT NULL
            """,
            CLUB,
        ):
            found[f"club.{row['indicator']}"] = place(row["rank"])
    found["club.place"] = place(next(p["place"] for p in players if p["team"] == CLUB))
    return found


def ticks(players: list[dict], mark: str) -> list[str]:
    """Where each player stands between the lowest and the highest value, in % of the width."""
    values = [p["values"][mark] for p in players]
    low, width = min(values), (max(values) - min(values)) or 1
    return sorted(f"{1.5 + 97 * (value - low) / width:.2f}" for value in values)


def check_page(folder: Path, page: str) -> tuple[int, list[str]]:
    """How many figures the page marks, and those that a fresh count does not give back."""
    expected, players = numbers(folder), full_backs(folder)
    marked = [(key, unescape(text).strip()) for key, text in MARKED.findall(page)]
    wrong = [
        f"{key}: {text!r} on the page, {expected.get(key)!r} counted"
        for key, text in marked
        if text.replace("\xa0", " ").replace("\u202f", " ") != expected.get(key)
    ]
    strips = TICKS.findall(page)
    wrong += [
        f"ticks of {mark}: not where the values are"
        for mark, drawing in strips
        if sorted(PLACE.findall(drawing)) != ticks(players, mark)
    ]
    return len(marked) + len(strips), wrong


def report(folder: Path) -> str:
    counted, players = numbers(folder), full_backs(folder)
    lines = ["Shortlists, the rule first, then the variants:"]
    lines += [f"  {', '.join(names)}" for names in shortlists(players)]
    shown = [LEAVING, *shortlists(players)[0]]
    lines += [f"{key}: {text}" for key, text in counted.items() if key.split(".")[0] in shown]
    lines += [f"{key}: {counted[key]}" for key in ("ranked", "left", "reach", "free", "short")]
    return "\n".join(lines)
