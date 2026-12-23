import altair as alt
import streamlit as st
import tables
from labels import FAMILIES, INDICATORS, number
from round_sheet import MOST_FACTS
from round_sheet import STREAKS as STREAK_WORDS
from sheet import STYLE

from football_desk.rounds import (
    CLEAR_GAP,
    PLACES,
    PLACES_FROM_WEEK,
    POSTPONED_AFTER,
    STREAKS,
    SURPRISE,
)
from football_desk.stability import DRAWS, MIN_AGREEMENT

SOURCES = {
    "naive": "Fréquences passées",
    "model": "Modèle de buts",
    "odds": "Cotes Bet365",
}

st.title("La méthode")

st.subheader("Les données")
st.markdown(
    "- **Matchs, joueurs, équipes** : StatsBomb Open Data, Ligue 1 2015-16. Trois matchs sur 380 "
    "n'ont pas d'événements, mais leur score compte au classement.\n"
    "- **Résultats passés et cotes** : football-data.co.uk, Ligue 1 et Ligue 2 depuis 2010. "
    "Ces fichiers confirment la date et le score de chaque match de la saison.\n"
    "- La base n'est remplacée que si tous les contrôles passent."
)

st.subheader("Les rangs fragiles")
stability = {(row["family"], row["indicator"]): row for row in tables.rank_stability()}
fragile = sum(bool(row["fragile"]) for row in stability.values())
st.markdown(
    "Un bon rang peut venir du joueur ou de la chance. Pour chaque poste, on coupe la saison en "
    f"deux moitiés tirées au hasard, {DRAWS} fois, et on compare l'ordre des joueurs. 1 : le même "
    f"ordre ; 0 : aucun lien. Sous {number(MIN_AGREEMENT, 1)}, le rang est dit fragile : il reste "
    "affiché, mais n'est jamais une force ni une faiblesse. C'est le cas de "
    f"{fragile} classements sur {len(stability)}."
)
SHORT = {
    "centre_back": "Déf.",
    "full_back": "Lat.",
    "central_midfielder": "Mil.",
    "attacking_midfielder_or_winger": "Ail.",
    "striker": "Av.",
    "goalkeeper": "Gardiens",
}


def agreement_table(families: list[str]) -> str:
    lines = []
    for key, wording in INDICATORS.items():
        found = [stability.get((family, key)) for family in families]
        if not any(found):
            continue
        cells = ""
        for row in found:
            value = "–" if row is None or row["agreement"] is None else number(row["agreement"], 2)
            solid = row is not None and not row["fragile"]
            cells += f'<td class="num">{f"<strong>{value}</strong>" if solid else value}</td>'
        lines.append(f'<tr class="row"><th scope="row">{wording.label}</th>{cells}</tr>')
    heads = "".join(f'<td class="num"><small>{SHORT[family]}</small></td>' for family in families)
    return (
        f'{STYLE}<div class="sheet"><section style="overflow-x:auto"><table><thead><tr><td></td>'
        f"{heads}</tr></thead><tbody>{''.join(lines)}</tbody></table></section></div>"
    )


st.html(agreement_table([family for family in FAMILIES if family != "goalkeeper"]))
st.html(agreement_table(["goalkeeper"]))
st.caption(
    "Déf. : défenseurs centraux ; Ail. : ailiers et milieux offensifs. En gras, les classements "
    "solides ; un 0,50 sans gras est juste sous le seuil. Près de lui, le verdict est incertain : "
    "avec quelques dizaines de joueurs, ces valeurs sont connues à 0,1 près environ. Un rang "
    "solide peut aussi tenir à l'équipe, la même des deux côtés."
)

st.subheader("Le rapport de journée")
lengths = ", ".join(f"{least} {STREAK_WORDS[name]}" for name, (_, least) in STREAKS.items())
st.markdown(
    f"« L'essentiel » suit des règles fixes et montre {MOST_FACTS} faits au plus, dans cet "
    "ordre :\n"
    f"- un résultat à qui le modèle donnait moins de {100 * SURPRISE:.0f}\u202f%, ou une équipe "
    f"qui ne gagne pas avec au moins {number(CLEAR_GAP)} xG de plus que l'autre ;\n"
    f"- une série qui commence ou s'arrête : {lengths} ;\n"
    f"- {PLACES} places gagnées ou perdues, à partir de la {PLACES_FROM_WEEK}e journée.\n\n"
    "Ces seuils sont choisis à la lecture, pas optimisés. Les séries ne remontent pas à la saison "
    f"d'avant. Un match joué plus de {POSTPONED_AFTER} jours après la date centrale de sa journée "
    "est reporté : il compte dans le premier rapport qui suit."
)

