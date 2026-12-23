import pytest
from made_up_season import LEAGUE, write_season

from football_desk.figure import positions, write_figure


def test_places_go_from_worst_to_best(tmp_path, monkeypatch):
    write_season(tmp_path)
    rows = positions(tmp_path, "P106")
    assert rows and all(0 <= row["place"] <= 1 for row in rows)
    for label in {row["label"] for row in rows}:
        ranked = sorted((r for r in rows if r["label"] == label), key=lambda r: r["rank"])
        places = [row["place"] for row in ranked]
        assert places == sorted(places, reverse=True)


def test_no_figure_without_the_logo(tmp_path):
    with pytest.raises(SystemExit, match="logo"):
        write_figure(LEAGUE, logo=tmp_path / "absent.png")
