"""The figure of the README: one player against every other player of the position."""

import base64
import io
from pathlib import Path

import altair as alt

from football_desk.checks import connect
from football_desk.config import DATA_DIR, Competition
from football_desk.indicators import INDICATORS, MIN_MINUTES
from football_desk.queries import fetch

PLAYER = "Sofiane Boufal"
FIGURE = Path("docs/player.png")
# The terms of the open data ask for the logo on anything published. It is not stored here.
LOGO = DATA_DIR / "brand" / "hudl-statsbomb-logo-default.png"

WIDTH, ROW = 430, 32
INK, SOFT, LINE, OTHERS, MARK = "#191919", "#666666", "#e4e4e1", "#a9a9a5", "#1d6fcf"
GROUPS = {
    "goalkeeper": "goalkeepers",
    "centre_back": "centre backs",
    "full_back": "full backs",
    "central_midfielder": "central midfielders",
    "attacking_midfielder_or_winger": "attacking midfielders and wingers",
    "striker": "strikers",
}


def ordinal(rank: int) -> str:
    ending = (
        "th" if rank % 100 in (11, 12, 13) else {1: "st", 2: "nd", 3: "rd"}.get(rank % 10, "th")
    )
    return f"{rank}{ending}"


def positions(folder: Path, player: str) -> list[dict]:
    """Every ranked value placed from 0, the worst of the position, to 1, the best."""
    with connect(folder) as connection:
        rows = fetch(
            connection,
            """
            SELECT i.*, r.fragile, p.known_as, max(CASE WHEN p.known_as = $1 THEN 1 ELSE 0 END)
                OVER (PARTITION BY i.indicator) AS shown
            FROM indicators i
            JOIN players p USING (player_id)
            LEFT JOIN rank_stability r USING (family, indicator)
            WHERE i.rank IS NOT NULL
                AND i.family = (
                    SELECT family FROM player_seasons JOIN players USING (player_id)
                    WHERE known_as = $1
                )
            """,
            player,
        )
    placed = []
    for order, indicator in enumerate(INDICATORS):
        same = [r for r in rows if r["indicator"] == indicator.key and r["shown"]]
        values = [r["value"] for r in same]
        for row in same:
            place = (row["value"] - min(values)) / ((max(values) - min(values)) or 1)
            unit = "%" if indicator.denominator else " per 90"
            if indicator.key == "losses":
                unit = " per 100"
            digits = 0 if unit == "%" else 2 if max(values) < 1 else 1
            placed.append(
                {
                    "order": order,
                    "label": indicator.label.removesuffix(" per 100 balls received"),
                    "place": place if indicator.higher_is_better else 1 - place,
                    "player": row["known_as"] == player,
                    "rank": row["rank"],
                    "of": row["ranked_players"],
                    "value": f"{row['value']:.{digits}f}{unit}",
                    "standing": f"{ordinal(row['rank'])} of {row['ranked_players']}",
                    "family": row["family"],
                    "fragile": bool(row["fragile"]),
                }
            )
    return placed


def draw(rows: list[dict], player: str, competition: Competition, logo: Path) -> alt.LayerChart:
    own = [row for row in rows if row["player"]]
    solid = [row for row in own if not row["fragile"]] or own
    best = min(solid, key=lambda r: r["rank"])
    worst = max(solid, key=lambda r: r["rank"] / r["of"])
    height = ROW * len(own)
    y = alt.Y("label:N", sort=[row["label"] for row in own], axis=None).scale(
        paddingInner=0, paddingOuter=0
    )
    x = alt.X("place:Q", axis=None).scale(domain=[0, 1], range=[0, WIDTH])
    others = alt.Chart(alt.Data(values=[row for row in rows if not row["player"]]))
    mine = alt.Chart(alt.Data(values=own))

    def words(at: float, field: str, align: str, **style) -> alt.Chart:
        return mine.mark_text(align=align, fontSize=13, **style).encode(
            x=alt.value(at), y=y, text=f"{field}:N"
        )

    def note(text: str, at: float, align: str, above: float) -> alt.Chart:
        return (
            alt.Chart(alt.Data(values=[{"text": text}]))
            .mark_text(align=align, fontSize=11, color=SOFT, baseline="middle")
            .encode(x=alt.value(at), y=alt.value(above), text="text:N")
        )

    picture = "data:image/png;base64," + base64.b64encode(logo.read_bytes()).decode()
    credit = (
        alt.Chart(alt.Data(values=[{"url": picture}]))
        .mark_image(width=150, height=28, align="right", baseline="middle")
        .encode(x=alt.value(WIDTH + 170), y=alt.value(height + 34), url="url:N")
    )
    return (
        alt.layer(
            mine.mark_rule(color=LINE).encode(x=alt.value(0), x2=alt.value(WIDTH), y=y),
            others.mark_tick(color=OTHERS, thickness=1.5, size=14, opacity=0.7).encode(x=x, y=y),
            mine.mark_circle(size=150, opacity=1, strokeWidth=2).encode(
                x=x,
                y=y,
                color=alt.when(alt.datum.fragile)
                .then(alt.value("white"))
                .otherwise(alt.value(MARK)),
                stroke=alt.when(alt.datum.fragile)
                .then(alt.value(SOFT))
                .otherwise(alt.value("white")),
            ),
            words(-16, "label", "right", color=INK),
            words(WIDTH + 90, "value", "right", color=SOFT),
            words(WIDTH + 170, "standing", "right", color=INK, fontWeight="bold").transform_filter(
                "!datum.fragile"
            ),
            words(WIDTH + 170, "standing", "right", color=SOFT).transform_filter("datum.fragile"),
            note("worst of the position", 0, "left", -10),
            note("best", WIDTH, "right", -10),
            note("Data: StatsBomb open data", -215, "left", height + 34),
            credit,
        )
        .properties(
            width=WIDTH,
            height=height,
            title=alt.Title(
                f"{player}: {best['standing']} for {best['label'].lower()}, "
                f"{ordinal(worst['rank'])} for {worst['label'].lower()}",
                subtitle=[
                    f"{competition.name}, {GROUPS[best['family']]} with at least "
                    f"{MIN_MINUTES} minutes. Each mark is a player, the dot is {player}.",
                    "Hollow dots: rankings that change a lot from one half of the season to the "
                    "other. Rates need 30 attempts.",
                ],
                anchor="start",
                fontSize=18,
                subtitleFontSize=12,
                color=INK,
                subtitleColor=SOFT,
                subtitlePadding=6,
                offset=22,
            ),
            padding=24,
            background="white",
        )
        .configure(font="Segoe UI", view=alt.ViewConfig(stroke=None))
    )


def write_figure(competition: Competition, player: str = PLAYER, logo: Path = LOGO) -> Path:
    from PIL import Image  # Development only, like the renderer behind chart.save

    if not logo.exists():
        raise SystemExit(
            f"The StatsBomb logo is missing: save it as {logo}, from "
            "https://statsbomb.com/media-pack/"
        )
    chart = draw(positions(competition.base_dir, player), player, competition, logo)
    drawn = io.BytesIO()
    chart.save(drawn, format="png", scale_factor=2)
    Image.open(drawn).convert("RGB").save(FIGURE, optimize=True)
    return FIGURE
