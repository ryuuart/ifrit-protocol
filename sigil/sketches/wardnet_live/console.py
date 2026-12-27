"""The wall as it is seen: one element that is given what the wall knows, and draws that and nothing else.

`console(shown)` follows a live value of a `Wall`. It keeps nothing of its own and asks for no time but the wall's, so
the same function draws what is live, what was, and what would stand if one word were another. Its two lists are functions
too: `alone(alarm_list(shown, rows=6))` is one of them by itself.

The largest line is of what somebody has to act on. What was seen already stands beside it, smaller, however grave.

EDIT THESE FIRST
  WIDE, HIGH: the size it is laid out in. GAP is what is between its columns.
  ALARMS_SHOWN, ROWS_SHOWN, UNREAD_SHOWN, NUMBERS_SHOWN: how many of each there is room for.
  ALARM_STEP, ROW_STEP, STEP: from one alarm to the next, from one row of the log, and from one line of the rest.
  LIT: seconds that a new row is lit at its edge.
"""

from collections.abc import Callable
from functools import partial
from math import exp, log10
from typing import Any

from sigil import Graphics, filters
from sigil.elements import Element, box, canvas, row, rule, text
from sigil.motion import clamp
from sigil.signals import Readable, access, computed, each, signal, when
from wardnet_live.network import WARDS
from wardnet_live.perimeter import LEFT, PLAN_HIGH, SLOWED, plan
from wardnet_live.signs import AMBER, BONE, CYAN, DIM, EDGE, GRADES, GROUND, LINE, MONO, PANEL, STEEL, age, clock, flash, mark
from wardnet_live.wall import (ACKNOWLEDGED, LADDER, NOTHING, RETURNED, SHELVED, SILENT, SPAN, UNACKNOWLEDGED, Alarm, Wall, is_forsaken, spoken_of,
                               wants_a_hand)

WIDE, HIGH, GAP = 1360, 1156, 36
LINES_HIGH = 300
ALARMS_SHOWN, ALARM_STEP = 9, 23
ROWS_SHOWN, ROW_STEP = 16, 21
UNREAD_SHOWN, NUMBERS_SHOWN, STEP = 4, 7, 20
SUMS = ("heard", "heard", 60), ("missing", "never came", 92), ("disordered", "out of order", 106), ("twice", "twice", 50)
LIT = 0.6
STILL_CALM = "Nothing wants a hand"

SHEET = [
    rule(".wall, .alone", background=GROUND, color=STEEL, font_family=MONO, font_size=13, line_height=1, letter_spacing=0.3, align_items="stretch"),
    rule(".wall", width=WIDE, height=HIGH, flex_shrink=0, position="relative", overflow="hidden", padding=(18, 22), gap=15),
    rule(".alone", padding=(14, 14, 12, 14)),
    rule(".line", flex_direction="row", align_items="center", gap=14, white_space="nowrap"),
    rule(".name", font_size=20, letter_spacing=6, color=BONE),
    rule(".clock", font_size=20, color=BONE, font_variant_numeric="tabular-nums"),
    rule(".band", height=116, padding=(0, 22), gap=22, background=PANEL, border=(1, "solid", LINE), align_items="center"),
    rule(".first", font_size=40, line_height="46px", letter_spacing=1),
    rule(".pane", gap=9),
    rule(".heads", font_size=12, color=DIM, justify_content="space-between"),
    rule(".row", position="absolute", left=0, width="100%", height=STEP, flex_direction="row", align_items="center", white_space="nowrap",
         transition="top 300ms cubic-bezier(0.2, 0.7, 0.2, 1)"),
    rule(".list", position="relative", overflow="hidden", border_width=(1, 0, 0, 0), border_color=LINE),
    rule(".alarm", height=ALARM_STEP, border_width=(1, 0, 0, 0), border_color=LINE),
    rule(".alarm.hot", background="#1b1410"),
    rule(".alarm.hot.gravest", background="#2a0d12"),
    rule(".slot", flex_shrink=0, padding_right=8),
    rule(".card", flex="1 1 0", height=104, padding=(11, 12), gap=7, font_size=12, white_space="nowrap", background=PANEL, border=(1, "solid", LINE)),
    rule(".value", font_size=21, letter_spacing=0, color=BONE),
]


