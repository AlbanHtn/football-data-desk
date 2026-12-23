import streamlit as st
import tables
from labels import number

ALL = "Toutes"

rows = tables.matches()
st.title("Les matchs de la saison")

team_box, week_box = st.columns(2)
team = team_box.selectbox(
    "Équipe",
    [ALL, *sorted({row["home"] for row in rows})],
    key="equipe_match",
    persist_state="session",
)
week = week_box.selectbox(
    "Journée",
    [ALL, *sorted({row["match_week"] for row in rows})],
    key="journee",
    persist_state="session",
)
shown = [
    row
    for row in rows
    if team in (ALL, row["home"], row["away"]) and week in (ALL, row["match_week"])
]


def open_match():
    row = shown[st.session_state.match_ouvert.row]
    st.switch_page(
        "app_pages/match.py", query_params={"rencontre": f"{row['home']} – {row['away']}"}
    )


st.dataframe(
    {
        "date": [row["match_date"] for row in shown],
        "week": [row["match_week"] for row in shown],
        "home": [row["home"] for row in shown],
        "score": [f"{row['home_score']} – {row['away_score']}" for row in shown],
        "away": [row["away"] for row in shown],
        "open": ["Ouvrir"] * len(shown),
        "xg": [f"{number(row['home_xg'], 1)} – {number(row['away_xg'], 1)}" for row in shown],
    },
    column_config={
        "date": st.column_config.DateColumn("Date", format="DD/MM/YYYY", width=85),
        "week": st.column_config.NumberColumn("Journée", width=65),
        "home": st.column_config.TextColumn("Domicile", width=150),
        "score": st.column_config.TextColumn("Score", alignment="center", width=60),
        "away": st.column_config.TextColumn("Extérieur", width=150),
        "open": st.column_config.ButtonColumn(
            "Fiche", type="tertiary", on_click=open_match, key="match_ouvert"
        ),
        "xg": st.column_config.TextColumn(
            "xG", alignment="center", width=75, help="Sans les penalties."
        ),
    },
    hide_index=True,
    height=560,
    alt="Matchs de la saison, du plus récent au plus ancien",
)
st.caption(f"{len(shown)} matchs. Trois matchs de la saison sont absents de la source.")
