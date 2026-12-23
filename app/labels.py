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


@dataclass(frozen=True)
class StyleWording:
    label: str
    unit: str
    digits: int
    # What a player high or low on the measure does.
    high: str
    low: str


STYLES = {
    "reception_height": StyleWording(
        "Hauteur des ballons reçus",
        "% du terrain",
        0,
        "reçoit le ballon plus haut",
        "reçoit le ballon plus bas",
    ),
    "reception_width": StyleWording(
        "Écart à l'axe des ballons reçus",
        "% vers la touche",
        0,
        "reçoit plus près de la touche",
        "reçoit plus dans l'axe",
    ),
    "pass_length": StyleWording(
        "Longueur des passes", "mètres", 1, "passe plus long", "passe plus court"
    ),
    "progressive_share": StyleWording(
        "Passes progressives",
        "% des passes",
        1,
        "passe plus vers l'avant",
        "passe moins vers l'avant",
    ),
    "cross_share": StyleWording("Centres", "% des passes", 1, "centre plus", "centre moins"),
    "carries": StyleWording(
        "Conduites progressives",
        "pour 100 ballons reçus",
        1,
        "avance plus balle au pied",
        "avance moins balle au pied",
    ),
    "dribbles_tried": StyleWording(
        "Dribbles tentés", "pour 100 ballons reçus", 1, "tente plus de dribbles", "dribble moins"
    ),
    "shots": StyleWording("Tirs", "pour 100 ballons reçus", 1, "tire plus", "tire moins"),
    "pressures": StyleWording(
        "Pressions", "pour 100 passes adverses", 1, "presse plus", "presse moins"
    ),
    "high_pressures": StyleWording(
        "Pressions dans le camp adverse",
        "% des pressions",
        0,
        "presse plus haut",
        "presse plus bas",
    ),
    "tackles": StyleWording(
        "Tacles et interceptions",
        "pour 100 passes adverses",
        1,
        "tacle et intercepte plus",
        "tacle et intercepte moins",
    ),
    "aerials": StyleWording(
        "Duels aériens",
        "par 90",
        1,
        "dispute plus de duels aériens",
        "dispute moins de duels aériens",
    ),
}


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


@dataclass(frozen=True)
class TeamWording:
    label: str
    unit: str
    digits: int
    definition: str
    # Filled with the season totals of the team.
    detail: str = ""
    # Said when the value is clearly below, or above, the rest of the league.
    low: str = ""
    high: str = ""


TEAM_INDICATORS = {
    "pass_share": TeamWording(
        "Part des passes",
        "%",
        0,
        "Part des passes du match faites par l'équipe.",
        low="a moins le ballon",
        high="a plus le ballon",
    ),
    "ppda": TeamWording(
        "Passes adverses par action défensive",
        "",
        1,
        "Passes que l'adversaire fait dans ses premiers 60 % du terrain, pour un tacle, une "
        "interception, une faute ou un dribble subi dans cette zone. Moins il y en a, plus "
        "l'équipe presse.",
        low="presse plus",
        high="presse moins",
    ),
    "long_pass_share": TeamWording(
        "Passes longues",
        "%",
        0,
        "Part des passes de 35 yards (32 mètres) ou plus, dans le jeu.",
        low="joue plus court",
        high="joue plus long",
    ),
    "cross_share": TeamWording(
        "Centres",
        "%",
        0,
        "Part des centres dans les passes tentées vers la surface, dans le jeu.",
        low="centre moins",
        high="centre plus",
    ),
    "np_xg": TeamWording(
        "xG créés",
        "par 90",
        2,
        "La valeur en buts attendus de ses tirs, sans les penalties.",
        "{np_xg} xG sur la saison",
    ),
    "np_xg_against": TeamWording(
        "xG concédés",
        "par 90",
        2,
        "La valeur en buts attendus des tirs adverses, sans penalties. Moins\u00a0=\u00a0mieux.",
        "{opp_np_xg} xG sur la saison",
    ),
    "np_shots": TeamWording(
        "Tirs",
        "par 90",
        1,
        "Tirs de l'équipe, sans les penalties.",
        "{np_shots} tirs",
    ),
    "np_shots_against": TeamWording(
        "Tirs concédés",
        "par 90",
        1,
        "Tirs adverses, sans les penalties. Moins\u00a0=\u00a0mieux.",
        "{opp_np_shots} tirs",
    ),
    "xg_per_shot": TeamWording(
        "xG par tir",
        "xG",
        3,
        "La qualité moyenne de ses tirs, sans les penalties.",
        "{np_xg} xG pour {np_shots} tirs",
    ),
}


def number(value: float | None, digits: int | None = None) -> str:
    value = value or 0
    if digits is None:
        digits = 0 if float(value).is_integer() else 1
    return f"{value:,.{digits}f}".replace(",", "\u202f").replace(".", ",")


def fill(template: str, season: dict) -> str:
    totals = {
        name: number(value)
        for name, value in season.items()
        if value is None or (isinstance(value, int | float) and not isinstance(value, bool))
    }
    return template.format(**totals)


def detail(indicator: str, season: dict) -> str:
    """The season totals behind a value, so that a small sample shows."""
    return fill(INDICATORS[indicator].detail, season)
