import html
from datetime import date

from labels import TEAM_INDICATORS, number
from sheet import STYLE, ordinal, plural
from team_sheet import shown_value, style_words

from football_desk.matches import MIN_MATCHES
from football_desk.queries import MatchSheet, MatchSide

HOME_COLOUR, AWAY_COLOUR = "#1d6fcf", "#c2410c"
CLEAR_GAP, SMALL_GAP = 1.0, 0.5
MONTHS = (
    "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
)
OUTCOMES = {
    "Goal": "but",
    "Saved": "arrêté",
    "Saved to Post": "arrêté sur le poteau",
    "Saved Off Target": "arrêté, non cadré",
    "Off T": "à côté",
    "Wayward": "loin du but",
    "Post": "sur le poteau",
    "Blocked": "contré",
}
MATCH_STYLE = f"""
<style>
.sheet {{ --home:{HOME_COLOUR}; --away:{AWAY_COLOUR}; }}
.sheet .face td, .sheet .face th {{ padding:8px 0; border-top:1px solid var(--line);
  text-align:center; vertical-align:middle; }}
.sheet .face thead > tr > * {{ border-top:0; font-weight:600; font-size:16px; }}
.sheet .face td {{ width:30%; font-weight:600; font-variant-numeric:tabular-nums; }}
.sheet .face td .sub {{ font-variant-numeric:tabular-nums; }}
.sheet .dot {{ display:inline-block; width:10px; height:10px; border-radius:50%;
  margin-right:6px; }}
.sheet .last li {{ display:grid; grid-template-columns:22px 1fr auto; gap:10px; padding:6px 0;
  border-top:1px solid var(--line); }}
.sheet .last li:first-child {{ border-top:0; }}
.sheet .last b {{ text-align:center; }}
.sheet .said li {{ display:grid; grid-template-columns:78px 1fr; gap:12px; padding:9px 0;
  border-top:1px solid var(--line); }}
.sheet .said li:first-child {{ border-top:0; }}
.sheet .said .tag {{ color:var(--soft); font-size:12px; letter-spacing:.04em; padding-top:2px; }}
.sheet .odds {{ display:grid; grid-template-columns:repeat(3,1fr); text-align:center;
  row-gap:4px; }}
.sheet .odds > :nth-child(3n+1) {{ text-align:left; }}
.sheet .odds > :nth-child(3n) {{ text-align:right; }}
.sheet .odds strong {{ font-size:20px; font-variant-numeric:tabular-nums; }}
.sheet .bar {{ display:flex; gap:2px; height:10px; margin:4px 0 14px; }}
.sheet .bar div:first-child {{ border-radius:4px 0 0 4px; }}
.sheet .bar div:last-child {{ border-radius:0 4px 4px 0; }}
.sheet .score {{ display:grid; grid-template-columns:1fr auto 1fr; gap:20px; align-items:start; }}
.sheet .score > div:last-child {{ text-align:right; }}
.sheet .score strong {{ font-size:20px; }}
.sheet .score .result {{ font-size:36px; font-weight:600; line-height:1.1; white-space:nowrap; }}
</style>
"""


def day(value: date) -> str:
    number_of_day = "1<sup>er</sup>" if value.day == 1 else str(value.day)
    return f"{number_of_day} {MONTHS[value.month - 1]} {value.year}"


def minute(row: dict) -> str:
    """Football counts the first minute as 1, and stoppage time on top of 45 or 90."""
    regular = 45 * row["period"]
    if row["minute"] >= regular:
        return f"{regular}+{row['minute'] - regular + 1}<sup>e</sup>"
    return "1<sup>re</sup>" if row["minute"] == 0 else ordinal(row["minute"] + 1)


def sides(sheet: MatchSheet) -> tuple[tuple[int, MatchSide, str], tuple[int, MatchSide, str]]:
    return (
        (sheet.match["home_team_id"], sheet.home, "home"),
        (sheet.match["away_team_id"], sheet.away, "away"),
    )


def dot(side: str) -> str:
    return f'<span class="dot" style="background:var(--{side})"></span>'


def heading(sheet: MatchSheet) -> str:
    match = sheet.match
    week = "1<sup>re</sup>" if match["match_week"] == 1 else ordinal(match["match_week"])
    return f"""<h1>{html.escape(sheet.home.team)} – {html.escape(sheet.away.team)}</h1>
  <p class="sub">{day(match["match_date"])} · {week} journée</p>"""


