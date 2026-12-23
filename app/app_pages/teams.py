import altair as alt
import streamlit as st
import tables
from label_places import GAP, sides
from labels import TEAM_INDICATORS

# Usual size of the plot on a computer, used to keep the names apart.
WIDTH, HEIGHT = 690, 520
INK, SOFT, LINE, MARK = "#191919", "#666666", "#d9d9d6", "#1d6fcf"

rows = tables.teams()


def open_team(team: str):
    st.switch_page("app_pages/team.py", query_params={"club": team})


st.title("Le style des vingt équipes")
st.markdown(
    "À droite, les équipes qui jouent long. En haut, celles qui pressent. "
    "Les traits marquent les médianes. Un clic sur un point ouvre la fiche."
)

shown = [row for row in rows if row["ppda"] is not None and row["long_pass_share"] is not None]


def on_screen(key: str, size: float) -> list[float]:
    values = [row[key] for row in shown]
    spread = (max(values) - min(values)) or 1
    return [size * (value - min(values)) / spread for value in values]


places = sides(
    {
        row["team"]: (x, y)
        for row, x, y in zip(
            shown, on_screen("long_pass_share", WIDTH), on_screen("ppda", HEIGHT), strict=True
        )
    },
    WIDTH,
)
points = alt.Data(
    values=[
        {
            "team": row["team"],
            "long": row["long_pass_share"],
            "ppda": row["ppda"],
            "place": row["place"],
            "side": places[row["team"]],
        }
        for row in shown
    ]
)
axis = alt.Axis(format="d", tickMinStep=1)
x = alt.X("long:Q", title="Passes longues (% des passes dans le jeu)", axis=axis).scale(
    zero=False, padding=30
)
y = alt.Y(
    "ppda:Q", title="Passes adverses par action défensive (échelle inversée)", axis=axis
).scale(zero=False, reverse=True, padding=25)
clicked = alt.selection_point(name="clic", fields=["team"], on="click", empty=False)
base = alt.Chart(points).encode(x=x, y=y)
medians = alt.Chart(points).mark_rule(color=LINE, strokeWidth=1)
chart = (
    alt.layer(
        medians.encode(x="median(long):Q"),
        medians.encode(y="median(ppda):Q"),
        base.mark_circle(size=130, color=MARK, opacity=1, cursor="pointer")
        .encode(
            tooltip=[
                alt.Tooltip("team:N", title="Équipe"),
                alt.Tooltip("place:Q", title="Classement"),
                alt.Tooltip("long:Q", title="Passes longues (%)", format=".1f"),
                alt.Tooltip("ppda:Q", title="Passes adverses par action", format=".1f"),
            ]
        )
        .add_params(clicked),
        *(
            base.transform_filter(alt.datum.side == side)
            .mark_text(fontSize=12, color=INK, **style)
            .encode(text="team:N")
            for side, style in {
                "right": {"align": "left", "dx": GAP},
                "left": {"align": "right", "dx": -GAP},
                "above": {"baseline": "bottom", "dy": -GAP},
                "below": {"baseline": "top", "dy": GAP},
            }.items()
        ),
    )
    .properties(height=560)
    .configure_axis(grid=False, labelColor=SOFT, titleColor=SOFT, titleFontWeight="normal")
    .configure_view(stroke=None)
)
event = st.altair_chart(
    chart,
    on_select="rerun",
    key="carte",
    alt="Carte des vingt équipes selon les passes longues et le pressing, "
    "reprise dans le tableau ci-dessous",
)
if event.selection.clic:
    open_team(event.selection.clic[0]["team"])

with st.expander("Comment lire ces deux mesures"):
    for key in ("long_pass_share", "ppda"):
        st.markdown(f"**{TEAM_INDICATORS[key].label}.** {TEAM_INDICATORS[key].definition}")
    st.markdown(
        "Une position décrit un style, pas un niveau. Deux équipes proches ne forment pas une "
        "famille : vingt équipes ne suffisent pas à en définir."
    )

st.subheader("Le tableau des équipes")


def open_row():
    open_team(rows[st.session_state.equipe_ouverte.row]["team"])


def number_column(label: str, key: str):
    return st.column_config.NumberColumn(
        label, format="localized", width=67, help=TEAM_INDICATORS[key].definition
    )


SHORT = {
    "pass_share": "Passes %",
    "ppda": "Pressing",
    "long_pass_share": "Longues %",
    "np_xg": "xG",
    "np_xg_against": "xG contre",
}
st.dataframe(
    {
        "place": [row["place"] for row in rows],
        "team": [row["team"] for row in rows],
        "open": ["Ouvrir"] * len(rows),
        "points": [row["points"] for row in rows],
        **{
            key: [None if row[key] is None else round(row[key], digits) for row in rows]
            for key, digits in ((k, max(TEAM_INDICATORS[k].digits, 1)) for k in SHORT)
        },
    },
    column_config={
        "place": st.column_config.NumberColumn("Rang", width=50, pinned=True),
        "team": st.column_config.TextColumn("Équipe", pinned=True, width=165),
        "open": st.column_config.ButtonColumn(
            "Fiche", type="tertiary", on_click=open_row, key="equipe_ouverte"
        ),
        "points": st.column_config.NumberColumn("Points", width=65),
        **{key: number_column(label, key) for key, label in SHORT.items()},
    },
    hide_index=True,
    height="content",
    alt="Les vingt équipes et leurs indicateurs, dans l'ordre du classement",
)
