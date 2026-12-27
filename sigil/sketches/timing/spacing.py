"""One move with many spacings, and then any of those spacings on anything: the first two sections of the sheet."""

import numpy as np

from sigil import Graphics, Path, color, kit
from sigil.elements import box, canvas, grid, text
from sigil.motion import clamp, ease, lerp, loop, spring
from sigil.signals import computed

from timing.drawing import ASH, FAINT, INK, PAPER, RATE, ROSE, RULE, WARM, fastest, filled, stroked, through, ticks, words

# The same way in the same second, seven times. Each is a function of the share of the second that has gone.
SPACINGS = {
    "linear": ease("linear"),
    "ease": ease("ease"),
    "quad-in": ease("quad-in"),
    "back-out": ease("back-out"),
    "bounce-out": ease("bounce-out"),
    "steps(6)": ease("steps(6)"),
    "spring": lambda t: spring(t, 0, 1, period=0.9, damping_ratio=0.4),
}
SAYS = {
    "linear": "no key is felt", "ease": "leaves fast, arrives slowly", "quad-in": "falls, and is stopped", "back-out": "passes the end and returns",
    "bounce-out": "meets the end four times", "steps(6)": "is held, then is elsewhere", "spring": "is still on its way at frame 24",
}
START, WAY, BALL = 176, 372, 12                 # where the way begins, how long it is, and the ball
CURVE, SPEED, MOST = (664, 96), (786, 112), 996  # where a row has its curve, its speed, and the figure at its end
STEP, OVER = 66, 24
QUICKEST = 6.0                                  # of the scale the speeds are drawn on


def spacing_rows(pen: Graphics):
    for at, said in ((0, "Spacing"), (START - BALL, "24 frames of one ball, and the chart of them"), (CURVE[0], "Place"), (SPEED[0], "Speed, all to one scale")):
        words(pen, said, at, 10, 10.5, ASH)
    words(pen, "× the average", MOST, 10, 10.5, ASH, align="right")
    for row, (name, move) in enumerate(SPACINGS.items()):
        top = OVER + STEP * row
        y, foot = top + 24, top + 48
        stroked(pen, RULE, 1)
        pen.line(0, top - 4, MOST, top - 4)
        words(pen, name, 0, y - 1, 13, INK, 700)
        words(pen, SAYS[name], 0, y + 14, 10.5, ASH)
        places = [move(frame / RATE) for frame in range(RATE + 1)]
        if name == "spring":
            for frame in range(RATE + 1, 2 * RATE):
                stroked(pen, ASH, 0.7)
                pen.circle(START + WAY * move(frame / RATE), y, BALL)
                pen.line(START + WAY * move(frame / RATE), y + 17, START + WAY * move(frame / RATE), y + 13)
        for frame, place in enumerate(places):
            stroked(pen, INK, 1.8 if frame in (0, RATE) else 0.8)
            pen.circle(START + WAY * place, y, BALL)
        ticks(pen, places, START, y + 17, WAY)
        # The curve over its second, and then its speed.
        left, wide = CURVE
        at = np.linspace(0, 1, 481)
        held = np.array([move(float(share)) for share in at])
        stroked(pen, RULE, 1)
        pen.line(left, foot, left + wide, foot)
        pen.line(left, foot - 36, left + wide, foot - 36)
        stroked(pen, INK, 1.4)
        through(pen, zip(left + wide * at, foot - 36 * held))
        left, wide = SPEED
        level = top + 36
        stroked(pen, RULE, 1)
        pen.line(left, level, left + wide, level)
        most = fastest(move)
        if most is None:
            for step in range(1, 7):
                x = left + wide * step / 6
                stroked(pen, INK, 1.2, (2, 2))
                pen.line(x, level, x, top + 4)
            words(pen, "none", MOST, y + 8, 22, INK, 700, "right")
            words(pen, "nowhere between", MOST, y + 21, 10, ASH, align="right")
        else:
            speeds = np.diff(held) / np.diff(at)
            stroked(pen, INK, 1.2)
            pen.fill("#14141014")
            pen.polygon([(left, level), *zip(left + wide * (at[1:] + at[:-1]) / 2, level - 34 * speeds / QUICKEST), (left + wide, level)])
            words(pen, f"{most:.2f}", MOST, y + 8, 22, INK, 700, "right")


