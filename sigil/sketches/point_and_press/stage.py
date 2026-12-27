"""The large picture: the yard with the instrument in it, the marks that are laid over it, and the hand that works it by itself."""

from collections.abc import Sequence
from math import cos, dist, sin
from operator import eq

from sigil import Frame, Graphics, kit, use_frame
from sigil.elements import box, canvas, text
from sigil.signals import computed, signal
from sigil.world import camera

from .instrument import instrument
from .lines import Pair, aimed, along, between, pieces, runs_seen, toward
from .survey import SPEED, Survey, bearing_of, name_of
from .yard import BLOCK, PEGS, SOIL, STAFF, TABLE, TABLE_HIGH, TRUNNION, Yard

INK, RED, PAPER = (getattr(kit.PALETTE, name) for name in ("foreground", "warm", "background"))
WIDE, HIGH = 1360, 720
AWAY = 3.0                                      # the seconds a yard is left as somebody made it before it goes by itself again
EYE = {"position": (-0.9, 3.5, 7.2), "target": (0.12, 0.54, 0.0), "fov": "28deg"}
STUDIO = {"reach": 3.4, "target": (0, 0.4, 0), "ground": SOIL}

#: Where a script may send the hand, by name: a place of the yard, or a function of the survey that says where it is now.
PLACES = {
    **{f"peg {index + 1}": (x + 0.01, 0.3, z + 0.05) for index, (x, _, z) in enumerate(PEGS)},
    "the ground": (0.75, 0.0, 1.75), "a step": (2.0, 0.28, -0.86), "the glass": (-1.25, 0.86, -1.72), "the wall": (-2.05, 0.95, -1.62),
    "the low wall": (0.2, 1.05, -0.55), "the turntable": (TABLE[0] - 0.52, TABLE_HIGH, TABLE[1] + 0.14), "the block": (TABLE[0], TABLE_HIGH + BLOCK[1], TABLE[1]),
    "the brake": (2.58, 0.03, 1.42), "the first pole": (-1.02, 0.62, 1.5),
    "the foot of the head": (TRUNNION[0] - 0.105, TRUNNION[1] - 0.185, TRUNNION[2] + 0.05),
    "the head": (TRUNNION[0] + 0.02, TRUNNION[1] - 0.185, TRUNNION[2] + 0.12),
}
#: The places that go round with the head, as the head has them.
TURNING = {"the clamp": (0.055, -0.183, 0.19), "the slow screw": (-0.055, -0.183, 0.16), "the lid": (-0.108, 0.13, 0.0), "the telescope": (0.0, 0.03, -0.09)}
#: What is said beside each thing that answers a touch, where in the picture, and from which side of it the line to the thing sets out.
CALLED = {
    "the lid": (lambda survey: f"hood of the level, {'open' if survey.lid() else 'shut'}: click", 24, 196, "right"),
    "the telescope": (lambda survey: "telescope: drag up and down", 24, 222, "right"),
    "the foot of the head": (lambda survey: "head: held by the clamp" if survey.clamped() else "head: drag round", 24, 330, "right"),
    "the slow screw": (lambda survey: "slow screw: wheel over the head" if survey.clamped() else "slow screw: wheel, once clamped", 340, 330, "left"),
    "the clamp": (lambda survey: f"clamp, {'down' if survey.clamped() else 'up'}: click", 340, 354, "left"),
    "the brake": (lambda survey: f"brake, {'on' if survey.braked() else 'off'}: click", 1172, 590, "top"),
}


def label(pen: Graphics, words: str, x: float, y: float, color: str = INK, on: str = PAPER) -> None:
    """Words on a slip of paper, their left end at a place."""
    pen.text_style(font_family="Helvetica Neue", font_size=13, font_weight=600, font_variant_numeric="tabular-nums")
    pen.text_align("left", "alphabetic")
    layout = pen.text_layout(words)
    pen.no_stroke()
    pen.fill(on)
    pen.rect(x - 5, y - 13, layout.width + 10, 18)
    pen.fill(color)
    pen.text(layout, x, y)


def arrow(pen: Graphics, x: float, y: float, held: bool) -> None:
    """The pointer of the one who is not there."""
    tip = [(0, 0), (0, 17.5), (4.2, 13.6), (7, 20), (10, 18.7), (7.2, 12.4), (12.8, 12)]
    if held:
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(2)
        pen.circle(x, y, 15)
    pen.fill("white")
    pen.stroke(INK)
    pen.stroke_width(1.4)
    pen.polygon([(x + a, y + b) for a, b in tip])


