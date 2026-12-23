import html

from labels import FAMILIES, INDICATORS, STYLES, number
from match_sheet import AWAY_COLOUR, HOME_COLOUR
from sheet import STYLE, THIN, listed, ordinal, standing

from football_desk.queries import PlayerSheet

CLEAR_GAP = 1 / 3

COMPARE_STYLE = f"""
<style>
.sheet {{ --home:{HOME_COLOUR}; --away:{AWAY_COLOUR}; }}
.sheet .dot {{ display:inline-block; width:10px; height:10px; border-radius:50%;
  margin-right:6px; }}
.sheet .pair {{ display:grid; grid-template-columns:1fr 1fr; gap:20px; }}
.sheet .pair > :last-child {{ text-align:right; }}
.sheet .pair h1 {{ font-size:24px; }}
.sheet .versus {{ margin-top:12px; }}
.sheet .versus li {{ display:grid; grid-template-columns:1fr 190px 1fr; gap:14px;
  align-items:center; padding:7px 0; border-top:1px solid var(--line); }}
.sheet .versus li > span {{ text-align:center; }}
.sheet .side {{ display:grid; align-items:center; gap:8px; }}
.sheet .side.a {{ grid-template-columns:auto 1fr; }}
.sheet .side.b {{ grid-template-columns:1fr auto; text-align:right; }}
.sheet .side strong {{ font-variant-numeric:tabular-nums; min-width:46px; }}
.sheet .side .rail {{ background:#f0f0ee; height:10px; border-radius:4px; display:flex; }}
.sheet .side.a .rail {{ justify-content:flex-end; }}
.sheet .side .rail i {{ display:block; height:10px; border-radius:4px; }}
.sheet .said li {{ display:grid; grid-template-columns:78px 1fr; gap:12px; padding:9px 0;
  border-top:1px solid var(--line); }}
.sheet .said li:first-child {{ border-top:0; }}
.sheet .said .tag {{ color:var(--soft); font-size:12px; letter-spacing:.04em; padding-top:2px; }}
@media (max-width:640px) {{
  .sheet .versus li {{ grid-template-columns:1fr 108px 1fr; gap:8px; font-size:13px; }}
  .sheet .side.a, .sheet .side.b {{ grid-template-columns:1fr; gap:3px; }}
  .sheet .side.b .rail {{ order:2; }}
}}
</style>
"""


def side(which: str, place: float | None, value: str, note: str = "") -> str:
    colour = "var(--home)" if which == "a" else "var(--away)"
    width = 0 if place is None else max(2, 100 * place)
    figure = f"<strong>{value}</strong>"
    rail = f'<span class="rail"><i style="width:{width:.0f}%; background:{colour}"></i></span>'
    label = f' role="img" aria-label="{note}"' if note else ""
    pieces = figure + rail if which == "a" else rail + figure
    return f'<div class="side {which}"{label}>{pieces}</div>'


def style_place(row: dict) -> float | None:
    return standing(row["from_lowest"], row["players"]) if row["from_lowest"] else None


def style_rows(a: PlayerSheet, b: PlayerSheet) -> str:
    lines = []
    for key, wording in STYLES.items():
        cells = []
        for which, sheet in (("a", a), ("b", b)):
            row = sheet.styles[key]
            value = "–" if row["value"] is None else number(row["value"], wording.digits)
            cells.append(side(which, style_place(row), value))
        lines.append(
            f'<li>{cells[0]}<span>{wording.label}<span class="sub">{wording.unit}</span></span>'
            f"{cells[1]}</li>"
        )
    return "".join(lines)


