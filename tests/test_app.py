"""The app is run on the invented season; no page may need the real data."""

import sys
from pathlib import Path

import pytest
from made_up_season import write_season
from streamlit.testing.v1 import AppTest

from football_desk.config import LIGUE_1
from football_desk.indicators import INDICATORS
from football_desk.players import player_names, player_sheet, ranking
from football_desk.positions import FAMILIES, FAMILY_OF

APP = Path(__file__).parents[1] / "app"
sys.path.insert(0, str(APP))

import labels  # noqa: E402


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


def test_missing_base_says_what_to_run(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    app = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=30).run()
    assert "football-desk build" in app.error[0].value
