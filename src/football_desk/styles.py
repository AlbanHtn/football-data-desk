"""How outfield players play, whatever their level, and which ones play alike.

Every measure is a habit, not a success rate. Players are only compared inside their position
group. A resemblance is trusted when it comes back on random halves of the season.
"""

from dataclasses import dataclass
from pathlib import Path

import duckdb
import numpy as np
import polars as pl

from football_desk.indicators import RESTARTS, progressive

NEAREST = 5
DRAWS = 500
MIN_RETURN = 0.5
METRES_PER_YARD = 0.9144


@dataclass(frozen=True)
class Style:
    key: str
    total: str
    base: str
    scale: float = 100


# Bases are balls received, passes or opponent passes rather than minutes, so that playing for a
# team that keeps the ball weighs less.
STYLES = (
    Style("reception_height", "reception_x", "receipts", 100 / 120),
    Style("reception_width", "reception_off_centre", "receipts", 100 / 40),
    Style("pass_length", "pass_yards", "open_passes", METRES_PER_YARD),
    Style("progressive_share", "progressive", "open_passes"),
    Style("cross_share", "crosses", "open_passes"),
    Style("carries", "progressive_carries", "receipts"),
    Style("dribbles_tried", "dribbles_tried", "receipts"),
    Style("shots", "np_shots", "receipts"),
    Style("pressures", "pressures", "opponent_passes"),
    Style("high_pressures", "high_pressures", "pressures"),
    Style("tackles", "tackles", "opponent_passes"),
    Style("aerials", "aerials", "minutes", 90),
)

STYLE_SCHEMA = {
    "player_id": pl.Int64,
    "family": pl.String,
    "measure": pl.String,
    "value": pl.Float64,
}
PAIR_SCHEMA = {
    "player_id": pl.Int64,
    "other_id": pl.Int64,
    "family": pl.String,
    "distance": pl.Float64,
    "returns": pl.Float64,
}

RECEIVED = "type = 'Ball Receipt' AND outcome IS NULL"

PER_MATCH = f"""
WITH actions AS (
    SELECT e.*, p.length, p."cross" AS crossed, s.shot_type,
           e.type = 'Pass' AND coalesce(p.pass_type, '') NOT IN {RESTARTS} AS open_pass
    FROM events e
    LEFT JOIN passes p USING (event_id)
    LEFT JOIN shots s USING (event_id)
    WHERE e.player_id IS NOT NULL
), counted AS (
    SELECT match_id, player_id, team_id,
        count(*) FILTER ({RECEIVED}) AS receipts,
        sum(x) FILTER ({RECEIVED}) AS reception_x,
        sum(abs(y - 40)) FILTER ({RECEIVED}) AS reception_off_centre,
        count(*) FILTER (open_pass) AS open_passes,
        sum(length) FILTER (open_pass) AS pass_yards,
        count(*) FILTER (open_pass AND {progressive("actions")}) AS progressive,
        count(*) FILTER (open_pass AND crossed) AS crosses,
        count(*) FILTER (type = 'Carry' AND {progressive("actions")}) AS progressive_carries,
        count(*) FILTER (type = 'Dribble') AS dribbles_tried,
        count(*) FILTER (shot_type <> 'Penalty') AS np_shots,
        count(*) FILTER (type = 'Pressure') AS pressures,
        count(*) FILTER (type = 'Pressure' AND x >= 60) AS high_pressures,
        count(*) FILTER (type IN ('Interception', 'Dribbled Past')
                         OR (type = 'Duel' AND sub_type = 'Tackle')) AS tackles,
        count(*) FILTER (aerial_won OR (type = 'Duel' AND sub_type = 'Aerial Lost')) AS aerials
    FROM actions GROUP BY ALL
), team_passes AS (
    SELECT match_id, team_id, count(*) AS passes FROM passes GROUP BY ALL
)
SELECT c.player_id, s.family, a.minutes,
       o.passes * a.minutes * 60 / m.duration AS opponent_passes,
       c.* EXCLUDE (match_id, player_id, team_id)
FROM counted c
JOIN appearances a USING (match_id, player_id)
JOIN matches m USING (match_id)
JOIN team_passes o ON o.match_id = c.match_id AND o.team_id <> c.team_id
JOIN player_seasons s ON s.player_id = c.player_id
WHERE s.ranked AND s.family <> 'goalkeeper'
ORDER BY s.family, c.player_id, c.match_id
"""


