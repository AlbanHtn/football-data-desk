import numpy as np
import polars as pl
import pytest
from made_up_season import MIDFIELDER, STRIKER, write_season

from football_desk.styles import STYLES, distances, returns


def test_measures_match_a_count_by_hand(tmp_path):
    write_season(tmp_path)
    styles = pl.read_parquet(tmp_path / "player_styles.parquet")

    def value(player, measure):
        return styles.filter(player_id=player, measure=measure)["value"].item()

    # Four balls received; one carry forward, two dribbles tried.
    assert value(MIDFIELDER, "carries") == pytest.approx(25)
    assert value(MIDFIELDER, "dribbles_tried") == pytest.approx(50)
    # Five open passes, one of them a cross; the corner does not count.
    assert value(MIDFIELDER, "cross_share") == pytest.approx(20)
    assert value(MIDFIELDER, "progressive_share") == pytest.approx(60)
    # Three aerials in 95 minutes.
    assert value(MIDFIELDER, "aerials") == pytest.approx(3 * 90 / 95)
    # No ball received: no value rather than zero.
    assert value(STRIKER, "shots") is None


def test_distance_ignores_the_unit_of_a_measure():
    values = np.array([[1.0, 10.0], [2.0, 30.0], [4.0, 20.0]])
    assert distances(values) == pytest.approx(distances(values * [1000, 0.1]))
    assert np.isinf(np.diag(distances(values))).all()


def season(profiles, matches=20, noise=0.0):
    """Every player repeats a profile in each match, more or less."""
    generator = np.random.default_rng(1)
    player = np.repeat(np.arange(len(profiles)), matches)
    counts = {s.base: np.full(len(player), 100.0) for s in STYLES}
    for column, style in enumerate(STYLES):
        if style.total not in counts:
            repeated = np.array(profiles)[player, column]
            counts[style.total] = repeated + noise * generator.normal(size=len(player))
    return player, counts


def test_twins_always_come_back_and_noise_does_not():
    generator = np.random.default_rng(2)
    profiles = generator.uniform(10, 90, (30, len(STYLES)))
    profiles[1] = profiles[0] + 0.1
    seen = returns(*season(profiles), draws=20)
    assert seen[0, 1] == seen[1, 0] == 1
    # Thirty identical players: who comes out nearest is luck.
    same = returns(*season(np.full((30, len(STYLES)), 50.0), noise=20), draws=100)
    assert same.max() < 0.75 and same.sum(1) == pytest.approx(5)
