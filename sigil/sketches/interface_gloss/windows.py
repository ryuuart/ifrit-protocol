"""The six windows and the borrowed page: one small program about the tide, and what it shows in each of its dresses."""

from math import cos, pi, sin, tau

import numpy as np

from sigil import Graphics, Path
from sigil.elements import Element, box, canvas, row, text
from sigil.signals import computed, signal

from interface_gloss import gel, glass, metal, plastic, player, shell, web
from interface_gloss.controls import (Hand, button, entry, hears, part, progress, scroller, slider, specimens, tabs, tick, tooltip)
from interface_gloss.desk import Desk, Window
from interface_gloss.lights import laid, stands
from interface_gloss.tide import HOURS, clock, height, pressure, slack


def note(*lines) -> list[Element]:
    """The words of a tooltip: what the chrome is after, and the lamp it is under."""
    return [text(line, font_size=12, line_height=1.25, white_space="nowrap", color="#1b1b1b", font_weight=700 if place == 0 else 400)
            for place, line in enumerate(lines)]


def plotted(pen: Graphics, ink: str, water: str, days: float, now: float, faint: str):
    """The tide as a line over the hours, with the water under it, the hours it stands still and the hour it is."""
    wide, high = pen.width, pen.height
    across = lambda hour: hour / 24 * wide
    down = lambda metres: high * (0.52 - 0.145 * metres)
    pen.no_fill()
    pen.stroke(faint)
    pen.stroke_width(1)
    for hour in range(3, 24, 3):
        pen.line(across(hour), 0, across(hour), high)
    line = [(across(hour), down(level)) for hour, level in zip(HOURS, height(HOURS + 24 * days))]
    pen.no_stroke()
    pen.fill(water)
    pen.path(Path.polygon([(0, high), *line, (wide, high)]))
    pen.no_fill()
    pen.stroke(ink)
    pen.stroke_width(2.2)
    pen.path(Path.polygon(line, closed=False))
    pen.stroke("#e8402c")
    pen.stroke_width(1.5)
    pen.line(across(now), 0, across(now), high)
    pen.no_stroke()
    pen.fill("#e8402c")
    pen.circle(across(now), down(height(now + 24 * days)), 4)


# Candy gel.


def bead(dress, role: str, sign: str):
    """A drop of coloured gel in the bar. What it does is written in it only while a pointer is by."""
    over, down = signal(0), signal(0)
    hand = Hand(enter=lambda: over.set(1), leave=lambda: over.set(0), press=lambda x, y: down.set(1), release=lambda: down.set(0))
    drop = part(dress, role, text(sign, font_size=14, font_weight=700, color="#3b1200b0", opacity=over), width=19, height=19, over=over, down=down)
    return hears(drop, hand, dress)


def candy(desk: Desk, time) -> Window:
    window = Window(desk, "gel", 44, 44, 612, 540)
    dress = gel.dress(window.awake)
    for name, color in ("shut", gel.RED), ("least", gel.AMBER), ("most", gel.GREEN):
        dress.finishes[name] = [gel.poured(clear=gel.colored(color, window.awake), margin=6, strength=1.25)]
    chosen, scale, ahead, days, pressed = signal("Today"), signal("Metres"), signal(0.44), signal(0.0), signal(None)
    turns = slack()
    said = computed(lambda: clock(24 * ahead()))
    unit = lambda: 1.0 if scale() == "Metres" else 3.281
    level = computed(lambda: f"{height(24 * ahead() + 24 * 27 * days()) * unit():+.2f} {'m' if scale() == 'Metres' else 'ft'}")
    bar = box(row(bead(dress, "shut", "×"), bead(dress, "least", "−"), bead(dress, "most", "+"), gap=10, position="absolute", left=12, top=7),
              text("Slack Water: Today", font_size=17.5), height=33, align_items="center", justify_content="center", position="relative", flex_shrink=0)
    chart = part(dress, "field", canvas(lambda pen: plotted(pen, "#1f62c4", "#7fb8f280", 27 * days(), 24 * ahead(), "#e3e7ec"),
                                        width=520, height=134), width=528, height=142)
    window.later = button(dress, "Later", 92, pressed)
    window.element = window.opened(
        dress, bar,
        box(tabs(dress, ("Today", "Week", "Moon"), 104, chosen, height=30, justify_content="center"),
            specimens(dress, 85),
            row(entry(dress, "Fowl Harbour", 206, focus=1), tick(dress, "Neaps", True), tick(dress, "Metres", role="choice", chosen=scale),
                tick(dress, "Feet", role="choice", chosen=scale), gap=17, align_items="center"),
            row(slider(dress, 206, ahead), text(said, "  ", level, width=136), progress(dress, 190, 0.66, computed(lambda: time() * 0.55)),
                gap=16, align_items="center"),
            row(text(f"The tide stands still at {', '.join(clock(hour) for hour, _ in turns[:-1])} and {clock(turns[-1][0])}.",
                     font_size=12, width=350, line_height=1.3, color="#33363a"),
                box(flex_grow=1), window.later, button(dress, "Set", 92, pressed, default=True), gap=12, align_items="center"),
            row(chart, scroller(dress, 142, 0.38, days), gap=10),
            padding=(14, 26, 0), gap=16),
        stylesheet=gel.STYLESHEET, **gel.TYPE)
    window.dress = dress
    return window