# The twelve lines.

def lines_of(pen: Graphics, wall: Wall) -> None:
    """Every ward over the last seconds, by when things were made. A line that ends is a ward that says nothing."""
    now, left, right, head = wall.now, 34, pen.width - 188, 17
    tall = (pen.height - head) / len(WARDS)

    def across(made: float) -> float:
        return right - (now - made) / SPAN * (right - left)

    pen.text_style(MONO, 12)
    pen.no_stroke()
    for second in range(int(now - SPAN) + 1, int(now) + 1):
        if second >= 0 and second % 5 == 0:
            pen.fill(LINE)
            pen.rect(across(second), head, 1, pen.height - head)
            pen.fill(DIM)
            if now - second > 1.7:              # nearer, it would stand in the next column
                pen.text(clock(second)[:-2], across(second) + 4, 10)
    pen.fill(DIM)
    pen.text_align("right")
    for name, x in (("strain", right + 52), ("jitter", right + 112), ("heard", pen.width)):
        pen.text(name, x, 10)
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
        last = wall.heard[ward].made
        if silent:
            ends = max(left, across(last))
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
            pen.fill(STEEL if jitter < 20 else BONE)
            pen.text(f"{jitter:.0f} ms", right + 112, foot - 3)
        pen.fill(AMBER if silent else STEEL)
        pen.text(f"as of {clock(gauge.made)}" if silent else age(now - last), pen.width, foot - 3)
        pen.text_align("left")


def ladder(pen: Graphics, wall: Wall, one: Alarm | None) -> None:
    """Who has been told, a step each, and how far time has gone to the next."""
    if one is None or one.state not in (UNACKNOWLEDGED, RETURNED):
        return
    waited = wall.now - one.noticed
    pen.no_stroke()
    if is_forsaken(one, wall.now):
        pen.fill(AMBER)
        pen.rect(15 * len(LADDER), 0, 2, 13)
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
    """How many messages a second come through each door, in figures, and by a bar that is ruled at 10, 100 and 1,000."""
    pen.text_style(MONO, 12)
    pen.no_stroke()
    long = lambda rate: 132 * clamp(log10(1 + rate) / 3.5)
    for place, (name, tally) in enumerate(sorted(wall.doors.items())):
        x, rate = place * 148, tally.rate * exp(-2 * max(0, wall.now - tally.newest))
        pen.fill(STEEL)
        pen.text(name.lower(), x, 10)
        pen.text_align("right")
        pen.fill(BONE if rate >= 0.5 else DIM)
        pen.text(f"{rate:,.0f}/s", x + 132, 10)
        pen.text_align("left")
        pen.fill(LINE)
        pen.rect(x, 17, 132, 3)
        pen.fill(BONE)
        pen.rect(x, 17, long(rate), 3)
        pen.fill(DIM)
        for ten in (10, 100, 1000):
            pen.rect(x + long(ten), 15, 1, 7)


def who(one: Alarm) -> str:
    return one.sender.upper().replace("/", " ")


def grade(one: Alarm) -> str:
    return GRADES.get(one.priority, GRADES[3])[1]


def cell(words, **declared) -> Element:
    """Words that keep to their column, whatever a stranger sends."""
    return text(words, **{"classes": "slot", "max_lines": 1, "text_overflow": "ellipsis", **declared})


def part(shown: Readable[Wall], draw: Callable[[Graphics, Wall], None], **declared) -> Element:
    return canvas(lambda pen: draw(pen, shown()), **declared)


def heads(*names, **declared) -> Element:
    return row(*names, classes="heads", **declared)


