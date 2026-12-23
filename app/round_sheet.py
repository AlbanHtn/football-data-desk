"""The report of a match week. The facts and their order come ready from the base."""

import html
from collections.abc import Iterator
from datetime import date

from labels import number
from match_sheet import day, whole_percents
from sheet import STYLE, ordinal

from football_desk.queries import RoundSheet
from football_desk.rounds import SURPRISE

MOST_FACTS = 6
MOST_NAMES = 3
STREAKS = {
    "wins": "victoires de suite",
    "defeats": "défaites de suite",
    "unbeaten": "matchs sans défaite",
    "winless": "matchs sans victoire",
}
DOMAINS = {
    "chances": ("Occasions", "xG tirés ou offerts", 1),
    "ball_wins": ("Ballons gagnés", "tacles et interceptions", 0),
    "dribbles": ("Dribbles", "réussis", 0),
    "progression": ("Progression", "passes et conduites progressives", 0),
}
ROUND_STYLE = """
<style>
.sheet .facts li { padding:9px 0; border-top:1px solid var(--line); }
.sheet .facts li:first-child { border-top:0; }
.sheet .league td, .sheet .league th { padding:5px 0; border-top:1px solid var(--line); }
.sheet .league thead > tr > * { border-top:0; color:var(--soft); font-size:13px; }
.sheet .league .num { padding-left:12px; }
.sheet .league .spot { width:44px; font-weight:600; font-variant-numeric:tabular-nums; }
.sheet .best li { display:grid; grid-template-columns:210px 1fr auto; gap:12px; padding:9px 0;
  border-top:1px solid var(--line); }
.sheet .best li:first-child { border-top:0; }
.sheet .best .big { font-size:20px; text-align:right; }
@media (max-width:640px) { .sheet .best li { grid-template-columns:110px 1fr auto; } }
</style>
"""


def period(first: date, last: date) -> str:
    if first == last:
        return f"le {day(first)}"
    if (first.year, first.month) == (last.year, last.month):
        start = "1<sup>er</sup>" if first.day == 1 else str(first.day)
    else:
        start = day(first).removesuffix(f" {last.year}")
    return f"du {start} au {day(last)}"


def against(fact: dict) -> str:
    """The team with the better chances did not win."""
    home_ahead = fact["home_xg"] > fact["away_xg"]
    team = fact["home"] if home_ahead else fact["away"]
    chances = sorted((fact["home_xg"], fact["away_xg"]), reverse=True)
    end = "n'a pas gagné" if fact["home_score"] == fact["away_score"] else "a perdu"
    return (
        f"{html.escape(team)} a eu {number(chances[0], 1)} xG contre {number(chances[1], 1)}, "
        f"et {end}."
    )


def fact_words(fact: dict) -> tuple[str, str]:
    if fact["kind"] == "result":
        title = (
            f"{html.escape(fact['home'])} {fact['home_score']} – {fact['away_score']} "
            f"{html.escape(fact['away'])}"
        )
        said = []
        if fact["surprise"]:
            chance = share(fact)
            # 19.6% is under the line, but would read as 20%.
            nearly = "un peu moins de " if chance >= 100 * SURPRISE else ""
            said.append(f"Le modèle donnait {nearly}{chance}\u202f% à ce résultat.")
        if fact["against_chances"]:
            said.append(against(fact))
        return title, " ".join(said)
    team = html.escape(fact["team"])
    if fact["kind"] == "move":
        gap = fact["place_before"] - fact["place"]
        verb = "gagne" if gap > 0 else "perd"
        return (
            f"{team} {verb} {abs(gap)} places",
            f"{ordinal(fact['place_before'])} avant, {ordinal(fact['place'])} maintenant.",
        )
    start = "Reste sur" if fact["starts"] else "Fin d'une série de"
    return team, f"{start} {fact['length']} {STREAKS[fact['streak']]}."


