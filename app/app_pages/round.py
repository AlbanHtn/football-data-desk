import streamlit as st
import tables
from labels import number
from round_sheet import bottom, share, top

weeks = tables.match_weeks()
week = st.selectbox(
    "Journée",
    weeks,
    index=len(weeks) - 1,
    key="numero",
    bind="query-params",
)
sheet = tables.round_sheet(week)
st.html(top(sheet))


def open_match():
    row = with_events[st.session_state.match_de_journee.row]
    st.switch_page(
        "app_pages/match.py", query_params={"rencontre": f"{row['home']} – {row['away']}"}
    )


def xg(row: dict) -> str:
    return f"{number(row['home_xg'], 1)} – {number(row['away_xg'], 1)}"


with_events = [row for row in sheet.matches if row["match_id"] is not None]
without = [row for row in sheet.matches if row["match_id"] is None]

st.subheader("Les résultats")
st.dataframe(
    {
        "date": [row["match_date"] for row in with_events],
        "home": [row["home"] for row in with_events],
        "score": [f"{row['home_score']} – {row['away_score']}" for row in with_events],
        "away": [row["away"] for row in with_events],
        "open": ["Ouvrir"] * len(with_events),
        "xg": [xg(row) for row in with_events],
        "given": [None if row["given"] is None else f"{share(row)}\u202f%" for row in with_events],
    },
    column_config={
        "date": st.column_config.DateColumn("Date", format="DD/MM", width=60),
        "home": st.column_config.TextColumn("Domicile", width=150),
        "score": st.column_config.TextColumn("Score", alignment="center", width=60),
        "away": st.column_config.TextColumn("Extérieur", width=150),
        "open": st.column_config.ButtonColumn(
            "Fiche", type="tertiary", on_click=open_match, key="match_de_journee"
        ),
        "xg": st.column_config.TextColumn(
            "xG", alignment="center", width=75, help="Sans les penalties."
        ),
        "given": st.column_config.TextColumn(
            "Chance donnée",
            alignment="right",
            width=95,
            help="Probabilité que le modèle de buts donnait à ce résultat avant le match.",
        ),
    },
    hide_index=True,
    height="content",
    alt=f"Résultats de la journée {week}",
)
notes = [
    f"{row['home']} {row['home_score']} – {row['away_score']} {row['away']} : résultat connu, "
    "actions absentes de la source."
    for row in without
]
notes += [
    f"{row['home']} – {row['away']} : match en retard de la journée {row['match_week']}."
    for row in sheet.matches
    if row["match_week"] != week
]
if notes:
    st.caption(" ".join(notes))

st.html(bottom(sheet))
