import os
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import polars as pl

from football_desk.checks import Result, connect, run_checks
from football_desk.config import PAST_RESULTS_DIR, RAW_DIR, Competition
from football_desk.download import matches_path, read_raw
from football_desk.indicators import write_indicators
from football_desk.matches import write_matches
from football_desk.parse import parse_match
from football_desk.probabilities import read_past_results, write_probabilities
from football_desk.rounds import write_rounds
from football_desk.stability import write_stability
from football_desk.styles import write_styles
from football_desk.teams import write_teams

WORKERS = max(1, min(6, (os.cpu_count() or 2) - 2))


def load_match(raw_dir: Path, match: dict) -> dict[str, pl.DataFrame]:
    match_id = match["match_id"]
    rows = parse_match(
        match,
        read_raw(raw_dir, f"lineups/{match_id}.json"),
        read_raw(raw_dir, f"events/{match_id}.json"),
    )
    return {table: pl.DataFrame(r, infer_schema_length=None) for table, r in rows.items() if r}


def combine(parts: list[dict[str, pl.DataFrame]]) -> dict[str, pl.DataFrame]:
    names = {name for part in parts for name in part}
    tables = {
        name: pl.concat([p[name] for p in parts if name in p], how="vertical_relaxed")
        for name in names
    }
    tables["matches"] = (
        tables["matches"].with_columns(pl.col("match_date").str.to_date()).sort("match_date")
    )
    tables["teams"] = tables["teams"].unique().sort("team")
    tables["players"] = (
        tables["squads"]
        .group_by("player_id")
        .agg(
            pl.col("player_name").first(),
            pl.col("nickname").drop_nulls().first(),
            pl.col("country").drop_nulls().first(),
        )
        .with_columns(known_as=pl.coalesce("nickname", "player_name"))
        .sort("player_id")
    )
    tables["squads"] = tables["squads"].drop("player_name", "nickname", "country")
    main_family = (
        tables["stints"]
        .group_by("match_id", "player_id", "family")
        .agg(pl.col("minutes").sum())
        .sort("minutes", "family", descending=[True, False])
        .unique(["match_id", "player_id"], keep="first")
        .select("match_id", "player_id", "family")
    )
    tables["appearances"] = tables["appearances"].join(
        main_family, on=["match_id", "player_id"], how="left"
    )
    return tables


def build_tables(competition: Competition, raw_dir: Path = RAW_DIR) -> dict[str, pl.DataFrame]:
    matches = sorted(read_raw(raw_dir, matches_path(competition)), key=lambda m: m["match_id"])
    os.environ.setdefault("POLARS_MAX_THREADS", "1")  # read by the workers when they start
    with ProcessPoolExecutor(WORKERS) as pool:
        parts = list(pool.map(partial(load_match, raw_dir), matches, chunksize=8))
    return combine(parts)


def write_tables(tables: dict[str, pl.DataFrame], folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, frame in tables.items():
        frame.write_parquet(folder / f"{name}.parquet")


def build(competition: Competition) -> list[Result]:
    """Write the tables next to the current base and swap them in only if every check passes."""
    candidate = competition.base_dir.with_name(f"{competition.slug}.candidate")
    write_tables(build_tables(competition), candidate)
    write_indicators(connect(candidate), candidate)
    write_stability(connect(candidate), candidate)
    write_styles(connect(candidate), candidate)
    write_teams(connect(candidate), candidate, competition.missing)
    write_matches(connect(candidate), candidate)
    past = read_past_results(PAST_RESULTS_DIR, competition.other_names)
    write_probabilities(connect(candidate), candidate, past, competition)
    write_rounds(connect(candidate), candidate)
    results = run_checks(candidate, competition)
    failed = [r for r in results if r.failures]
    if failed:
        lines = [f"- {r.name}: {len(r.failures)} rows, e.g. {r.failures[:3]}" for r in failed]
        raise SystemExit(f"Base not replaced, see {candidate}\n" + "\n".join(lines))
    competition.base_dir.mkdir(parents=True, exist_ok=True)
    for file in candidate.glob("*.parquet"):
        file.replace(competition.base_dir / file.name)
    candidate.rmdir()
    return results