# The band.

def band(shown: Readable[Wall]) -> Element:
    """What to act on, and beside it the gravest of what was seen and still stands."""
    @computed
    def seen() -> Alarm | None:
        standing = [shown().alarms.standing[key] for key in spoken_of(shown().alarms)]
        return min((one for one in standing if one.state == ACKNOWLEDGED), key=lambda one: (one.priority, one.raised), default=None)

    @computed
    def first() -> Alarm | None:
        """The first that wants a hand, and where none does the gravest there is."""
        keys = spoken_of(shown().alarms)
        one = shown().alarms.standing[keys[0]] if keys else None
        return one if one and one.state in (UNACKNOWLEDGED, RETURNED) else seen()

    wants = computed(lambda: bool(first()) and first().state in (UNACKNOWLEDGED, RETURNED))
    beside = computed(lambda: seen() if wants() else None)

    def in_a_sentence() -> str:
        wall, one = shown(), first()
        if one is None:
            answering = sum(ward in wall.beats and not wall.beats[ward].is_silent for ward in WARDS)
            return f"{answering} of {len(WARDS)} wards answer" if wall.beats else "nothing has arrived at any door"
        many = sum(many for _, many in one.followed)
        if (one.sender, one.name) == NOTHING:
            said = "no ward and nobody else: look at the wall's own line first · "
        elif one.name == SILENT and many:
            said = f"none of the {many} wards behind it is heard · "
        else:
            said = "its cause has gone · " * (one.state == RETURNED)
        if one.state == ACKNOWLEDGED:
            return f"seen by {one.by} after {age(one.acted - one.raised)} · its cause still stands"
        if is_forsaken(one, wall.now):
            return said + f"all {len(LADDER)} were told and nobody has answered · there is nobody left to tell"
        return (said or "nobody has seen it · ") + f"{LADDER[one.told - 1][0]} was told"

    def what_followed(one: Alarm | None) -> str:
        many = sum(many for _, many in one.followed) if one else 0
        return "" if not many else f"{many} silent wards, one cause" if one.followed[0][0] == SILENT else f"+{many} that followed"

    def at_the_side() -> str:
        one = beside()
        if one:
            return f"seen by {one.by} after {age(one.acted - one.raised)}\nits cause still stands\n{what_followed(one)}"
        return "\n".join(f"{many:3d} {name.lower()}" for name, many in first().followed[:3] if name != SILENT) if first() else ""

    return row(
        canvas(lambda pen: first() and mark(pen, first(), 30, 32, 50, shown().now), width=60, height=60, flex_shrink=0),
        box(cell(computed(lambda: f"{first().name} · {who(first())}" if first() else STILL_CALM), classes="first",
                 color=computed(lambda: STEEL if not first() else grade(first()) if wants() else BONE)),
            text(computed(in_a_sentence), color=computed(lambda: BONE if wants() else CYAN if first() else STEEL), max_lines=1), gap=8, flex_grow=1, min_width=0),
        box(text(computed(lambda: age(shown().now - first().raised) if first() else ""), font_size=30, color=BONE),
            text(computed(lambda: f"since {clock(first().raised)}" if first() else ""), font_size=12), gap=9, align_items="flex-end", width=136, flex_shrink=0),
        row(canvas(lambda pen: beside() and mark(pen, beside(), 10, 9, 17, shown().now), width=20, height=20, flex_shrink=0),
            box(cell(computed(lambda: f"{beside().name} · {who(beside())}" if beside() else what_followed(first())), color=BONE),
                text(computed(at_the_side), white_space="pre", line_height="17px", font_size=12, color=computed(lambda: CYAN if beside() else STEEL)), gap=6),
            gap=10, align_items="flex-start", width=256, flex_shrink=0),
        classes="band", filter=computed(lambda: partial(filters.glow, radius=12, strength=0.7) if first() and first().state == UNACKNOWLEDGED
                                        and flash(shown().now) else None))


