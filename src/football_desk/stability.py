"""Does a ranking of players repeat from one half of the season to the other?

The matches of every player are split at random into two halves, and the two orders are compared
with a rank correlation: 1 for the same order, 0 for no link. A ranking below MIN_AGREEMENT is
fragile: it tells what happened, not what the player is like.
"""

from pathlib import Path

import duckdb
import numpy as np
import polars as pl

from football_desk.indicators import INDICATORS, player_counts, shots_faced

DRAWS = 300
MIN_AGREEMENT = 0.5

PER_MATCH = f"""
WITH counted AS ({player_counts("player_id, match_id")}),
     faced AS ({shots_faced("player_id, match_id")})
SELECT s.family, a.player_id, a.minutes,
       c.* EXCLUDE (player_id, match_id), f.* EXCLUDE (player_id, match_id)
FROM appearances a
JOIN player_seasons s USING (player_id)
LEFT JOIN counted c USING (player_id, match_id)
LEFT JOIN faced f USING (player_id, match_id)
WHERE s.ranked
ORDER BY s.family, a.player_id, a.match_id
"""

SCHEMA = {
    "family": pl.String,
    "indicator": pl.String,
    "agreement": pl.Float64,
    "fragile": pl.Boolean,
}


def random_half(player: np.ndarray, generator: np.random.Generator) -> np.ndarray:
    """0 or 1 for every match, as many of each per player, give or take one. Players are sorted."""
    order = np.lexsort((generator.random(len(player)), player))
    half = np.empty(len(player), dtype=int)
    half[order] = (np.arange(len(player)) - np.searchsorted(player, player)) % 2
    return half


def ranks(values: np.ndarray) -> np.ndarray:
    """Ties share the average rank."""
    _, place, count = np.unique(values, return_inverse=True, return_counts=True)
    return (np.cumsum(count) - (count - 1) / 2)[place]


def agreement(one: np.ndarray, other: np.ndarray) -> float:
    both = np.isfinite(one) & np.isfinite(other)
    if both.sum() < 3:
        return np.nan
    first, second = ranks(one[both]), ranks(other[both])
    if first.std() == 0 or second.std() == 0:
        return np.nan
    return np.corrcoef(first, second)[0, 1]


def repeats(
    player: np.ndarray, total: np.ndarray, base: np.ndarray, kept: np.ndarray, draws: int
) -> float:
    """Average agreement between two random halves, for the players of the ranking."""
    generator, players = np.random.default_rng(0), player.max() + 1
    found = []
    for _ in range(draws):
        half = random_half(player, generator)
        with np.errstate(divide="ignore", invalid="ignore"):
            one, other = (
                np.bincount(player, total * (half == side), players)
                / np.bincount(player, base * (half == side), players)
                for side in (0, 1)
            )
        found.append(agreement(one[kept], other[kept]))
    known = [value for value in found if np.isfinite(value)]
    return float(np.mean(known)) if known else np.nan


def write_stability(
    connection: duckdb.DuckDBPyConnection, folder: Path, draws: int = DRAWS
) -> None:
    """Add `rank_stability` to a folder: one row per position group and indicator."""
    cursor = connection.execute(PER_MATCH)
    names = [column[0] for column in cursor.description]
    matches = pl.DataFrame(cursor.fetchall(), schema=names, orient="row", infer_schema_length=None)
    ranked = pl.read_parquet(folder / "indicators.parquet").filter(pl.col("rank").is_not_null())
    rows = []
    for (family,), group in matches.group_by("family", maintain_order=True):
        ids, player = np.unique(group["player_id"].to_numpy(), return_inverse=True)
        for indicator in INDICATORS:
            kept = ranked.filter(family=family, indicator=indicator.key)["player_id"]
            if kept.is_empty():
                continue
            total, base = (
                group[name].cast(pl.Float64).fill_null(0).to_numpy()
                for name in (indicator.numerator, indicator.denominator or "minutes")
            )
            value = repeats(player, total, base, np.isin(ids, kept.to_numpy()), draws)
            measured = None if np.isnan(value) else value
            fragile = None if measured is None else measured < MIN_AGREEMENT
            rows.append((family, indicator.key, measured, fragile))
    pl.DataFrame(rows, schema=SCHEMA, orient="row").write_parquet(folder / "rank_stability.parquet")
