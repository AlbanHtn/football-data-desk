import streamlit as st
import tables
from sheet import render

from football_desk.config import LIGUE_1

name = st.selectbox(
    "Joueur",
    tables.player_names(),
    index=None,
    placeholder="Chercher un joueur",
    key="joueur",
    bind="query-params",
)
if name is None:
    st.info("Choisir un joueur ici, ou ouvrir une fiche depuis le classement.")
else:
    st.html(render(tables.player_sheet(name), LIGUE_1))
