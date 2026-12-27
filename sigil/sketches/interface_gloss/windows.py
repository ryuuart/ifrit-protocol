"""The six windows and the borrowed page: one small program about the tide, and what it shows in each of its dresses."""

from collections.abc import Callable
from math import cos, exp, pi, sin, tau
from typing import NamedTuple

import numpy as np

from sigil import Frame, Graphics, Path, use_frame
from sigil.elements import Element, box, canvas, row, text
from sigil.signals import computed, signal

from interface_gloss import gel, glass, metal, plastic, player, shell, web
from interface_gloss.controls import (Hand, button, entry, hears, part, progress, scroller, slider, specimens, tabs, tick, tooltip)
from interface_gloss.desk import Desk, Window
from interface_gloss.lights import PIXEL, laid, stands
from interface_gloss.tide import MONTH, clock, height, neap, pressure, slack, springs, swell, wind


def note(heavy: int, *lines) -> list[Element]:
    """The words of a tooltip: what the chrome is after, and the lamp it is under."""
    return [text(line, font_size=12.5, line_height=1.25, white_space="nowrap", color="#1b1b1b", font_weight=heavy if place == 0 else 400)
            for place, line in enumerate(lines)]


def plotted(pen: Graphics, ink: str, water: str, first: float, days: float, now: float, mark: float | None, faint: str):
    """The tide as a line over so many days from the ``first`` on, with the water under it, the hour it is and the hour that was marked."""
    wide, high = pen.width, pen.height
    across = lambda hour: (hour / 24 - first) / days * wide
    down = lambda metres: high * (0.5 - 0.165 * metres)
    pen.no_fill()
    pen.stroke(faint)
    pen.stroke_width(1)
    apart = 3 if days < 2 else 24 if days < 10 else 168
    for hour in np.arange(np.ceil(24 * first / apart) * apart, 24 * (first + days), apart):
        pen.line(across(hour), 0, across(hour), high)
    hours = np.linspace(24 * first, 24 * (first + days), int(wide * 2) if days > 2 else 289)
    line = [(across(hour), down(level)) for hour, level in zip(hours, height(hours))]
    pen.no_stroke()
    pen.fill(water)
    pen.path(Path.polygon([(0, high), *line, (wide, high)]))
    pen.no_fill()
    pen.stroke(ink)
    pen.stroke_width(2.2 if days < 10 else 1.3)
    pen.path(Path.polygon(line, closed=False))
    if mark is not None and first <= mark / 24 <= first + days:
        pen.stroke("#2f9a2a")
        pen.stroke_width(1.5)
        pen.line(across(mark), 0, across(mark), high)
        pen.no_stroke()
        pen.fill("#2f9a2a")
        pen.triangle(across(mark), 11, across(mark), 1, across(mark) + 13, 6)
    pen.stroke("#e8402c")
    pen.stroke_width(1.5)
    pen.line(across(now), 0, across(now), high)
    pen.no_stroke()
    pen.fill("#e8402c")
    pen.circle(across(now), down(height(now)), 4)


# Candy gel.


def bead(dress, role: str, sign: str):
    """A drop of coloured gel in the bar. What it does is written in it only while a pointer is by."""
    over, down = signal(0), signal(0)
    hand = Hand(enter=lambda: over.set(1), leave=lambda: over.set(0), press=lambda x, y: down.set(1), release=lambda: down.set(0))
    drop = part(dress, role, text(sign, font_size=14, font_weight=700, color="#3b1200b0", opacity=over), width=19, height=19, over=over, down=down)
    return hears(drop, hand, dress)


SPANS = {"Today": 1.0, "Week": 7.0, "Moon": MONTH}


