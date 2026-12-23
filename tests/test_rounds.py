import polars as pl
import pytest
from made_up_season import AWAY, HOME, STRIKER, frames, write_season

from football_desk.checks import connect
from football_desk.rounds import write_rounds


def played(match_id, week, date, home_score=2, away_score=1):
    """The home team has 1.0 xG in every invented match, the away team 0.1."""
    tables = frames(match_id, date, home_score, away_score)
    tables["matches"] = tables["matches"].with_columns(match_week=pl.lit(week))
    return tables


def read(folder, name):
    return pl.read_parquet(folder / f"{name}.parquet")


def write(folder, matches):
    write_season(folder, matches, missing=())


def facts(folder, week, kind):
    return (
        read(folder, "round_facts")
        .filter(pl.col("match_week") == week, pl.col("kind") == kind)
        .rows(named=True)
    )


@pytest.fixture
def season():
    first = [played(i, 1, "2016-02-01") for i in (1, 2)]
    put_back = played(3, 1, "2016-02-10", 0, 3)
    return [*first, put_back, played(4, 2, "2016-02-08"), played(5, 3, "2016-02-15")]


def test_a_postponed_match_joins_the_next_report(season, tmp_path):
    write(tmp_path, season)
    reports = dict(read(tmp_path, "round_matches").select("match_id", "report_week").rows())
    assert reports == {1: 1, 2: 1, 3: 3, 4: 2, 5: 3}
    home = read(tmp_path, "round_tables").filter(pl.col("team_id") == HOME)
    assert home["matches"].to_list() == [2, 3, 5]
    assert home["points"].to_list() == [6, 9, 12]
    assert home["goals_against"].to_list() == [2, 3, 7]


def test_nothing_after_the_last_evening_changes_a_report(season, tmp_path):
    write(tmp_path / "a", season)
    season[2], season[4] = played(3, 1, "2016-02-10", 9, 0), played(5, 3, "2016-02-15", 0, 8)
    write(tmp_path / "b", season)
    for name in ("round_tables", "round_facts", "round_players"):
        a, b = (
            read(tmp_path / x, name).filter(pl.col("match_week") <= 2).sort(pl.all())
            for x in ("a", "b")
        )
        assert a.equals(b), name


def test_a_streak_is_told_when_it_starts_and_when_it_ends(tmp_path):
    scores = [(1, 0)] * 5 + [(0, 1)]
    write(tmp_path, [played(w, w, f"2016-02-{w:02}", *s) for w, s in enumerate(scores, start=1)])
    told = {
        week: {
            (f["team_id"], f["streak"], f["starts"], f["length"])
            for f in facts(tmp_path, week, "streak")
        }
        for week in range(1, 7)
    }
    assert told[3] == told[5] == set()
    assert told[4] == {(HOME, "wins", True, 4), (AWAY, "defeats", True, 4)}
    assert told[6] == {(HOME, "wins", False, 5), (AWAY, "defeats", False, 5)}


def test_a_result_is_told_when_it_goes_against_the_chances_or_the_model(tmp_path):
    def result(home_score, away_score, given, xg_scale=1.2):
        match = played(1, 1, "2016-02-01", home_score, away_score)
        match["shots"] = match["shots"].with_columns(pl.col("xg") * xg_scale)
        write(tmp_path, [match])
        chances = {"p_home": given, "p_draw": given, "p_away": given}
        model = {"home_team_id": HOME, "away_team_id": AWAY, "match_id": 1, "source": "model"}
        row = model | {"expected_home": 1.0, "expected_away": 1.0} | chances
        pl.DataFrame([row]).write_parquet(tmp_path / "probabilities.parquet")
        write_rounds(connect(tmp_path), tmp_path)
        return len(facts(tmp_path, 1, "result"))

    assert result(2, 1, 0.5) == 0
    assert result(1, 1, 0.5) == 1
    assert result(1, 1, 0.5, xg_scale=1.0) == 0
    assert result(2, 1, 0.19) == 1
    assert result(1, 1, 0.19) == 1


def test_the_best_of_a_week_only_counts_that_week(tmp_path):
    write(tmp_path, [played(1, 1, "2016-02-01"), played(2, 2, "2016-02-08")])
    best = read(tmp_path, "round_players").filter(pl.col("domain") == "chances")
    assert best["player_id"].to_list() == [STRIKER, STRIKER]
    assert best["value"].to_list() == pytest.approx([1.0, 1.0])
