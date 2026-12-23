"""The app is run on the invented season; no page may need the real data."""

import sys
from pathlib import Path

import pytest
from made_up_season import write_season
from streamlit.testing.v1 import AppTest

from football_desk.config import LIGUE_1
from football_desk.indicators import INDICATORS
from football_desk.positions import FAMILIES, FAMILY_OF
from football_desk.queries import TeamSheet, player_names, player_sheet, ranking

APP = Path(__file__).parents[1] / "app"
sys.path.insert(0, str(APP))

import labels  # noqa: E402
from label_places import box, overlap, sides  # noqa: E402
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


def test_missing_base_says_what_to_run(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    app = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=30).run()
    assert "football-desk build" in app.error[0].value