def level_rows(a: PlayerSheet, b: PlayerSheet) -> str:
    lines = []
    for key, wording in INDICATORS.items():
        if key not in a.indicators:
            continue
        cells = []
        for which, sheet in (("a", a), ("b", b)):
            row = sheet.indicators[key]
            place = 1 - standing(row["rank"], row["ranked_players"]) if row["rank"] else None
            cells.append(side(which, place, ordinal(row["rank"]) if row["rank"] else "–"))
        values = [
            "–"
            if sheet.indicators[key]["value"] is None
            else number(sheet.indicators[key]["value"], wording.digits)
            for sheet in (a, b)
        ]
        unit = f"{THIN}%" if wording.unit == "%" else f" {wording.unit}"
        fragile = " · fragile" if a.indicators[key]["fragile"] else ""
        lines.append(
            f'<li>{cells[0]}<span>{wording.label}<span class="sub">{values[0]} contre '
            f"{values[1]}{unit}{fragile}</span></span>{cells[1]}</li>"
        )
    return "".join(lines)


def differences(a: PlayerSheet, b: PlayerSheet) -> str:
    """The three widest gaps in habits, each told from the player who does more of it."""
    gaps = []
    for key in STYLES:
        places = [style_place(sheet.styles[key]) for sheet in (a, b)]
        if None not in places:
            gaps.append((places[0] - places[1], key))
    widest = sorted(gaps, key=lambda gap: -abs(gap[0]))[:3]
    more = {
        name: [STYLES[key].high for gap, key in widest if sign * gap >= CLEAR_GAP]
        for name, sign in ((a.season["known_as"], 1), (b.season["known_as"], -1))
    }
    said = [f"{html.escape(name)} {listed(words)}." for name, words in more.items() if words]
    return " ".join(said) or "Aucun grand écart de style entre les deux."


def closeness(a: PlayerSheet, b: PlayerSheet) -> str:
    row = next(row for row in a.similar if row["known_as"] == b.season["known_as"])
    one, other = html.escape(a.season["known_as"]), html.escape(b.season["known_as"])
    text = (
        f"Sur {len(a.similar)} joueurs du poste, {other} est le {ordinal(row['closeness'])} plus "
        f"proche de {one} par le style"
    )
    if row["reliable"]:
        return f"{text}. Le nom revient dans {100 * row['returns']:.0f}{THIN}% des demi-saisons."
    if row["closeness"] <= 5:
        return f"{text}, mais le nom ne revient pas assez souvent pour s'y fier."
    return f"{text}."


def compare(a: PlayerSheet, b: PlayerSheet) -> str:
    heads = "".join(
        f'<div><h1><span class="dot" style="background:{colour}"></span>'
        f"{html.escape(sheet.season['known_as'])}</h1>"
        f"<p>{html.escape(sheet.season['team'])}</p>"
        f'<p class="sub">{number(sheet.season["minutes"], 0)} minutes</p></div>'
        for sheet, colour in ((a, "var(--home)"), (b, "var(--away)"))
    )
    group = FAMILIES[a.season["family"]][1].lower()
    style = ""
    said = ""
    fragile = ""
    if any(row["fragile"] for row in a.indicators.values()):
        fragile = (
            " « Fragile » : l'ordre des joueurs change beaucoup d'une moitié de saison à l'autre."
        )
    if a.styles:
        said = f"""<ul class="said" style="margin-top:16px">
  <li><span class="tag">FAIT</span><span>{closeness(a, b)}</span></li>
  <li><span class="tag">LECTURE</span><span>{differences(a, b)}</span></li></ul>"""
        style = f"""<section><h2>Le style</h2>
  <p class="sub">Une barre longue : le joueur le fait plus que la plupart des {group}. Ce n'est
  ni bien ni mal.</p><ul class="versus">{style_rows(a, b)}</ul></section>"""
    return f"""{STYLE}{COMPARE_STYLE}<div class="sheet">
<section><div class="pair">{heads}</div>{said}</section>
{style}
<section><h2>Le niveau</h2>
  <p class="sub">Le rang parmi les {group}. Une barre longue : mieux classé.{fragile}</p>
  <ul class="versus">{level_rows(a, b)}</ul></section>
<footer><p>Joueurs d'au moins 900 minutes, comparés dans leur poste. Le style de l'équipe
  joue aussi : les mesures en tiennent compte en partie, sans l'effacer.</p></footer>
</div>"""
