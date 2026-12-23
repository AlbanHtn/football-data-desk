"""A tiny invented match: 2-1, one substitution, one shift, one sending-off, one own goal."""

HOME, AWAY = 1, 2
SHAPE = [
    "Goalkeeper",
    "Right Back",
    "Right Center Back",
    "Left Center Back",
    "Left Back",
    "Center Defensive Midfield",
    "Right Center Midfield",
    "Left Center Midfield",
    "Right Wing",
    "Center Forward",
    "Left Wing",
]


def named(identifier, name):
    return {"id": identifier, "name": name}


def lineup(team, moved=None):
    moved = moved or {}
    return [
        {
            "player": named(team * 100 + i, f"P{team * 100 + i}"),
            "position": named(i, moved.get(team * 100 + i, position)),
        }
        for i, position in enumerate(SHAPE, start=1)
    ]


class Script:
    def __init__(self):
        self.events = []

    def add(self, kind, period, clock, team, player=None, position="Center Forward", **extra):
        index = len(self.events) + 1
        minute, second = (int(part) for part in clock.split(":"))
        event = {
            "id": f"e{index}",
            "index": index,
            "period": period,
            "timestamp": f"00:{clock}.000",
            "minute": minute + (45 if period == 2 else 0),
            "second": second,
            "type": named(0, kind),
            "possession": 1,
            "possession_team": named(team, f"T{team}"),
            "play_pattern": named(1, "Regular Play"),
            "team": named(team, f"T{team}"),
            **extra,
        }
        if player:
            event |= {"player": named(player, f"P{player}"), "position": named(0, position)}
        self.events.append(event)
        return event["id"]


def goal(xg):
    return {
        "shot": {
            "statsbomb_xg": xg,
            "type": named(87, "Open Play"),
            "outcome": named(97, "Goal"),
            "body_part": named(40, "Right Foot"),
            "end_location": [120.0, 40.0, 0.5],
        },
        "location": [110.0, 40.0],
    }


def events():
    s = Script()
    s.add("Starting XI", 1, "00:00", HOME, tactics={"lineup": lineup(HOME)})
    s.add("Starting XI", 1, "00:00", AWAY, tactics={"lineup": lineup(AWAY)})
    backwards = {"length": 10.0, "end_location": [50.0, 40.0]}
    s.add("Pass", 1, "05:00", HOME, 107, location=[60.0, 40.0], **{"pass": backwards})
    s.add("Shot", 1, "10:00", HOME, 110, **goal(0.4))
    s.add("Own Goal Against", 1, "20:00", AWAY, 203)
    s.add("Own Goal For", 1, "20:00", HOME)
    # First half: 47 minutes. Second half: 48 minutes.
    s.add("Half End", 1, "47:00", HOME)
    s.add("Half End", 1, "47:00", AWAY)
    s.add(
        "Substitution",
        2,
        "13:00",
        HOME,
        109,
        position="Right Wing",
        substitution={"replacement": named(112, "P112"), "outcome": named(103, "Tactical")},
    )
    s.add("Shot", 2, "20:00", AWAY, 210, **goal(0.1))
    s.add(
        "Foul Committed",
        2,
        "28:00",
        AWAY,
        206,
        foul_committed={"card": named(6, "Second Yellow")},
    )
    # The source still lists the player sent off two minutes earlier.
    s.add(
        "Tactical Shift",
        2,
        "30:00",
        AWAY,
        tactics={"lineup": lineup(AWAY, {206: "Center Attacking Midfield", 209: "Right Midfield"})},
    )
    s.add("Half End", 2, "48:00", HOME)
    s.add("Half End", 2, "48:00", AWAY)
    return s.events


def spell(position, start, end=None, start_period=1, end_period=None):
    return {
        "position": position,
        "from": start,
        "to": end,
        "from_period": start_period,
        "to_period": end_period,
    }


def squad(team):
    players = [(entry["player"], [spell("x", "00:00")]) for entry in lineup(team)]
    if team == HOME:
        players[8] = (players[8][0], [spell("x", "00:00", "58:00", 1, 2)])
        players.append((named(112, "P112"), [spell("x", "58:00", None, 2)]))
    return {
        "team_id": team,
        "team_name": f"T{team}",
        "lineup": [
            {
                "player_id": player["id"],
                "player_name": player["name"],
                "player_nickname": None,
                "country": named(1, "Nowhere"),
                "positions": positions,
            }
            for player, positions in players
        ],
    }


def lineups():
    return [squad(HOME), squad(AWAY)]


def match():
    return {
        "match_id": 1,
        "match_date": "2016-02-27",
        "match_week": 27,
        "home_team": {"home_team_id": HOME, "home_team_name": "T1"},
        "away_team": {"away_team_id": AWAY, "away_team_name": "T2"},
        "home_score": 2,
        "away_score": 1,
        "metadata": {},
        "last_updated": "2023-08-05T00:00:00",
    }