# The alarms, each known by who raised it and its name.

def alarm_list(shown: Readable[Wall], mode: Readable[str] | str = "", press: Callable[[dict], Any] | None = None, rows: int = ALARMS_SHOWN) -> Element:
    """The alarms that stand by themselves. A row that is pressed is acknowledged, where what is shown is now: a hand at a
    moment that is over would act on the one that stands today."""
    keys = computed(lambda: spoken_of(shown().alarms))
    is_live = computed(lambda: access(mode) == "LIVE")
    refused = signal(None)                          # the moment in which a hand was turned away

    def push(key: tuple):
        if press and is_live():
            press({"kind": "ack", "of": " ".join(key), "by": "a hand at the wall"})
        elif press:
            refused.set(shown().now)

    is_refused = computed(lambda: refused() is not None and not is_live() and abs(shown().now - refused()) < 4)

    def head() -> str:
        if press and is_refused():
            return f"NOT SENT · this is {clock(shown().now)}, and a hand acts on now"
        if press and not is_live():
            return "a replay: no hand reaches it"
        many, under, below = wants_a_hand(shown().alarms), len(shown().alarms.standing) - len(keys()), len(keys()) - rows
        return " · ".join(["1 wants a hand" if many == 1 else f"{many} want a hand", *([f"{under} more under the first" if under > 1 else "1 more under another"] if under else []),
                           *([f"{below} below"] if below > 0 else [])])

    def alarm_row(key, place):
        one = computed(lambda: shown().alarms.standing.get(key))
        tell = lambda what: computed(lambda: what(one()) if one() else "")
        wants = computed(lambda: bool(one()) and one().state in (UNACKNOWLEDGED, RETURNED))
        lost = computed(lambda: bool(one()) and is_forsaken(one(), shown().now))
        return row(
            canvas(lambda pen: one() and mark(pen, one(), 9, 11, 12, shown().now), width=25, height=22, flex_shrink=0),
            cell(tell(lambda one: one.name + (f" ×{one.count}" if one.count > 1 else "")), flex="1 1 0", min_width=0,
                 color=computed(lambda: grade(one()) if wants() else STEEL)),
            cell(tell(lambda one: f"+{sum(many for _, many in one.followed)}" if one.followed else ""), width=48, color=STEEL),
            cell(key[0], width=86, color=BONE),
            cell(tell(lambda one: in_words(shown(), one)), width=128,
                 color=computed(lambda: CYAN if one() and not wants() else BONE)),
            cell(tell(lambda one: one.by or ("nobody left" if lost() else LADDER[one.told - 1][0])), width=108,
                 color=computed(lambda: CYAN if one() and one().by else AMBER if lost() else STEEL)),
            canvas(lambda pen: ladder(pen, shown(), one()), width=52, height=16, flex_shrink=0),
            cell(tell(lambda one: age(shown().now - one.raised)), width=56, text_align="right", padding_right=0, color=BONE),
            classes=["row", "alarm", {"hot": computed(lambda: wants() and flash(shown().now)), "gravest": computed(lambda: bool(one()) and one().priority == 1)}],
            top=computed(lambda: ALARM_STEP * place()), on_click=lambda: push(key))

    return box(heads(text("ALARMS"), text(computed(head), color=computed(lambda: AMBER if press and is_refused() else CYAN if press and not is_live() else DIM))),
               box(each(computed(lambda: keys()[:rows]), alarm_row, fallback=lambda: text("none stands", classes="row", color=DIM)),
                   position="relative", overflow="hidden", height=ALARM_STEP * rows), classes="pane")


# The log.