class Stage:
    """The picture, and what is asked of it in every frame."""

    def __init__(self, survey: Survey, script: Sequence[tuple], again: float):
        self.survey, self.script, self.again = survey, script, again
        self.yard = Yard(survey, live=True)
        self.tool, self.head, self.barrel = instrument(survey, live=True)
        self.space = kit.studio(self.yard.all, self.tool, camera(**EYE), floor=-0.162, background="#a29c90", width=WIDE, height=HIGH, key="yard", **STUDIO)
        survey.space, survey.table = self.space, self.yard.table
        self.alone, self.clock, self.said, self.left = signal(True), 0.0, 0, 0.0
        self.held = signal(False)
        self.pointing = signal(((0.0, 0.0), [], [], ""), equals=eq)
        self.lines = signal([], equals=eq)
        self.length = signal(None, equals=eq)
        self.over = canvas(self.mark, position="absolute", inset=0, pointer_events="none", key="marks")
        self.under = canvas(self.stretch, position="absolute", inset=0, pointer_events="none")
        self.called = signal([], equals=eq)
        self.names = canvas(self.call, position="absolute", inset=0, pointer_events="none")
        self.hand = canvas(lambda pen: self.alone() and arrow(pen, *self.pointing()[0], self.held()), position="absolute", inset=0, pointer_events="none")
        self.element = box(
            self.space, self.names, self.under, self.over, self.hand,
            text(computed(lambda: "Nobody is here, so it goes by itself. Come over it and it is yours." if self.alone() else
                          "Click: a pole, or a target on a wall. Double click: take it up. What else is touched has its name beside it."),
                 position="absolute", left=16, top=14, font_size=12, color="#f4f2ed", pointer_events="none"),
            position="relative", width=WIDE, height=HIGH, overflow="hidden")
        survey.reset()
        use_frame(self.go)

    # In every frame.

    def go(self, frame: Frame) -> None:
        survey = self.survey
        if not survey.braked.peek():
            survey.turned.set(survey.turned.peek() + SPEED * frame.delta)
        x, y = frame.pointer.x, frame.pointer.y
        inside = frame.pointer.inside and self.space.contains_point(x, y)
        if inside or survey.held and not self.alone.peek():
            if self.alone.peek():
                survey.let_go()
                self.held.set(False)
            self.alone.set(False)
            self.left = frame.time
        else:
            if not self.alone.peek():
                if frame.time < self.left + AWAY:
                    survey.nowhere()
                    self.pointing.set(((-99.0, -99.0), [], [], ""))
                    self.stretched()
                    return
                self.alone.set(True)
                self.clock = 0.0
                self.said = 0
                survey.reset()
            self.clock += frame.delta
            x, y = self.act()
        survey.point_at(x, y)
        found, here = survey.seen(), self.over.to_local
        ring = [None if point is None else self.seen_at(point) for point in survey.ring.peek()]
        stem = [self.seen_at(point) for point in survey.stem.peek()]
        self.pointing.set((here(x, y), pieces([*ring, ring[0]] if ring else []), stem, f"{name_of(found)}, {found.distance:.2f} m" if found and ring else ""))
        self.stretched()

    def seen_at(self, point) -> Pair:
        x, y, _ = self.space.project(point)
        x, y = self.over.to_local(x, y)
        return round(x, 2), round(y, 2)

    def parts(self, start, end, count: int = 24) -> list[tuple[bool, list[Pair]]]:
        """A line through the yard as it is seen: in runs that nothing stands before and runs that are behind something."""
        return runs_seen(self.space, [between(start, end, step / count) for step in range(count + 1)], self.seen_at)

    def name_all(self) -> None:
        """Where each thing that is touched is now, and whether it is seen from here or behind what turns with it."""
        eye, found = self.space.ray(*self.space.to_global(1, 1)).origin, []
        for name in CALLED:
            point = self.head.to_global(TURNING[name]) if name in TURNING else PLACES[name]
            far = dist(eye, point)
            stands = next((met.distance for met in self.space.raycast(eye, toward(eye, point)) if met.body.key not in ("shade", "pole")), far)
            found.append((name, self.seen_at(point), stands > far - 0.03))
        self.called.set(found)

    def stretched(self) -> None:
        """The tape between the last two poles, and the sight of the instrument to what it meets first."""
        self.name_all()
        survey, drawn = self.survey, []
        tops = survey.tops()
        self.length.set(None)
        if len(tops) == 2:
            start, end = tops
            way, whole = toward(start, end), dist(start, end)
            stops = next((met for met in survey.cast(along(start, way, 0.03), way) if met.distance < whole - 0.06 and met.body.key not in ("pole", "glass")), None)
            for open_, run in self.parts(start, end):
                drawn.append(("tape" if open_ else "tape behind", run))
            self.length.set((whole, name_of(stops) if stops else None))
            middle = self.seen_at(between(start, end, 0.36))
            drawn.append((f"{whole:.2f} m" + (f", if the {name_of(stops)} were not there" if stops else ""), [middle]))
        way = aimed(survey.yaw.peek(), survey.pitch.peek())
        start = along(TRUNNION, way, 0.225)
        met = next(iter(survey.cast(start, way)), None)
        end = met.point if met else along(start, way, 6)
        drawn += [("sight" if open_ else "sight behind", run) for open_, run in self.parts(start, end)]
        if met:
            drawn.append(("sight ends", [self.seen_at(end)]))
        self.lines.set(drawn)

    # What is drawn over the picture.

    def mark(self, pen: Graphics) -> None:
        (x, y), ring, stem, words = self.pointing()
        pen.stroke(INK + "66")
        pen.stroke_width(0.8)
        for start, end in (((0, y), (x - 9, y)), ((x + 9, y), (WIDE, y)), ((x, 0), (x, y - 9)), ((x, y + 9), (x, HIGH))):
            pen.line(*start, *end)
        if not stem:
            return
        pen.no_fill()
        for color, width in ((INK, 5.5), ("white", 3)):
            pen.stroke(color)
            pen.stroke_width(width)
            for run in ring:
                pen.polygon(run, closed=False)
            pen.line(*stem[0], *stem[1])
        pen.fill(INK)
        pen.no_stroke()
        pen.circle(*stem[1], 5.5)
        pen.fill("white")
        pen.circle(*stem[1], 4)
        label(pen, words, stem[1][0] + 14, stem[1][1] + 1, on=RED, color="white")

    def call(self, pen: Graphics) -> None:
        """The name of each thing that is touched and how, with a line to it, which is broken where the thing is behind another."""
        pen.text_style(font_family="Helvetica Neue", font_size=12, font_weight=500)
        for name, (x, y), is_seen in self.called():
            says, left, foot, end = CALLED[name]
            laid = pen.text_layout(says(self.survey))
            color = "#f4f2ed" if end == "right" else INK
            pen.no_stroke()
            pen.fill(color)
            pen.text(laid, left, foot)
            pen.no_fill()
            pen.stroke(color)
            pen.stroke_width(1)
            pen.stroke_dasharray(() if is_seen else (2, 3))
            pen.line(*{"left": (left - 5, foot - 4), "right": (left + laid.width + 5, foot - 4), "top": (left + 0.5 * laid.width, foot - 13)}[end], x, y)
            pen.stroke_dasharray(())
            pen.no_stroke()
            pen.fill(color)
            pen.circle(x, y, 2)

    def stretch(self, pen: Graphics) -> None:
        pen.no_fill()
        pen.stroke_linecap("butt")
        for kind, run in self.lines():
            pen.stroke_dasharray(())
            if kind.startswith("tape"):
                pen.stroke("#fbfaf6" if kind == "tape" else "#fbfaf699")
                pen.stroke_width(4)
                if kind == "tape":
                    pen.stroke([("#fbfaf6", 3), (INK, 5)])
                else:
                    pen.stroke_width(1.6)
                    pen.stroke_dasharray((5, 4))
                pen.polygon(run, closed=False)
            elif kind == "sight" or kind == "sight behind":
                pen.stroke(RED)
                pen.stroke_width(1.8 if kind == "sight" else 1.2)
                if kind != "sight":
                    pen.stroke_dasharray((4, 4))
                pen.polygon(run, closed=False)
            elif kind == "sight ends":
                pen.stroke(RED)
                pen.stroke_width(2)
                x, y = run[0]
                pen.line(x - 7, y - 7, x + 7, y + 7)
                pen.line(x - 7, y + 7, x + 7, y - 7)
            else:
                label(pen, kind, run[0][0] - 24, run[0][1] - 9)
                pen.no_fill()

    # The one who is not there.

    def place(self, name) -> Pair:
        """Where on the page a named place is now."""
        survey = self.survey
        if name == "off the picture":
            return self.over.to_global(WIDE * 0.46, -34)
        if name == "round to the staff":
            # The hand has the head a little beside its axis, so it goes as much beside the staff.
            bearing = survey.start + bearing_of(STAFF)
            point = along(TRUNNION, (sin(bearing), 0, cos(bearing)), 1.5)
        else:
            point = self.head.to_global(TURNING[name]) if name in TURNING else PLACES[name]
        x, y, _ = self.space.project(point)
        return x, y

    def act(self) -> Pair:
        """What the script has it do by now, and where it has it be."""
        survey = self.survey
        if self.clock >= self.again:
            self.clock, self.said = 0.0, 0
            survey.reset()
        while self.said < len(self.script) and self.script[self.said][0] <= self.clock:
            _, name, *what = self.script[self.said]
            self.said += 1
            if what:
                self.do(what[0], *self.place(name))
        done, ahead = self.script[max(0, self.said - 1)], self.script[min(self.said, len(self.script) - 1)]
        (ax, ay), (bx, by) = self.place(done[1]), self.place(ahead[1])
        share = min(1.0, max(0.0, (self.clock - done[0]) / max(1e-6, ahead[0] - done[0])))
        share = share * share * (3 - 2 * share)
        x, y = ax + share * (bx - ax), ay + share * (by - ay)
        if survey.held == "head":
            survey.turn_with(x, y)
        return x, y

    def do(self, what: str, x: float, y: float) -> None:
        survey = self.survey
        survey.point_at(x, y)
        self.held.set(what in ("click", "double click", "hold"))
        if what == "click":
            survey.plant()
        elif what == "double click":
            where = survey.seen()
            made = min(survey.standing.peek(), key=lambda each: dist(each.place, where.point), default=None) if where else None
            if made:
                survey.take_up(made)
        elif what == "hold":
            survey.take_hold(x, y)
        elif what == "let go":
            survey.let_go()
        elif what == "wheel":
            survey.fine(3)
        elif what in ("clamp", "lid", "brake"):
            survey.flip(what)