def candy(desk: Desk, time) -> Window:
    window = Window(desk, "gel", 44, 44, 612, 488)
    dress = gel.dress(window.awake)
    for name, color in ("shut", gel.RED), ("least", gel.AMBER), ("most", gel.GREEN):
        dress.finishes[name] = [gel.poured(clear=gel.colored(color, window.awake), margin=6, strength=1.25)]
    chosen, scale, ahead, scrolled, pressed, mark = signal("Today"), signal("Metres"), signal(0.44), signal(0.0), signal(None), signal(None)
    place = signal("Fowl Harbour")
    quiet = neap()
    first = computed(lambda: round(28 * scrolled()))                  # the day the chart begins at, and how many it shows
    days = computed(lambda: SPANS[chosen()])
    now = computed(lambda: 24 * (first() + ahead() * days()))

    def said():
        level = height(now()) * (1.0 if scale() == "Metres" else 3.281)
        day = int(now() // 24)
        return f"{f'+{day} d ' if day else ''}{clock(now())}  {level:+.2f} {'m' if scale() == 'Metres' else 'ft'}".replace("-", "−")

    def later():
        """Goes on to the next hour at which the tide turns, or back to the first when there is no more on the chart."""
        turns = [hour for hour, _ in slack(24 * days(), 24 * first())]
        ahead.set((next((hour for hour in turns if hour > now() + 0.02), turns[0]) / 24 - first()) / days())

    titled = computed(lambda: "Slack Water: " + ("Today" if first() == 0 else "Tomorrow" if first() == 1 else f"in {first()} days"))
    still = computed(lambda: [clock(hour) for hour, _ in slack(24, 24 * first())])
    bar = box(row(bead(dress, "shut", "×"), bead(dress, "least", "−"), bead(dress, "most", "+"), gap=10, position="absolute", left=12, top=7),
              text(titled, font_size=17.5), height=33, align_items="center", justify_content="center", position="relative", flex_shrink=0)
    chart = part(dress, "field", canvas(lambda pen: plotted(pen, "#1f62c4", "#7fb8f280", first(), days(), now(), mark(), "#e3e7ec"), width=520, height=150),
                 width=528, height=158)
    window.later = button(dress, "Later", 92, pressed, on_click=later)
    window.element = window.opened(
        dress, bar,
        box(tabs(dress, tuple(SPANS), 104, chosen, height=30, justify_content="center"),
            specimens(dress, 85),
            row(entry(dress, place, 206, time, has=True), tick(dress, "Springs", computed(lambda: springs(first())), turned=lambda on: scrolled.set(0.0 if on else quiet / 28)),
                tick(dress, "Metres", role="choice", chosen=scale), tick(dress, "Feet", role="choice", chosen=scale), gap=17, align_items="center"),
            row(slider(dress, 206, ahead), text(computed(said), width=170, white_space="nowrap"), progress(dress, 156, 0.66, computed(lambda: time() * 0.55)),
                gap=16, align_items="center"),
            row(text("The tide stands still at ", computed(lambda: f"{', '.join(still()[:-1])} and {still()[-1]}."), font_size=12.5, width=350, line_height=1.3, color="#33363a"),
                box(flex_grow=1), window.later, button(dress, "Set", 92, pressed, default=True, on_click=lambda: mark.set(now())), gap=12, align_items="center"),
            row(chart, scroller(dress, 158, 0.38, scrolled), gap=10),
            padding=(14, 26, 0), gap=16),
        stylesheet=gel.STYLESHEET, **gel.TYPE)
    window.dress = dress
    return window


# Brushed metal.


class Scale(NamedTuple):
    """What the dial can be told to show: how it is worked out, its first and last mark, how far apart the long marks are, and the unit."""
    read: Callable
    first: float
    last: float
    apart: float
    unit: str

    def share(self, value: float) -> float:
        return min(max((value - self.first) / (self.last - self.first), 0.0), 1.0)


SCALES = {"Glass": Scale(pressure, 980, 1040, 10, "mbar"), "Wind": Scale(wind, 0, 60, 10, "knots"), "Swell": Scale(swell, 0, 6, 1, "metres")}


def dial(pen: Graphics, scale: Scale, hour: float, left: float | None):
    """The face of the instrument: enamel, with the needle and the shadow it throws on it, and the brass hand that was set to an earlier reading."""
    middle = pen.width / 2
    pen.no_stroke()
    pen.fill("#f6f4ea")
    pen.circle(middle, middle, middle - 3)
    angle = lambda share: pi * (0.75 + 1.5 * share)
    pen.no_fill()
    marks = round((scale.last - scale.first) / scale.apart)
    for place in range(5 * marks + 1):
        turn, long = angle(place / (5 * marks)), 11 if place % 5 == 0 else 6
        pen.stroke("#22262b")
        pen.stroke_width(2 if place % 5 == 0 else 1)
        reach = middle - 10
        pen.line(middle + cos(turn) * reach, middle + sin(turn) * reach, middle + cos(turn) * (reach - long), middle + sin(turn) * (reach - long))
    pen.no_stroke()
    pen.fill("#22262b")
    pen.text_align("center")
    for place in range(marks + 1):
        turn = angle(place / marks)
        pen.text(f"{scale.first + place * scale.apart:.0f}", middle + cos(turn) * (middle - 39), middle + sin(turn) * (middle - 34) + 4)
    now = scale.read(hour)
    pen.text(f"{now:.0f}" if scale.apart > 1 else f"{now:.1f}", middle, middle + 40)
    pen.text(scale.unit, middle, middle + 54)

    def hand(share, color, thick, x=0.0, y=0.0):
        with pen.state():
            pen.translate(middle + x, middle + y)
            pen.rotate(angle(share))
            pen.fill(color)
            pen.path(Path.polygon([(-20, -2.6 * thick), (middle - 24, -0.7 * thick), (middle - 24, 0.7 * thick), (-20, 2.6 * thick)]))
            pen.circle(0, 0, 6.5)

    if left is not None:
        hand(left, "#00000030", 0.8, 3.5, 6)
        hand(left, "#b9862c", 0.8)
    hand(scale.share(now), "#00000038", 1, 2.5, 4.5)
    hand(scale.share(now), "#16181b", 1)


def brushed(desk: Desk, time) -> Window:
    window = Window(desk, "metal", 740, 36, 656, 508)
    dress = metal.dress(stands, time, window.corner, window.awake)
    hour, scrolled, pressed, chosen, kind = signal(0.66), signal(0.25), signal(None), signal("Glass"), signal("Bar")
    words, handed, left = signal("since six this morning"), signal(True), signal({name: scale.share(scale.read(6)) for name, scale in SCALES.items()})
    turn = computed(lambda: pi * (0.75 + 1.5 * hour()))
    knob = part(dress, "knob", width=112, height=112, turn=turn)
    hears(knob, Hand(move=lambda x, y, dx, dy: hour.set(min(max(hour.peek() + (dx - dy) / 260, 0.0), 1.0))), dress)
    dress.finishes["rim"] = [metal.cut("#0c0d0f", 6), metal.ringed(stands, metal.hangs(time))]
    lens = part(dress, "rim", canvas(lambda pen: dial(pen, SCALES[chosen()], 24 * hour(), left()[chosen()] if handed() else None), width=182, height=182, font_size=11.5),
                width=194, height=194)
    window.element = window.opened(
        dress, None,
        row(row(*(button(dress, sign, 26, height=22, role="tab") for sign in "×−"), gap=6),
            text("Barometer", font_size=17, classes="engraved", flex_grow=1, text_align="center"),
            box(width=58), height=40, padding=(6, 16, 0), align_items="center"),
        row(box(tabs(dress, tuple(SCALES), 96, chosen, height=30),
                entry(dress, words, 288, time),
                row(tick(dress, "Set hand", handed), tick(dress, "Bar", role="choice", chosen=kind), tick(dress, "Dot", role="choice", chosen=kind), gap=20),
                slider(dress, 288, hour),
                progress(dress, 288, computed(lambda: 0.62 + 0.09 * sin(2.3 * time()) + 0.07 * sin(5.1 * time())), computed(lambda: float(kind() == "Dot"))),
                gap=15),
            scroller(dress, 206, 0.34, scrolled),
            box(lens, align_items="center", flex_grow=1),
            gap=20, padding=(12, 26, 0)),
        row(box(text("held in each state", font_size=12.5, classes="engraved"), specimens(dress, 86, gap=6), gap=6), padding=(16, 26, 0)),
        row(box(text("hour", font_size=12.5, classes="engraved"), text(computed(lambda: clock(24 * hour())), font_size=22, classes="engraved"), width=74), knob,
            box(flex_grow=1),
            box(button(dress, "Later", 92, pressed, on_click=lambda: hour.set((hour() + 1 / 24) % 1)),
                button(dress, "Set", 92, pressed, default=True,
                       on_click=lambda: left.set({name: scale.share(scale.read(24 * hour())) for name, scale in SCALES.items()})), gap=12),
            padding=(10, 30, 0, 300), align_items="center"),
        stylesheet=metal.STYLESHEET, **metal.TYPE)
    window.dress = dress
    return window


# Glass.


def cross(color="white", size=11, thick=2.4):
    def drawn(pen):
        pen.stroke(color)
        pen.stroke_width(thick)
        pen.stroke_linecap("round")
        pen.line(2, 2, size - 2, size - 2)
        pen.line(2, size - 2, size - 2, 2)
    return canvas(drawn, width=size, height=size)


def squared(kind: str, color="white"):
    def drawn(pen):
        pen.no_stroke()
        pen.fill(color)
        if kind == "least":
            pen.rect(1, 8, 11, 3)
        else:
            pen.no_fill()
            pen.stroke(color)
            pen.stroke_width(2)
            pen.rect(2, 2, 9, 9)
    return canvas(drawn, width=13, height=13)


TURNS = {"Turns": lambda level: True, "Highs": lambda level: level > 0, "Lows": lambda level: level < 0}
LISTED = 5                                       # how many lines the list of the turns has room for


def pane(desk: Desk, time) -> Window:
    window = Window(desk, "glass", 372, 478, 640, 404)
    dress = glass.dress(window.awake)
    blur, scrolled, pressed, chosen, tinted = signal(0.375), signal(0.0), signal(None), signal("Turns"), signal(True)
    words = signal("what lies under the ferry")
    window.shut = button(dress, cross(), 54, height=26, role="shut")
    caption = row(button(dress, squared("least"), 36, height=26, role="least"), button(dress, squared("most"), 34, height=26, role="most"), window.shut,
                  position="absolute", right=9, top=1)
    bar = box(text("Harbour Glass", classes="hazed", font_size=17), caption, height=40, justify_content="center", padding=(0, 16),
              position="relative", flex_shrink=0)
    turns = slack(24 * 7)
    asked = computed(lambda: [turn for turn in turns if TURNS[chosen()](turn[1])])
    first = computed(lambda: round(scrolled() * (len(asked()) - LISTED)))

    def line(place):
        hour, level = asked()[first() + place]
        day = int(hour // 24)
        return f"{clock(hour)}   {'high' if level > 0 else 'low'}   {level:+.2f} m{f'   +{day} d' if day else ''}".replace("-", "−")

    page = part(dress, "page", box(*(text(computed(lambda place=place: line(place)), font_size=14.5, white_space="pre") for place in range(LISTED)),
                                   gap=6, position="absolute", left=14, top=12),
                scroller(dress, 138, 0.42, scrolled), width=246, height=138, justify_content="flex-end", flex_direction="row")

    def seen():
        """What is laid on what lies behind. While Look is held nothing is, and the pane is a hole."""
        return dict(laid=1.0 if pressed() == "Look" else 9.0, without=-1.0 if tinted() else 3.0)

    window.element = window.opened(
        dress, bar,
        box(tabs(dress, tuple(TURNS), 100, chosen, height=30),
            specimens(dress, 92, classes="hazed"),
            row(entry(dress, words, 226, time), tick(dress, "Tint", tinted), tick(dress, "Sand", role="choice", chosen=desk.bed),
                tick(dress, "Rock", role="choice", chosen=desk.bed), gap=20, align_items="center", classes="hazed"),
            row(text("Blur", classes="hazed"), slider(dress, 200, blur), text(computed(lambda: f"{12 * blur() / PIXEL:.1f} px"), width=52, classes="hazed"),
                progress(dress, 246, 0.72, time),
                gap=14, align_items="center"),
            row(page, box(flex_grow=1),
                box(row(button(dress, "Later", 104, pressed, on_click=lambda: scrolled.set(min((first() + 1) / (len(asked()) - LISTED), 1.0))),
                        button(dress, "Look", 104, pressed, default=True), gap=10),
                    justify_content="flex-end", height=138),
                gap=10),
            padding=(14, 22, 0), gap=17),
        border_radius=10,
        backdrop_filter=computed(lambda: glass.through(window.corner(), (window.width, window.height), awake=window.awake(), blur=12 * blur(), **seen())),
        stylesheet=glass.STYLESHEET, **glass.TYPE)
    window.dress = dress
    return window


# Moulded plastic.


BOATS = [("Annet", "A 3", 14, "in"), ("Gannet", "A 7", 22, "out"), ("Merlin", "B 1", 9, "in"), ("Petrel", "B 2", 9, "in"), ("Sanderling", "C 4", 31, "out"),
         ("Teal", "C 9", 12, "in"), ("Whimbrel", "D 1", 26, "out"), ("Wigeon", "D 5", 18, "in")]
BERTHED = {"All": ("in", "out"), "In": ("in",), "Out": ("out",)}
HIGH = 24                                        # of a line of the list


def moulding(desk: Desk, time) -> Window:
    window = Window(desk, "plastic", 36, 862, 500, 382)
    dress = plastic.dress(window.awake)
    pressed, chosen, down, pace, run, dues = signal(None), signal("All"), signal(0.0), signal(0.6), signal(0.55), signal(True)
    name, where = signal("Merlin"), signal(tuple(state for *_, state in BOATS))
    # The boat that is meant is the first whose name begins with what is in the field, and none if none does.
    meant = computed(lambda: next((place for place, boat in enumerate(BOATS) if name() and boat[0].lower().startswith(name().lower())), None))
    shown = computed(lambda: [place for place, state in enumerate(where()) if state in BERTHED[chosen()]])
    dress.finishes["chosen"] = [laid("""fn coat(p: vec2<f32>) -> vec4<f32> { return ink(vec3(0.19, 0.42, 0.78), params.live); }""", corners=0.0)]
    bar = row(text("Moorings", **plastic.TITLE), box(flex_grow=1),
              button(dress, squared("least"), 28, height=27, role="least"), button(dress, squared("most"), 28, height=27, role="least"),
              button(dress, cross(size=13, thick=2.8), 28, height=27, role="shut"), height=42, padding=(2, 9, 0, 14), gap=3, align_items="center", flex_shrink=0)

    def goes(state: str):
        """The boat that is meant comes in, or goes out."""
        if meant() is not None:
            where.set(tuple(state if place == meant() else old for place, old in enumerate(where())))

    def berth(place, boat):
        ink = computed(lambda: "white" if meant() == place else "#0a0a0a")
        words = (boat[0], 112), (computed(lambda: f"£ {boat[2]}" if dues() else boat[1]), 54), (computed(lambda: where()[place]), 40)
        return hears(part(dress, "chosen", *(text(word, width=wide, color=ink, font_size=15) for word, wide in words), width=226, height=HIGH,
                          flex_direction="row", justify_content="flex-start", padding=(0, 8), live=computed(lambda: float(meant() == place)),
                          display=computed(lambda: "flex" if place in shown() else "none")), Hand(press=lambda x, y: name.set(boat[0])), dress)

    boats = box(*(berth(place, boat) for place, boat in enumerate(BOATS)), position="absolute", left=2, top=2,
                translate_y=computed(lambda: round(-max(len(shown()) * HIGH - 124, 0) * down())))
    listed = part(dress, "field", box(boats, position="absolute", inset=2, overflow="hidden"),
                  box(scroller(dress, 124, 124 / 192, down), position="absolute", right=2, top=2),
                  width=258, height=128)
    state = computed(lambda: None if meant() is None else where()[meant()].capitalize())
    window.go = button(dress, "Tie up", 92, pressed, default=True, on_click=lambda: goes("in"))

    @use_frame
    def filled(frame: Frame):
        run.set((run.peek() + 0.18 * pace.peek() * frame.delta) % 1.0)

    window.element = window.opened(
        dress, bar,
        box(tabs(dress, tuple(BERTHED), 88, chosen, height=30),
            row(listed, box(row(*(tick(dress, word, role="choice", chosen=state, turned=lambda word: goes(word.lower())) for word in ("In", "Out")), gap=18),
                            tick(dress, "Show dues", dues),
                            entry(dress, name, 164, time, has=True), gap=16), gap=18),
            row(slider(dress, 200, pace), progress(dress, 232, run, 0), gap=20, align_items="center"),
            specimens(dress, 69, gap=7),
            row(box(flex_grow=1), button(dress, "Let go", 92, pressed, on_click=lambda: goes("out")), window.go, gap=10),
            padding=(12, 24, 0), gap=15),
        stylesheet=plastic.STYLESHEET, **plastic.TYPE)
    window.dress = dress
    return window


# The translucent shell.


def struck(time: float) -> float:
    """How loud a bell is that is struck every two and a half seconds and dies away."""
    return exp(-0.9 * (time % 2.5))


def blown(time: float) -> float:
    """How loud a horn is that is blown for three seconds in every eight, and takes a little breath to come up."""
    into = time % 8
    return min(into / 0.3, 1.0) * float(into < 3) + max(1 - (into - 3) / 0.4, 0.0) * float(into >= 3)


def buoy(desk: Desk, time) -> Window:
    window = Window(desk, "shell", 1016, 574, shell.WIDTH, shell.HEIGHT)
    chosen, pick, loud, pressed, down, lamp, sounds = signal("Near"), signal("Bell"), signal(0.62), signal(None), signal(0.2), signal(True), signal(True)
    words = signal("bell, two miles off")
    dress = shell.dress(window.corner, window.awake, lambda placed: float(lamp()))
    beside = dict(position="absolute")
    window.sound = button(dress, "Sound", 98, pressed, default=True, on_click=lambda: sounds.set(True))
    heard = computed(lambda: sounds() * (struck if pick() == "Bell" else blown)(time()) * (0.3 + 0.7 * loud()) * (1.0 if chosen() == "Near" else 0.35))
    window.element = window.opened(
        dress, None,
        text("Buoy", font_size=27, **beside, left=66, top=26),
        canvas(lambda pen: shell.grille(pen, 72, 72, 62), **beside, left=240, top=56, width=144, height=144),
        box(tabs(dress, ("Near", "Far"), 96, chosen, height=30), entry(dress, words, 192, time), **beside, left=38, top=74, gap=14),
        box(row(tick(dress, "Lamp", lamp), tick(dress, "Bell", role="choice", chosen=pick), tick(dress, "Horn", role="choice", chosen=pick), gap=9),
            slider(dress, 203, loud),
            progress(dress, 203, heard, 0),
            *(specimens(dress, 98, words, gap=7) for words in (("Rest", "Over"), ("Held", "Default"), ("Keys", "Off"))),
            row(button(dress, "Hush", 98, pressed, on_click=lambda: sounds.set(False)), window.sound, gap=7), **beside, left=38, top=174, gap=12),
        box(scroller(dress, 200, 0.36, down), **beside, left=360, top=216),
        stylesheet=shell.STYLESHEET, **shell.TYPE)
    window.dress = dress
    return window


# The skinned player.


def foghorn(desk: Desk, time) -> Window:
    window = Window(desk, "player", 560, 984, player.WIDTH, player.HEIGHT)
    dress = player.dress()
    loud, tone, state, at = signal(0.7), signal(0.45), signal("▶"), signal(277.0)
    shape = player.region()
    beats = np.random.default_rng(3).uniform(0, tau, (15, 2))

    def wheel(value, **declared):
        made = part(dress, "wheel", turn=computed(lambda: 5 * value()), **declared)
        return hears(made, Hand(move=lambda x, y, dx, dy: value.set(min(max(value.peek() - dy / 160, 0.0), 1.0))), dress)

    @use_frame
    def runs(frame: Frame):
        if state.peek() == "▶":
            at.set(at.peek() + frame.delta)

    def readout(pen: Graphics):
        now = at()
        player.digits(pen, f"{int(now) // 60:02d}:{int(now) % 60:02d}", 16, 15, 17, 4.6)
        # The tone wheel gives to the low ones, at the left, what it takes from the high ones, or the other way about.
        swells = [loud() * (0.25 + 0.75 * abs(sin(first + 2.6 * now) * sin(second + 1.1 * now))) * (1 + 1.2 * (tone() - 0.5) * (place / 7 - 1))
                  for place, (first, second) in enumerate(beats)]
        player.levels(pen, [round(min(max(level, 0.06), 1.0), 2) if state() != "■" else 0.12 for level in swells], 128, 13, 116, 36)

    def pressed(sign):
        if sign in "⏮■":
            at.set(0.0)
        if sign != "⏮":
            state.set(sign)

    signs = {"⏮": lambda pen: (pen.rect(2, 2, 2, 8), pen.triangle(11, 2, 11, 10, 4.5, 6)), "▶": lambda pen: pen.triangle(3, 1.5, 3, 10.5, 11, 6),
             "⏸": lambda pen: (pen.rect(3, 2, 2.6, 8), pen.rect(7.4, 2, 2.6, 8)), "■": lambda pen: pen.rect(2.5, 2.5, 7.5, 7.5)}

    def key(sign):
        drawn = canvas(lambda pen: (pen.no_stroke(), pen.fill("#dfe6ee"), signs[sign](pen)), width=13, height=12)
        return button(dress, drawn, 30, height=30, role="key", default=lambda: state() == sign, on_click=lambda: pressed(sign))

    beside = dict(position="absolute")
    window.element = window.opened(
        dress, None,
        wheel(loud, **beside, left=32, top=58, width=36, height=94), wheel(tone, **beside, left=369, top=60, width=30, height=62),
        text("volume", **beside, left=44, top=158, font_size=10, color="#aab4c0"), text("tone", **beside, left=372, top=44, font_size=10, color="#aab4c0"),
        part(dress, "crystal", canvas(readout, width=260, height=70),
             text("FOGHORN  3 s IN EVERY 30", **beside, left=132, top=58, font_size=9, color=player.SEGMENT), **beside,
             left=88, top=42, width=268, height=76),
        specimens(dress, 51, **beside, left=74, top=128),
        row(*(key(sign) for sign in signs), **beside, left=236, top=166, gap=8),
        border_shape=lambda width, height: shape, stylesheet=player.STYLESHEET, **player.TYPE)
    window.dress = dress
    return window


# The page of 2006, in a frame of nobody's.


def browser(desk: Desk, time) -> Window:
    window = Window(desk, "web", 1052, 1080, 344, 164)
    dress = web.dress()
    held = signal(0.0)
    dress.finishes.update({name: steps for name, steps in glass.dress().finishes.items() if name in ("scroll", "rail", "tip")})
    dress.finishes["window"] = [glass.edged((0.0,) * 4, margin=30)]
    dress.track = 18, 0
    window.element = window.opened(dress, None, *web.page(dress),
                                   box(scroller(dress, window.height - 2, 0.55, held), position="absolute", right=1, top=1), overflow="visible")
    window.dress = dress
    return window


def notes(windows: dict) -> list[Element]:
    """A tooltip by each window, in its own paper: which system it is after, and what lamp it stands under."""
    said = {
        "gel": (18, 442, "After the candy gel of 2001", "One panel hangs straight above it.", "It gave a pointer no answer until it was pressed."),
        "metal": (292, 456, "After the brushed windows of 2002", "One small round lamp. Drag the window: the band stays.",
                  "Their buttons were gel. These are cut from the plate."),
        "glass": (206, 384, "After the glass of 2006", "The room's windows lie on the screen: it slides under them."),
        "plastic": (54, 364, "After the moulded plastic of 2001", "A lamp over the left shoulder. The frame is one picture, cut in nine."),
        "shell": (64, 458, "After a computer's case of 1999, not an interface", "Lit from behind, and through its rim."),
        "player": (150, 226, "After the skinned players", "Cut from whole pixels, so it casts no shadow."),
        "web": (4, 146, "After the web of 2006", "No window of its own: the scroll bar is the system's."),
    }
    return [tooltip(windows[name].dress, *note(windows[name].dress.heavy, *lines), left=computed(lambda window=windows[name], x=x: window.x() + x),
                    top=computed(lambda window=windows[name], y=y: window.y() + y), z_index=windows[name].z)
            for name, (x, y, *lines) in said.items()]


OPENERS = (moulding, candy, brushed, buoy, foghorn, browser, pane)