# Brushed metal.


def dial(pen: Graphics, hour: float):
    """The face of the barometer: enamel, with the needle and the shadow it throws on it."""
    middle = pen.width / 2
    pen.no_stroke()
    pen.fill("#f6f4ea")
    pen.circle(middle, middle, middle - 3)
    angle = lambda hectopascals: pi * (0.75 + 1.5 * (hectopascals - 980) / 60)
    pen.no_fill()
    for mark in range(980, 1041, 2):
        turn, long = angle(mark), 11 if mark % 10 == 0 else 6
        pen.stroke("#22262b")
        pen.stroke_width(2 if mark % 10 == 0 else 1)
        reach = middle - 10
        pen.line(middle + cos(turn) * reach, middle + sin(turn) * reach, middle + cos(turn) * (reach - long), middle + sin(turn) * (reach - long))
    pen.no_stroke()
    pen.fill("#22262b")
    pen.text_align("center")
    for mark in range(980, 1041, 10):
        turn = angle(mark)
        pen.text(str(mark), middle + cos(turn) * (middle - 39), middle + sin(turn) * (middle - 34) + 4)
    now = pressure(hour)
    pen.text(f"{now:.0f}", middle, middle + 40)
    for color, x, y in ("#00000038", 2.5, 4.5), ("#16181b", 0, 0):
        with pen.state():
            pen.translate(middle + x, middle + y)
            pen.rotate(angle(now))
            pen.fill(color)
            pen.path(Path.polygon([(-20, -2.6), (middle - 24, -0.7), (middle - 24, 0.7), (-20, 2.6)]))
            pen.circle(0, 0, 6.5)