def face(title: str, rows: list[tuple[str, str, str]], sheet: MatchSheet) -> str:
    body = "".join(
        f'<tr><td>{home}</td><th scope="row">{label}</th><td>{away}</td></tr>'
        for home, label, away in rows
    )
    return f"""<section><h2>{title}</h2><table class="face">
  <thead><tr><th scope="col">{dot("home")}{html.escape(sheet.home.team)}</th><td></td>
  <th scope="col">{dot("away")}{html.escape(sheet.away.team)}</th></tr></thead>
  <tbody>{body}</tbody></table></section>"""


def record(side: MatchSide) -> str:
    if side.before is None:
        return "–"
    b = side.before
    earned = f"{plural(b['points'], 'point')} en {plural(b['matches'], 'match')}"
    return f'{ordinal(b["place"])}<span class="sub">{earned}</span>'


def known_value(side: MatchSide, key: str) -> str:
    row = side.known.get(key)
    if row is None or row["value"] is None:
        return "–"
    rank = f'<span class="sub">{ordinal(row["rank"])} sur {row["teams"]}</span>'
    return shown_value(key, row["value"]) + (rank if row["rank"] else "")


def label(key: str) -> str:
    wording = TEAM_INDICATORS[key]
    unit = "" if wording.unit in ("", "%", "xG") else f'<span class="sub">{wording.unit}</span>'
    return wording.label + unit


def last_results(side: MatchSide, colour: str) -> str:
    lines = []
    for r in side.last:
        at_home = r["home"] == side.team
        scored, conceded = (
            (r["home_score"], r["away_score"]) if at_home else (r["away_score"], r["home_score"])
        )
        letter, word = (
            ("V", "victoire")
            if scored > conceded
            else ("N", "nul")
            if scored == conceded
            else ("D", "défaite")
        )
        where = "domicile" if at_home else "extérieur"
        xg = (
            "xG absents de la source"
            if r["xg"] is None
            else f"xG {number(r['xg'], 1)} – {number(r['xg_against'], 1)}"
        )
        opponent = html.escape(r["away"] if at_home else r["home"])
        lines.append(
            f'<li><b role="img" aria-label="{word}">{letter}</b>'
            f'<span>{opponent}<span class="sub">{where} · {day(r["match_date"])}</span></span>'
            f'<span class="num"><strong>{scored} – {conceded}</strong>'
            f'<span class="sub">{xg}</span></span></li>'
        )
    body = "".join(lines) or "<li><b></b><span>Aucun match avant celui-ci.</span></li>"
    return (
        f"<section><h2>{dot(colour)}{html.escape(side.team)}, derniers matchs</h2>"
        f'<ul class="last">{body}</ul></section>'
    )


def whole_percents(row: dict) -> list[int]:
    """Rounded so that the three add up to 100."""
    exact = [100 * row[key] for key in ("p_home", "p_draw", "p_away")]
    rounded = [int(value) for value in exact]
    by_remainder = sorted(range(3), key=lambda i: rounded[i] - exact[i])
    for i in by_remainder[: 100 - sum(rounded)]:
        rounded[i] += 1
    return rounded


def probabilities(sheet: MatchSheet) -> str:
    model, odds = sheet.probabilities.get("model"), sheet.probabilities.get("odds")
    if model is None:
        return ""
    heads = (
        f"{dot('home')}Victoire {html.escape(sheet.home.team)}",
        "Nul",
        f"{dot('away')}Victoire {html.escape(sheet.away.team)}",
    )
    blocks = []
    for name, row in (("Le modèle de buts", model), ("Les cotes, marge retirée", odds)):
        if row is None:
            continue
        shares = whole_percents(row)
        values = "".join(f"<strong>{share}\u202f%</strong>" for share in shares)
        colours = ("var(--home)", "#c9c9c5", "var(--away)")
        bar = "".join(
            f'<div style="width:{share}%; background:{colour}"></div>'
            for share, colour in zip(shares, colours, strict=True)
        )
        blocks.append(
            f'<h3>{name}</h3><div class="odds">{values}</div><div class="bar">{bar}</div>'
        )
    missing = "" if odds else " Pas de cote dans la source pour ce match."
    return f"""<section><h2>Les probabilités</h2>
  <div class="odds">{"".join(f'<span class="sub">{head}</span>' for head in heads)}</div>
  {"".join(blocks)}
  <p>Buts attendus par le modèle : {number(model["expected_home"], 1)} –
  {number(model["expected_away"], 1)}.</p>
  <p class="sub">Le modèle ne connaît que les buts des matchs passés, ni les absents ni l'enjeu.
  Les cotes sont relevées un peu avant le match, pas au coup d'envoi.{missing}</p></section>"""


