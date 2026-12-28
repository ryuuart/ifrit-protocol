"""One window of the chart, its one number taken five ways, and under each what that way of taking it has to say of the whole window."""

from math import tau

import numpy as np

from sigil import Frame, Graphics, Path, io, kit, motion, use_frame
from sigil.color import mix
from sigil.elements import Element, image
from sigil.signals import Readable, computed, signal

from .contour import area, contours
from .field import HOURS, ISLANDS, MILE, RELIEF, Grid, number
from .pen import ASH, FAINT, INK, PAPER, RED, filled, lines, pictured, stroked, words

SIDE = 256                                      # units: a well is as high as it is wide
WINDOW = Grid(left=230, top=190, width=320, height=320, cell=4)
SMALLER = SIDE / 320                            # how much smaller the window is shown
CROSS = np.array([428.0, 330.0])                # one place, marked in every one of the five
VALUES = number(*WINDOW.places)
SMOOTH = number(*WINDOW.places, octaves=2)      # its two longest octaves, which the stream of the chart is made of too
STEEP = 0.6                                     # units to a metre of height, in the section
PIXELS = 128                                    # along a side of the dye
STEP, LAP = 1 / 30, 15.0                        # seconds of a step of the dye, and until it is laid anew
BEGINS = 7.0                                    # the hour of the tide that the gauges begin at
BOX = np.array([(290, 250), (400, 250), (400, 360), (290, 360)], dtype=float)
NET = 110 / 6


def shown(places: np.ndarray) -> np.ndarray:
    return (np.asarray(places) - (WINDOW.left, WINDOW.top)) * SMALLER


def crossed(pen: Graphics) -> None:
    """The one place that every reading is asked at."""
    x, y = shown(CROSS)
    for color, width in ((PAPER, 4.2), (RED, 1.8)):
        stroked(pen, color, width, cap="butt")
        pen.lines(np.array([(x - 9, y, x + 9, y), (x, y - 9, x, y + 9)]))


def at_the_cross() -> float:
    return float(WINDOW.at(VALUES, CROSS[None])[0])


# As lightness.


def lightness() -> Element:
    sharp = Grid(WINDOW.left + 0.625, WINDOW.top + 0.625, 320, 320, 1.25)
    values = number(*sharp.places)[2:258, 2:258]
    picture = io.image(np.clip(0.5 + values / 1.0, 0, 1), colors=(INK, PAPER))

    def draw(pen: Graphics) -> None:
        pen.image(picture, 0, 0, SIDE, SIDE)
        crossed(pen)

    def under(pen: Graphics) -> None:
        counts, edges = np.histogram(values, bins=64, range=(-0.65, 0.65))
        tall = counts / counts.max() * 50
        for index, high in enumerate(tall):
            filled(pen, mix(INK, PAPER, float(np.clip(0.5 + edges[index] / 1.0, 0, 1)), "srgb"))
            pen.rect(index * 4, 54 - high, 4, high)
        stroked(pen, INK, 1, cap="butt")
        pen.line(0, 54.5, SIDE, 54.5)
        words(pen, "how much of the page is so light", 0, 68, 10, ASH)
    return reading("A lightness", "io.image(number, colors=(INK, PAPER))", draw, under, f"{0.5 + at_the_cross():.2f} of white at the cross. Most of a noise is near its middle, so most of the page is grey.")


# As a height.


def heights() -> Element:
    metres = (VALUES - ISLANDS) * RELIEF

    def draw(pen: Graphics) -> None:
        pen.scale(SMALLER)
        pen.translate(-WINDOW.left, -WINDOW.top)
        filled(pen, "#cdc7b8", "evenodd")
        lines(pen, contours(WINDOW, metres, 0), closed=True)
        for level in range(-100, 61, 10):
            stroked(pen, INK, 2.4 if level == 0 else 0.75)
            lines(pen, contours(WINDOW, metres, level), closed=True)
        stroked(pen, RED, 1.4, (5, 4), "butt")
        pen.line(WINDOW.left, CROSS[1], WINDOW.left + 320, CROSS[1])
        pen.reset_transform()
        crossed(pen)

    def under(pen: Graphics) -> None:
        across = np.linspace(WINDOW.left, WINDOW.left + 320, 257)
        level = WINDOW.at(metres, np.column_stack([across, np.full(257, CROSS[1])]))
        x, y = (across - WINDOW.left) * SMALLER, 18 - level * STEEP
        filled(pen, "#cdc7b8")
        pen.polygon(np.vstack([np.column_stack([x, y]), [(SIDE, 56), (0, 56)]]))
        stroked(pen, INK, 1.3)
        pen.polygon(np.column_stack([x, y]), closed=False)
        stroked(pen, INK, 0.7, (2, 2), "butt")
        pen.line(0, 18, SIDE, 18)
        filled(pen, RED)
        pen.circle((CROSS[0] - WINDOW.left) * SMALLER, 18 - float(np.interp(CROSS[0], across, level)) * STEEP, 3)
        words(pen, f"along the broken line, made {STEEP / (SMALLER * MILE / 1852):.0f} times as steep", 0, 68, 10, ASH)
    return reading("A height", "contours(number, level)", draw, under, f"{abs((at_the_cross() - ISLANDS) * RELIEF):.0f} metres of water at the cross. Where one value holds is a line, so it closes or leaves the page. It is steep where they crowd.")