def log(shown: Readable[Wall], rows: int = ROWS_SHOWN) -> Element:
    """The rows, by when they were made or by when they came, as the wall was told to put them. The wheel holds it at a row."""
    held = signal(None)

    @computed
    def window() -> tuple:
        keys = [each.key for each in shown().rows]
        end = keys.index(held()) + 1 if held() in keys else len(keys)
        return tuple(keys[max(0, end - rows):end])

    def newer() -> int:
        keys = [each.key for each in shown().rows]
        return len(keys) - 1 - keys.index(held()) if held() in keys else 0

    def turn(event):
        keys = [each.key for each in shown().rows]
        if keys:
            stands = keys.index(held()) if held() in keys else len(keys) - 1
            stands = stands + (1 if event.delta_y > 0 else -1)
            held.set(keys[max(stands, min(rows, len(keys)) - 1)] if stands < len(keys) - 1 else None)

    by_key = computed(lambda: {each.key: each for each in shown().rows})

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
            box(width=3, height=15, margin_right=9, flex_shrink=0,
                background=computed(lambda: BONE if one() and shown().now - one().arrived < LIT else "transparent")),
            cell(tell(lambda one: clock(one.made)), width=76),
            cell(tell(lambda one: f"+{late(one):.2f}" if is_late() else ""), width=54, color=BONE),
            cell(tell(lambda one: one.sender), width=98),
            cell(tell(lambda one: one.tag), width=58, color=computed(lambda: BONE if one() and one().tag in ("WARN", "ALARM") else DIM)),
            cell(tell(body), flex_shrink=1, min_width=0,
                 color=computed(lambda: BONE if one() and (is_late() or one().tag in ("WARN", "ALARM")) else STEEL)),
            classes="row", height=ROW_STEP, top=computed(lambda: ROW_STEP * place()))

    def head() -> str:
        return f"held · {newer()} newer below" if newer() else f"in the order things {'were made' if shown().order == 'made' else 'came in'}"

    return box(heads(text("LOG"), text(computed(head), color=computed(lambda: CYAN if newer() else DIM))),
               box(each(window, log_row, fallback=lambda: text("nothing yet", classes="row", color=DIM, top=3)),
                   classes="list", height=ROW_STEP * rows + 1, on_wheel=turn), classes="pane")


def alone(pane: Element, **declared) -> Element:
    """One pane by itself, on the wall's ground and in its type."""
    return box(pane, classes="alone", stylesheet=SHEET, **declared)


