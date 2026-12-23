import polars as pl
import pytest
from made_up_season import AWAY, HOME, frames, write_season


def before(folder, match_id):
    return {
        name: pl.read_parquet(folder / f"{name}.parquet").filter(pl.col("match_id") == match_id)
        for name in ("before_matches", "before_indicators")
    }


@pytest.fixture
def played():
    return [
        frames(1, "2016-02-01"),
        frames(2, "2016-02-08"),
        frames(3, "2016-02-15"),
        frames(4, "2016-02-15"),
        frames(5, "2016-02-22"),
    ]


def test_nothing_from_the_day_of_the_match_or_later_gets_in(played, tmp_path):
    write_season(tmp_path / "a", played)
    # Same past, another future: scores, shots and passes of the later matches all change.
    later = [frames(3, "2016-02-15", 0, 5), frames(4, "2016-02-15", 0, 9)]
    for tables in later:
        tables["shots"] = tables["shots"].with_columns(xg=pl.lit(0.9))
        tables["passes"] = tables["passes"].with_columns(length=pl.lit(60.0))
    write_season(tmp_path / "b", played[:2] + later)
    for match_id in (1, 2, 3, 4):
        for name, table in before(tmp_path / "a", match_id).items():
            assert table.equals(before(tmp_path / "b", match_id)[name]), (match_id, name)


def test_before_a_match_adds_up_the_earlier_ones(played, tmp_path):
    write_season(tmp_path, played)
    home, away = before(tmp_path, 3)["before_matches"].rows(named=True)
    # Two wins and the goalless draw of January, whose events are missing.
    assert (home["matches"], home["measured_matches"], home["points"]) == (3, 2, 7)
    assert (home["place"], away["place"], away["points"]) == (1, 2, 1)
    assert home["np_xg"] == pytest.approx(2 * 1.0)


def test_no_rank_before_both_teams_have_played_enough(played, tmp_path):
    write_season(tmp_path, played)  # two matches needed here
    assert before(tmp_path, 2)["before_indicators"]["rank"].null_count() == 26
    ranks = before(tmp_path, 3)["before_indicators"].filter(pl.col("indicator") == "np_xg")
    assert dict(ranks.select("team_id", "rank").rows()) == {HOME: 1, AWAY: 2}