def brushed(desk: Desk, time) -> Window:
    window = Window(desk, "metal", 740, 36, 656, 508)
    dress = metal.dress(stands, time, window.awake)
    hour, days, pressed, chosen, kind = signal(0.34), signal(0.25), signal(None), signal("Glass"), signal("Bell")
    turn = computed(lambda: pi * (0.75 + 1.5 * hour()))
    knob = part(dress, "knob", width=112, height=112, turn=turn)
    hears(knob, Hand(move=lambda x, y, dx, dy: hour.set(min(max(hour.peek() + (dx - dy) / 260, 0.0), 1.0))), dress)
    dress.finishes["rim"] = [metal.cut("#0c0d0f", 6), metal.ringed(stands, time)]
    lens = part(dress, "rim", canvas(lambda pen: dial(pen, 24 * hour()), width=182, height=182, font_size=11.5), width=194, height=194)
    window.element = window.opened(
        dress, None,
        row(row(*(button(dress, sign, 26, height=22, role="tab") for sign in "×−"), gap=6),
            text("Barometer", font_size=17, classes="engraved", flex_grow=1, text_align="center"),
            box(width=58), height=40, padding=(6, 16, 0), align_items="center"),
        row(box(tabs(dress, ("Glass", "Wind", "Swell"), 96, chosen, height=30),
                entry(dress, "since six this morning", 288, height=32),
                row(tick(dress, "Alarm", True), tick(dress, "Bell", role="choice", chosen=kind), tick(dress, "Horn", role="choice", chosen=kind), gap=20),
                slider(dress, 288, hour),
                progress(dress, 288, computed(lambda: 0.62 + 0.09 * sin(2.3 * time()) + 0.07 * sin(5.1 * time())), 0),
                gap=15),
            scroller(dress, 206, 0.34, days),
            box(lens, align_items="center", flex_grow=1),
            gap=20, padding=(12, 26, 0)),
        row(box(text("held in each state", font_size=12, classes="engraved"), specimens(dress, 86, gap=6), gap=6), padding=(16, 26, 0)),
        row(box(text("hour", font_size=12, classes="engraved"), text(computed(lambda: clock(24 * hour())), font_size=22, classes="engraved"), width=74), knob,
            box(flex_grow=1), box(button(dress, "Later", 92, pressed), button(dress, "Set", 92, pressed, default=True), gap=12),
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


def pane(desk: Desk, time) -> Window:
    window = Window(desk, "glass", 372, 462, 640, 462)
    dress = glass.dress(window.awake)
    blur, days, pressed, chosen, pick = signal(0.375), signal(0.1), signal(None), signal("Bed"), signal("Sand")
    window.shut = button(dress, cross(), 54, height=26, role="shut")
    caption = row(button(dress, squared("least"), 36, height=26, role="least"), button(dress, squared("most"), 34, height=26, role="most"), window.shut,
                  position="absolute", right=9, top=1)
    bar = box(text("Harbour Glass", classes="hazed", font_size=17), caption, height=40, justify_content="center", padding=(0, 16),
              position="relative", flex_shrink=0)
    turns = [*slack(), *((hour + 24.0, level) for hour, level in slack())]
    lines = [f"{clock(hour)}   {'high' if level > 0 else 'low'}   {level:+.2f} m".replace("-", "−") for hour, level in turns]
    page = part(dress, "page", box(*(text(line, font_size=14.5) for line in lines[:5]), gap=6, position="absolute", left=14, top=12),
                scroller(dress, 138, 0.42, days), width=236, height=138, justify_content="flex-end", flex_direction="row")
    at = computed(lambda: window.corner())
    window.element = window.opened(
        dress, bar,
        box(tabs(dress, ("Bed", "Surface", "Weather"), 100, chosen, height=30),
            specimens(dress, 92, classes="hazed"),
            row(entry(dress, "what lies under the ferry", 226), tick(dress, "Tint", True), tick(dress, "Sand", role="choice", chosen=pick),
                tick(dress, "Rock", role="choice", chosen=pick), gap=20, align_items="center", classes="hazed"),
            row(text("Blur", classes="hazed"), slider(dress, 200, blur), text(computed(lambda: f"{12 * blur():.1f}"), width=34, classes="hazed"),
                progress(dress, 264, 0.72, time),
                gap=14, align_items="center"),
            row(page, box(flex_grow=1),
                box(row(button(dress, "Later", 104, pressed), button(dress, "Look", 104, pressed, default=True), gap=10),
                    justify_content="flex-end", height=138),
                gap=10),
            padding=(14, 22, 0), gap=17),
        border_radius=10,
        backdrop_filter=computed(lambda: glass.through(at(), (window.width, window.height), awake=window.awake(), blur=12 * blur())),
        stylesheet=glass.STYLESHEET, **glass.TYPE)
    window.dress = dress
    return window


# Moulded plastic.


BOATS = [("Annet", "A 3", "in"), ("Gannet", "A 7", "out"), ("Merlin", "B 1", "in"), ("Petrel", "B 2", "in"), ("Sanderling", "C 4", "out"),
         ("Teal", "C 9", "in"), ("Whimbrel", "D 1", "out"), ("Wigeon", "D 5", "in")]


def moulding(desk: Desk, time) -> Window:
    window = Window(desk, "plastic", 36, 800, 500, 424)
    dress = plastic.dress(window.awake)
    pressed, chosen, pick, down, row_ = signal(None), signal("Boats"), signal("In"), signal(0.0), signal(2)
    dress.finishes["chosen"] = [laid("""fn coat(p: vec2<f32>) -> vec4<f32> { return ink(vec3(0.19, 0.42, 0.78), params.live); }""", corners=0.0)]
    bar = row(text("Moorings", **plastic.TITLE), box(flex_grow=1),
              button(dress, squared("least"), 27, height=26, role="least"), button(dress, squared("most"), 27, height=26, role="least"),
              button(dress, cross(), 27, height=26, role="shut"), height=40, padding=(1, 9, 0, 14), gap=3, align_items="center", flex_shrink=0)

    def berth(place, boat):
        lit = computed(lambda: float(row_() == place))
        ink = computed(lambda: "white" if row_() == place else "#0a0a0a")
        return hears(part(dress, "chosen", *(text(word, width=wide, color=ink, font_size=15) for word, wide in zip(boat, (116, 50, 40))), width=226, height=24,
                          flex_direction="row", justify_content="flex-start", padding=(0, 8), live=lit), Hand(press=lambda x, y: row_.set(place)), dress)

    boats = box(*(berth(place, boat) for place, boat in enumerate(BOATS)), position="absolute", left=2, top=2,
                translate_y=computed(lambda: round(-(len(BOATS) * 24 - 124) * down())))
    listed = part(dress, "field", box(boats, position="absolute", inset=2, overflow="hidden"),
                  box(scroller(dress, 124, 124 / 192, down), position="absolute", right=2, top=2),
                  width=258, height=128)
    window.go = button(dress, "Tie up", 92, pressed, default=True)
    window.element = window.opened(
        dress, bar,
        box(tabs(dress, ("Boats", "Berths", "Dues"), 88, chosen, height=30),
            row(listed, box(row(tick(dress, "In", role="choice", chosen=pick), tick(dress, "Out", role="choice", chosen=pick), gap=18),
                            tick(dress, "Show dues", True),
                            entry(dress, "Merlin", 164, focus=1), gap=16), gap=18),
            row(slider(dress, 200, signal(0.6)), progress(dress, 232, computed(lambda: (0.12 + 0.11 * time()) % 1.0), 0), gap=20, align_items="center"),
            specimens(dress, 69, gap=7),
            row(box(flex_grow=1), button(dress, "Later", 92, pressed), window.go, gap=10),
            padding=(12, 24, 0), gap=15),
        stylesheet=plastic.STYLESHEET, **plastic.TYPE)
    window.dress = dress
    return window


# The translucent shell.


def buoy(desk: Desk, time) -> Window:
    window = Window(desk, "shell", 988, 574, shell.WIDTH, shell.HEIGHT)
    dress = shell.dress(window.corner, window.awake)
    chosen, pick, loud, pressed, down = signal("Near"), signal("Bell"), signal(0.5), signal(None), signal(0.2)
    beside = dict(position="absolute")
    window.sound = button(dress, "Sound", 104, pressed, default=True)
    window.element = window.opened(
        dress, None,
        text("Buoy", font_size=27, **beside, left=66, top=26),
        canvas(lambda pen: shell.grille(pen, 72, 72, 62), **beside, left=240, top=56, width=144, height=144),
        box(tabs(dress, ("Near", "Far"), 96, chosen, height=30), entry(dress, "bell, two miles off", 192, height=32), **beside, left=38, top=74, gap=14),
        box(row(tick(dress, "Lamp", True), tick(dress, "Bell", role="choice", chosen=pick), tick(dress, "Horn", role="choice", chosen=pick), gap=16),
            slider(dress, 206, loud),
            progress(dress, 296, computed(lambda: 0.25 + 0.7 * abs(sin(1.7 * time())) * loud()), 0),
            specimens(dress, 94, ("Rest", "Over", "Held"), gap=7), specimens(dress, 94, ("Default", "Keys", "Off"), gap=7),
            row(button(dress, "Later", 104, pressed), window.sound, gap=10), **beside, left=38, top=176, gap=15),
        box(scroller(dress, 190, 0.36, down), **beside, left=350, top=218),
        stylesheet=shell.STYLESHEET, **shell.TYPE)
    window.dress = dress
    return window


# The skinned player.


def foghorn(desk: Desk, time) -> Window:
    window = Window(desk, "player", 560, 984, player.WIDTH, player.HEIGHT)
    dress = player.dress(stands, time)
    loud, tone = signal(0.7), signal(0.2)
    shape = player.region()
    beats = np.random.default_rng(3).uniform(0, tau, (15, 2))

    def wheel(value, **declared):
        made = part(dress, "wheel", turn=computed(lambda: 5 * value()), **declared)
        return hears(made, Hand(move=lambda x, y, dx, dy: value.set(min(max(value.peek() - dy / 160, 0.0), 1.0))), dress)

    def readout(pen: Graphics):
        now = time()
        player.digits(pen, f"{int(now + 277) // 60:02d}:{int(now + 277) % 60:02d}", 16, 15, 17, 4.6)
        swells = [loud() * (0.25 + 0.75 * abs(sin(first + 2.6 * now) * sin(second + 1.1 * now))) for first, second in beats]
        player.levels(pen, [round(max(level, 0.06), 2) for level in swells], 128, 13, 116, 36)

    signs = {"⏮": lambda pen: (pen.rect(2, 2, 2, 8), pen.triangle(11, 2, 11, 10, 4.5, 6)), "▶": lambda pen: pen.triangle(3, 1.5, 3, 10.5, 11, 6),
             "⏸": lambda pen: (pen.rect(3, 2, 2.6, 8), pen.rect(7.4, 2, 2.6, 8)), "■": lambda pen: pen.rect(2.5, 2.5, 7.5, 7.5)}

    def key(sign, on=False):
        drawn = canvas(lambda pen: (pen.no_stroke(), pen.fill("#dfe6ee"), signs[sign](pen)), width=13, height=12)
        return button(dress, drawn, 30, height=30, role="key", default=on)

    beside = dict(position="absolute")
    window.element = window.opened(
        dress, None,
        wheel(loud, **beside, left=32, top=58, width=36, height=94), wheel(tone, **beside, left=374, top=54, width=30, height=66),
        text("volume", **beside, left=44, top=158, font_size=10, color="#aab4c0"), text("tone", **beside, left=378, top=39, font_size=10, color="#aab4c0"),
        part(dress, "crystal", canvas(readout, width=260, height=70),
             text("FOGHORN  3 s IN EVERY 30", **beside, left=132, top=58, font_size=9, color=player.SEGMENT), **beside,
             left=88, top=42, width=268, height=76),
        specimens(dress, 46, **beside, left=78, top=128),
        row(*(key(sign, sign == "▶") for sign in signs), **beside, left=236, top=166, gap=8),
        border_shape=lambda width, height: shape, stylesheet=player.STYLESHEET, **player.TYPE)
    window.dress = dress
    return window


# The page of 2006, in a frame of nobody's.


def browser(desk: Desk, time) -> Window:
    window = Window(desk, "web", 1052, 1076, 344, 164)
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
        "gel": (18, 488, "After the candy gel of 2001", "One panel hangs straight above it.", "It gave a pointer no answer until it was pressed."),
        "metal": (326, 482, "After the brushed windows of 2002", "One tube stands beside it. Drag it past.",
                  "Their buttons were gel. These are cut from the plate."),
        "glass": (262, 438, "After the glass of 2006", "The room's windows lie on the screen: it slides under them."),
        "plastic": (96, 398, "After the moulded plastic of 2001", "A lamp over the left shoulder. The frame is one picture, cut in nine."),
        "shell": (150, 456, "After the translucent shell of 1998", "Lit from behind, and through its rim."),
        "player": (190, 226, "After the skinned players", "Cut from whole pixels, so it casts no shadow."),
        "web": (24, 148, "After the web of 2006", "No window of its own: the scroll bar is the system's."),
    }
    return [tooltip(windows[name].dress, *note(*lines), left=computed(lambda window=windows[name], x=x: window.x() + x),
                    top=computed(lambda window=windows[name], y=y: window.y() + y), z_index=windows[name].z)
            for name, (x, y, *lines) in said.items()]


OPENERS = (moulding, candy, brushed, buoy, foghorn, browser, pane)