# As a heading.


def headings() -> Element:
    way = WINDOW.curl(SMOOTH)

    def draw(pen: Graphics) -> None:
        apart = np.arange(WINDOW.left + 8, WINDOW.left + 320, 16)
        places = np.stack(np.meshgrid(apart, np.arange(WINDOW.top + 8, WINDOW.top + 320, 16)), axis=-1).reshape(-1, 2)
        here = WINDOW.at(way, places)
        fast, turned = np.hypot(*here.T), np.arctan2(here[:, 1], here[:, 0])
        stroked(pen, INK, 1.2)
        pen.instances(Path.polygons([[(-0.5, 0), (0.5, 0)], [(0.22, -0.16), (0.5, 0), (0.22, 0.16)]], closed=False), shown(places), rotate=turned,
                      scale=4 + 10 * np.minimum(fast / np.percentile(fast, 90), 1), stroke_scaling=False)
        crossed(pen)

    def under(pen: Graphics) -> None:
        turned = np.arctan2(way[..., 1], way[..., 0]).ravel() % tau
        counts, _ = np.histogram(turned, bins=32, range=(0, tau))
        filled(pen, INK)
        for index, count in enumerate(counts):
            pen.rect(index * 8, 54 - count / counts.max() * 50, 7, count / counts.max() * 50)
        stroked(pen, INK, 1, cap="butt")
        pen.line(0, 54.5, SIDE, 54.5)
        for share, name in ((0, "east"), (0.25, "south"), (0.5, "west"), (0.75, "north")):
            words(pen, name, share * SIDE, 68, 10, ASH)
    x, y = WINDOW.at(way, CROSS[None])[0]
    return reading("A heading", "(slope_y, -slope_x)", draw, under, f"{np.degrees(np.arctan2(x, -y)) % 360:.0f}° by the compass at the cross: along the level line, and not up it. It is made of the two longest octaves alone, and so it has no small turns.")


# As a push on something else.


def dye(hour: Readable[float]) -> Element:
    """A square with a net on it, carried by the heading. Each pixel is followed back to where it was, and takes the ink of that place.

    So nothing blurs however long it goes on: what is kept is where every pixel came from, and not what colour it was.
    """
    way = WINDOW.curl(SMOOTH) * 6500
    side = np.stack(np.meshgrid(*((np.arange(PIXELS) + 0.5) / PIXELS * 320 + start for start in (WINDOW.left, WINDOW.top))), axis=-1).reshape(-1, 2)
    corners = np.concatenate([start + (end - start) * (np.arange(90) / 90)[:, None] for start, end in zip(BOX, np.roll(BOX, -1, 0))])
    state = {"from": side.copy(), "outline": corners.copy(), "steps": 0, "long": [440.0], "area": [1.0]}
    drawn = signal(0)
    velocity = lambda places: WINDOW.at(way, places)

    def went(places: np.ndarray, seconds: float) -> np.ndarray:
        return places + seconds * velocity(places + seconds / 2 * velocity(places))

    @use_frame(time_step=STEP)
    def go(frame: Frame) -> None:
        state["steps"] += 1
        if state["steps"] > LAP / STEP:
            state.update({"from": side.copy(), "outline": corners.copy(), "steps": 0, "long": [440.0], "area": [1.0]})
        state["from"], state["outline"] = went(state["from"], -STEP), went(state["outline"], STEP)
        outline = state["outline"]
        state["long"].append(float(np.hypot(*(np.roll(outline, -1, 0) - outline).T).sum()))
        state["area"].append(abs(area(outline)) / 110 ** 2)
        drawn.set(drawn.peek() + 1)

    def picture() -> object:
        drawn()
        x, y = (state["from"] - BOX[0]).T
        inside = (x >= 0) & (x < 110) & (y >= 0) & (y < 110)
        net = (x % NET < 2.6) | (y % NET < 2.6)
        pixels = np.empty((PIXELS * PIXELS, 3), dtype=np.uint8)
        pixels[:] = (226, 222, 210)
        pixels[inside] = (20, 20, 16)
        pixels[inside & net] = (226, 222, 210)
        pixels[inside & (x < NET) & (y < NET)] = (228, 0, 43)
        return io.image(pixels.reshape(PIXELS, PIXELS, 3))

    def under(pen: Graphics) -> None:
        drawn()
        across = np.arange(len(state["long"])) * STEP / LAP * (SIDE - 34)
        stroked(pen, FAINT, 1, cap="butt")
        pen.line(0, 54.5, SIDE - 34, 54.5)
        for values, color in ((np.array(state["long"]) / 440, INK), (np.array(state["area"]), RED)):
            if len(values) > 1:
                stroked(pen, color, 1.6)
                pen.polygon(np.column_stack([across, 54 - 6 * values]), closed=False)
            words(pen, f"{values[-1]:.1f}", across[-1] + 5, 57 - 6 * values[-1] - (5 if color == INK else -2), 10, color, 700)
        words(pen, "how long its edge is, and in red how large it is", 0, 68, 10, ASH)

    held = kit.well(image(computed(picture), width=SIDE, height=SIDE, image_rendering="pixelated"), height=SIDE)
    return kit.figure(held, pictured(under, 72, background="transparent"), label="A push on something else", code="places + step * heading(places)",
                      caption="The net is sheared and folded, and its edge grows without end, but no part of it is squeezed: what this heading brings in at one side it takes out at another.")


