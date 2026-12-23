import altair as alt
import streamlit as st
import tables
from match_sheet import AWAY_COLOUR, HOME_COLOUR, OUTCOMES, after_rest, after_top, before

BEFORE, AFTER = "Avant le match", "Après le match"

fixtures = {f"{row['home']} – {row['away']}": row for row in tables.matches()}
name = st.selectbox(
    "Match",
    sorted(fixtures),
    index=None,
    placeholder="Chercher un match",
    key="rencontre",
    bind="query-params",
)
if name is None:
    st.info("Choisir un match ici, ou ouvrir une fiche depuis la liste.")
    st.stop()

view = st.segmented_control(
    "Moment",
    [BEFORE, AFTER],
    default=BEFORE,
    required=True,
    key="moment",
    persist_state="session",
    label_visibility="collapsed",
)
sheet = tables.match_sheet(fixtures[name]["home"], fixtures[name]["away"])
COLOUR = alt.Color("team:N", legend=None).scale(
    domain=[sheet.home.team, sheet.away.team], range=[HOME_COLOUR, AWAY_COLOUR]
)


def running_xg() -> tuple[list[dict], list[dict], list[dict]]:
    """Steps of the two curves, the goals on them, and where each curve ends."""
    end = sheet.match["duration"] / 60
    steps, goals, ends = [], [], []
    for team_id, side in (
        (sheet.match["home_team_id"], sheet.home),
        (sheet.match["away_team_id"], sheet.away),
    ):
        total = 0.0
        steps.append({"team": side.team, "time": 0, "xg": 0})
        moments = [s | {"own": False} for s in sheet.shots if s["team_id"] == team_id]
        moments += [
            g | {"own": True, "penalty": False, "xg": 0, "outcome": "Goal"}
            for g in sheet.own_goals
            if g["team_id"] == team_id
        ]
        for moment in sorted(moments, key=lambda m: m["elapsed"]):
            time = moment["elapsed"] / 60
            if not moment["penalty"]:
                total += moment["xg"]
            steps.append({"team": side.team, "time": time, "xg": total})
            if moment["outcome"] == "Goal":
                kind = " (c.s.c.)" if moment["own"] else " (pen.)" if moment["penalty"] else ""
                goals.append(
                    {"team": side.team, "time": time, "xg": total, "who": moment["player"] + kind}
                )
        ends.append({"team": side.team, "time": end, "xg": total})
        steps.append(ends[-1])
    return steps, goals, ends


def curve() -> alt.LayerChart:
    steps, goals, ends = running_xg()
    x = alt.X("time:Q", title="Minutes jouées").scale(
        domain=[0, sheet.match["duration"] / 60], nice=False
    )
    y = alt.Y("xg:Q", title="xG cumulés, sans les penalties")
    tips = [
        alt.Tooltip("team:N", title="Équipe"),
        alt.Tooltip("time:Q", title="Minute", format=".0f"),
        alt.Tooltip("xg:Q", title="xG cumulés", format=".2f"),
    ]
    close = abs(ends[0]["xg"] - ends[1]["xg"]) < 0.12 * max(1, ends[0]["xg"], ends[1]["xg"])
    top = max(ends, key=lambda e: e["xg"])
    labels = [
        e | {"text": e["team"], "shift": (-9 if e is top else 9) if close else 0} for e in ends
    ]
    half = alt.Chart(alt.Data(values=[{"time": sheet.match["first_half"] / 60}]))
    return (
        alt.layer(
            half.mark_rule(color="#d9d9d6").encode(x=x),
            alt.Chart(alt.Data(values=steps))
            .mark_line(interpolate="step-after", strokeWidth=2)
            .encode(x=x, y=y, color=COLOUR, tooltip=tips),
            alt.Chart(alt.Data(values=goals))
            .mark_circle(size=110, opacity=1, stroke="#ffffff", strokeWidth=2)
            .encode(x=x, y=y, color=COLOUR, tooltip=[alt.Tooltip("who:N", title="But"), *tips]),
            *(
                alt.Chart(alt.Data(values=[one]))
                .mark_text(align="left", dx=8, dy=one["shift"], fontSize=12, color="#191919")
                .encode(x=x, y=y, text="text:N")
                for one in labels
            ),
        )
        .properties(height=300, padding={"right": 110, "left": 5, "top": 5, "bottom": 5})
        .configure_axis(
            grid=False, labelColor="#666666", titleColor="#666666", titleFontWeight="normal"
        )
        .configure_view(stroke=None)
    )


