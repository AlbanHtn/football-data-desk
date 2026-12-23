import made_up_match as made_up
import pytest

from football_desk.presence import Clock, read_presence


@pytest.fixture
def presence():
    events = made_up.events()
    return read_presence(events, Clock(events))


def minutes(player):
    return (player.end - player.start) / 60


def test_stoppage_time_counts_as_played(presence):
    assert minutes(presence[101]) == 95


def test_substitution_splits_the_match_between_two_players(presence):
    assert minutes(presence[109]) == 60
    assert minutes(presence[112]) == 35
    assert presence[112].stints() == [("Right Wing", 60 * 60, 95 * 60)]


def test_sent_off_player_stops_at_the_card_even_if_listed_later(presence):
    assert minutes(presence[206]) == 75
    assert presence[206].exit_reason == "sent_off"
    assert [position for position, _, _ in presence[206].stints()] == ["Center Defensive Midfield"]


def test_tactical_shift_opens_a_new_spell_only_when_the_position_changes(presence):
    assert presence[209].stints() == [
        ("Right Wing", 0, 77 * 60),
        ("Right Midfield", 77 * 60, 95 * 60),
    ]
    assert len(presence[210].stints()) == 1


@pytest.mark.parametrize(("returns", "expected"), [(False, 80), (True, 95)])
def test_a_permanent_exit_only_holds_if_the_player_stays_off(returns, expected):
    script = made_up.Script()
    script.events = made_up.events()
    script.add("Player Off", 2, "33:00", made_up.AWAY, 205, player_off={"permanent": True})
    if returns:
        script.add("Player On", 2, "34:00", made_up.AWAY, 205)
    player = read_presence(script.events, Clock(script.events))[205]
    assert minutes(player) == expected
    assert player.treatment == (60 if returns else 0)