def console(shown: Readable[Wall], mode: Readable[str] | str = "LIVE", press: Callable[[dict], Any] | None = None) -> Element:
    """The wall. `press` is given the message that a hand at it sends, which is one like any other."""
    of = lambda function: computed(lambda: function(shown()))

    def say(what, **declared):
        return text(of(what), **declared)

    # What the numbers of each sender say, and what could not be read.
    def uneven(wall: Wall) -> list[tuple]:
        """The worst first, by doubles, so that two that are about as bad do not change places at every message."""
        return [key for key, one in sorted(wall.streams.items(), key=lambda pair: (-(len(pair[1].missing) + 5 * pair[1].twice).bit_length(), pair[0]))
                if one.missing or one.twice]

    def gap_row(key, place):
        one = of(lambda wall: wall.streams.get(key))
        tell = lambda name: computed(lambda: "" if not one() else f"{value if isinstance(value := getattr(one(), name), int) else len(value):,}")
        return row(cell(key[0], width=96, color=BONE), cell(key[1], width=80), row(flex_grow=1),
                   *(cell(tell(name), width=width, text_align="right", padding_right=0, color=BONE if name == "missing" else STEEL)
                     for name, _, width in SUMS), classes="row", top=computed(lambda: STEP * place()))

    def the_rest(wall: Wall) -> str:
        more = len(uneven(wall)) - NUMBERS_SHOWN
        return " · ".join([*([f"and {more} more like them"] if more > 0 else []),
                           *([f"{wall.unnumbered} had no number, so nobody knows what was lost"] if wall.unnumbered else [])])

    def unread_row(item, place):
        heard, door, unread = item
        return row(box(row(cell(clock(heard), width=76), cell(door.lower(), width=88), cell(unread.why, color=BONE, flex_shrink=1)),
                       cell(unread.shown, font_size=12, padding_left=76), gap=5, min_width=0),
                   classes="row", height=1.9 * STEP, top=computed(lambda: 1.9 * STEP * place() + 2))

    # What is known of the rest, each as of when it was made.
    def card_of(title: str):
        card = of(lambda wall: wall.cards.get(title))
        silent = computed(lambda: bool(card()) and card().sender in shown().beats and shown().beats[card().sender].is_silent)
        return box(text(title),
                   cell(computed(lambda: card().value if card() else ""), classes="value", color=computed(lambda: STEEL if silent() else BONE)),
                   cell(computed(lambda: card().note if card() else "")),
                   text(computed(lambda: f"as of {clock(card().made)}" if card() else ""), color=computed(lambda: AMBER if silent() else DIM)),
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

    is_replay = computed(lambda: access(mode) != "LIVE")
    return box(
        row(text("WARDNET", classes="name"), text(mode, color=computed(lambda: BONE if is_replay() else STEEL)),
            part(shown, doors_of, width=740, height=22, margin_left=8),
            say(lambda wall: f"behind by {1000 * (wall.now - load().made):.0f} ms" if load() else "", margin_left="auto"),
            say(lambda wall: clock(wall.now), classes="clock"), classes="line", height=24),
        band(shown),
        row(
            box(heads(text("PERIMETER"), say(lambda wall: f"what comes in, slowed {SLOWED} times · "
                                             f"{sum(ward in wall.beats and not wall.beats[ward].is_silent for ward in WARDS)} of {len(WARDS)} answer")),
                part(shown, plan, height=PLAN_HIGH), row(
                    card_of("GUARD"), card_of("GATE"), card_of("BATTERY"),
                    box(text("LOAD"), text(computed(lambda: f"{load().value:.0%}" if load() else ""), classes="value"),
                        canvas(load_drawn, height=10),
                        text(computed(lambda: f"{load().highest:.0%} at {clock(load().highest_at)}" if load() else ""), color=DIM),
                        classes="card"), gap=8), classes="pane", width=LEFT, flex_shrink=0),
            box(heads(text("TWELVE LINES"), say(lambda wall: "by when it was made, not by when it came" if wall.order == "made" else "by when it came")),
                part(shown, lines_of, height=LINES_HIGH), box(alarm_list(shown, mode, press), margin_top=8),
                classes="pane", flex_grow=1, min_width=0),
            gap=GAP, align_items="stretch"),
        row(box(log(shown), width=700, flex_shrink=0),
            box(heads(text("NUMBERS THAT DO NOT ADD UP"), row(cell(said, width=width, text_align="right", padding_right=0) for _, said, width in SUMS)),
                box(each(of(lambda wall: uneven(wall)[:NUMBERS_SHOWN]), gap_row, fallback=lambda: text("none so far", classes="row", color=DIM, top=3)),
                    classes="list", height=STEP * NUMBERS_SHOWN + 1),
                say(the_rest, font_size=12),
                heads(text("NOT READ"), say(lambda wall: f"{wall.unread_count} of {sum(tally.count for tally in wall.doors.values()):,}"
                                            + (f" · the last {UNREAD_SHOWN}" if wall.unread_count > UNREAD_SHOWN else "")), margin_top=6),
                box(each(of(lambda wall: wall.unread[:UNREAD_SHOWN]), unread_row, fallback=lambda: text("none so far", classes="row", color=DIM, top=3)),
                    classes="list", height=STEP * UNREAD_SHOWN * 1.9 + 2),
                classes="pane", flex_grow=1, min_width=0), gap=GAP),
        when(is_replay, lambda: box(position="absolute", inset=0, border=(5, "solid", STEEL), opacity=0.8)),
        classes="wall", stylesheet=SHEET)
