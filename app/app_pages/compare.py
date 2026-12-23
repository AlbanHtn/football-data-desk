import streamlit as st
import tables
from compare_sheet import compare

families = tables.ranked_players()
first_box, second_box = st.columns(2)
first = first_box.selectbox(
    "Premier joueur",
    list(families),
    index=None,
    placeholder="Chercher un joueur",
    key="joueur_a",
    bind="query-params",
)
second = second_box.selectbox(
    "Second joueur, du même poste",
    [n for n, family in families.items() if n != first and family == families.get(first)],
    index=None,
    placeholder="Chercher un joueur",
    key="joueur_b",
    bind="query-params",
    disabled=first is None,
)
if first is None or second is None:
    st.info("Choisir deux joueurs du même poste, d'au moins 900 minutes.")
else:
    st.html(compare(tables.player_sheet(first), tables.player_sheet(second)))
