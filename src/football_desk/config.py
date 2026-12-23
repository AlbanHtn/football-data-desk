from dataclasses import dataclass
from pathlib import Path

SOURCE_REPO = "statsbomb/open-data"
SOURCE_COMMIT = "4b73468fc5b0f1950f9f66fada70ad3a4f9327cb"

DATA_DIR = Path("data")
RAW_DIR = DATA_DIR / "raw" / SOURCE_COMMIT[:12]
REPORTS_DIR = Path("reports")


@dataclass(frozen=True)
class Competition:
    slug: str
    name: str
    competition_id: int
    season_id: int
    expected_matches: int
    scheduled_matches: int
    # (home, away, match week, score) of the scheduled matches the source does not hold
    missing: tuple[tuple[str, str, int, str], ...] = ()

    @property
    def base_dir(self) -> Path:
        return DATA_DIR / "base" / self.slug


LIGUE_1 = Competition(
    slug="ligue1-2015-16",
    name="Ligue 1 2015-16",
    competition_id=7,
    season_id=27,
    expected_matches=377,
    scheduled_matches=380,
    missing=(
        ("Bastia", "Gazélec Ajaccio", 14, "1-2"),
        ("Saint-Étienne", "Paris Saint-Germain", 23, "0-2"),
        ("Troyes", "Bordeaux", 36, "2-4"),
    ),
)

COMPETITIONS = {LIGUE_1.slug: LIGUE_1}
