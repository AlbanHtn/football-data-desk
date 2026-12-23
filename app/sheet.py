"""The player sheet, and the pieces the team sheet shares with it.

Streamlit has no element to show a rank inside a group, hence the HTML.
"""

import html

from labels import FAMILIES, INDICATORS, POSITIONS, STYLES, detail, number

from football_desk.config import Competition
from football_desk.indicators import MIN_ATTEMPTS, MIN_MINUTES
from football_desk.queries import PlayerSheet

THIN = "\u202f"
SHORT_SPELL_MINUTES = 45

STYLE = """
<style>
.sheet { --ink:#191919; --soft:#666; --line:#e4e4e2; --track:#d9d9d6; --mark:#1d6fcf;
  color:var(--ink); font-size:15px; line-height:1.4; }
.sheet section { background:#fff; border:1px solid var(--line); border-radius:8px;
  padding:20px 24px; margin-bottom:12px; }
.sheet h1 { font-size:30px; line-height:1.15; margin:0 0 4px; padding:0; }
.sheet h2 { font-size:16px; line-height:1.3; margin:0 0 4px; padding:0; }
.sheet p { margin:0; }
.sheet .sub, .sheet small { color:var(--soft); font-size:13px; font-weight:400; }
.sheet .sub { display:block; }
.sheet sup { font-size:.6em; line-height:0; }
.sheet ul { list-style:none; margin:0; padding:0; }
.sheet li { margin:0; }
.sheet .key { margin-top:16px; }
.sheet .key li { display:grid; grid-template-columns:22px 1fr auto; gap:10px;
  align-items:center; padding:10px 0; border-top:1px solid var(--line); }
.sheet .sign { font-size:22px; font-weight:600; text-align:center; }
.sheet .big { font-size:26px; font-weight:600; white-space:nowrap; }
.sheet table { width:100%; border-collapse:collapse; margin-top:12px; }
.sheet th, .sheet td { border:0; }
.sheet th { text-align:left; font-weight:400; }
.sheet .theme th { padding:16px 0 4px; font-weight:600; border-bottom:1px solid var(--line); }
.sheet .row > * { padding:7px 0; vertical-align:middle; }
.sheet .num { text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap; }
.sheet .row .num { padding-left:12px; }
.sheet .where { width:36%; padding:0 24px; }
.sheet .rank { width:78px; font-weight:600; }
.sheet .track { position:relative; height:2px; background:var(--track); margin:0 6px; }
.sheet .track i { position:absolute; top:-5px; width:1px; height:12px;
  background:var(--soft); }
.sheet .track b { position:absolute; top:-6px; width:14px; height:14px; margin-left:-7px;
  border-radius:50%; background:var(--mark); box-shadow:0 0 0 2px #fff; }
.sheet .ends { display:flex; justify-content:space-between; }
.sheet thead td { color:var(--soft); font-size:13px; padding-bottom:0; }
.sheet .two { display:grid; grid-template-columns:1fr 1fr; gap:12px; margin-bottom:12px; }
.sheet .two section { margin:0; }
.sheet .spots li { display:grid; grid-template-columns:150px 1fr 76px; gap:10px;
  align-items:center; padding:5px 0; }
.sheet .bar i { display:block; height:8px; border-radius:0 4px 4px 0; background:var(--mark); }
.sheet dl, .sheet dt, .sheet dd { margin:0; padding:0; }
.sheet dl div { display:grid; grid-template-columns:1fr 150px; gap:12px; padding:7px 0;
  border-top:1px solid var(--line); }
.sheet .track.fragile b { background:#fff; border:2px solid var(--soft); }
.sheet dl div:first-child { border-top:0; }
.sheet dt { font-weight:400; }
.sheet dd { text-align:right; font-weight:600; }
.sheet footer { color:var(--soft); font-size:13px; }
@media (max-width:640px) {
  .sheet .two { grid-template-columns:1fr; }
  .sheet section { padding:16px; }
  .sheet .where { width:24%; padding:0 8px; }
  .sheet .rank { width:62px; }
  .sheet .ends, .sheet.team .where { display:none; }
  .sheet .spots li { grid-template-columns:120px 1fr 70px; }
}
</style>
"""


def ordinal(rank: int) -> str:
    return "1<sup>er</sup>" if rank == 1 else f"{rank}<sup>e</sup>"


def plural(count: int, word: str) -> str:
    return f"{number(count)} {word}{'s' if count > 1 else ''}"


def standing(rank: int, count: int) -> float:
    """0 for the first of the group, 1 for the last."""
    return (rank - 1) / max(count - 1, 1)