def spacing_live(time):
    """The red ball in each row, by one second in two."""
    def draw(pen: Graphics):
        seconds = 2 * loop(time(), 2)
        for row, (name, move) in enumerate(SPACINGS.items()):
            top = OVER + STEP * row
            place = move(seconds if name == "spring" else min(seconds, 1.0))
            stroked(pen, WARM, 2)
            pen.fill(ROSE)
            pen.circle(START + WAY * place, top + 24, BALL)
            if seconds <= 1:
                filled(pen, WARM)
                pen.circle(CURVE[0] + CURVE[1] * seconds, top + 48 - 36 * place, 3)
    return draw


def spacings(time):
    high = OVER + STEP * len(SPACINGS) - 6
    return box(canvas(spacing_rows, position="absolute", inset=0), canvas(spacing_live(time), position="absolute", inset=0), position="relative", height=high)


DROPPED, LASTS = ("quad-in", "linear", "quad-out"), (8, 16, 32)


def by_duration(pen: Graphics):
    """Three spacings down, three durations across: how many drawings there are is one thing, and where they stand another."""
    left, wide, high, way = 0, 114, 152, 108
    for column, frames in enumerate(LASTS):
        x = left + wide * column
        words(pen, f"{frames} frames", x, 10, 10.5, INK, 700)
        words(pen, f"{frames / RATE:.2f} s", x + 60, 10, 10.5, ASH)
    for row, name in enumerate(DROPPED):
        top = 20 + high * row
        stroked(pen, RULE, 1)
        pen.line(0, top, pen.width, top)
        for column, frames in enumerate(LASTS):
            x, y = left + wide * column + 12, top + 20
            places = [ease(name)(frame / frames) for frame in range(frames + 1)]
            for frame, place in enumerate(places):
                stroked(pen, INK, 1.8 if frame in (0, frames) else 0.8)
                pen.circle(x, y + way * place, 9)
            stroked(pen, INK, 0.8)
            pen.line(x + 20, y, x + 20, y + way)
            pen.lines([(x + 20, y + way * place, x + 27, y + way * place) for place in places])
            words(pen, name if column == 0 else "", x + 34, y + 4, 10.5, INK, 700)
            words(pen, f"{100 * float(np.abs(np.diff(places)).max()):.1f}%", x + 34, y + way / 2 + 2, 15, INK, 700)
            words(pen, "widest gap", x + 34, y + way / 2 + 14, 9.5, ASH)


# Any of them on anything.

CURVES = ("ease-in-out", "quad-in", "back-out", "elastic-out", "bounce-out", "steps(5)")
ONE, OTHER = "#f2b705", "#1c3a9e"
LANE = 100                                      # the way of what is moved across
HAIRPIN = Path.from_svg("M6 16 H122 A15 15 0 0 1 122 46 H6")
SHOWN = {                                       # what is told an amount, and how: a line each
    "Place": lambda amount: dict(translate_x=lerp(0, LANE, amount)),
    "Turn": lambda amount: dict(rotate=f"{lerp(-70, 70, amount):.3f}deg"),
    "Size": lambda amount: dict(scale=lerp(0.3, 1, amount)),
    "Colour": lambda amount: dict(background=color.css(lerp(ONE, OTHER, amount))),
    "Weight": lambda amount: dict(font_weight=clamp(lerp(100, 900, amount), 1, 1000)),
    "Distance": lambda amount: dict(offset_distance=f"{100 * amount:.3f}%"),
}
TOLD = {
    "Place": ("translate_x=lerp(0, 100, amount)", ""), "Turn": ('rotate=f"{lerp(-70, 70, amount)}deg"', ""), "Size": ("scale=lerp(0.3, 1, amount)", ""),
    "Colour": ("background=color.css(lerp(a, b, amount))", "Below, as a transition between the two has it: by sRGB, not Oklab."),
    "Weight": ("font_weight=clamp(lerp(100, 900, amount), 1, 1000)", "Below, in the face of this sheet, which has but some weights."),
    "Distance": ('offset_distance=f"{100 * amount}%"', "An open road has two ends."),
}
SEEN = 7                                        # exposures in a cell
HIGH = {"Place": 40, "Turn": 62, "Size": 62, "Colour": 40, "Weight": 52, "Distance": 62}