def share(match: dict) -> int:
    """The chance given to the result, rounded as on the match page."""
    home, draw, away = whole_percents(match)
    if match["home_score"] == match["away_score"]:
        return draw
    return home if match["home_score"] > match["away_score"] else away


def essentials(sheet: RoundSheet) -> str:
    lines = [fact_words(fact) for fact in sheet.facts[:MOST_FACTS]]
    body = "".join(
        f'<li><strong>{title}</strong><span class="sub">{said}</span></li>' for title, said in lines
    )
    left = len(sheet.facts) - len(lines)
    more = f'<p class="sub">Non affichés, moins prioritaires : {left}.</p>' if left else ""
    empty = "<p>Rien d'assez marquant cette journée, selon les règles de la page Méthode.</p>"
    return (
        f"<section><h2>L'essentiel</h2>"
        f"{f'<ul class="facts">{body}</ul>' if lines else empty}{more}</section>"
    )


def top(sheet: RoundSheet) -> str:
    week = sheet.week
    waiting = ""
    if sheet.not_played:
        names = ", ".join(f"{m['home']} – {m['away']}" for m in sheet.not_played)
        waiting = f'<p class="sub">Reporté, pas encore joué : {html.escape(names)}.</p>'
    return f"""{STYLE}{ROUND_STYLE}<div class="sheet">
<section><h1>Journée {week["match_week"]}</h1>
  <p>Ligue 1 2015-16, {period(week["first_day"], week["last_day"])}</p>
  <p class="sub">Arrêté au soir du dernier match : rien de ce qui suit n'est utilisé.</p>
  {waiting}</section>
{essentials(sheet)}</div>"""


def best_players(sheet: RoundSheet) -> Iterator[str]:
    for domain, (label, unit, digits) in DOMAINS.items():
        rows = [row for row in sheet.players if row["domain"] == domain]
        if not rows:
            continue
        if len(rows) > MOST_NAMES:
            who = f"{len(rows)} joueurs à égalité"
        else:
            who = "".join(
                f"<div>{html.escape(row['player'])}"
                f'<span class="sub">{html.escape(row["team"])}</span></div>'
                for row in rows
            )
        yield (
            f'<li><div>{label}<span class="sub">{unit}</span></div><div>{who}</div>'
            f'<span class="big">{number(rows[0]["value"], digits)}</span></li>'
        )


def signed(value: int) -> str:
    return f"+{value}" if value > 0 else f"−{-value}" if value < 0 else "0"


def move(row: dict) -> str:
    if row["place_before"] is None:
        return ""
    gap = row["place_before"] - row["place"]
    return signed(gap) if gap else "="


def league(sheet: RoundSheet) -> str:
    lines = "".join(
        f'<tr><td class="spot">{row["place"]}</td><th scope="row">{html.escape(row["team"])}</th>'
        f'<td class="num">{move(row)}</td><td class="num">{row["matches"]}</td>'
        f'<td class="num">{signed(row["goals"] - row["goals_against"])}</td>'
        f'<td class="num"><strong>{row["points"]}</strong></td></tr>'
        for row in sheet.table
    )
    return f"""<section><h2>Le classement au soir de la journée</h2>
  <table class="league"><thead><tr><td></td><td></td><td class="num">Places</td>
  <td class="num">Matchs</td><td class="num">Diff.</td><td class="num">Points</td></tr></thead>
  <tbody>{lines}</tbody></table>
  <p class="sub">Places : gagnées ou perdues depuis le rapport précédent.</p></section>"""


def bottom(sheet: RoundSheet) -> str:
    players = "".join(best_players(sheet))
    return f"""{STYLE}{ROUND_STYLE}<div class="sheet">
<section><h2>Les joueurs</h2>
  <p class="sub">Le total le plus élevé de la journée dans chaque domaine. Un constat, pas une
  note : un grand match annonce peu le suivant.</p>
  <ul class="best">{players}</ul></section>
{league(sheet)}</div>"""
