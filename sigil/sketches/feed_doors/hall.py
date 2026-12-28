"""The hall: the rows of the board by the schedule and by what is heard, and the drums that turn to show them."""

import json
from pathlib import Path

from sigil import Frame, use_frame
from sigil.feed import Feed, Message
from sigil.signals import signal

from feed_doors.board import Drums, line
from feed_doors.hearing import Sky

SCHEDULE = Path(__file__).with_name("schedule.jsonl")
SAVED = 240                             # when the schedule is saved again, in seconds of the sky
LIT, DARK = (1.0, 0.72, 0.25), (0.20, 0.185, 0.165)     # a row's lamp while what it says of its flight is believed, and while it is not


class Hall:
    """A board that says for each flight of the schedule what the sky says of it, and turns a card only where a word is another."""

    def __init__(self, sky: Sky, schedule: str, rows: int = 8) -> None:
        self.sky, self.rows, self.drums = sky, {}, Drums(rows)
        self.moved, self.lamps = signal(0), signal([DARK] * rows)
        self.words = [""] * rows

        def hear(message: Message) -> None:
            self.rows[message.data["flight"]] = message.data

        self.file = Feed(schedule, decode=json.loads, on_message=hear)

        @use_frame
        def follow(frame: Frame) -> None:
            self.write()
            before = self.drums.turned
            self.drums.turn(frame.delta)
            if self.drums.turned != before or (self.drums.at % 1).any():
                self.moved.set(self.moved() + 1)

    def write(self) -> None:
        named = {one.name: one for one in self.sky.aircraft.values()}
        lamps = []
        for row, (flight, said) in enumerate([*self.rows.items()][:len(self.words)]):
            one = named.get(flight)
            words = line(said["time"], f"{flight[:3]} {flight[3:]}", said["from"].upper(), str(said["gate"]), one.status(self.sky.now) if one else "")
            lamps.append(LIT if one and (one.landed or one.timed(self.sky.now)) else DARK)
            if words != self.words[row]:
                self.words[row] = words
                self.drums.write(row, words)
        self.lamps.set(lamps + [DARK] * (len(self.words) - len(lamps)))


def editions() -> dict[float, str]:
    """The schedule as it is at first, and as it is saved again: one gate is another, and a flight that never left is struck out."""
    first = SCHEDULE.read_text(encoding="utf-8")
    kept = [line for line in first.splitlines(keepends=True) if '"NOV511"' not in line]
    return {0: first, SAVED: "".join(kept).replace('"gate": 16', '"gate": 21')}
