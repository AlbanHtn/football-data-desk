import gzip
import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

from football_desk.config import RAW_DIR, SOURCE_COMMIT, SOURCE_REPO, Competition

BASE_URL = f"https://raw.githubusercontent.com/{SOURCE_REPO}/{SOURCE_COMMIT}/data"
PAUSE_BETWEEN_MATCHES = 1.0
MAX_ATTEMPTS = 5


def matches_path(competition: Competition) -> str:
    return f"matches/{competition.competition_id}/{competition.season_id}.json"


def local_path(raw_dir: Path, source_path: str) -> Path:
    return raw_dir / f"{source_path}.gz"


def read_raw(raw_dir: Path, source_path: str):
    with gzip.open(local_path(raw_dir, source_path), "rt", encoding="utf-8") as handle:
        return json.load(handle)


def fetch(client: httpx.Client, source_path: str) -> bytes:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = client.get(f"{BASE_URL}/{source_path}")
            if response.status_code != 429 and response.status_code < 500:
                response.raise_for_status()
                return response.content
            problem = f"HTTP {response.status_code}"
        except httpx.TransportError as error:
            problem = repr(error)
        if attempt < MAX_ATTEMPTS:
            time.sleep(2**attempt)
    raise RuntimeError(f"{source_path}: gave up after {MAX_ATTEMPTS} attempts ({problem})")


def store(client: httpx.Client, raw_dir: Path, source_path: str, log: Path) -> bool:
    """Download one file unless it is already there; return whether the network was used."""
    target = local_path(raw_dir, source_path)
    if target.exists():
        return False
    content = fetch(client, source_path)
    json.loads(content)
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".part")
    partial.write_bytes(gzip.compress(content, compresslevel=6, mtime=0))
    entry = {
        "path": source_path,
        "bytes": len(content),
        "sha256": hashlib.sha256(content).hexdigest(),
        "fetched_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    with log.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")
    partial.replace(target)
    return True


def download(competition: Competition, raw_dir: Path = RAW_DIR) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    log = raw_dir / "manifest.jsonl"
    with httpx.Client(headers={"User-Agent": "football-data-desk/0.1"}, timeout=60) as client:
        store(client, raw_dir, matches_path(competition), log)
        matches = read_raw(raw_dir, matches_path(competition))
        for done, match in enumerate(matches, start=1):
            used_network = [
                store(client, raw_dir, f"{folder}/{match['match_id']}.json", log)
                for folder in ("lineups", "events")
            ]
            if done % 25 == 0 or done == len(matches):
                print(f"{done}/{len(matches)} matches", flush=True)
            if any(used_network):
                time.sleep(PAUSE_BETWEEN_MATCHES)