def ratios(totals: dict[str, np.ndarray]) -> np.ndarray:
    """One row per player and one column per measure; NaN without anything to divide by."""
    with np.errstate(divide="ignore", invalid="ignore"):
        columns = [
            np.where(totals[s.base] > 0, s.scale * totals[s.total] / totals[s.base], np.nan)
            for s in STYLES
        ]
    return np.column_stack(columns)


def distances(values: np.ndarray) -> np.ndarray:
    """Typical gap between two players, each measure counted in standard deviations.

    A missing value counts as the average of the group.
    """
    known = ~np.isnan(values)
    filled = np.where(known, values, 0)
    count = np.maximum(known.sum(0), 1)
    average = filled.sum(0) / count
    centred = np.where(known, values - average, 0)
    spread = np.sqrt((centred**2).sum(0) / count)
    scaled = centred / np.where(spread > 0, spread, 1)
    squares = (scaled**2).sum(1)
    gaps = squares[:, None] + squares - 2 * scaled @ scaled.T
    gaps = np.sqrt(np.maximum(gaps, 0) / values.shape[1])
    np.fill_diagonal(gaps, np.inf)
    return gaps


def returns(player: np.ndarray, matches: dict[str, np.ndarray], draws: int) -> np.ndarray:
    """How often each player is among the nearest of another, over random halves of the season."""
    players = player.max() + 1
    first = np.searchsorted(player, np.arange(players))
    seen = np.zeros((players, players))
    rows = np.repeat(np.arange(players), min(NEAREST, players - 1))
    generator = np.random.default_rng(0)
    for _ in range(draws):
        order = np.lexsort((generator.random(len(player)), player))
        half = np.empty(len(player), dtype=int)
        half[order] = (np.arange(len(player)) - first[player]) % 2
        for side in (0, 1):
            totals = {
                name: np.bincount(player, column * (half == side), players)
                for name, column in matches.items()
            }
            nearest = np.argsort(distances(ratios(totals)), axis=1, kind="stable")
            seen[rows, nearest[:, : min(NEAREST, players - 1)].ravel()] += 1
    return seen / (2 * draws)


def write_styles(connection: duckdb.DuckDBPyConnection, folder: Path, draws: int = DRAWS) -> None:
    """Add `player_styles` and `similar_players` to a folder."""
    cursor = connection.execute(PER_MATCH)
    names = [column[0] for column in cursor.description]
    counted = pl.DataFrame(cursor.fetchall(), schema=names, orient="row", infer_schema_length=None)
    styles, pairs = [pl.DataFrame(schema=STYLE_SCHEMA)], [pl.DataFrame(schema=PAIR_SCHEMA)]
    for (family,), group in counted.group_by("family", maintain_order=True):
        ids, player = np.unique(group["player_id"].to_numpy(), return_inverse=True)
        matches = {name: group[name].cast(float).fill_null(0).to_numpy() for name in names[2:]}
        values = ratios({name: np.bincount(player, c) for name, c in matches.items()})
        styles += [
            pl.DataFrame(
                {"player_id": ids, "family": family, "measure": s.key, "value": values[:, i]},
                schema=STYLE_SCHEMA,
            )
            for i, s in enumerate(STYLES)
        ]
        one, other = np.nonzero(~np.eye(len(ids), dtype=bool))
        if len(one):
            gaps, seen = distances(values), returns(player, matches, draws)
            pairs.append(
                pl.DataFrame(
                    {
                        "player_id": ids[one],
                        "other_id": ids[other],
                        "family": family,
                        "distance": gaps[one, other],
                        "returns": seen[one, other],
                    },
                    schema=PAIR_SCHEMA,
                )
            )
    same = ["family", "measure"]
    pl.concat(styles).with_columns(pl.col("value").fill_nan(None)).with_columns(
        from_lowest=pl.col("value").rank("min").over(same),
        players=pl.col("value").count().over(same),
    ).sort("measure", "player_id").write_parquet(folder / "player_styles.parquet")
    pl.concat(pairs).sort("player_id", "distance", "other_id").with_columns(
        closeness=pl.int_range(1, pl.len() + 1).over("player_id")
    ).with_columns(
        reliable=(pl.col("closeness") <= NEAREST) & (pl.col("returns") >= MIN_RETURN)
    ).write_parquet(folder / "similar_players.parquet")