st.subheader("Les joueurs proches")
st.markdown(
    "Douze mesures disent comment un joueur joue, sans dire s'il joue bien. Deux joueurs du même "
    "poste sont proches quand leurs douze mesures se ressemblent. On refait le calcul sur des "
    "moitiés de saison tirées au hasard : un nom n'est montré que s'il est parmi les cinq plus "
    "proches sur la saison et s'il revient au moins une fois sur deux. À la limite des 50\u202f%, "
    "un autre tirage peut faire entrer ou sortir un nom.\n\n"
    "Pas de familles de style : avec trois groupes par poste, 24 à 44\u202f% des joueurs, "
    "selon le poste, changeaient de groupe d'une moitié de saison à l'autre."
)

st.subheader("Les probabilités")
scores = {row["source"]: row for row in tables.probability_scores()}
if "model" not in scores:
    st.info("Les fichiers de résultats passés ne sont pas installés : pas de probabilités.")
    st.stop()

st.markdown(
    "Chaque équipe a une note d'attaque et une note de défense, tirées des buts de ses cinq "
    "dernières années. Un match perd la moitié de son poids tous les 365 jours. Les deux notes "
    "donnent les buts attendus, puis la probabilité de chaque score. Pour un match, seuls ceux "
    "joués à une date antérieure comptent."
)
st.dataframe(
    {
        "source": [SOURCES[key] for key in scores],
        "log_loss": [number(row["log_loss"], 3) for row in scores.values()],
        "best_guess": [f"{100 * row['best_guess']:.0f}\u202f%" for row in scores.values()],
    },
    column_config={
        "source": st.column_config.TextColumn("Source", width=130),
        "log_loss": st.column_config.TextColumn(
            "Pénalité",
            width=75,
            alignment="right",
            help="Log loss : forte quand la source donnait peu de chances au résultat réel.",
        ),
        "best_guess": st.column_config.TextColumn(
            "Favori gagnant",
            width=105,
            alignment="right",
            help="Part des matchs où le résultat le plus probable est arrivé.",
        ),
    },
    hide_index=True,
    alt="Pénalité moyenne du modèle, des cotes et du modèle naïf",
)


def compared(key: str, name: str) -> str:
    gap, margin = scores[key]["model_minus_source"], scores[key]["margin"]
    size = f"{number(abs(gap), 3)} ± {number(margin, 3)}"
    if abs(gap) <= margin:
        return f"Entre le modèle et {name}, l'écart ({size}) n'est pas démontré sur cette saison."
    return f"Le modèle fait {'mieux' if gap < 0 else 'moins bien'} que {name} ({size})."


st.markdown(
    "Plus la pénalité est basse, mieux c'est. Le modèle naïf donne à tous les matchs les "
    "fréquences des saisons passées ; les cotes sont prises sans leur marge. "
    f"Mesure sur {scores['model']['matches']} matchs. "
    f"{compared('naive', 'le naïf')} {compared('odds', 'les cotes')} Sur les cinq saisons "
    "d'avant, les cotes étaient nettement devant."
)

st.subheader("Ce qu'il annonce arrive-t-il ?")
st.markdown(
    "Les annonces du modèle, regroupées par niveau. Sur la diagonale, ce qu'il annonce à 30 % "
    "arrive 30 fois sur 100. Le trait vertical montre l'écart que le hasard suffit à créer."
)
rows = [
    row
    | {
        "low": max(0, row["announced"] - row["margin"]),
        "high": min(1, row["announced"] + row["margin"]),
    }
    for row in tables.calibration()
]
x = alt.X("announced:Q", title="Annoncé").axis(format=".0%").scale(domain=[0, 1])
base = alt.Chart(alt.Data(values=rows)).encode(x=x)
st.altair_chart(
    alt.layer(
        alt.Chart(alt.Data(values=[{"a": 0, "b": 0}, {"a": 1, "b": 1}]))
        .mark_line(color="#c9c9c5", strokeWidth=1)
        .encode(x="a:Q", y="b:Q"),
        base.mark_rule(color="#8a8a86", strokeWidth=2).encode(y="low:Q", y2="high:Q"),
        base.mark_circle(size=110, color="#1d6fcf", opacity=1).encode(
            y=alt.Y("happened:Q", title="Arrivé").axis(format=".0%").scale(domain=[0, 1]),
            tooltip=[
                alt.Tooltip("announced:Q", title="Annoncé", format=".0%"),
                alt.Tooltip("happened:Q", title="Arrivé", format=".0%"),
                alt.Tooltip("cases:Q", title="Annonces"),
            ],
        ),
    )
    .properties(height=380)
    .configure_axis(
        grid=False, labelColor="#666666", titleColor="#666666", titleFontWeight="normal"
    )
    .configure_view(stroke=None),
    alt="Fréquence réelle des résultats selon la probabilité annoncée par le modèle",
)

st.subheader("Les limites")
st.markdown(
    "- Le modèle ignore les blessés, l'enjeu et les transferts. À la dernière journée, il donnait "
    "Angers favori contre Toulouse, qui jouait son maintien et a gagné.\n"
    "- Il ne se sert pas des xG : aucune saison passée n'en a dans nos données pour apprendre leur "
    "poids.\n"
    "- Une saison est un petit échantillon pour départager deux bonnes prévisions.\n"
    "- Ces probabilités servent à lire un match, pas à parier."
)
