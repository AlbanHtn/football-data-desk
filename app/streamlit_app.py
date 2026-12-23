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
            title="Joueurs",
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
        st.Page(
            "app_pages/teams.py",
            title="Équipes",
            icon=":material/scatter_plot:",
            url_path="equipes",
            help="La carte des styles et le tableau des vingt équipes.",
        ),
        st.Page(
            "app_pages/team.py",
            title="Fiche équipe",
            icon=":material/shield:",
            url_path="equipe",
            help="Les forces, la faiblesse et le style d'une équipe.",
        ),
        st.Page(
            "app_pages/matches.py",
            title="Matchs",
            icon=":material/calendar_month:",
            url_path="matchs",
            help="Tous les matchs, par équipe ou par journée.",
        ),
        st.Page(
            "app_pages/match.py",
            title="Fiche match",
            icon=":material/sports_soccer:",
            url_path="match",
            help="Ce qu'on savait avant un match, et ce qu'il a montré.",
        ),
        st.Page(
            "app_pages/method.py",
            title="Méthode",
            icon=":material/fact_check:",
            url_path="methode",
            help="Les sources, la vérification des probabilités et les limites.",
        ),
    ],
    position="top",
)
page.run()
st.caption(
    "Données : StatsBomb Open Data, Ligue 1 2015-16. "
    "Résultats passés et cotes : football-data.co.uk."
)
