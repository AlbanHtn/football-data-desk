"""The app is run on the invented season; no page may need the real data."""

import sys
from datetime import date
from pathlib import Path

import pytest
from made_up_season import frames, past_results, write_season
from streamlit.testing.v1 import AppTest

from football_desk.config import LIGUE_1
from football_desk.indicators import INDICATORS
from football_desk.positions import FAMILIES, FAMILY_OF
from football_desk.queries import TeamSheet, player_names, player_sheet, ranking

APP = Path(__file__).parents[1] / "app"
sys.path.insert(0, str(APP))

import labels  # noqa: E402
from label_places import box, overlap, sides  # noqa: E402
from match_sheet import minute, verdict, whole_percents  # noqa: E402
from round_sheet import fact_words, period  # noqa: E402
from sheet import comparison, highlights  # noqa: E402
from team_sheet import reading  # noqa: E402


@pytest.fixture(scope="module")
def home(tmp_path_factory):
    """A working folder laid out like the repository, holding the invented season."""
    root = tmp_path_factory.mktemp("home")
    folder = root / LIGUE_1.base_dir
    folder.mkdir(parents=True)
    write_season(folder)
    return root


@pytest.fixture
def app(home, monkeypatch):
    monkeypatch.chdir(home)
    return AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=30)


def test_every_name_of_the_tables_has_a_french_wording():
    assert labels.FAMILIES.keys() == FAMILIES.keys()
    assert labels.POSITIONS.keys() == FAMILY_OF.keys()
    assert list(labels.INDICATORS) == [indicator.key for indicator in INDICATORS]


def test_ranking_puts_players_without_a_rank_last(home):
    rows = ranking(home / LIGUE_1.base_dir, "central_midfielder", "dribblers_stopped")
    ranks = [row["rank"] for row in rows]
    assert ranks[0] == 1 and ranks[-1] is None
    assert None not in ranks[: ranks.index(None)]


def test_a_fragile_rank_is_shown_but_never_a_strength(home):
    sheet = player_sheet(home / LIGUE_1.base_dir, "P106")
    for row in sheet.indicators.values():
        row |= {"rank": 1, "ranked_players": 20, "fragile": True}
    assert comparison(sheet).count("fragile</span>") == len(sheet.indicators)
    assert "Aucun rang solide" in highlights(sheet)
    sheet.indicators["dribbles"]["fragile"] = False
    assert labels.INDICATORS["dribbles"].label in highlights(sheet)
    assert labels.INDICATORS["ball_wins"].label not in highlights(sheet)


def test_unknown_player_has_no_sheet(home):
    assert player_sheet(home / LIGUE_1.base_dir, "Nobody") is None


def test_ranking_page_follows_the_position(app):
    app.run()
    app.selectbox(key="poste").select("central_midfielder").run()
    app.selectbox(key="indicateur").select("ball_wins").run()
    assert not app.exception
    first = app.dataframe[0].value.iloc[0]
    # Two balls won in 95 minutes.
    assert (first["rank"], first["player"], first["value"]) == (1, "P106", "1,89")

    app.selectbox(key="poste").select("goalkeeper").run()
    assert not app.exception
    assert app.selectbox(key="indicateur_gardien").value == "save_rate"


def test_every_player_has_a_sheet(app, home):
    app.run()
    app.switch_page("app_pages/player.py").run()
    assert not app.exception and app.info
    for name in player_names(home / LIGUE_1.base_dir):
        app.selectbox(key="joueur").select(name).run()
        assert not app.exception, name
        assert f"<h1>{name}</h1>" in app.html[0].value


def test_sheet_opens_from_a_link(app):
    app.run()
    app.switch_page("app_pages/player.py")
    app.query_params["joueur"] = "P106"
    app.run()
    assert "<h1>P106</h1>" in app.html[0].value


def test_team_pages_open(app):
    app.run()
    app.switch_page("app_pages/teams.py").run()
    assert not app.exception
    assert app.dataframe[0].value["team"].to_list() == ["T1", "T2"]
    app.switch_page("app_pages/team.py").run()
    assert not app.exception and app.info
    for name in ("T1", "T2"):
        app.selectbox(key="club").select(name).run()
        assert not app.exception, name
        assert f"<h1>{name}</h1>" in app.html[0].value


def test_reading_only_says_what_sets_a_team_apart():
    def sheet(places):
        rows = {
            key: {"kind": "style", "value": 1.0, "from_highest": place, "teams": 20}
            for key, place in places.items()
        }
        others = {key: {"kind": "quality"} for key in labels.TEAM_INDICATORS if key not in rows}
        return TeamSheet(season={}, indicators=rows | others, players=[])

    middle = {"pass_share": 8, "ppda": 13, "long_pass_share": 10, "cross_share": 10}
    assert "proche de la moyenne" in reading(sheet(middle))
    apart = middle | {"ppda": 20, "long_pass_share": 1}
    assert reading(sheet(apart)).endswith("elle presse plus et joue plus long.")


def test_close_names_do_not_overlap_and_stay_on_the_map():
    points = {"Rennes": (400, 100), "Bordeaux": (425, 97), "Reims": (455, 97), "Ajaccio": (690, 50)}
    chosen = sides(points, width=690)
    boxes = [box(*points[name], name, side) for name, side in chosen.items()]
    assert all(overlap(a, b) == 0 for i, a in enumerate(boxes) for b in boxes[:i])
    assert chosen["Ajaccio"] == "left"


def test_match_list_starts_with_the_latest(tmp_path, monkeypatch):
    folder = tmp_path / LIGUE_1.base_dir
    write_season(folder, [frames(1, "2016-02-01"), frames(2, "2016-02-08", 7, 4)], missing=())
    monkeypatch.chdir(tmp_path)
    app = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=30).run()
    app.switch_page("app_pages/matches.py").run()
    assert not app.exception
    assert app.dataframe[0].value["score"].to_list() == ["7 – 4", "2 – 1"]