def highlight_list(rows: list[tuple[int, int, str, str]], otherwise: str) -> str:
    """Two strengths from the top quarter and one weakness from the bottom quarter, at most.

    Each row holds a rank, the number of ranked, a label and the totals behind it.
    """
    ranked = sorted(rows, key=lambda row: standing(row[0], row[1]))
    chosen = [("+", "force", row) for row in ranked[:2] if standing(row[0], row[1]) <= 0.25]
    chosen += [("–", "faiblesse", row) for row in ranked[-1:] if standing(row[0], row[1]) >= 0.75]
    if not chosen:
        return f"<li><span></span><div>{otherwise}</div></li>"
    return "".join(
        f'<li><span class="sign" role="img" aria-label="{word}">{sign}</span>'
        f'<div><strong>{label}</strong><span class="sub">{note}</span></div>'
        f'<span class="big">{ordinal(rank)}<small> sur {count}</small></span></li>'
        for sign, word, (rank, count, label, note) in chosen
    )


def track(spot: float, middle: float, label: str) -> str:
    """A dot on a line; both positions go from 0 on the left to 1 on the right."""
    return (
        f'<div class="track" role="img" aria-label="{label}">'
        f'<i style="left:{100 * middle:.1f}%"></i><b style="left:{100 * spot:.1f}%"></b></div>'
    )


def rank_cells(rank: int, count: int) -> tuple[str, str]:
    line = track(1 - standing(rank, count), 0.5, f"{rank} sur {count}")
    return line, f"{ordinal(rank)}<small> / {count}</small>"


def highlights(sheet: PlayerSheet) -> str:
    if not sheet.season["ranked"]:
        return highlight_list(
            [],
            f"Moins de {MIN_MINUTES} minutes jouées : les valeurs sont affichées, sans rang.",
        )
    return highlight_list(
        [
            (row["rank"], row["ranked_players"], INDICATORS[key].label, detail(key, sheet.season))
            for key, row in sheet.indicators.items()
            if row["rank"] and not row["fragile"]
        ],
        "Aucun rang solide dans le premier ni le dernier quart de son poste.",
    )


def fragile_note(sheet: PlayerSheet) -> str:
    if not any(row["rank"] and row["fragile"] for row in sheet.indicators.values()):
        return ""
    return (
        " « Fragile » : à ce poste, l'ordre des joueurs change beaucoup d'une moitié de saison à "
        "l'autre. Ce rang raconte la saison, il n'est jamais une force ni une faiblesse."
    )


def comparison(sheet: PlayerSheet) -> str:
    lines, theme = [], None
    for key, wording in INDICATORS.items():
        row = sheet.indicators.get(key)
        if row is None:
            continue
        if wording.theme != theme:
            theme = wording.theme
            lines.append(f'<tr class="theme"><th colspan="4" scope="rowgroup">{theme}</th></tr>')
        suffix = f"{THIN}%" if wording.unit == "%" else ""
        if row["rank"]:
            line, place = rank_cells(row["rank"], row["ranked_players"])
            if row["fragile"]:
                line = line.replace('class="track"', 'class="track fragile"')
                place += '<span class="sub">fragile</span>'
        else:
            place = "–"
            few = "trop peu de tentatives" if sheet.season["ranked"] else "trop peu de minutes"
            line = f'<span class="sub">{few}</span>'
        value = "–" if row["value"] is None else number(row["value"], wording.digits) + suffix
        hint = ". Moins = mieux" if key == "losses" else ""
        lines.append(
            f'<tr class="row"><th scope="row">{wording.label}'
            f'<span class="sub">{detail(key, sheet.season)}{hint}</span></th>'
            f'<td class="num">{value}<span class="sub">médiane '
            f"{number(row['median'], wording.digits)}{suffix}</span></td>"
            f'<td class="where">{line}</td><td class="num rank">{place}</td></tr>'
        )
    return "".join(lines)


def positions(sheet: PlayerSheet) -> str:
    longest = sheet.positions[0][1]
    # Short spells are left out, unless the player has nothing else.
    shown = [p for p in sheet.positions if p[1] >= SHORT_SPELL_MINUTES] or sheet.positions[:1]
    return "".join(
        f"<li><span>{POSITIONS[name]}</span>"
        f'<span class="bar"><i style="width:{100 * minutes / longest:.1f}%"></i></span>'
        f'<span class="num">{number(minutes, 0)}{THIN}min</span></li>'
        for name, minutes in shown
    )