# As a delay.


def delays(hour: Readable[float]) -> Element:
    """The number as the hour of high water: a column at every gauge, which rises when the tide has come to it."""
    low, high = float(VALUES.min()), float(VALUES.max())
    late = (VALUES - low) / (high - low) * HOURS
    places = np.stack(np.meshgrid(np.arange(WINDOW.left + 10, WINDOW.left + 320, 17), np.arange(WINDOW.top + 22, WINDOW.top + 324, 17)), axis=-1).reshape(-1, 2)
    waits, places = WINDOW.at(late, places), shown(places)
    hours = [contours(WINDOW, late, each) for each in range(1, 12)]

    def level(wait: np.ndarray, now: float) -> np.ndarray:
        since = (now - wait + 1.5) % HOURS
        return motion.smoothstep(0, 1.5, since) * (1 - motion.smoothstep(1.5, 5.0, since))

    def draw(pen: Graphics) -> None:
        now = (hour() + BEGINS) % HOURS
        with pen.state():
            pen.scale(SMALLER)
            pen.translate(-WINDOW.left, -WINDOW.top)
            stroked(pen, "#b9b2a1", 0.9)
            for found in hours:
                lines(pen, found, closed=True)
            stroked(pen, RED, 2)
            lines(pen, contours(WINDOW, late, now), closed=True)
        up = level(waits, now)
        filled(pen, INK)
        pen.instances(Path.rect(-2.6, -1, 5.2, 1), places, scale=np.column_stack([np.ones(len(places)), 1.2 + 11.5 * up]))
        crossed(pen)

    def under(pen: Graphics) -> None:
        now = (hour() + BEGINS) % HOURS
        across = np.linspace(0, HOURS, 129)
        share = np.array([level(waits, each).mean() for each in across])
        filled(pen, INK)
        pen.polygon(np.vstack([np.column_stack([across / HOURS * SIDE, 54 - share * 100]), [(SIDE, 54), (0, 54)]]))
        stroked(pen, RED, 1.6, cap="butt")
        pen.line(now / HOURS * SIDE, 0, now / HOURS * SIDE, 58)
        words(pen, "how much of the coast has it, by the hour", 0, 68, 10, ASH)
    return reading("A delay", "smoothstep(0, 1.5, hour - number)", draw, under, f"{float(WINDOW.at(late, CROSS[None])[0]):.1f} hours at the cross. Each column is a gauge and rises when high water has come to it. The red line is where it is now.")


def reading(name: str, code: str, draw, under, said: str) -> Element:
    return kit.figure(pictured(draw, SIDE), pictured(under, 72, background="transparent"), label=name, code=code, caption=said)


def shapes_of_a_field() -> Element:
    """What each word of the library that takes a field asks one for."""
    rows = [
        ("motion.noise", "one tuple of columns, (x, y)", "a number for each", "all at once"),
        ("a force of sigil.physics", "rows of places, and rows of speeds", "a row (x, y) for each", "all at once"),
        ("Path.transformed", "x and y, two arrays", "two arrays", "all at once"),
        ("world.heightfield", "u and v, from 0 to 1", "a number", "a place at a time"),
        ("world.parametric", "u and v, from 0 to 1", "three numbers", "a place at a time"),
        ("compositor.shader", "uv, from 0 to 1", "a colour, in WGSL", "on the device"),
        ("io.image", "nothing: it is handed the array", "from 0 to 1, 256 of them", "all at once"),
    ]
    return kit.figure(kit.table(rows, heads=("a field is taken by", "it is asked", "and answers", "how"), left=(1, 2, 3)), label="Seven words that take a field, and what each takes for one",
                      caption="There is no word for a field, so the one number of this sheet is a function of two arrays and is made over for each of these.")


def section(hour: Readable[float]) -> list[Element]:
    return [
        kit.comparison(lightness(), heights(), headings(), dye(hour), delays(hour)),
        kit.columns(shapes_of_a_field(), kit.figure(
            kit.listing("def number(x, y, octaves=5):", "    for octave in range(octaves):", "        finer = 2 ** octave / 330", "        across, down = turned(x, y, 0.6 + 1.9 * octave)",
                        "        total += 0.48 ** octave * noise((across * finer, down * finer),", '                                        seed=f"{SEED} {octave}")', marked=("turned", "seed"), font_size=12),
            label="The number itself", caption="Five octaves, each half as long as the last and about half as strong. Each is turned off the one before. Section 4 shows what comes of it where they are not."), spans=(7, 5)),
    ]