def styles(sheet: MatchSheet) -> str:
    lines = []
    for _, side, colour in sides(sheet):
        if not any(row["from_highest"] for row in side.known.values()):
            continue
        said = style_words({k: side.known[k] for k in TEAM_INDICATORS}) or (
            "a un style proche de la moyenne"
        )
        lines.append(
            f'<li><span class="tag">LECTURE</span><span>{dot(colour)}Par rapport à la plupart des '
            f"équipes, {html.escape(side.team)} {said}.</span></li>"
        )
    return f'<ul class="said">{"".join(lines)}</ul>' if lines else ""


def before(sheet: MatchSheet) -> str:
    def rows(kind: str) -> list[tuple[str, str, str]]:
        return [
            (known_value(sheet.home, key), label(key), known_value(sheet.away, key))
            for key in TEAM_INDICATORS
            if (sheet.home.known or sheet.away.known)
            and (sheet.home.known or sheet.away.known)[key]["kind"] == kind
        ]

    leg = sheet.first_leg
    if leg:
        met = (
            f"Match aller : {html.escape(leg['home'])} {leg['home_score']} – {leg['away_score']} "
            f"{html.escape(leg['away'])}, le {day(leg['match_date'])}."
        )
    else:
        met = "Les deux équipes ne se sont pas encore rencontrées cette saison."
    ranked = any(row["rank"] for row in sheet.home.known.values())
    without_rank = (
        ""
        if ranked
        else f" Pas de rang sur les indicateurs : il faut {MIN_MATCHES} matchs mesurés de chaque "
        "côté."
    )
    season = [(record(sheet.home), "Classement", record(sheet.away)), *rows("quality")]
    cards = (
        face("La saison jusque-là", season, sheet) if sheet.home.before or sheet.away.before else ""
    )
    if rows("style"):
        style = face("Le style jusque-là", rows("style"), sheet)
        cards += style.replace("</table>", "</table>" + styles(sheet))
    return f"""{STYLE}{MATCH_STYLE}<div class="sheet">
<section>{heading(sheet)}
  <p style="margin-top:12px">{met}</p>
  <p class="sub">Tout ce qui suit s'arrête à la veille du match.{without_rank}</p></section>
{probabilities(sheet)}
{cards}
<div class="two">{last_results(sheet.home, "home")}{last_results(sheet.away, "away")}</div>
<footer><p>Les derniers matchs sont un constat. Sur cette saison, une fois connu le parcours
depuis août, les cinq derniers n'ajoutent rien de mesurable pour prévoir le suivant.</p></footer>
</div>"""


def goals(sheet: MatchSheet, team_id: int) -> str:
    scored = [
        (s["elapsed"], f"{html.escape(s['player'])} {minute(s)}" + (" (pen.)" * s["penalty"]))
        for s in sheet.shots
        if s["outcome"] == "Goal" and s["team_id"] == team_id
    ]
    scored += [
        (g["elapsed"], f"{html.escape(g['player'])} {minute(g)} (c.s.c.)")
        for g in sheet.own_goals
        if g["team_id"] == team_id
    ]
    return "<br>".join(text for _, text in sorted(scored))


def verdict(home: str, away: str, xg: tuple[float, float], score: tuple[int, int]) -> str:
    """Chances and result side by side. It never says a team deserved to win."""
    gap = xg[0] - xg[1]
    if abs(gap) < SMALL_GAP:
        return f"Les occasions se valent, à moins de {number(SMALL_GAP, 1)} xG près."
    ahead = home if gap > 0 else away
    result = (score[0] - score[1]) * (1 if gap > 0 else -1)
    how = "nettement les meilleures" if abs(gap) >= CLEAR_GAP else "de meilleures"
    end = "et a gagné" if result > 0 else "sans gagner" if result == 0 else "et a pourtant perdu"
    return f"{ahead} a eu {how} occasions {end}."


