import streamlit as st

from football_desk.config import LIGUE_1

if not (LIGUE_1.base_dir / "indicators.parquet").exists():
    st.error(
        "Lancer `uv run football-desk download`, puis `uv run football-desk build`.",
        title="La base n'est pas construite",
    )
    st.stop()

page = st.navigation(
    [
        st.Page(
            "app_pages/ranking.py",
            title="Classement",
            icon=":material/format_list_numbered:",
            url_path="classement",
            default=True,
            help="Les joueurs d'un même poste, classés sur un indicateur.",
        ),
        st.Page(
            "app_pages/player.py",
            title="Fiche joueur",
            icon=":material/person:",
            url_path="fiche",
            help="Les forces, la faiblesse et les rangs d'un joueur face à son poste.",
        ),
    ],
    position="top",
)
page.run()
st.caption("Données : StatsBomb Open Data, Ligue 1 2015-16.")
