"""The still life at the head of the sheet: ten rows of a list, laid one after another, a stroke at a time.

LAYING is the drawing. A row is what is drawn, with what, in what, how a light becomes a pressure and how the stick is held.
What a finished row left is kept as a picture; the row that is being laid goes on from there.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import cached_property
from math import atan2, degrees

import numpy as np

from sigil import Frame, Graphics, Path, brush, kit, use_frame
from sigil.brush import Brush
from sigil.color import rgba
from sigil.elements import box, canvas, image, text
from sigil.motion import noise
from sigil.signals import computed, signal

from brushes import paper
from brushes.forms import STALK, WINDOW, Line, Still, bowed, curve, jug, pear, silhouette, table_at
from brushes.paper import TONED, Sheet
from brushes.tools import CHALK, SANGUINE, SOOT, STICK, darker, lighter

WIDE, HIGH = 900, 640
REST = 8.0                                      # seconds that the finished drawing stands
STILL = Still({**jug(-0.68, -0.30), "pear": pear(0.64, 0.14)}, table_at((-1.5, 1.4), (-2.2, 2.3)), scale=206, middle=(418, 512))
PEAR_AT = np.array([0.64, 0.14])
LEAD = replace(brush.pencil, size=2.2)


@dataclass
class Row:
    """A row of the drawing."""
    what: str
    lines: Callable[[], list[Line]]
    tool: Brush
    word: str                                   # and what it is called in the code
    ink: str
    press: Callable[[np.ndarray], np.ndarray]   # how hard, for how light it is
    seconds: float
    called: str                                 # the tool as it is spoken of
    how: str = "dry"                            # what the paper makes of it
    tilt: tuple[float, float] = (0.0, 0.0)      # how far down it is laid where it is pressed, and where it only passes over
    strength: float = 0.94

    @cached_property
    def strokes(self) -> list[Line]:
        return [part for line in self.lines() for part in line.where(self.press(line.light) > 0.03)]

    def lean(self, light: np.ndarray) -> np.ndarray:
        """How far down the stick lies. A hand that wants a dark stands it up, and rolls it on to its side to let the tone go."""
        pressed, passing = self.tilt
        return passing + (pressed - passing) * np.clip(self.press(light) / 0.6, 0, 1)

    @cached_property
    def pace(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """When the hand is at each place of the row, how far it has gone by then, and how fast it goes: slowly out of a start, round a bend and to an end."""
        when, gone, fast, now = [], [], [], 0.0
        for number, stroke in enumerate(self.strokes):
            step = np.gradient(stroke.at, axis=0)
            bend = np.abs(np.gradient(np.unwrap(np.arctan2(step[:, 1], step[:, 0])))) / np.maximum(np.hypot(*step.T), 1e-6)
            share = stroke.along / stroke.along[-1]
            speed = (0.22 + 0.78 * np.sin(np.pi * share) ** 0.6) / (1 + 45 * np.minimum(bend, 0.1))
            taken = np.concatenate([[0], np.cumsum(np.diff(stroke.along) / (0.5 * (speed[1:] + speed[:-1])))])
            when.append(now + taken)
            gone.append(self.begins[number] + stroke.along)
            fast.append(speed)
            now += taken[-1] + 12               # and it is lifted, and set down again
        whole = now / self.seconds
        return np.concatenate(when) / whole, np.concatenate(gone), np.concatenate(fast) * whole

    @cached_property
    def begins(self) -> np.ndarray:
        """How far the hand has gone when it sets out on each stroke, and when it has done with the last."""
        return np.concatenate([[0], np.cumsum([stroke.along[-1] for stroke in self.strokes])])

    def lay(self, sheet: Sheet, start: float, end: float) -> None:
        """The part of the row between two distances along it, over what is on the sheet."""
        first, last = np.searchsorted(self.begins, start, "right") - 1, np.searchsorted(self.begins, end, "left")
        parts = [(number, self.strokes[number]) for number in range(max(first, 0), min(last, len(self.strokes)))]
        if not parts:
            return
        places = np.concatenate([stroke.at for _, stroke in parts])
        (left, top), (right, foot) = places.min(0) - 3 * self.tool.size, places.max(0) + 3 * self.tool.size

        def draw(pen: Graphics):
            for number, stroke in parts:
                long = stroke.along[-1]
                brush.paint(pen, stroke.path(), self.tool, color="white", pressure=self.press(stroke.light), at=stroke.along,
                            tilt=self.lean(stroke.light), seed=number, start=max((start - self.begins[number]) / long, 0),
                            end=min((end - self.begins[number]) / long, 1))

        sheet.lay(draw, (left, top, right - left, foot - top))


def ruled(places, light: float = 0.3) -> Line:
    """A line of the setting out, straight from place to place, as a hand draws it: not quite."""
    path = Path.polygon([tuple(place) for place in places], closed=False)
    at = np.array([path.point_at_length(along)[:2] for along in np.linspace(0, path.length(), max(int(path.length() / 5), 8))])
    at += 0.8 * np.stack([noise((at[:, 0], at[:, 1]), -1, 1, frequency=0.02, seed=seed) for seed in (1, 2)], 1)
    return Line(at, np.full(len(at), light))


def setting_out() -> list[Line]:
    """The upright of each body, the rounds it is turned from, both outlines, and the rays that find where the shadows end."""
    round_about = np.linspace(-0.55, 0.55, 90)
    made = []
    for name, middle, top in (("jug", np.array([-0.68, -0.30]), 1.86), ("pear", PEAR_AT, 1.44)):
        made.append(ruled(STILL.seen(np.array([[*middle, -0.06], [*middle, top]]))))
        for along in (0.10, 0.42, 0.66, 0.995) if name == "jug" else (0.30, 0.46, 0.8):
            made.append(Line(STILL.seen(STILL.things[name].place(along, round_about)), np.full(90, 0.3)))
        edge = STILL.outline(name)
        made.append(Line(np.array([edge.point_at_length(at)[:2] for at in np.linspace(0, edge.length(), 260)]), np.full(260, 0.3)))
    for tip in (np.array([-0.24, -0.30, 1.70]), np.array([*(PEAR_AT + (0.16, 0)), 1.26])):
        made.append(ruled([STILL.seen(tip - 0 * WINDOW + 0.5 * WINDOW), STILL.cast(tip[None])[0]]))
    return [*made, ruled([(26, 402), (WIDE - 26, 398)])]


def on_the_wall() -> list[Line]:
    """Slanting lines behind the lit sides, and away into nothing: a light body reads by the dark that it stands against."""
    behind = paper.inside(Path.rect(24, 24, WIDE - 48, 374), WIDE, HIGH) * (1 - paper.inside(silhouette(STILL), WIDE, HIGH))
    behind *= 1 - paper.inside(STILL.outline("pear"), WIDE, HIGH)
    lines, chance = [], np.random.default_rng(4)
    for ruling in brush.hatch(Path.rect(24, 24, WIDE - 48, 374), 21, angle="-52deg", jitter=0.3, seed=3).subpaths():
        at = np.array([ruling.point_at_length(along)[:2] for along in np.linspace(0, ruling.length(), max(int(ruling.length() / 4), 6))])
        x, y = at.T
        off = np.minimum(np.hypot((x - 190) / 230, (y - 250) / 190), np.hypot((x - 520) / 95, (y - 330) / 130) + 0.12)
        light = chance.uniform(0.10, 0.24) + 0.5 * np.clip(off * chance.uniform(0.75, 1.2), 0, 1) ** 1.6
        free = behind[np.clip(y * paper.FINE, 0, HIGH * paper.FINE - 1).astype(int), np.clip(x * paper.FINE, 0, WIDE * paper.FINE - 1).astype(int)] > 0.5
        lines += Line(at, np.where(free, light, 1)).where(free)
    return lines


def contours() -> list[Line]:
    """A stalk, the lip, and the few places where an edge has to be found again."""
    stalk = curve(STALK)
    seen = STILL.seen(np.stack([PEAR_AT[0] + bowed(np.array(1.24)) - 0.02 + stalk[:, 0], np.full(len(stalk), PEAR_AT[1]), stalk[:, 1]], 1))
    made = [Line(seen + (aside, 0), np.linspace(0.05, 0.3, len(seen))) for aside in (-1.6, 0, 1.4)]
    round_about = np.linspace(-0.5, 0.5, 170)
    for along, dark in ((0.998, 0.16), (0.085, 0.34)):
        made += [Line(line.at, np.full(len(line.at), dark) + 0.25 * np.clip(line.light, 0, 1))
                 for line in STILL.line("jug", np.full(170, along), round_about)]
    for name in ("jug", "pear"):
        edge = STILL.outline(name)
        at = np.array([edge.point_at_length(along)[:2] for along in np.linspace(0, edge.length(), 500)])
        middle = at.mean(0)
        low = (at[:, 1] > middle[1] + (60 if name == "jug" else 40)) & (at[:, 0] > middle[0] - 40)
        made += Line(at, np.where(low, 0.2, 1)).where(low)
    return made


def shaded_edge() -> list[Line]:
    """The last of every round on the dark side, where the table sends some light back."""
    made = []
    for name, between in (("jug", (0.30, 0.66)), ("pear", (0.26, 0.60))):
        for line in STILL.rounds(name, 26, between):
            share = line.along / line.along[-1]
            made += Line(line.at, np.where(line.light < 0.4, np.clip((share - 0.90) / 0.05, 0, 1) * np.clip((0.995 - share) / 0.02, 0, 1), 0)).where(share > 0.9)
    return made


def rounds(*names: str, close: float = 1.0) -> Callable[[], list[Line]]:
    counts = {"jug": 62, "handle": 34, "neck": 13, "pear": 50}
    return lambda: [line for name in names for line in STILL.rounds(name, round(counts[name] * close))]


LIGHTS = np.linspace(0, 1, 61)
HELD = lambda light: 0 * light + 0.55
LAYING = [
    Row("Set out", setting_out, LEAD, "LEAD", "#3c3a38", HELD, 3.5, "a hard pencil", how="lead", strength=0.7),
    Row("The wall", on_the_wall, STICK, "STICK", SOOT, lambda light: darker(light, 0.62, 1.1, 0.74), 4, "charcoal, on its side", tilt=(0.45, 0.9)),
    Row("The shadows", lambda: STILL.lengths("table", 40), STICK, "STICK", SOOT, lambda light: darker(light, 0.5, 0.9, 0.7), 3.5, "charcoal, on its side", tilt=(0.6, 1)),
    Row("Jug, its dark", rounds("jug", "handle", "neck"), STICK, "STICK", SOOT, darker, 6, "charcoal, stood up", tilt=(0, 0.45)),
    Row("Pear, its blush", rounds("pear", close=0.8), replace(brush.pastel, size=12, hardness=1), "RED", SANGUINE,
        lambda light: 0.5 * np.exp(-((light - 0.46) / 0.16) ** 2), 3, "red chalk"),
    Row("Pear, its dark", rounds("pear"), STICK, "STICK", SOOT, darker, 4, "charcoal, stood up", tilt=(0, 0.45)),
    Row("Accents", lambda: [line for name in ("jug", "pear", "neck") for line in STILL.lengths(name, 70)], replace(STICK, size=5), "STICK", SOOT,
        lambda light: darker(light, 0.17, 0.6, 1), 3, "charcoal, pressed"),
    Row("White", rounds("jug", "handle", "pear"), STICK, "STICK", CHALK, lighter, 5, "white chalk", tilt=(0, 0.5)),
    Row("Lifted", shaded_edge, replace(STICK, size=8), "ERASER", TONED, lambda light: 0.5 * light, 1.5, "a kneaded eraser", how="lifted"),
    Row("Found again", contours, replace(brush.ink, size=3.2, pressure=1), "INK", "#1b1512", lambda light: np.clip(0.95 - light, 0.04, 1), 2.5, "pen and ink", how="ink"),
]
STARTS = np.concatenate([[0], np.cumsum([row.seconds for row in LAYING])])
LOOP = STARTS[-1] + REST


class Laid:
    """The drawing as it stands at a time, and the pictures that each row began from."""

    def __init__(self):
        self.sheet = Sheet(WIDE, HIGH, TONED)
        bodies = np.maximum(paper.inside(silhouette(STILL), WIDE, HIGH), paper.inside(STILL.outline("pear"), WIDE, HIGH)) > 0.5
        self.before, self.bare, self.middle, self.maps = [self.sheet.drawn.copy()], [], [], []
        for row in LAYING:
            row.lay(self.begin(row), 0, row.begins[-1])
            self.before.append(self.sheet.drawn.copy())
            # A pixel counts as drawn on where it differs from its paper by more than the paper differs from itself. One that
            # is bare is of the middle tone where most of what lies about it is bare as well. The others are pinholes in a tone.
            bare = self.sheet.changed() < 0.1
            middle = bare & (paper.about(bare.astype(np.float32), 7) > 0.6)
            self.bare.append(float(bare[bodies].mean()))
            self.middle.append(float(middle[bodies].mean()))
            self.maps.append(map_of(bodies, middle, bare))
        self.row, self.gone = len(LAYING) - 1, LAYING[-1].begins[-1]

    def begin(self, row: Row) -> Sheet:
        return self.sheet.passage(row.how, row.ink, row.strength)

    def stand(self, number: int, share: float) -> None:
        """Lays what is missing, or begins the row again where the time has gone back."""
        row = LAYING[number]
        when, far, _ = row.pace
        gone = float(np.interp(share * row.seconds, when, far))
        if number != self.row or gone < self.gone:
            self.sheet.drawn[:] = self.before[number]
            self.sheet.pixels[:] = self.before[number][..., :3] / np.float32(255)
            self.begin(row)
            self.row, self.gone = number, 0.0
        if gone > self.gone:
            row.lay(self.sheet, self.gone, gone)
            self.gone = gone

    def hand(self) -> dict[str, float]:
        """What the hand does at the end of what is laid."""
        row = LAYING[self.row]
        number = min(int(np.searchsorted(row.begins, self.gone, "right")) - 1, len(row.strokes) - 1)
        stroke = row.strokes[number]
        at = min(self.gone - row.begins[number], stroke.along[-1])
        x, y = (np.interp(at, stroke.along, stroke.at[:, part]) for part in (0, 1))
        place = min(int(np.searchsorted(stroke.along, at)), len(stroke.at) - 2)
        way = atan2(*(stroke.at[place + 1] - stroke.at[place])[::-1])
        light = float(np.interp(at, stroke.along, stroke.light))
        _, far, fast = row.pace
        return {"light": light, "stroke": number + 1, "x": float(x), "y": float(y), "way": way,
                "tilt": float(np.interp(at, stroke.along, row.lean(stroke.light))),
                "pressure": float(np.interp(at, stroke.along, row.press(stroke.light))), "speed": float(np.interp(self.gone, far, fast))}


def map_of(bodies: np.ndarray, middle: np.ndarray, bare: np.ndarray):
    """The two bodies in grey, their middle tone in red and the pinholes in their tones in black, cut out of the sheet."""
    pixels = np.zeros((*bodies.shape, 4), np.uint8)
    for where, color in ((bodies, "#d6d1c6"), (bodies & bare, kit.PALETTE.figure), (bodies & middle, kit.PALETTE.warm)):
        pixels[where] = np.array(rgba(color)) * 255 + 0.5
    down, across = np.flatnonzero(bodies.any(1)), np.flatnonzero(bodies.any(0))
    return paper.picture(np.ascontiguousarray(pixels[down[0]:down[-1] + 1, across[0]:across[-1] + 1]))


def head(time):
    """The drawing, the list it is made from, and what was read of it."""
    laid = Laid()

    held, waited = signal(None), signal(0.0)    # the time a click stopped at, and how long the clicks have stopped for
    hand = signal({"stroke": 0, "x": 0, "y": 0, "way": 0, "tilt": 0, "pressure": 0, "speed": 0, "light": 0})
    row, done = signal(0), signal(False)
    now = computed(lambda: ((time() if held() is None else held()) - waited()) % LOOP)

    def press():
        if held() is None:
            held.set(time())
        else:
            waited.set(waited() + time() - held())
            held.set(None)

    @use_frame
    def lay(_: Frame):
        at = min(now(), STARTS[-1])
        number = min(int(np.searchsorted(STARTS, at, "right")) - 1, len(LAYING) - 1)
        laid.stand(number, float((at - STARTS[number]) / LAYING[number].seconds))
        hand.set(laid.hand())
        row.set(number)
        done.set(now() >= STARTS[-1])

    def picture(pen: Graphics):
        now()
        pen.image(laid.sheet.image(), 0, 0, WIDE, HIGH)
        if not done():
            pen.no_fill()
            pen.stroke(kit.PALETTE.warm)
            pen.stroke_width(1.2)
            pen.circle(hand()["x"], hand()["y"], max(LAYING[row()].tool.size * (0.5 + 0.8 * hand()["tilt"]), 4))

    def words() -> str:
        """The call that lays the stroke now being made, as Row.lay makes it."""
        each = LAYING[row()]
        return (f"sheet.passage(\"{each.how}\", \"{each.ink}\").lay(lambda pen:\n"
                f"    brush.paint(pen, stroke, {each.word}, color=\"white\",\n"
                f"        pressure=press(light),    # {hand()['pressure']:.2f} here\n"
                f"        tilt=lean(light),         # {hand()['tilt']:.2f} here\n"
                f"        at=along, seed={hand()['stroke'] - 1}))")

    rows = [(f"{number}", each.what, each.called, f"{len(each.strokes)}", f"{100 * laid.bare[number - 1]:.0f}%")
            for number, each in enumerate(LAYING, 1)]
    strokes = sum(len(each.strokes) for each in LAYING)

    def dial():
        return kit.figure(box(kit.dial(computed(lambda: hand()["way"]), ticks=12, width=58, height=58), align_items="center"),
                          caption=computed(lambda: f"way it goes, {degrees(hand()['way']):.0f}°"))

    side = box(
        kit.table(rows, heads=("", "a row", "with", "strokes", "left bare"), left=(1, 2), marked=computed(lambda: None if done() else row()),
                  grid_template_columns="20px 92px 1fr 50px 58px"),
        kit.listing(computed(words), marked=("pressure", "tilt", "passage")),
        kit.columns(
            box(kit.meter(computed(lambda: hand()["pressure"]), "pressure", computed(lambda: f"{hand()['pressure']:.2f}")),
                kit.meter(computed(lambda: hand()["tilt"]), "tilt", computed(lambda: f"{hand()['tilt']:.2f}")),
                kit.meter(computed(lambda: hand()["speed"] / LAYING[row()].pace[2].max()), "speed, of its fastest in this row", computed(lambda: f"{hand()['speed']:,.0f} a second")), gap=10),
            dial(), spans=(9, 3)),
        kit.figure(kit.chart(computed(lambda: list(zip(LIGHTS, LAYING[row()].press(LIGHTS)))), at=computed(lambda: hand()["light"]), marked=True, height=118,
                             x=(0, 1), y=(0, 1), x_ticks={0: "dark", 1: "light"}, y_ticks=(0, 0.5, 1)),
                   caption="How hard this row presses, for how light the place is. The dot is where the hand is. A stick is round, so turning it in the fingers does nothing."),
        gap=14)
    states = [box(image(paper.picture(state), width=168, height=168 * HIGH / WIDE), text(f"{number}  {each.what}", classes="caption"), gap=5)
              for number, (state, each) in enumerate(zip(laid.before[1:], LAYING), 1)]
    wide, high = laid.maps[0].width / 6.6, laid.maps[0].height / 6.6
    middle = box(
        kit.numeral(computed(lambda: f"{100 * laid.middle[row()]:.0f}%")),
        box(canvas(lambda pen: pen.image(laid.maps[row()], 0, 0, wide, high), width=wide, height=high, flex_shrink=0),
            text(computed(lambda: "of the pear and the jug is a tone that nobody draws once this row is down, red here: paper left bare with bare paper round it. "
                                  f"Black goes down from it and white goes up. Another {100 * (laid.bare[row()] - laid.middle[row()]):.0f}% is bare in pinholes, between the grains of the black and of the white."),
                 classes="caption"), flex_direction="row", gap=16), gap=10)
    return strokes, box(
        kit.columns(kit.figure(kit.well(canvas(picture, width=WIDE, height=HIGH, on_click=press), padding=0, height=HIGH),
                               caption=computed(lambda: "Click on the drawing to go on." if held() is not None else "Click on the drawing to hold the time. The red ring is as broad as the stick lies.")),
                    side, spans=(8, 4)),
        kit.columns(middle, kit.comparison(states, columns=5, gap=12), spans=(4, 8)), gap=22)
