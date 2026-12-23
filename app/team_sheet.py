import html

from labels import TEAM_INDICATORS, fill, number
from sheet import STYLE, THIN, highlight_list, ordinal, plural, rank_cells, track

from football_desk.config import Competition
from football_desk.queries import TeamSheet


def shown_value(key: str, value: float | None) -> str:
    if value is None:
        return "–"
    wording = TEAM_INDICATORS[key]
    return number(value, wording.digits) + (f"{THIN}%" if wording.unit == "%" else "")


def rows_of(sheet: TeamSheet, kind: str) -> list[tuple[str, dict]]:
    return [
        (key, sheet.indicators[key])
        for key in TEAM_INDICATORS
        if sheet.indicators[key]["kind"] == kind
    ]


def highlights(sheet: TeamSheet) -> str:
    return highlight_list(
        [
            (
                row["rank"],
                row["teams"],
                TEAM_INDICATORS[key].label,
                fill(TEAM_INDICATORS[key].detail, sheet.season),
            )
            for key, row in rows_of(sheet, "quality")
        ],
        "Aucun indicateur dans le premier ni le dernier quart du championnat.",
    )


def style_words(indicators: dict[str, dict]) -> str:
    """Only what sets the team apart: a value in the first or last third of the league."""
    said = []
    for key, row in indicators.items():
        if row["kind"] != "style" or row["from_highest"] is None or row["value"] is None:
            continue
        place = (row["from_highest"] - 1) / max(row["teams"] - 1, 1)
        if place <= 1 / 3:
            said.append(TEAM_INDICATORS[key].high)
        elif place >= 2 / 3:
            said.append(TEAM_INDICATORS[key].low)
    *first, last = said or [""]
    return f"{', '.join(first)} et {last}" if first else last


def reading(sheet: TeamSheet) -> str:
    said = style_words({key: sheet.indicators[key] for key in TEAM_INDICATORS})
    if not said:
        return "Un style proche de la moyenne du championnat."
    return f"Par rapport à la plupart des équipes, elle {said}."


def line(key: str, row: dict, middle: str, last: str) -> str:
    wording = TEAM_INDICATORS[key]
    unit = "" if wording.unit in ("", "%") else f" {wording.unit}"
    return (
        f'<tr class="row"><th scope="row">{wording.label}'
        f'<span class="sub">{wording.definition}</span></th>'
        f'<td class="num">{shown_value(key, row["value"])}<span class="sub">médiane '
        f"{shown_value(key, row['median'])}{unit}</span></td>"
        f'<td class="where">{middle}</td><td class="num rank">{last}</td></tr>'
    )


def quality(sheet: TeamSheet) -> str:
    return "".join(
        line(key, row, *rank_cells(row["rank"], row["teams"]))
        for key, row in rows_of(sheet, "quality")
    )


def style(sheet: TeamSheet) -> str:
    lines = []
    for key, row in rows_of(sheet, "style"):
        spread = row["highest"] - row["lowest"] if row["value"] is not None else 0
        if not spread:
            lines.append(line(key, row, "", ""))
            continue
        spot, middle = ((v - row["lowest"]) / spread for v in (row["value"], row["median"]))
        ends = f"de {shown_value(key, row['lowest'])} à {shown_value(key, row['highest'])}"
        lines.append(line(key, row, track(spot, middle, ends), f"<small>{ends}</small>"))
    return "".join(lines)


def signed(value: float) -> str:
    return ("+" if value > 0 else "–" if value < 0 else "") + number(abs(value), 1)


def facts(sheet: TeamSheet) -> str:
    season = sheet.season
    values = {key: sheet.indicators[key]["value"] for key in sheet.indicators}
    lines = [
        (
            "Buts marqués, comparés aux xG",
            signed(values["goals_minus_xg"]),
            f"{season['np_goals']} buts pour {number(season['np_xg'], 1)} xG",
        ),
        (
            "Buts évités, comparés aux xG",
            signed(values["xg_minus_conceded"]),
            f"{season['opp_np_goals']} buts pour {number(season['opp_np_xg'], 1)} xG concédés",
        ),
        (
            "xG créés sur coups de pied arrêtés",
            number(values["set_piece_xg"], 2),
            f"par 90, sur {number(values['np_xg'], 2)} créés",
        ),
        (
            "xG concédés sur coups de pied arrêtés",
            number(values["set_piece_xg_against"], 2),
            f"par 90, sur {number(values['np_xg_against'], 2)} concédés",
        ),
    ]
    return "".join(
        f'<div><dt>{name}</dt><dd>{value}<span class="sub">{note}</span></dd></div>'
        for name, value, note in lines
    )


def render(sheet: TeamSheet, competition: Competition) -> str:
    season = sheet.season
    measured = (
        ""
        if season["measured_matches"] == season["matches"]
        else f" · indicateurs sur {season['measured_matches']} matchs, "
        f"{season['matches'] - season['measured_matches']} absent de la source"
    )
    return f"""{STYLE}<div class="sheet team">
<section>
  <h1>{html.escape(season["team"])}</h1>
  <p>{ordinal(season["place"])} · {plural(season["points"], "point")} · {competition.name}</p>
  <p class="sub">{plural(season["wins"], "victoire")}, {plural(season["draws"], "nul")},
  {plural(season["defeats"], "défaite")} · {season["goals"]} buts marqués,
  {season["goals_against"]} encaissés{measured}</p>
  <ul class="key">{highlights(sheet)}</ul>
</section>
<section>
  <h2>Qualité, face aux autres équipes</h2>
  <p class="sub">Le point donne le rang : à droite, les premiers. Le trait vertical marque le
  milieu du classement.</p>
  <table>
    <thead><tr><td></td><td class="num">Valeur</td>
    <td class="where"><div class="ends"><span>dernier</span><span>premier</span></div></td>
    <td class="num">Rang</td></tr></thead>
    <tbody>{quality(sheet)}</tbody>
  </table>
</section>
<section>
  <h2>Style, sans bon ni mauvais</h2>
  <p>{reading(sheet)}</p>
  <p class="sub">Phrase tirée des valeurs situées dans le premier ou le dernier tiers du
  championnat. Le point place l'équipe entre la valeur la plus basse et la plus haute, le trait
  marque la médiane.</p>
  <table>
    <thead><tr><td></td><td class="num">Valeur</td>
    <td class="where"><div class="ends"><span>plus bas</span><span>plus haut</span></div></td>
    <td class="num">Étendue</td></tr></thead>
    <tbody>{style(sheet)}</tbody>
  </table>
</section>
<section>
  <h2>Pour nuancer</h2>
  <p class="sub">Des constats, sans rang. Marquer plus ou encaisser moins que les xG se répète peu
  d'une moitié de saison à l'autre : ce n'est pas présenté comme une force.</p>
  <dl>{facts(sheet)}</dl>
</section>
<footer>
  <p>Par 90 minutes de match, temps additionnel compris. Les tirs, buts et xG des indicateurs
  laissent de côté les penalties et les buts contre son camp.</p>
</footer>
</div>"""
