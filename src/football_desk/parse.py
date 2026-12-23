"""Turn the three source files of one match into rows for each table."""

from football_desk.positions import FAMILY_OF
from football_desk.presence import Clock, card_of, read_presence, seconds

# Nested object of the source that carries the outcome and sub-type of an event.
DETAIL_KEYS = (
    "pass",
    "shot",
    "carry",
    "dribble",
    "duel",
    "interception",
    "goalkeeper",
    "clearance",
    "ball_receipt",
    "50_50",
    "miscontrol",
    "foul_committed",
    "substitution",
)


def name_of(value: dict | None) -> str | None:
    return value["name"] if value else None


def point(location: list | None) -> tuple[float | None, float | None]:
    return (location[0], location[1]) if location else (None, None)


def event_row(match_id: int, event: dict, clock: Clock) -> dict:
    detail = next((event[key] for key in DETAIL_KEYS if key in event), {})
    x, y = point(event.get("location"))
    end_x, end_y = point(detail.get("end_location"))
    return {
        "event_id": event["id"],
        "match_id": match_id,
        "event_index": event["index"],
        "period": event["period"],
        "elapsed": clock.of(event),
        "minute": event["minute"],
        "second": event["second"],
        "possession": event["possession"],
        "possession_team_id": event["possession_team"]["id"],
        "team_id": event["team"]["id"],
        "player_id": event.get("player", {}).get("id"),
        "position": name_of(event.get("position")),
        "type": event["type"]["name"].rstrip("*"),
        "sub_type": name_of(detail.get("type")),
        "outcome": name_of(detail.get("outcome")),
        "play_pattern": event["play_pattern"]["name"],
        "x": x,
        "y": y,
        "end_x": end_x,
        "end_y": end_y,
        "under_pressure": event.get("under_pressure", False),
        "aerial_won": detail.get("aerial_won", False),
        "card": card_of(event),
    }


def shot_row(match_id: int, event: dict) -> dict:
    shot = event["shot"]
    return {
        "event_id": event["id"],
        "match_id": match_id,
        "player_id": event["player"]["id"],
        "team_id": event["team"]["id"],
        "xg": shot["statsbomb_xg"],
        "shot_type": shot["type"]["name"],
        "outcome": shot["outcome"]["name"],
        "body_part": shot["body_part"]["name"],
        "key_pass_id": shot.get("key_pass_id"),
    }


def pass_row(match_id: int, event: dict) -> dict:
    details = event["pass"]
    return {
        "event_id": event["id"],
        "match_id": match_id,
        "player_id": event["player"]["id"],
        "team_id": event["team"]["id"],
        "recipient_id": details.get("recipient", {}).get("id"),
        "length": details["length"],
        "end_x": details["end_location"][0],
        "end_y": details["end_location"][1],
        "pass_type": name_of(details.get("type")),
        "outcome": name_of(details.get("outcome")) or "Complete",
        "cross": details.get("cross", False),
        "assisted_shot_id": details.get("assisted_shot_id"),
    }


def match_row(match: dict, clock: Clock) -> dict:
    return {
        "match_id": match["match_id"],
        "match_date": match["match_date"],
        "match_week": match["match_week"],
        "home_team_id": match["home_team"]["home_team_id"],
        "away_team_id": match["away_team"]["away_team_id"],
        "home_score": match["home_score"],
        "away_score": match["away_score"],
        "first_half": clock.period_length[1],
        "second_half": clock.period_length[2],
        "duration": clock.duration,
        "data_version": match["metadata"].get("data_version"),
        "source_updated": match["last_updated"][:10],
    }


def listed_seconds(positions: list[dict], clock: Clock) -> float:
    """Time on the pitch according to the line-up file, whose clock restarts at 45:00."""

    def at(period: int, label: str) -> float:
        return clock.at(period, seconds(f"00:{label}") - (2700 if period == 2 else 0))

    return sum(
        (at(p["to_period"], p["to"]) if p["to"] else clock.duration)
        - at(p["from_period"], p["from"])
        for p in positions
    )


def parse_match(match: dict, lineups: list[dict], events: list[dict]) -> dict[str, list[dict]]:
    match_id = match["match_id"]
    clock = Clock(events)
    presence = read_presence(events, clock)
    ids = {"match_id": match_id}
    return {
        "matches": [match_row(match, clock)],
        "teams": [
            {"team_id": match[side][f"{side}_id"], "team": match[side][f"{side}_name"]}
            for side in ("home_team", "away_team")
        ],
        "squads": [
            ids
            | {
                "team_id": team["team_id"],
                "player_id": player["player_id"],
                "player_name": player["player_name"],
                "nickname": player["player_nickname"],
                "country": name_of(player.get("country")),
                "listed_minutes": listed_seconds(player["positions"], clock) / 60,
            }
            for team in lineups
            for player in team["lineup"]
        ],
        "appearances": [
            ids
            | {
                "player_id": p.player_id,
                "team_id": p.team_id,
                "started": p.started,
                "start": p.start,
                "end": p.end,
                "exit_reason": p.exit_reason,
                "minutes": (p.end - p.start) / 60,
                "treatment_minutes": p.treatment / 60,
                "never_came_back": p.off_since is not None,
            }
            for p in presence.values()
        ],
        "stints": [
            ids
            | {
                "player_id": p.player_id,
                "team_id": p.team_id,
                "position": position,
                "family": FAMILY_OF[position],
                "start": start,
                "end": end,
                "minutes": (end - start) / 60,
            }
            for p in presence.values()
            for position, start, end in p.stints()
        ],
        "events": [event_row(match_id, event, clock) for event in events],
        "shots": [shot_row(match_id, e) for e in events if e["type"]["name"] == "Shot"],
        "passes": [pass_row(match_id, e) for e in events if e["type"]["name"] == "Pass"],
    }
