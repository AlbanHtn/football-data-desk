import numpy as np
import pytest

from football_desk.stability import agreement, random_half, repeats


def test_a_player_has_as_many_matches_in_each_half():
    player = np.repeat([0, 1, 2], [4, 7, 1])
    half = random_half(player, np.random.default_rng(0))
    assert np.bincount(player[half == 1], minlength=3).tolist() == [2, 3, 0]


def test_agreement_looks_at_the_order_only():
    values = np.array([1.0, 2.0, 3.0, 4.0])
    assert agreement(values, values**3) == pytest.approx(1)
    assert agreement(values, -values) == pytest.approx(-1)
    # Two swapped neighbours out of four: 1 - 6 * 2 / (4 * 15).
    assert agreement(values, np.array([2.0, 1.0, 3.0, 4.0])) == pytest.approx(0.8)
    assert np.isnan(agreement(values, np.array([1.0, np.nan, np.nan, 4.0])))


def test_real_differences_repeat_and_luck_does_not():
    generator = np.random.default_rng(1)
    player = np.repeat(np.arange(60), 30)
    minutes, everyone = np.full(len(player), 90.0), np.ones(60, dtype=bool)
    apart = generator.poisson(np.linspace(1, 6, 60)[player]).astype(float)
    alike = generator.poisson(3, len(player)).astype(float)
    assert repeats(player, apart, minutes, everyone, draws=50) > 0.9
    assert abs(repeats(player, alike, minutes, everyone, draws=50)) < 0.3
