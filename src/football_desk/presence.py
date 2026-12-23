"""Who is on the pitch, when, and at which position, read from the event stream.

The line-up files keep a sent-off player on the pitch until the final whistle, so they
are only used as a cross-check.
"""

from collections import defaultdict
from dataclasses import dataclass, field

SENDING_OFF_CARDS = {"Red Card", "Second Yellow"}


def seconds(timestamp: str) -> float:
    hours, minutes, rest = timestamp.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(rest)


class Clock:
    """Played time since kick-off, stoppage time included."""

    def __init__(self, events: list[dict]):
        self.period_length: dict[int, float] = defaultdict(float)
        for event in events:
            if event["type"]["name"] == "Half End":
                period = event["period"]
                self.period_length[period] = max(
                    self.period_length[period], seconds(event["timestamp"])
                )

    @property
    def duration(self) -> float:
        return sum(self.period_length.values())

    def at(self, period: int, within_period: float) -> float:
        before = sum(length for p, length in self.period_length.items() if p < period)
        return before + within_period

    def of(self, event: dict) -> float:
        return self.at(event["period"], seconds(event["timestamp"]))


@dataclass
class Presence:
    player_id: int
    team_id: int
    started: bool
    start: float
    end: float
    exit_reason: str = "final_whistle"
    off_since: float | None = None
    treatment: float = 0.0
    positions: list[tuple[float, str]] = field(default_factory=list)

    def leave(self, time: float, reason: str) -> None:
        if time < self.end:
            self.end = time
            self.exit_reason = reason
        self.come_back(time)

    def come_back(self, time: float) -> None:
        if self.off_since is not None:
            self.treatment += time - self.off_since
            self.off_since = None

    def stints(self) -> list[tuple[str, float, float]]:
        """Consecutive spells at one position, clipped to the time on the pitch."""
        spells: list[tuple[str, float, float]] = []
        limits = [time for time, _ in self.positions[1:]] + [self.end]
        for (start, position), end in zip(self.positions, limits, strict=True):
            end = min(end, self.end)
            if end <= start:
                continue
            if spells and spells[-1][0] == position:
                spells[-1] = (position, spells[-1][1], end)
            else:
                spells.append((position, start, end))
        return spells


def card_of(event: dict) -> str | None:
    for key in ("foul_committed", "bad_behaviour"):
        card = event.get(key, {}).get("card")
        if card:
            return card["name"]
    return None


def read_presence(events: list[dict], clock: Clock) -> dict[int, Presence]:
    on_pitch: dict[int, Presence] = {}
    for event in sorted(events, key=lambda e: e["index"]):
        kind, time = event["type"]["name"], clock.of(event)
        if kind in ("Starting XI", "Tactical Shift"):
            for entry in event["tactics"]["lineup"]:
                player_id, position = entry["player"]["id"], entry["position"]["name"]
                if kind == "Starting XI":
                    on_pitch[player_id] = Presence(
                        player_id, event["team"]["id"], True, 0.0, clock.duration
                    )
                if player_id in on_pitch:
                    on_pitch[player_id].positions.append((time, position))
        elif kind == "Substitution":
            on_pitch[event["player"]["id"]].leave(time, "substituted")
            player_id = event["substitution"]["replacement"]["id"]
            on_pitch[player_id] = Presence(
                player_id, event["team"]["id"], False, time, clock.duration
            )
            on_pitch[player_id].positions.append((time, event["position"]["name"]))
        elif kind == "Player Off":
            player = on_pitch[event["player"]["id"]]
            if event.get("player_off", {}).get("permanent"):
                player.leave(time, "injured_not_replaced")
            else:
                player.off_since = time
        elif kind == "Player On":
            player = on_pitch[event["player"]["id"]]
            if player.exit_reason == "injured_not_replaced":
                # An exit flagged as permanent can still be followed by a return.
                player.off_since = player.end
                player.end, player.exit_reason = clock.duration, "final_whistle"
            player.come_back(time)
        elif card_of(event) in SENDING_OFF_CARDS and event["player"]["id"] in on_pitch:
            on_pitch[event["player"]["id"]].leave(time, "sent_off")
    return on_pitch