def shot_map() -> alt.LayerChart:
    """The home team attacks to the right, the away team to the left."""
    boxes = [(0, 120, 0, 80), (0, 60, 0, 80)]
    boxes += [(0, 18, 18, 62), (102, 120, 18, 62), (0, 6, 30, 50), (114, 120, 30, 50)]
    pitch = alt.Data(values=[dict(zip(("x", "x2", "y", "y2"), b, strict=True)) for b in boxes])
    shots = []
    for s in sorted(sheet.shots, key=lambda s: -s["xg"]):
        if s["penalty"]:
            continue
        at_home = s["team_id"] == sheet.match["home_team_id"]
        shots.append(
            {
                "team": sheet.home.team if at_home else sheet.away.team,
                "player": s["player"],
                "minute": s["minute"] + 1,
                "xg": s["xg"],
                "end": OUTCOMES[s["outcome"]],
                "goal": s["outcome"] == "Goal",
                "x": s["x"] if at_home else 120 - s["x"],
                "y": s["y"] if at_home else 80 - s["y"],
            }
        )
    x = alt.X("x:Q", axis=None).scale(domain=[-1, 121], nice=False)
    y = alt.Y("y:Q", axis=None).scale(domain=[81, -1], nice=False)
    return (
        alt.layer(
            alt.Chart(pitch)
            .mark_rect(fillOpacity=0, stroke="#c9c9c5", strokeWidth=1)
            .encode(x=x, x2="x2:Q", y=y, y2="y2:Q"),
            alt.Chart(alt.Data(values=shots))
            .mark_circle(strokeWidth=1.5, strokeOpacity=1, opacity=1)
            .encode(
                x=x,
                y=y,
                size=alt.Size("xg:Q", legend=None).scale(domain=[0, 1], range=[25, 1400]),
                color=COLOUR,
                stroke=alt.Stroke("team:N", legend=None).scale(
                    domain=[sheet.home.team, sheet.away.team], range=[HOME_COLOUR, AWAY_COLOUR]
                ),
                fillOpacity=alt.condition("datum.goal", alt.value(1), alt.value(0.15)),
                tooltip=[
                    alt.Tooltip("player:N", title="Joueur"),
                    alt.Tooltip("team:N", title="Équipe"),
                    alt.Tooltip("minute:Q", title="Minute"),
                    alt.Tooltip("xg:Q", title="xG", format=".2f"),
                    alt.Tooltip("end:N", title="Résultat"),
                ],
            ),
        )
        .properties(height=470)
        .configure_view(stroke=None)
    )


if view == BEFORE:
    st.html(before(sheet))
else:
    st.html(after_top(sheet))
    st.subheader("Les occasions, minute par minute")
    st.altair_chart(
        curve(),
        alt=f"xG cumulés de {sheet.home.team} et {sheet.away.team} au fil du match",
    )
    st.caption("Un point marque un but, le trait vertical la mi-temps. Temps additionnel compris.")
    st.subheader("Les tirs")
    st.markdown(
        f"{sheet.home.team} attaque vers la droite, {sheet.away.team} vers la gauche. Plus le "
        "cercle est grand, plus l'occasion vaut cher. Cercle plein : but."
    )
    st.altair_chart(
        shot_map(),
        alt=f"Tirs de {sheet.home.team} et {sheet.away.team} sur le terrain",
    )
    st.caption("Sans les penalties ni les buts contre son camp.")
    st.html(after_rest(sheet))
