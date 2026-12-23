import streamlit as st
import tables
from labels import FAMILIES
from team_sheet import render

from football_desk.config import LIGUE_1
from football_desk.indicators import MIN_MINUTES

name = st.selectbox(
    "Équipe",
    sorted(row["team"] for row in tables.teams()),
    index=None,
    placeholder="Chercher une équipe",
    key="club",
    bind="query-params",
)
if name is None:
    st.info("Choisir une équipe ici, ou ouvrir une fiche depuis la carte.")
    st.stop()

sheet = tables.team_sheet(name)
st.html(render(sheet, LIGUE_1))


def open_player():
    player = sheet.players[st.session_state.joueur_ouvert.row]["known_as"]
    st.switch_page("app_pages/player.py", query_params={"joueur": player})


st.subheader("Ses joueurs")
st.dataframe(
    {
        "player": [row["known_as"] for row in sheet.players],
        "open": ["Ouvrir"] * len(sheet.players),
        "family": [FAMILIES[row["family"]][0] for row in sheet.players],
        "matches": [row["matches"] for row in sheet.players],
        "minutes": [round(row["minutes"]) for row in sheet.players],
    },
    column_config={
        "player": st.column_config.TextColumn("Joueur"),
        "open": st.column_config.ButtonColumn(
            "Fiche", type="tertiary", on_click=open_player, key="joueur_ouvert"
        ),
        "family": st.column_config.TextColumn("Poste"),
        "matches": st.column_config.NumberColumn("Matchs", width="small"),
        "minutes": st.column_config.NumberColumn("Minutes", format="localized", width="small"),
    },
    hide_index=True,
    height="content",
    alt=f"Joueurs de {name}",
)
st.caption(
    f"À partir de {MIN_MINUTES} minutes sur la saison. Un joueur passé par deux clubs est rangé "
    "dans celui où il a le plus joué."
)
