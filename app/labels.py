"""French wording of the app, keyed by the names used in the tables."""

from dataclasses import dataclass

# family: (one player, the group)
FAMILIES = {
    "goalkeeper": ("Gardien", "Gardiens"),
    "centre_back": ("Défenseur central", "Défenseurs centraux"),
    "full_back": ("Latéral", "Latéraux"),
    "central_midfielder": ("Milieu central", "Milieux centraux"),
    "attacking_midfielder_or_winger": (
        "Milieu offensif ou ailier",
        "Milieux offensifs et ailiers",
    ),
    "striker": ("Avant-centre", "Avant-centres"),
}

POSITIONS = {
    "Goalkeeper": "Gardien",
    "Right Back": "Latéral droit",
    "Left Back": "Latéral gauche",
    "Right Wing Back": "Piston droit",
    "Left Wing Back": "Piston gauche",
    "Center Back": "Défenseur central",
    "Right Center Back": "Central droit",
    "Left Center Back": "Central gauche",
    "Center Defensive Midfield": "Milieu défensif",
    "Right Defensive Midfield": "Milieu défensif droit",
    "Left Defensive Midfield": "Milieu défensif gauche",
    "Center Midfield": "Milieu central",
    "Right Center Midfield": "Milieu central droit",
    "Left Center Midfield": "Milieu central gauche",
    "Center Attacking Midfield": "Milieu offensif axial",
    "Right Attacking Midfield": "Milieu offensif droit",
    "Left Attacking Midfield": "Milieu offensif gauche",
    "Right Midfield": "Milieu droit",
    "Left Midfield": "Milieu gauche",
    "Right Wing": "Ailier droit",
    "Left Wing": "Ailier gauche",
    "Center Forward": "Avant-centre",
    "Right Center Forward": "Avant-centre droit",
    "Left Center Forward": "Avant-centre gauche",
    "Striker": "Attaquant",
    "Secondary Striker": "Second attaquant",
}


@dataclass(frozen=True)
class Wording:
    theme: str
    label: str
    unit: str
    digits: int
    # Filled with the season totals of the player.
    detail: str
    definition: str
    caution: str


INDICATORS = {
    "np_xg": Wording(
        "Tir",
        "xG hors penalty",
        "par 90",
        2,
        "{np_xg} xG sur {np_shots} tirs",
        "La valeur en buts attendus de ses tirs, sans les penalties.",
        "Mesure les occasions, pas la finition.",
    ),
    "xg_assisted": Wording(
        "Création",
        "xG offerts, dans le jeu",
        "par 90",
        2,
        "{xg_assisted} xG sur la saison",
        "La valeur des tirs qui suivent ses passes, hors coups de pied arrêtés.",
        "Dépend aussi du tireur. Quelques passes décisives suffisent à faire monter un joueur.",
    ),
    "passes_into_box": Wording(
        "Création",
        "Passes dans la surface",
        "par 90",
        1,
        "{passes_into_box} passes réussies",
        "Passes réussies de l'extérieur vers la surface, dans le jeu.",
        "Avantage modéré aux équipes qui ont le ballon.",
    ),
    "progressive_passes": Wording(
        "Progression",
        "Passes progressives",
        "par 90",
        1,
        "{progressive_passes} passes",
        "Passes réussies dans le jeu qui rapprochent du but d'au moins 10 yards (9 mètres), "
        "au-delà des premiers 40 % du terrain.",
        "Chez les défenseurs et milieux centraux, net avantage aux équipes qui ont le ballon.",
    ),
    "progressive_carries": Wording(
        "Progression",
        "Conduites progressives",
        "par 90",
        1,
        "{progressive_carries} conduites",
        "La même règle que les passes progressives, balle au pied.",
        "Un espace libre suffit, sans adversaire battu.",
    ),
    "pressured_pass_rate": Wording(
        "Progression",
        "Passes réussies sous pression",
        "%",
        0,
        "{pressured_passes_completed} sur {pressured_passes}",
        "Part des passes réussies quand un adversaire le presse, dans le jeu.",
        "Une passe en retrait compte autant qu'une passe vers l'avant.",
    ),
    "dribbles": Wording(
        "Balle au pied",
        "Dribbles réussis",
        "par 90",
        1,
        "{dribbles_completed} réussis sur {dribbles_tried} tentés",
        "Dribbles qui éliminent un adversaire.",
        "Un joueur qui tente beaucoup réussit plus de dribbles, et perd plus de ballons.",
    ),
    "losses": Wording(
        "Balle au pied",
        "Pertes pour 100 ballons reçus",
        "pour 100",
        1,
        "{losses} pertes, {receipts} ballons reçus",
        "Contrôles ratés, ballons pris et dribbles ratés. Moins = mieux.",
        "Pénalise ceux qui tentent.",
    ),
    "pressures": Wording(
        "Défense",
        "Pressions",
        "par 90",
        1,
        "{pressures} pressions",
        "Nombre de fois où il va presser un adversaire.",
        "Dit l'activité, pas la réussite.",
    ),
    "ball_wins": Wording(
        "Défense",
        "Tacles et interceptions gagnés",
        "par 90",
        1,
        "{ball_wins} ballons gagnés",
        "Tacles et interceptions qui récupèrent le ballon.",
        "Un défenseur bien placé en a parfois moins besoin.",
    ),
    "dribblers_stopped": Wording(
        "Défense",
        "Dribbleurs arrêtés",
        "%",
        0,
        "{tackles} tacles sur {tackles_and_beaten} duels",
        "Part des duels au sol où il tacle au lieu de se faire passer.",
        "Ignore le défenseur qui évite le duel.",
    ),
    "aerials_won": Wording(
        "Jeu aérien",
        "Duels aériens gagnés",
        "%",
        0,
        "{aerials_won} sur {aerials} duels",
        "Part des duels de la tête gagnés.",
        "Ne dit pas contre qui.",
    ),
    "save_rate": Wording(
        "Gardien",
        "Arrêts",
        "%",
        0,
        "{saves} sur {shots_on_target} tirs cadrés",
        "Part des tirs cadrés arrêtés, hors penalty.",
        "Fragile : environ 7 points d'incertitude, même sur 150 tirs.",
    ),
    "claims": Wording(
        "Gardien",
        "Sorties",
        "par 90",
        1,
        "{claims} sorties",
        "Ballons captés, boxés, et interventions hors de sa ligne.",
        "Dépend de la hauteur de sa défense.",
    ),
    "long_pass_rate": Wording(
        "Gardien",
        "Jeu long réussi",
        "%",
        0,
        "{long_completed} sur {long}",
        "Part des passes de 35 yards (32 mètres) ou plus qui trouvent un partenaire.",
        "Dépend de l'attaquant visé.",
    ),
}


def number(value: float | None, digits: int | None = None) -> str:
    value = value or 0
    if digits is None:
        digits = 0 if float(value).is_integer() else 1
    return f"{value:,.{digits}f}".replace(",", "\u202f").replace(".", ",")


def detail(indicator: str, season: dict) -> str:
    """The season totals behind a value, so that a small sample shows."""
    totals = {
        name: number(value)
        for name, value in season.items()
        if value is None or (isinstance(value, int | float) and not isinstance(value, bool))
    }
    return INDICATORS[indicator].detail.format(**totals)