def forecast_facts(sheet: MatchSheet, names: dict[int, str]) -> list[tuple[str, str]]:
    model, odds = sheet.probabilities.get("model"), sheet.probabilities.get("odds")
    if model is None:
        return []
    match = sheet.match
    gap = match["home_score"] - match["away_score"]
    index = 0 if gap > 0 else 1 if gap == 0 else 2
    result = (
        f"une victoire de {names[match['home_team_id']]}",
        "un nul",
        f"une victoire de {names[match['away_team_id']]}",
    )[index]
    market = f", {whole_percents(odds)[index]}\u202f% selon les cotes" if odds else ""
    return [
        (
            "FAIT",
            f"Avant le match, {result} avait {whole_percents(model)[index]}\u202f% de chances "
            f"selon le modèle{market}.",
        ),
        (
            "FAIT",
            f"Buts attendus avant : {number(model['expected_home'], 1)} – "
            f"{number(model['expected_away'], 1)}. xG du match, sans les penalties : "
            f"{number(sheet.home.totals['np_xg'], 1)} – {number(sheet.away.totals['np_xg'], 1)}.",
        ),
    ]


def facts(sheet: MatchSheet) -> list[tuple[str, str]]:
    names = {team_id: html.escape(side.team) for team_id, side, _ in sides(sheet)}
    home, away = sheet.home, sheet.away
    said = [
        (
            "LECTURE",
            verdict(
                names[sheet.match["home_team_id"]],
                names[sheet.match["away_team_id"]],
                (home.totals["np_xg"], away.totals["np_xg"]),
                (sheet.match["home_score"], sheet.match["away_score"]),
            ),
        )
    ]
    said += forecast_facts(sheet, names)
    open_shots = [s for s in sheet.shots if not s["penalty"]]
    if open_shots:
        best = max(open_shots, key=lambda s: s["xg"])
        said.append(
            (
                "FAIT",
                f"La plus grosse occasion est pour {html.escape(best['player'])} "
                f"({names[best['team_id']]}), à la {minute(best)} : {number(best['xg'], 2)} xG, "
                f"{OUTCOMES[best['outcome']]}.",
            )
        )
    for s in sheet.shots:
        if s["penalty"]:
            result = "marqué" if s["outcome"] == "Goal" else "manqué"
            said.append(
                (
                    "FAIT",
                    f"Penalty {result} par {html.escape(s['player'])} ({names[s['team_id']]}) à la "
                    f"{minute(s)}. Il n'entre pas dans les xG.",
                )
            )
    said += [
        (
            "FAIT",
            f"{html.escape(red['player'])} ({names[red['team_id']]}) est exclu à la {minute(red)}.",
        )
        for red in sheet.sent_off
    ]
    return said


def after_top(sheet: MatchSheet) -> str:
    match = sheet.match
    boxes = [
        f"<strong>{dot(colour)}{html.escape(side.team)}</strong>"
        f'<span class="sub">{goals(sheet, team_id)}</span>'
        for team_id, side, colour in sides(sheet)
    ]
    said = "".join(
        f'<li><span class="tag">{tag}</span><span>{text}</span></li>' for tag, text in facts(sheet)
    )
    return f"""{STYLE}{MATCH_STYLE}<div class="sheet">
<section>{heading(sheet)}
  <div class="score" style="margin-top:18px"><div>{boxes[0]}</div>
  <div class="result">{match["home_score"]} – {match["away_score"]}</div>
  <div>{boxes[1]}</div></div></section>
<section><h2>À retenir</h2><ul class="said">{said}</ul></section>
</div>"""


def after_rest(sheet: MatchSheet) -> str:
    def cell(side: MatchSide, key: str) -> str:
        usual = side.known.get(key)
        if key in ("np_xg", "np_xg_against", "np_shots", "np_shots_against"):
            # Totals of the match rather than per 90 minutes: they match the score and the list.
            column = key.removesuffix("_against")
            total = side.totals[f"opp_{column}" if key.endswith("_against") else column]
            value = number(total, 0 if "shots" in key else 2)
        else:
            value = shown_value(key, side.shown.get(key))
        if usual is None or usual["value"] is None:
            return value
        return f'{value}<span class="sub">{shown_value(key, usual["value"])} jusque-là</span>'

    keys = ("np_xg", "np_shots", "xg_per_shot", "pass_share", "ppda", "long_pass_share")
    rows = [
        (cell(sheet.home, key), TEAM_INDICATORS[key].label, cell(sheet.away, key)) for key in keys
    ]
    return f"""{STYLE}{MATCH_STYLE}<div class="sheet">
{face("Ce match, et la saison jusque-là", rows, sheet)}
<footer><p>« Jusque-là » : par 90 minutes, sur les matchs d'avant. Un seul match dit peu : une
équipe nettement devant aux xG perd parfois.</p></footer>
</div>"""
