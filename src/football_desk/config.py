from dataclasses import dataclass, field
from pathlib import Path

SOURCE_REPO = "statsbomb/open-data"
SOURCE_COMMIT = "4b73468fc5b0f1950f9f66fada70ad3a4f9327cb"

DATA_DIR = Path("data")
RAW_DIR = DATA_DIR / "raw" / SOURCE_COMMIT[:12]
PAST_RESULTS_DIR = DATA_DIR / "raw" / "football-data"
REPORTS_DIR = Path("reports")


@dataclass(frozen=True)
class MissingMatch:
    home: str
    away: str
    week: int
    date: str
    score: str


@dataclass(frozen=True)
class Competition:
    slug: str
    name: str
    competition_id: int
    season_id: int
    expected_matches: int
    scheduled_matches: int
    # Scheduled matches the source does not hold
    missing: tuple[MissingMatch, ...] = ()
    # Code of the division in the football-data.co.uk files, and the team names that differ there
    division: str = ""
    other_names: dict[str, str] = field(default_factory=dict)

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
        MissingMatch("Bastia", "Gazélec Ajaccio", 14, "2015-11-22", "1-2"),
        MissingMatch("Saint-Étienne", "Paris Saint-Germain", 23, "2016-01-31", "0-2"),
        MissingMatch("Troyes", "Bordeaux", 36, "2016-04-30", "2-4"),
    ),
    division="F1",
    other_names={
        "Ajaccio GFCO": "Gazélec Ajaccio",
        "Caen": "Stade Malherbe Caen",
        "Marseille": "Olympique de Marseille",
        "Monaco": "AS Monaco",
        "Nice": "OGC Nice",
        "Paris SG": "Paris Saint-Germain",
        "Reims": "Stade de Reims",
        "St Etienne": "Saint-Étienne",
    },
)

COMPETITIONS = {LIGUE_1.slug: LIGUE_1}