def test_match_page_shows_both_views(app):
    app.run()
    app.switch_page("app_pages/match.py").run()
    assert not app.exception and app.info
    app.selectbox(key="rencontre").select("T1 – T2").run()
    assert not app.exception
    assert "2 – 1" not in app.html[0].value
    app.segmented_control(key="moment").select("Après le match").run()
    assert not app.exception
    assert "2 – 1" in app.html[0].value and "c.s.c." in app.html[0].value


@pytest.mark.parametrize(
    ("xg", "score", "said"),
    [
        ((1.2, 0.9), (0, 3), "Les occasions se valent, à moins de 0,5 xG près."),
        ((3.2, 0.5), (2, 3), "A a eu nettement les meilleures occasions et a pourtant perdu."),
        ((0.5, 1.2), (1, 1), "B a eu de meilleures occasions sans gagner."),
        ((0.2, 1.3), (0, 1), "B a eu nettement les meilleures occasions et a gagné."),
    ],
)
def test_verdict_compares_chances_and_result(xg, score, said):
    assert verdict("A", "B", xg, score) == said


@pytest.mark.parametrize(
    ("period", "raw", "said"),
    [(1, 0, "1<sup>re</sup>"), (1, 46, "45+2"), (2, 46, "47"), (2, 90, "90+1")],
)
def test_minutes_follow_the_usual_count(period, raw, said):
    assert minute({"period": period, "minute": raw}).startswith(said)


def test_every_match_week_has_a_report(app, home):
    app.run()
    app.switch_page("app_pages/round.py").run()
    assert not app.exception
    assert "Journée 27" in app.html[0].value
    assert app.dataframe[0].value["score"].to_list() == ["2 – 1"]
    assert "P110" in app.html[1].value
    # The only match of that week has no events.
    app.selectbox(key="numero").select(1).run()
    assert not app.exception
    assert "T2 0 – 0 T1" in app.caption[0].value


def test_facts_are_told_in_words():
    match = {"home": "A", "away": "B", "home_score": 0, "away_score": 1}
    fact = match | {"kind": "result", "surprise": True, "against_chances": True}
    fact |= {"p_home": 0.664, "p_draw": 0.213, "p_away": 0.123}
    title, said = fact_words(fact | {"home_xg": 1.35, "away_xg": 0.17})
    assert title == "A 0 – 1 B"
    assert (
        said == "Le modèle donnait 12\u202f% à ce résultat. A a eu 1,4 xG contre 0,2, et a perdu."
    )
    streak = {"kind": "streak", "team": "A", "streak": "winless", "starts": False, "length": 7}
    assert fact_words(streak)[1] == "Fin d'une série de 7 matchs sans victoire."
    move = {"kind": "move", "team": "A", "place_before": 5, "place": 8}
    assert fact_words(move)[0] == "A perd 3 places"


def test_the_dates_of_a_week_read_well():
    assert period(date(2016, 3, 18), date(2016, 3, 20)) == "du 18 au 20 mars 2016"
    assert period(date(2015, 10, 30), date(2015, 11, 1)).endswith("1<sup>er</sup> novembre 2015")
    assert period(date(2016, 5, 14), date(2016, 5, 14)) == "le 14 mai 2016"


PAST = past_results(
    (date(2015, 5, 1), "T1", "T2", 2, 0, 1.5, 4.0, 6.0),
    (date(2015, 5, 8), "T2", "T1", 1, 1, 3.0, 3.0, 2.5),
    (date(2015, 5, 15), "T1", "T2", 0, 1, 1.6, 4.0, 6.0),
    (date(2016, 1, 10), "T2", "T1", 0, 0, 3.0, 3.0, 2.5),
    (date(2016, 2, 27), "T1", "T2", 2, 1, 2.0, 4.0, 4.0),
)


def test_probabilities_show_before_the_match_and_on_the_method_page(tmp_path, monkeypatch):
    write_season(tmp_path / LIGUE_1.base_dir, past=PAST)
    monkeypatch.chdir(tmp_path)
    app = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=30).run()
    app.switch_page("app_pages/match.py").run()
    app.selectbox(key="rencontre").select("T1 – T2").run()
    assert not app.exception
    # Odds of 2, 4 and 4 leave no margin.
    page = app.html[0].value
    assert "Les probabilités" in page and page.count("<strong>25\u202f%</strong>") >= 2
    app.segmented_control(key="moment").select("Après le match").run()
    assert "50\u202f% selon les cotes" in app.html[0].value
    app.switch_page("app_pages/method.py").run()
    assert not app.exception
    assert app.dataframe[0].value["source"].to_list()
    assert not any("{" in text.value for text in app.markdown)


def test_two_players_of_a_position_are_compared(app):
    app.run()
    app.switch_page("app_pages/compare.py").run()
    assert not app.exception and app.info
    first = app.selectbox(key="joueur_a")
    first.select(first.options[0]).run()
    second = app.selectbox(key="joueur_b")
    assert first.value not in second.options
    second.select(second.options[0]).run()
    assert not app.exception
    assert second.value in app.html[0].value


def test_method_page_opens_without_past_results(app):
    app.run()
    app.switch_page("app_pages/method.py").run()
    assert not app.exception and app.info


def test_whole_percents_add_up():
    assert whole_percents({"p_home": 0.414, "p_draw": 0.293, "p_away": 0.293}) == [42, 29, 29]


def test_missing_base_says_what_to_run(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    app = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=30).run()
    assert "football-desk build" in app.error[0].value
