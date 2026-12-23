import streamlit as st
import tables
from labels import FAMILIES, INDICATORS, detail, number

from football_desk.indicators import INDICATORS as DEFINED
from football_desk.indicators import MIN_ATTEMPTS, MIN_MINUTES

ALL_TEAMS = "Toutes"
OPEN = "Ouvrir"

st.title("Classement des joueurs")

group_box, indicator_box, team_box = st.columns(3)
family = group_box.selectbox(
    "Poste",
    list(FAMILIES),
    index=list(FAMILIES).index("attacking_midfielder_or_winger"),
    format_func=lambda key: FAMILIES[key][1],
    key="poste",
    persist_state="session",
)
choices = [i.key for i in DEFINED if i.goalkeeper == (family == "goalkeeper")]
# One key per kind of player: the two lists have nothing in common.
indicator = indicator_box.selectbox(
    "Indicateur",
    choices,
    index=choices.index("dribbles") if "dribbles" in choices else 0,
    format_func=lambda key: INDICATORS[key].label,
    key="indicateur_gardien" if family == "goalkeeper" else "indicateur",
    persist_state="session",
)
rows = tables.ranking(family, indicator)
team = team_box.selectbox(
    "Équipe",
    [ALL_TEAMS, *sorted({row["team"] for row in rows})],
    key="equipe",
    persist_state="session",
)

wording = INDICATORS[indicator]
ranked = [row for row in rows if row["rank"]]
st.markdown(f"**{wording.label}.** {wording.definition}  \n**À savoir.** {wording.caution}")

if ranked and ranked[0]["fragile"]:
    st.warning(
        "Classement fragile : à ce poste, l'ordre des joueurs change beaucoup d'une moitié de "
        "saison à l'autre. Il raconte la saison, il ne dit pas qui est le meilleur."
    )

shown = [row for row in ranked if team in (ALL_TEAMS, row["team"])]


# One more decimal than on the sheet, where close values are not compared side by side.
decimals = 2 if wording.unit == "par 90" else 1


def open_sheet():
    player = shown[st.session_state.fiche_ouverte.row]["known_as"]
    st.switch_page("app_pages/player.py", query_params={"joueur": player})


st.dataframe(
    {
        "rank": [row["rank"] for row in shown],
        "player": [row["known_as"] for row in shown],
        # Next to the name, so that it stays in view on a narrow screen.
        "open": [OPEN] * len(shown),
        "team": [row["team"] for row in shown],
        "value": [number(row["value"], decimals) for row in shown],
        "detail": [detail(indicator, row) for row in shown],
        "minutes": [round(row["minutes"]) for row in shown],
    },
    column_config={
        "rank": st.column_config.NumberColumn("Rang", width=50),
        "player": st.column_config.TextColumn("Joueur"),
        "team": st.column_config.TextColumn("Équipe", width=150),
        "value": st.column_config.TextColumn(wording.unit.capitalize(), alignment="right"),
        "detail": st.column_config.TextColumn("Sur la saison"),
        "minutes": st.column_config.NumberColumn("Minutes", format="localized", width="small"),
        "open": st.column_config.ButtonColumn(
            "Fiche", type="tertiary", on_click=open_sheet, key="fiche_ouverte"
        ),
    },
    hide_index=True,
    height=560,
    alt=f"{FAMILIES[family][1]} classés par {wording.label.lower()}",
)

notes = [f"{len(ranked)} joueurs classés, à partir de {MIN_MINUTES} minutes."]
if team != ALL_TEAMS:
    notes.append("Le rang reste celui de tout le championnat.")
if len(rows) > len(ranked):
    notes.append(f"{len(rows) - len(ranked)} sans rang : moins de {MIN_ATTEMPTS} tentatives.")
st.caption(" ".join(notes))