def bodied(name: str, at: int, live: bool = False, **declared):
    """What is told, in the row of that name: an outline where it has been, and red where it is now."""
    ink = WARM if live else INK
    line = (2 if live else 1, "solid", ink)
    if name == "Place":
        return box(position="absolute", left=14, top=8, width=24, height=24, border_radius=12, border=line, **declared)
    if name == "Turn":
        return box(position="absolute", left=59, top=54, width=3 if live else 2, height=48, margin_top=-48, background=ink, transform_origin="50% 100%", **declared)
    if name == "Size":
        return box(position="absolute", left=52, top=4, width=54, height=54, border_radius=27, border=line, **declared)
    if name == "Colour":
        return box(position="absolute", left=150 if live else 20 * at, top=4, width=26 if live else 19, height=20 if not live else 32, border=(2, "solid", WARM) if live else None, **declared)
    if name == "Weight":
        return text("Rg", position="absolute", left=150 if live else 20.5 * at, top=6, font_family="system-ui", font_size=22 if live else 15, color=ink, line_height=1, **declared)
    return box(position="absolute", width=11, height=11, border_radius=6, border=line, background=PAPER if not live else ROSE, offset_path=HAIRPIN, **declared)


def past_an_end(name: str, curve) -> str:
    """What became of a curve that goes past its ends, in the words of whoever was told the amount."""
    most = max(float(curve(share)) for share in np.linspace(0, 1, 801)) - 1
    if most < 0.001:
        return ""
    if name == "Colour":
        return "held where the screen ends"
    if name == "Weight":
        return "refused past 1000, so clamped here" if 100 + 800 * (1 + most) > 1000 else f"on to {100 + 800 * (1 + most):.0f}"
    return "held at the end" if name == "Distance" else f"on to {100 * (1 + most):.0f}%"


def cell(name: str, curve_name: str, now):
    curve = ease(curve_name)
    shares = [at / (SEEN - 1) for at in range(SEEN)]
    told = SHOWN[name]
    parts = [bodied(name, at, **told(float(curve(share)))) for at, share in enumerate(shares)]
    if name == "Colour":                        # what a transition between the same two makes of them, which goes by sRGB
        parts += [box(position="absolute", left=20 * at, top=27, width=19, height=8, background=color.css(color.mix(ONE, OTHER, float(curve(share)), "srgb")))
                  for at, share in enumerate(shares)]
    if name == "Weight":                        # and the face of the house, which has but some weights
        parts += [text("Rg", position="absolute", left=20.5 * at, top=30, font_size=15, line_height=1, **told(float(curve(share)))) for at, share in enumerate(shares)]
    if name == "Distance":
        def way(pen: Graphics):
            stroked(pen, FAINT, 1)
            pen.path(HAIRPIN)
        parts.insert(0, canvas(way, position="absolute", inset=0))
    if name == "Turn":
        def round_(pen: Graphics):
            stroked(pen, FAINT, 1)
            pen.arc(60, 54, 48, 48, np.radians(-160), np.radians(-20))
        parts.insert(0, canvas(round_, position="absolute", inset=0))
    word, = told(0.0)
    parts.append(bodied(name, 0, True, **{word: computed(lambda: told(float(curve(now())))[word])}))
    said = past_an_end(name, curve)
    return box(*parts, text(said, position="absolute", right=0, top=HIGH[name] - 13, font_size=9.5, color=ASH) if said and name in ("Turn", "Size", "Distance") else None,
               text(said, position="absolute", left=0, top=HIGH[name] - 2, font_size=9.5, color=ASH) if said and name not in ("Turn", "Size", "Distance") else None,
               position="relative", height=HIGH[name] + 12)


def crossing(time):
    """What is driven down, the curves across. A cell is the one line of its row given the one word of its column."""
    now = computed(lambda: min(1.0, 1.5 * loop(time(), 3)))

    def head(pen: Graphics, name: str):
        curve = ease(name)
        stroked(pen, RULE, 1)
        pen.line(0, 36, 60, 36)
        pen.line(0, 10, 60, 10)
        stroked(pen, INK, 1.3)
        through(pen, [(60 * share, 36 - 26 * float(curve(share))) for share in np.linspace(0, 1, 241)])
        words(pen, name, 70, 36, 11, INK, 700)

    ruled = dict(border_width=(1, 0, 0, 0), border_color=RULE, padding_top=6)
    heads = [box(text("told an amount", font_size=10.5, color=ASH), justify_content="flex-end"), *(canvas(lambda pen, name=name: head(pen, name), height=44) for name in CURVES)]
    rows = [part for name in SHOWN for part in (
        box(text(name, font_size=13, font_weight=700), text(TOLD[name][0], font_family=kit.MONO, font_size=9.5, color=ASH, line_height=1.25),
            text(TOLD[name][1], font_size=10, color=ASH, line_height=1.2) if TOLD[name][1] else None, gap=3, **ruled),
        *(box(cell(name, curve, now), **ruled) for curve in CURVES))]
    return grid(*heads, *rows, grid_template_columns="184px repeat(6, minmax(0px, 1fr))", column_gap=16, row_gap=4)
