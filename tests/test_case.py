from football_desk import case


def player(name, team, place, left_share, rank, **ranks):
    marks = dict.fromkeys(case.SOLID, rank) | ranks
    return {
        "name": name,
        "team": team,
        "place": place,
        "left_share": left_share,
        "closeness": rank,
        "minutes": 1000.0,
        "ranks": marks,
        "values": {mark: 10.0 - value for mark, value in marks.items()},
    }


PLAYERS = [
    player(case.LEAVING, case.CLUB, 5, 0.9, 1),
    player("On the right", "Below", 6, 0.1, 2),
    player("Club above", "Above", 1, 1.0, 3),
    player(case.GONE[0], "Below", 6, 1.0, 4),
    player("Both sides", "Below", 7, 0.7, 5),
    player("First", "Below", 8, 1.0, 6),
    player("Second", "Below", 9, 1.0, 7, losses=1, progressive_passes=1),
    player("Third", "Below", 10, 1.0, 8),
]


def names(players):
    return [p["name"] for p in players]


def test_filters_leave_the_players_the_club_could_sign():
    assert names(case.candidates(PLAYERS)) == ["Both sides", "First", "Second", "Third"]
    assert names(case.candidates(PLAYERS, 0.8)) == ["First", "Second", "Third"]


def test_the_rule_comes_first_and_each_variant_changes_one_thing():
    lists = case.shortlists(PLAYERS)
    assert len(lists) == 4 + len(case.STRENGTHS)
    assert lists[0] == ["Both sides", "First", "Second"]
    # Losses and progressive passes put the second before the first: (5 x 7 + 2) / 7 against 6.
    assert lists[1] == ["Both sides", "Second", "First"]
    assert lists[2] == ["First", "Second", "Third"]


def test_players_level_with_the_last_place_are_all_kept():
    level = player("Level", "Below", 11, 1.0, 7, losses=9)
    assert case.shortlists([*PLAYERS, level])[0] == ["Both sides", "First", "Second", "Level"]


def test_figures_are_written_as_on_the_page():
    assert case.french(3474.47) == "3 474"
    assert case.french(0.0743, 2) == "0,07"
    assert [case.place(rank) for rank in (1, 2)] == ["1er", "2e"]
    assert case.median([1, 2, 4, 9]) == 3


def test_a_wrong_figure_on_the_page_is_named(monkeypatch):
    monkeypatch.setattr(case, "numbers", lambda folder: {"a": "3 474", "b": "6e"})
    monkeypatch.setattr(case, "full_backs", lambda folder: PLAYERS)
    drawing = "".join(f'<line x1="{x}%"/>' for x in case.ticks(PLAYERS, "pressures"))
    page = '<b data-n="a">3&nbsp;474</b><td class="x" data-n="b">7e</td><i data-n="c">1</i>'
    page += f'<svg data-ticks="pressures" height="26">{drawing}</svg>'
    count, wrong = case.check_page(None, page)
    assert count == 4
    assert [line.split(":")[0] for line in wrong] == ["b", "c"]
    assert len(case.check_page(None, page.replace('x1="98.50%"', 'x1="50.00%"'))[1]) == 3