def context(sheet: PlayerSheet) -> str:
    season = sheet.season
    share = (
        "Passes du match faites par son équipe",
        f"{number(100 * season['team_pass_share'], 0)}{THIN}%",
        f"au-dessus de 50{THIN}%, elle a plus le ballon",
    )
    if season["family"] == "goalkeeper":
        faced = season["shots_on_target"] or 0
        conceded = faced - (season["saves"] or 0)
        facts = [
            ("Buts encaissés hors penalty", number(conceded), f"sur {number(faced)} tirs cadrés"),
            share,
        ]
    else:
        shots, xg = season["np_shots"] or 0, season["np_xg"] or 0
        goals = number(season["np_goals"])
        if season["penalty_goals"]:
            goals += f" + {plural(season['penalty_goals'], 'penalty')}"
        per_shot = f"{number(xg / shots, 2)} xG par tir" if shots else "aucun tir"
        facts = [
            ("Buts", goals, f"pour {number(xg, 1)} xG hors penalty"),
            ("Tirs hors penalty", number(shots), per_shot),
            (
                "xG offerts sur coups de pied arrêtés",
                number(season["xg_assisted_restarts"], 1),
                "non comptés dans le rang",
            ),
            share,
        ]
    return "".join(
        f'<div><dt>{name}</dt><dd>{value}<span class="sub">{note}</span></dd></div>'
        for name, value, note in facts
    )


def listed(words: list[str]) -> str:
    *first, last = words
    return f"{', '.join(first)} et {last}" if first else last


def style_words(sheet: PlayerSheet) -> str:
    """The three habits that set the player apart most, from the first or last fifth only."""
    placed = [
        (standing(row["from_lowest"], row["players"]), key)
        for key, row in sheet.styles.items()
        if row["from_lowest"]
    ]
    marked = sorted(
        ((place, key) for place, key in placed if place <= 0.2 or place >= 0.8),
        key=lambda pair: -abs(pair[0] - 0.5),
    )
    if not marked:
        return "a un style proche de la moyenne de son poste"
    return listed(
        [STYLES[key].high if place > 0.5 else STYLES[key].low for place, key in marked[:3]]
    )


def own_style(sheet: PlayerSheet) -> str:
    if not sheet.styles:
        return ""
    name = html.escape(sheet.season["known_as"])
    alike = ""
    for row in sheet.similar:
        if row["reliable"]:
            other, team = html.escape(row["known_as"]), html.escape(row["team"])
            share = f"{100 * row['returns']:.0f}{THIN}%"
            alike += f'<div><dt>{other}<span class="sub">{team}</span></dt><dd>{share}</dd></div>'
    known = (
        '<p class="sub">À quelle fréquence le nom revient parmi les cinq plus proches, quand on '
        "ne regarde que la moitié des matchs, tirée au hasard. Sous 50\u202f%, il n'est pas "
        "montré.</p>"
        f"<dl>{alike}</dl>"
        if alike
        else '<p class="sub">Aucun nom ne revient assez souvent pour être montré.</p>'
    )
    return f"""<section><h2>Son style</h2>
  <p>Par rapport aux autres {FAMILIES[sheet.season["family"]][1].lower()}, {name}
  {style_words(sheet)}.</p>
  <h2 style="margin-top:18px">Ils jouent de façon proche</h2>{known}
  <p class="sub">Une façon de jouer, pas un niveau.</p></section>"""


def render(sheet: PlayerSheet, competition: Competition) -> str:
    season = sheet.season
    role, group = FAMILIES[season["family"]]
    mixed = " · polyvalent" if season["family_share"] < 0.6 else ""
    matches = plural(season["matches"], "match")
    if season["teams"] == 1:
        matches += f" sur {sheet.team_matches}"
    else:
        matches += ", dans plusieurs clubs"
    return f"""{STYLE}<div class="sheet">
<section>
  <h1>{html.escape(season["known_as"])}</h1>
  <p>{role}{mixed} · {html.escape(season["team"])} · {competition.name}</p>
  <p class="sub">{number(season["minutes"], 0)} minutes · {matches}
  · {plural(season["starts"], "titularisation")}</p>
  <ul class="key">{highlights(sheet)}</ul>
</section>
<section>
  <h2>Face aux autres {group.lower()}</h2>
  <p class="sub">Joueurs d'au moins {MIN_MINUTES} minutes. Le point donne le rang : à droite,
  les premiers. Le trait vertical marque le milieu du classement.{fragile_note(sheet)}</p>
  <table>
    <thead><tr><td></td><td class="num">Valeur</td>
    <td class="where"><div class="ends"><span>dernier</span><span>premier</span></div></td>
    <td class="num">Rang</td></tr></thead>
    <tbody>{comparison(sheet)}</tbody>
  </table>
</section>
<div class="two">
  <section><h2>Où il joue</h2><ul class="spots">{positions(sheet)}</ul></section>
  <section><h2>Pour nuancer</h2><dl>{context(sheet)}</dl></section>
</div>
{own_style(sheet)}
</div>"""


def footer(competition: Competition) -> str:
    missing = competition.scheduled_matches - competition.expected_matches
    return f"""<div class="sheet">
<footer>
  <p>Volumes par 90 minutes jouées, temps additionnel compris. Un pourcentage n'est classé qu'à
  partir de {MIN_ATTEMPTS} tentatives. Les postes viennent du schéma de l'équipe, pas du rôle
  réel. {missing} matchs de la saison manquent dans la source.</p>
</footer>
</div>"""
