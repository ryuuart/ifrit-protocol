"""The wall as it is seen: one element that is given what the wall knows, and draws that and nothing else.

`console(shown)` follows a live value of a `Wall`. It keeps nothing of its own and asks for no time but the wall's, so
the same function draws what is live, what was, and what would stand if one word were another.

What is normal is grey. Red, amber and white are the three grades of an alarm, each with a shape, and cyan is what a
hand did. What flashes is what nobody has acknowledged, all of it by one clock.

EDIT THESE FIRST
  WIDE, HIGH: the size it is laid out in. GAP is what is between its columns.
  ALARMS_SHOWN, ROWS_SHOWN, STEP: how many of each there is room for, and from one row to the next.
  LIT: seconds that a new row is lit at its edge.
"""

from collections.abc import Callable
from functools import partial
from math import log10
from typing import Any

from sigil import Graphics, filters
from sigil.elements import Element, box, canvas, row, rule, text
from sigil.motion import clamp
from sigil.signals import Readable, computed, each, signal, when
from wardnet_live.network import WARDS
from wardnet_live.perimeter import LEFT, PLAN_HIGH, plan
from wardnet_live.signs import AMBER, BONE, CYAN, DIM, EDGE, GRADES, GROUND, LINE, MONO, PANEL, STEEL, age, clock, flash, mark
from wardnet_live.wall import (ACKNOWLEDGED, LADDER, RETURNED, SHELVED, SPAN, UNACKNOWLEDGED, Alarm, Wall, spoken_of, wants_a_hand)

WIDE, HIGH, GAP = 1360, 1040, 36
LINES_HIGH = 290
ALARMS_SHOWN, ROWS_SHOWN, STEP = 8, 18, 17
UNREAD_SHOWN, NUMBERS_SHOWN = 5, 7
SUMS = ("heard", "heard", 62), ("missing", "never came", 84), ("disordered", "out of order", 96), ("twice", "twice", 48)
LIT = 0.6
STILL_CALM = "Nothing wants a hand"

SHEET = [
    rule(":root", width=WIDE, height=HIGH, flex_shrink=0, position="relative", overflow="hidden", background=GROUND, color=STEEL,
         font_family=MONO, font_size=11.5, line_height=1, letter_spacing=0.3, padding=(18, 22), gap=14, align_items="stretch"),
    rule(".line", flex_direction="row", align_items="center", gap=14, white_space="nowrap"),
    rule(".name", font_size=20, letter_spacing=6, color=BONE),
    rule(".clock", font_size=20, color=BONE, font_variant_numeric="tabular-nums"),
    rule(".band", height=98, padding=(0, 22), gap=22, background=PANEL, border=(1, "solid", LINE), align_items="center"),
    rule(".first", font_size=40, letter_spacing=1),
    rule(".pane", gap=8),
    rule(".heads", font_size=10.5, color=DIM, justify_content="space-between"),
    rule(".row", position="absolute", left=0, width="100%", height=STEP, flex_direction="row", align_items="center", white_space="nowrap",
         transition="top 300ms cubic-bezier(0.2, 0.7, 0.2, 1)"),
    rule(".alarm", height=20, border_width=(1, 0, 0, 0), border_color=LINE),
    rule(".alarm.hot", background="#1b1410"),
    rule(".alarm.hot.gravest", background="#2a0d12"),
    rule(".slot", flex_shrink=0, padding_right=8),
    rule(".card", flex="1 1 0", height=88, padding=(10, 12), gap=6, white_space="nowrap", background=PANEL, border=(1, "solid", LINE)),
    rule(".value", font_size=21, letter_spacing=0, color=BONE),
    rule(".glass", position="absolute", inset=0,
         background="repeating-linear-gradient(to bottom, rgb(0 0 0 / 0.16) 0 1px, transparent 1px 3px)"),
]


# The twelve lines.

