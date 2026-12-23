import streamlit as st
import tables
from sheet import footer, render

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
    sheet = tables.player_sheet(name)
    st.html(render(sheet, LIGUE_1))
    if sheet.season["ranked"]:
        close = [row["known_as"] for row in sheet.similar if row["reliable"]]
        with st.container(horizontal=True):
            for other in close or [None]:
                st.page_link(
                    "app_pages/compare.py",
                    label=f"Comparer avec {other}" if other else "Comparer à un autre joueur",
                    icon=":material/compare_arrows:",
                    query_params={"joueur_a": name} | ({"joueur_b": other} if other else {}),
                )
    st.html(footer(LIGUE_1))
