"""A sky of fourteen aircraft as a receiver hears it, over a model of an island, and the board of the hall that turns by it.

Another program, `feed_doors/sender.py`, plays the receiver on a roof: twice a second each aircraft says where it is and how fast it
goes, in the 112 bits of the frames that aircraft send, some of them spoiled on the way. The sketch starts it, tells it the time in
every frame and waits until it has sent what is due, so every run hears the same. All that stands on the table and on the board is what
came in by one `Feed`, and what the sheet shows below is that same sky taken apart: the bits of a frame, four ways to write one report,
five doors it may come through, what a reader makes of what is missing, how long a reading is good for, who else may listen, and what
it costs a drum to say so.

A second of the sketch is twenty of the sky, and after a minute the sky begins again. One flight is heard by a second mast too, which is another feed. The island, the flights and the towns' gates are
made up; the frames are as real ones are.

EDIT THESE FIRST
  feed_doors/schedule.jsonl: the board's flights, their towns and gates. The board turns as soon as the file that is made of it is saved.
  feed_doors/hearing.py, BELIEVED: how long each kind of reading is believed.
  feed_doors/flights.py, FLIGHTS: who flies where, how high and when.
  feed_doors/board.py, DRUM and FLAPS: the letters of a drum in their order, and how many cards fall in a second.
  RED: the one flight that is in the accent.
"""

import shutil
import tempfile
from pathlib import Path

from sigil import Frame, kit, on_cleanup, sketch, use_frame, use_time
from sigil.elements import rule
from sigil.feed import Feed, Message
from sigil.signals import signal

from feed_doors import ages, bits, crossing, drum, facts, listeners, missing, overview
from feed_doors.doors import Program
from feed_doors.drawing import STYLESHEET
from feed_doors.flights import LAP
from feed_doors.hall import Hall, editions
from feed_doors.hearing import Sky
from feed_doors.sender import PACE
from feed_doors.stage import LARGER, LIFT

RED = 0x4B17F2                          # LQA327, which is about to land
HIDDEN = 0x4B1A03                       # LQA551, which goes behind the hills


@sketch(size=(1440, 7640), capture_at=19.3, pixel_ratio=1.75, fps=30)
def feed_doors():
    folder = Path(tempfile.mkdtemp(prefix="sky-"))
    time, now, sky = use_time(), signal(0.0), Sky()
    tally = overview.Tally(sky)

    def hear(message: Message):
        sky.hear(*message.data)
        tally.hear()

    port = Feed("udp://127.0.0.1:0", decode=tally.checked, on_message=hear, capacity=2 ** 16)
    doors = crossing.Crossing(folder)
    schedule = folder / "schedule.jsonl"
    program = Program(port.url, doors.doors() | {"schedule": {"path": str(schedule), "editions": editions()}})
    on_cleanup(lambda: shutil.rmtree(folder, ignore_errors=True))        # after the program has ended, which writes there
    doors.opened(program)

    begun = 0.0

    @use_frame
    def tell(frame: Frame):
        nonlocal begun
        if program.told < 0:            # one that is started as the sketch is saved begins with the lap that is on
            begun = LAP * (PACE * frame.time // LAP)
        now.set(PACE * frame.time - begun)
        program.tell(now(), doors.look)

    hall = Hall(sky, f"file:{schedule}")
    return kit.stage(
        overview.hero(sky, now, hall, RED),
        overview.key(),
        overview.summary(port, sky, hall, tally, now, 'def hear(message: Message):\n    sky.hear(*message.data)\n    tally.hear()\n\nport = Feed("udp://127.0.0.1:0",\n            decode=tally.checked,\n            on_message=hear)'),
        kit.section("One message, opened", *bits.section(sky, now, time, RED), index=1,
                    note="A frame has 112 bits and takes 112 microseconds. This is the newest of LQA327."),
        kit.section("The same facts, four ways", *facts.section(sky, now, RED), index=2, note="One report of LQA327, by the byte."),
        kit.section("Any door, any encoding", *crossing.section(doors, hall, port, sky, now), index=3,
                    note="KTA377 goes once round its hold, and is sent through each of the five doors in each of the four ways. Above is its way, below it its height over the time. In red: a cross for a report that was lost, a dot for one with an old value."),
        kit.section("Something is missing", *missing.section(folder, time), index=4,
                    note="Nine messages of one landing, seven times. What is wrong with the sixth, three readers take in three ways."),
        ages.section(sky, now, HIDDEN),
        kit.section("One feed, three who hear it", *listeners.section(port), index=6, note="All of them hear the frames of the roof, and each keeps one height."),
        kit.section("A drum has one way round", *drum.section(), index=7, note="It turns forward only, so one minute less costs nearly a whole round of cards."),
        title="A sky by five doors",
        subtitle=f"What a receiver hears of fourteen aircraft, twenty times as fast as it is. A model is {round(LARGER, -1):.0f} times life size, and heights are {LIFT:g} times as high.",
        footer="Not shown: messages that come late, twice or out of order, which a feed hands on as they are, and what is sent back. The reports of section 3 are sent without a trail.",
        stylesheet=[*STYLESHEET, rule(".content", gap=30)],
    )