def lines_of(pen: Graphics, wall: Wall) -> None:
    """Every ward over the last seconds, by when things were made. A line that ends is a ward that says nothing."""
    now, left, right, head = wall.now, 34, pen.width - 176, 16
    tall = (pen.height - head) / len(WARDS)

    def across(made: float) -> float:
        return right - (now - made) / SPAN * (right - left)

    pen.text_style(MONO, 10)
    pen.no_stroke()
    for second in range(int(now - SPAN) + 1, int(now) + 1):
        if second >= 0 and second % 5 == 0:
            pen.fill(LINE)
            pen.rect(across(second), head, 1, pen.height - head)
            pen.fill(DIM)
            if now - second > 1.2:              # nearer, it would stand in the next column
                pen.text(clock(second)[:-2], across(second) + 4, 9)
    pen.fill(DIM)
    pen.text_align("right")
    for name, x in (("strain", right + 52), ("jitter", right + 108), ("heard", pen.width)):
        pen.text(name, x, 9)
    for place, ward in enumerate(WARDS):
        top, foot = head + place * tall, head + (place + 1) * tall - 3
        gauge, beat, stream = (part.get(key) for part, key in (
            (wall.gauges, (ward, "strain")), (wall.beats, ward), (wall.streams, (ward, "gauge"))))
        pen.no_stroke()
        pen.fill(LINE)
        pen.rect(0, foot + 2, pen.width, 1)
        silent = beat is not None and beat.is_silent
        pen.text_align("left")
        pen.fill(AMBER if silent else STEEL)
        pen.text(ward[-2:], 0, foot - 3)
        if beat is None or gauge is None:
            pen.text("not heard of yet", left, foot - 3)
            continue
        if silent:
            ends = max(left, across(max(beat.made, gauge.made)))
            pen.fill("#2b2214")
            pen.rect(ends, top + 2, right - ends, tall - 3)
            pen.fill(AMBER)
            pen.rect(ends, top + 2, 1.5, tall - 3)

        stretches = [[]]
        for made, _, value in gauge.trace:
            if stretches[-1] and made - stretches[-1][-1][0] > 0.35:
                stretches.append([])
            stretches[-1].append((made, value))
        pen.no_fill()
        pen.stroke_width(1.1)
        for stretch in stretches:
            pen.stroke(DIM if silent else STEEL)
            points = [(across(made), foot - 9 * value / 40) for made, value in stretch if across(made) >= left]
            if len(points) > 1:
                pen.polygon(points, closed=False)
        pen.stroke_width(1)
        for made, arrived in beat.marks:
            x, y = across(made), top + 5
            if x < left:
                continue
            if arrived is None:
                pen.no_fill()
                pen.stroke(BONE)
                pen.circle(x, y, 2.6)
                continue
            pen.no_stroke()
            pen.fill(BONE)
            pen.rect(x - 0.6, y - 2.5, 1.2, 5)
            if arrived - made > 0.3:
                pen.rect(x, y - 0.5, across(arrived) - x, 1)
                pen.circle(across(arrived), y, 1.8)
        pen.no_stroke()
        pen.text_align("right")
        pen.fill(DIM if silent else BONE)
        pen.text(f"{gauge.value:.0f}", right + 52, foot - 3)
        jitter = 1000 * stream.jitter if stream else 0
        if not silent:
            pen.fill(DIM if jitter < 20 else BONE)
            pen.text(f"{jitter:.0f} ms", right + 108, foot - 3)
        pen.fill(AMBER if silent else DIM)
        pen.text(f"as of {clock(beat.made)}" if silent else age(now - beat.made), pen.width, foot - 3)
        pen.text_align("left")


def ladder(pen: Graphics, wall: Wall, one: Alarm | None) -> None:
    """Who has been told, a step each, and how far time has gone to the next."""
    if one is None or one.state not in (UNACKNOWLEDGED, RETURNED):
        return
    waited = wall.now - one.noticed
    pen.no_stroke()
    for step, (_, due) in enumerate(LADDER):
        begins = LADDER[step - 1][1] if step else 0
        share = 1 if step < one.told else clamp((waited - begins) / (due - begins)) if step == one.told else 0
        x, high = step * 15, 4 + 3 * step
        pen.fill(EDGE)
        pen.rect(x, 13 - high, 13, high)
        pen.fill(BONE if step < one.told else STEEL)
        pen.rect(x, 13 - high, 13 * share, high)


def in_words(wall: Wall, one: Alarm) -> str:
    return f"shelved {age(max(0, one.until - wall.now))}" if one.state == SHELVED else one.state


def doors_of(pen: Graphics, wall: Wall) -> None:
    """How much comes through each door, by tens: a bar is as long as the figures of its messages a second."""
    pen.text_style(MONO, 10.5)
    pen.no_stroke()
    for place, (name, tally) in enumerate(sorted(wall.doors.items())):
        x, rate = place * 108, tally.rate * 2.718 ** (-2 * max(0, wall.now - tally.newest))
        pen.fill(STEEL if wall.now - tally.newest < 5 else DIM)
        pen.text(name.lower(), x, 9)
        pen.fill(LINE)
        pen.rect(x, 15, 92, 3)
        pen.fill(BONE)
        pen.rect(x, 15, 92 * clamp(log10(1 + rate) / 3.5), 3)


