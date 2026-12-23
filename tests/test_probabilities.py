from datetime import date, timedelta
from math import exp, factorial

import numpy as np
import polars as pl
import pytest
from made_up_season import past_results

from football_desk.probabilities import Rates, forecast, outcomes, read_past_results

START = date(2015, 8, 1)


def played(days, home, away, home_goals, away_goals):
    return (START + timedelta(days=days), home, away, home_goals, away_goals, 2.0, 4.0, 4.0)


HISTORY = [
    played(-30, "A", "B", 3, 0),
    played(-20, "B", "C", 1, 1),
    played(-10, "C", "A", 0, 2),
    played(0, "A", "C", 1, 0),
    played(0, "B", "A", 0, 1),
    played(7, "C", "B", 2, 1),
]


def test_outcomes_come_from_the_probability_of_every_score():
    def poisson(mean, goals):
        return exp(-mean) * mean**goals / factorial(goals)

    scores = {(h, a): poisson(1.6, h) * poisson(0.9, a) for h in range(11) for a in range(11)}
    total = sum(scores.values())
    home, draw, away = outcomes(1.6, 0.9)
    assert home == pytest.approx(sum(p for (h, a), p in scores.items() if h > a) / total)
    assert draw == pytest.approx(sum(p for (h, a), p in scores.items() if h == a) / total)
    assert home + draw + away == pytest.approx(1)


def test_goals_of_the_day_or_later_change_nothing():
    known = forecast(past_results(*HISTORY), "L", START)
    other = [*HISTORY[:3], *(row[:3] + (9, 0) + row[5:] for row in HISTORY[3:])]
    changed = forecast(past_results(*other), "L", START)
    assert len(known) == len(changed) == 3
    assert known[:2] == changed[:2]
    assert known[2] != changed[2]


def test_the_better_team_is_the_favourite():
    (a_c, b_a, _) = forecast(past_results(*HISTORY), "L", START)
    assert a_c[4] > 0.5 and b_a[6] > b_a[4]


def test_a_recent_match_weighs_more():
    home, away = np.array([0, 0]), np.array([1, 1])
    goals, none = np.array([4, 0]), np.array([1, 1])
    first, last = Rates(2), Rates(2)
    first.fit(home, away, goals, none, np.array([1.0, 0.5]))
    last.fit(home, away, goals, none, np.array([0.5, 1.0]))
    assert first.expected(0, 1)[0] > last.expected(0, 1)[0]


def test_files_with_short_and_long_years_are_read_alike(tmp_path):
    header = "Div,Date,HomeTeam,AwayTeam,FTHG,FTAG,Referee,B365H,B365D,B365A\n"
    (tmp_path / "a.csv").write_text(header + "L,07/08/15,One,Two,1,0,X,2.5,3.2,2.9\n,,,,,,,,,\n")
    (tmp_path / "b.csv").write_text(header + "L,08/08/2015,Two,One,2,2,X,,,\n")
    read = read_past_results(tmp_path, {"One": "First"})
    assert read["match_date"].to_list() == [date(2015, 8, 7), date(2015, 8, 8)]
    assert read["home"].to_list() == ["First", "Two"]
    assert read["odds_home"].to_list() == [2.5, None]


def test_without_files_there_is_nothing_to_forecast(tmp_path):
    empty = read_past_results(tmp_path, {})
    assert empty.is_empty() and isinstance(empty, pl.DataFrame)
    assert forecast(empty, "L", START) == []