def cell(words, **declared) -> Element:
    """Words that keep to their column, whatever a stranger sends."""
    return text(words, **{"classes": "slot", "max_lines": 1, "text_overflow": "ellipsis", **declared})


def part(shown: Readable[Wall], draw: Callable[[Graphics, Wall], None], **declared) -> Element:
    return canvas(lambda pen: draw(pen, shown()), **declared)


def console(shown: Readable[Wall], mode: Readable[str] | str = "LIVE", press: Callable[[dict], Any] | None = None) -> Element:
    """The wall. `press` is given the message that a hand at it sends, which is one like any other."""
    of = lambda function: computed(lambda: function(shown()))

    def say(what, **declared):
        return text(of(what), **declared)

    # The band: the gravest alarm that stands, whoever has seen it.
    def gravest(wall: Wall) -> tuple | None:
        standing = wall.alarms.standing
        keys = [key for key in spoken_of(wall.alarms) if standing[key].state != SHELVED]
        return min(keys, key=lambda key: (standing[key].priority, standing[key].raised) if wall.alarms.first_out else 0, default=None)

    first = of(lambda wall: wall.alarms.standing.get(gravest(wall)))

    def seen(wall: Wall) -> str:
        one = first()
        if one is None:
            answering = sum(not beat.is_silent for beat in wall.beats.values())
            return f"{answering} of {len(WARDS)} wards answer" if wall.beats else "nothing has arrived at any door"
        if one.state == ACKNOWLEDGED:
            return f"seen by {one.by} after {age(one.acted - one.raised)} · its cause still stands"
        return f"nobody has seen it · {LADDER[one.told - 1][0]} was told" + (" · its cause has gone" * (one.state == RETURNED))

    def followed() -> str:
        one = first()
        many = sum(many for _, many in one.followed) if one else 0
        return f"+{many} that followed" if many else ""

    band = row(
        canvas(lambda pen: first() and mark(pen, first(), 30, 32, 50, shown().now), width=60, height=60, flex_shrink=0),
        box(cell(computed(lambda: f"{first().name} · {first().sender.upper().replace('/', ' ')}" if first() else STILL_CALM), classes="first",
                 color=computed(lambda: DIM if not first() else BONE if first().state == ACKNOWLEDGED else GRADES.get(first().priority, GRADES[3])[1])),
            say(seen, color=computed(lambda: CYAN if first() and first().state == ACKNOWLEDGED else STEEL), font_size=13), gap=9, flex_grow=1, min_width=0),
        box(text(computed(lambda: age(shown().now - first().raised) if first() else ""), font_size=30, color=BONE),
            text(computed(lambda: f"since {clock(first().raised)}" if first() else ""), font_size=11), gap=9, align_items="flex-end", width=130),
        box(text(computed(followed), color=BONE, font_size=13),
            text(computed(lambda: "\n".join(f"{many:3d} {name.lower()}" for name, many in first().followed[:4]) if first() else ""),
                 white_space="pre", line_height=1.25, font_size=10.5), gap=5, width=178, flex_shrink=0),
        classes="band", filter=computed(lambda: partial(filters.glow, radius=12, strength=0.7) if first() and first().state == UNACKNOWLEDGED
                                        and flash(shown().now) else None))

    # The alarms, each known by who raised it and its name.
    listed = of(lambda wall: spoken_of(wall.alarms)[:ALARMS_SHOWN])

    def alarm_row(key, place):
        one = of(lambda wall: wall.alarms.standing.get(key))
        tell = lambda what: computed(lambda: what(one()) if one() else "")
        hot = computed(lambda: bool(one()) and one().state in (UNACKNOWLEDGED, RETURNED) and flash(shown().now))
        gravest = computed(lambda: bool(one()) and one().priority == 1)
        return row(
            canvas(lambda pen: one() and mark(pen, one(), 9, 10, 11, shown().now), width=24, height=19),
            cell(tell(lambda one: one.name + (f"  ×{one.count}" if one.count > 1 else "")), width=184,
                 color=computed(lambda: GRADES.get(one().priority, GRADES[3])[1] if one() and one().state in (UNACKNOWLEDGED, RETURNED) else STEEL)),
            cell(key[0], width=88, color=BONE),
            cell(tell(lambda one: in_words(shown(), one)), width=142,
                 color=computed(lambda: CYAN if one() and one().state in (ACKNOWLEDGED, SHELVED) else BONE)),
            cell(tell(lambda one: one.by or LADDER[one.told - 1][0]), width=116,
                 color=computed(lambda: CYAN if one() and one().by else STEEL)),
            canvas(lambda pen: ladder(pen, shown(), one()), width=56, height=16),
            cell(tell(lambda one: age(shown().now - one.raised)), margin_left="auto", padding_right=0, color=BONE),
            classes=["row", "alarm", {"hot": hot, "gravest": gravest}], top=computed(lambda: 20 * place()),
            on_click=lambda: press and press({"kind": "ack", "of": " ".join(key), "by": "a hand at the wall"}))

    under = of(lambda wall: len(wall.alarms.standing) - len(spoken_of(wall.alarms)))
    waiting = of(lambda wall: wants_a_hand(wall.alarms))

    # The log. The wheel holds it at the row it stands at.
    held = signal(None)

    @computed
    def window() -> tuple:
        keys = [each.key for each in shown().rows]
        end = keys.index(held()) + 1 if held() in keys else len(keys)
        return tuple(keys[max(0, end - ROWS_SHOWN):end])

    def newer() -> int:
        keys = [each.key for each in shown().rows]
        return len(keys) - 1 - keys.index(held()) if held() in keys else 0

    def turn(event):
        keys = [each.key for each in shown().rows]
        if keys:
            stands = keys.index(held()) if held() in keys else len(keys) - 1
            stands = stands + (1 if event.delta_y > 0 else -1)
            held.set(keys[max(stands, min(ROWS_SHOWN, len(keys)) - 1)] if stands < len(keys) - 1 else None)

    by_key = of(lambda wall: {each.key: each for each in wall.rows})

    def log_row(key, place):
        one = computed(lambda: by_key().get(key))
        tell = lambda what: computed(lambda: what(one()) if one() else "")

        def body(one) -> str:
            if one.count == 1:
                return one.body
            gone = len(shown().streams[one.sender, "row"].missing)
            return f"{one.count:,} like it · {gone} never came · {one.body}"

        late = lambda one: one.arrived - one.made
        is_late = computed(lambda: bool(one()) and late(one()) > 0.3)
        return row(
            box(width=3, height=13, margin_right=9, flex_shrink=0,
                background=computed(lambda: BONE if one() and shown().now - one().arrived < LIT else "transparent")),
            cell(tell(lambda one: clock(one.made)), width=76),
            cell(tell(lambda one: f"+{late(one):.2f}" if is_late() else ""), width=54, color=BONE),
            cell(tell(lambda one: one.sender), width=96, color=STEEL),
            cell(tell(lambda one: one.tag), width=58, color=computed(lambda: BONE if one() and one().tag in ("WARN", "ALARM") else DIM)),
            cell(tell(body), flex_shrink=1, min_width=0,
                 color=computed(lambda: BONE if one() and (is_late() or one().tag in ("WARN", "ALARM")) else STEEL)),
            classes="row", top=computed(lambda: STEP * place()))

    # What the numbers of each sender say, and what could not be read.
    def gaps(wall: Wall) -> list[tuple]:
        """The worst first, by doubles, so that two that are about as bad do not change places at every message."""
        return [key for key, one in sorted(wall.streams.items(), key=lambda pair: (-(len(pair[1].missing) + 5 * pair[1].twice).bit_length(), pair[0]))
                if one.missing or one.twice][:NUMBERS_SHOWN]

    def gap_row(key, place):
        one = of(lambda wall: wall.streams.get(key))
        tell = lambda name: computed(lambda: "" if not one() else f"{value if isinstance(value := getattr(one(), name), int) else len(value):,}")
        return row(cell(key[0], width=96, color=BONE), cell(key[1], width=80), row(flex_grow=1),
                   *(cell(tell(name), width=width, text_align="right", padding_right=0, color=BONE if name == "missing" else STEEL)
                     for name, _, width in SUMS), classes="row", top=computed(lambda: STEP * place()))

    def unread_row(item, place):
        heard, door, unread = item
        return row(box(row(cell(clock(heard), width=70), cell(door.lower(), width=84), cell(unread.why, color=BONE, flex_shrink=1)),
                       cell(unread.shown, color=DIM, font_size=10, padding_left=70), gap=4, min_width=0),
                   classes="row", height=1.9 * STEP, top=computed(lambda: 1.9 * STEP * place() + 3))

    # What is known of the rest, each as of when it was made.
    def card_of(title: str):
        card = of(lambda wall: wall.cards.get(title))
        silent = computed(lambda: bool(card()) and card().sender in shown().beats and shown().beats[card().sender].is_silent)
        return box(text(title, font_size=10.5),
                   cell(computed(lambda: card().value if card() else ""), classes="value", color=computed(lambda: STEEL if silent() else BONE)),
                   cell(computed(lambda: card().note if card() else ""), font_size=10.5),
                   text(computed(lambda: f"as of {clock(card().made)}" if card() else ""), font_size=10.5,
                        color=computed(lambda: AMBER if silent() else DIM)),
                   classes="card")

    load = of(lambda wall: wall.gauges.get(("node/07", "load")))

    def load_drawn(pen: Graphics):
        pen.no_stroke()
        pen.fill(LINE)
        pen.rect(0, 0, pen.width, 5)
        if load():
            pen.fill(STEEL)
            pen.rect(0, 0, pen.width * load().value, 5)
            pen.fill(BONE)
            pen.rect(pen.width * load().highest - 1, -3, 2, 11)

    def heads(*names, **declared):
        return row(*names, classes="heads", **declared)

    is_replay = computed(lambda: (mode if isinstance(mode, str) else mode()) != "LIVE")
    return box(
        row(text("WARDNET", classes="name"), text(mode, color=computed(lambda: BONE if is_replay() else STEEL)),
            part(shown, doors_of, width=440, height=20, margin_left=20),
            say(lambda wall: f"behind by {1000 * (wall.now - load().made):.0f} ms" if load() else "", margin_left="auto"),
            say(lambda wall: clock(wall.now), classes="clock"), classes="line", height=22),
        band,
        row(
            box(heads(text("PERIMETER"), say(lambda wall: f"{sum(not beat.is_silent for beat in wall.beats.values())} of {len(WARDS)} answer")),
                part(shown, plan, height=PLAN_HIGH), row(
                    card_of("GUARD"), card_of("GATE"), card_of("BATTERY"),
                    box(text("LOAD", font_size=10.5), text(computed(lambda: f"{load().value:.0%}" if load() else ""), classes="value"),
                        canvas(load_drawn, height=10),
                        text(computed(lambda: f"{load().highest:.0%} at {clock(load().highest_at)}" if load() else ""), font_size=10.5, color=DIM),
                        classes="card"), gap=8), classes="pane", width=LEFT, flex_shrink=0),
            box(heads(text("TWELVE LINES"), text("by when it was made, not by when it came")), part(shown, lines_of, height=LINES_HIGH),
                heads(text("ALARMS"), text(computed(lambda: f"{waiting()} want a hand" + (f" · {under()} more under the first" if under() else ""))),
                      margin_top=10),
                box(each(listed, alarm_row, fallback=lambda: text("none stands", classes="row", color=DIM)),
                    position="relative", height=20 * ALARMS_SHOWN),
                classes="pane", flex_grow=1, min_width=0),
            gap=GAP, align_items="stretch"),
        row(box(heads(text("LOG"), text(computed(lambda: f"held · {newer()} newer below" if newer() else "in the order things were made"),
                                    color=computed(lambda: CYAN if newer() else DIM))),
            box(each(window, log_row, fallback=lambda: text("nothing yet", classes="row", color=DIM, top=3)),
                position="relative", height=STEP * ROWS_SHOWN, overflow="hidden", on_wheel=turn, border_width=(1, 0, 0, 0), border_color=LINE),
            classes="pane", width=700, flex_shrink=0),
            box(heads(text("NUMBERS THAT DO NOT ADD UP"), row(cell(said, width=width, text_align="right", padding_right=0) for _, said, width in SUMS)),
                box(each(of(gaps), gap_row, fallback=lambda: text("none so far", classes="row", color=DIM, top=3)),
                    position="relative", height=STEP * NUMBERS_SHOWN, border_width=(1, 0, 0, 0), border_color=LINE),
                heads(text("NOT READ"), say(lambda wall: f"{wall.unread_count} of {sum(tally.count for tally in wall.doors.values()):,}"), margin_top=8),
                box(each(of(lambda wall: wall.unread[:UNREAD_SHOWN]), unread_row, fallback=lambda: text("none so far", classes="row", color=DIM, top=3)),
                    position="relative", height=STEP * UNREAD_SHOWN * 1.9, border_width=(1, 0, 0, 0), border_color=LINE),
                classes="pane", flex_grow=1, min_width=0), gap=GAP),
        when(is_replay, lambda: box(position="absolute", inset=0, border=(5, "solid", STEEL), opacity=0.8)),
        box(classes="glass"),
        stylesheet=SHEET)
