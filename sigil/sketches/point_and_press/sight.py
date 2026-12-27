"""A line of sight taken apart: the cut it lies in, what the instrument sees of the ground, and what is read through its telescope."""

from math import acos, atan, atan2, ceil, cos, degrees, dist, floor, hypot, pi, sin, sqrt, tau

import numpy as np

from sigil import Frame, Graphics, Path, kit, use_frame
from sigil.elements import Element, box, canvas, grid, row, text
from sigil.signals import computed, signal
from sigil.world import camera

from .lines import aimed, along, angles, first
from .stage import HIGH, STUDIO, Stage
from .survey import name_of
from .yard import DEEP, PEGS, ROUND, STAFF, STEPS, TABLE, TRUNNION, WALLS, Yard
from .yard import WIDE as BROAD

INK, RED, ASH, HAIR, CELL, PAPER = (getattr(kit.PALETTE, name) for name in ("foreground", "warm", "ash", "rule", "cell", "background"))
SMALL = {"font_family": "Helvetica Neue", "font_size": 11, "font_weight": 500, "font_variant_numeric": "tabular-nums"}
#: What the instrument is made of. A ray that starts in it meets it first, and no word of the scene leaves it out.
OWN = {"leg", "circle", "foot screws", "foot of the instrument", "standards", "telescope", "clamp", "lid", "level"}


def number(value: float, digits: int = 2) -> str:
    return f"{round(value, digits) + 0.0:.{digits}f}".replace("-", "\N{MINUS SIGN}")


def three(values, digits: int = 2) -> str:
    return "  ".join(number(value, digits) for value in values)


def minutes(angle: float) -> str:
    """An angle as it is read off a circle, in degrees and minutes."""
    whole = round(degrees(angle % tau) * 60)
    return f"{whole // 60 % 360}° {whole % 60:02d}\N{PRIME}"


def bar(pen: Graphics, x0: float, y0: float, x1: float, y1: float, words: str, color: str = INK) -> None:
    """A length between two places, with its ends marked across and its figure on it."""
    long = hypot(x1 - x0, y1 - y0) or 1
    ax, ay = -(y1 - y0) / long * 4, (x1 - x0) / long * 4
    pen.stroke(color)
    pen.stroke_width(1)
    pen.line(x0, y0, x1, y1)
    pen.line(x0 - ax, y0 - ay, x0 + ax, y0 + ay)
    pen.line(x1 - ax, y1 - ay, x1 + ax, y1 + ay)
    pen.text_style(**SMALL)
    laid = pen.text_layout(words)
    with pen.state():
        pen.translate((x0 + x1) / 2, (y0 + y1) / 2)
        pen.rotate(atan2(y1 - y0, x1 - x0))
        pen.no_stroke()
        pen.fill(CELL)
        pen.rect(-laid.width / 2 - 5, -8, laid.width + 10, 16)
        pen.fill(color)
        pen.text(laid, -laid.width / 2, 4)


def numbered(pen: Graphics, index: int | str, x: float, y: float, color: str = INK) -> None:
    pen.no_stroke()
    pen.fill(color)
    pen.rect(x - 7.5, y - 8, 15, 16)
    pen.fill("white")
    pen.text_style(**SMALL | {"font_weight": 700})
    pen.text_align("center")
    pen.text(f"{index}", x, y + 4)
    pen.text_align("left")


def fanned(pen: Graphics, tags: list[tuple[str, float, float, str]], aside: float, over: float, within: tuple[float, float, float] | None = None) -> None:
    """A number for each place, from the left in the order they are given, in a row over those that lie close, each with a line to its own.

    With ``within``, the middle and the radius of a round, those of places in it stay in it, and the others have none.
    """
    if within:
        cx, cy, radius = within
        tags = [tag for tag in tags if hypot(tag[1] - cx, tag[2] - cy) < radius]
    rows: list[list[tuple[str, float, float, str]]] = []
    for tag in tags:
        if rows and tag[1] - rows[-1][-1][1] < 40:
            rows[-1].append(tag)
        else:
            rows.append([tag])
    for row_ in rows:
        level, places = min(y for _, _, y, _ in row_) - over, []
        for _, to, *_ in row_:
            places.append(max(places[-1] + 20, to + aside) if places else to + aside)
        if within:
            level = max(level, cy - 0.8 * radius)
            past = places[-1] - (cx + sqrt(radius * radius - (level - cy) ** 2) - 14)
            places = [place - max(0.0, past) for place in places]
        for (words, to, y, color), x in zip(row_, places):
            pen.stroke(color)
            pen.stroke_width(0.9)
            pen.line(to, y, x, level + 8)
            numbered(pen, words, x, level, color)


def last_seconds(stage: Stage, shown: float = 8.0) -> Element:
    """How far off the first thing was in the last seconds. The line breaks where one thing gives way to another."""
    past = signal([])

    def note(frame: Frame) -> None:
        seen = stage.survey.seen()
        there = (frame.time, seen.distance, name_of(seen)) if seen else (frame.time, None, None)
        past.set([*(each for each in past.peek() if each[0] > frame.time - shown), there])

    def draw(pen: Graphics) -> None:
        known = [far for _, far, _ in past() if far is not None]
        if not known:
            return
        now, low, high, wide, foot = past()[-1][0], floor(min(known)), ceil(max(known) + 0.01), pen.width - 40, pen.height - 16
        at = lambda time, far: (wide * (1 - (now - time) / shown), 5 + (foot - 5) * (far - low) / (high - low))
        pen.text_style(**SMALL)
        for far in (low, high):
            y = at(now, far)[1]
            pen.stroke(HAIR)
            pen.stroke_width(1)
            pen.line(0, y, wide, y)
            pen.no_stroke()
            pen.fill(ASH)
            pen.text(f"{far} m", wide + 8, y + 4)
        pen.text(f"−{shown:.0f} s", 0, pen.height - 2)
        pen.text_align("right")
        pen.text("now", wide, pen.height - 2)
        pen.text_align("left")
        run, before = [], None
        for time, far, name in [*past(), (now, None, None)]:
            if run and (name != before or far is None):
                pen.no_fill()
                pen.stroke(INK)
                pen.stroke_width(1.6)
                pen.polygon(run if len(run) > 1 else [run[0], (run[0][0] + 1.5, run[0][1])], closed=False)
                run = []
            if far is not None:
                run.append(at(time, far))
            before = name
        if past()[-1][1] is not None:
            pen.no_stroke()
            pen.fill(RED)
            pen.circle(*at(now, past()[-1][1]), 4)

    use_frame(note)
    return canvas(draw, width="100%", height=78)


class Cut:
    """The yard cut through upright where the line of sight lies, found by rays alone: down on what is there, and up from under it."""

    STEP, FINE, FINEST = 0.03, 0.01, 0.002      # how far apart the rays are, where the round is drawn larger, and at an edge
    AROUND = 0.24                               # how far to each side of the first hit they are closer

    def __init__(self, stage: Stage):
        self.stage = stage
        self.found = signal(None)
        self.last, self.frames = None, 0
        self.back = signal((0.0, 0.0))
        self.count = signal(0)
        use_frame(self.ask)

    def ask(self, _: Frame) -> None:
        survey, space = self.stage.survey, self.stage.space
        met, at = survey.met.peek(), survey.at.peek()
        self.frames += 1
        # What goes round is asked after anew only where the cut goes through it.
        found = self.found.peek()
        now = at, len(met), survey.turned.peek() if found and any(body.key in ("turntable", "block", "flag", "pole") for body, _ in found["solids"]) else None
        if now == self.last or self.frames % 3 != 1 or not space.contains_point(*at):
            return
        self.last = now
        eye, way = space.ray(*at)
        level = hypot(way[0], way[2])
        ux, uz = way[0] / level, way[2] / level
        asked = 0

        def column(s: float) -> dict:
            """What stands over one place of the line: for each body how low it begins there and how high it ends."""
            nonlocal asked
            x, z = eye[0] + s * ux, eye[2] + s * uz
            tops = {(each.body, each.instance): each.point[1] for each in survey.cast((x, 3.4, z), (0, -1, 0))}
            asked += 2 if tops else 1
            return {(each.body, each.instance): (each.point[1], tops[each.body, each.instance])
                    for each in survey.cast((x, -0.5, z), (0, 1, 0)) if (each.body, each.instance) in tops} if tops else {}

        def reach(from_: float, step: float, half: float) -> tuple[float, float]:
            low, high = (-half - from_) / (step or 1e-9), (half - from_) / (step or 1e-9)
            return min(low, high), max(low, high)

        # Only where to ask is known beforehand, a little past the base on both sides. Where the ground ends is found as the rest is.
        (a, b), (c, d) = reach(eye[0], ux, BROAD / 2 + 0.05), reach(eye[2], uz, DEEP / 2 + 0.05)
        start, end = max(a, c), min(b, d)
        hits = [level * each.distance for each in met]
        places = {start + step * self.STEP for step in range(int((end - start) / self.STEP) + 2)} if start < end else set()
        if hits:
            places |= {hits[0] + self.FINE * step for step in range(-int(self.AROUND / self.FINE), int(self.AROUND / self.FINE) + 1)}
        # A pane is thinner than the rays are apart, so one goes down just before and just within each thing the line meets.
        places |= {hit + side * self.FINEST for hit in hits for side in (-1, 1)}
        columns = [(s, column(s)) for s in sorted(places)]
        solids: dict = {}
        cut: list[tuple[float, dict]] = columns[:1]
        for place in columns[1:]:
            # Where a body begins or ends between two rays, one more goes down half way, until the edge is found.
            waiting = [place]
            while waiting:
                s, stands = waiting[-1]
                before, stood = cut[-1]
                if s - before > self.FINEST and stood.keys() != stands.keys():
                    middle = (before + s) / 2
                    waiting.append((middle, column(middle)))
                else:
                    cut.append(waiting.pop())
        before: dict = {}
        for s, stands in cut:
            for key, (low, top) in stands.items():
                runs = solids.setdefault(key, [])
                if key not in before:
                    runs.append([])
                runs[-1].append((s, low, top))
            before = stands
        ground = [s for (body, _), runs in solids.items() if body.key == "ground" for run in runs for s, *_ in run] or [7.0]
        x, y = at
        edges = [space.ray(x, self.stage.over.to_global(0, down)[1]) for down in (0, HIGH)]
        self.count.set(asked)
        self.found.set({
            "eye": eye[1], "way": (level, way[1]), "end": max(ground), "solids": solids, "page": [(hypot(w[0], w[2]), w[1]) for _, w in edges],
            "met": [(each.distance, name_of(each), (each.normal[0] * ux + each.normal[2] * uz, each.normal[1])) for each in met]})
        if met:
            back = space.project(met[0].point)
            self.back.set((back.x - x, back.y - y))

    LENS, LARGER = 116, 4.0                     # the radius of the round where the line meets a thing, and how much larger that is drawn

    def draw(self, pen: Graphics) -> None:
        found = self.found()
        if found is None:
            return
        unit = min((pen.width - 40) / (found["end"] + 0.35), (pen.height - 64) / (found["eye"] + 0.25))
        left, foot = 26, pen.height - 40
        at = lambda s, h: (left + unit * s, foot - unit * h)
        level, up = found["way"]
        on = lambda distance: (level * distance, found["eye"] + up * distance)
        seen = found["met"][0] if found["met"] else None
        self.parts(pen, found, at, on, seen)
        eye, near = at(0, found["eye"]), 0.75
        # The eye, and the page before it with the place where the line goes through.
        corners = [at(near * a, found["eye"] + near * b) for a, b in found["page"]]
        pen.stroke(INK)
        pen.stroke_width(4)
        pen.line(*corners[0], *corners[1])
        (ax, ay), (bx, by), (ex, ey) = *corners, eye
        dx, dy = at(*on(1))[0] - ex, at(*on(1))[1] - ey
        share = ((ax - ex) * (by - ay) - (ay - ey) * (bx - ax)) / (dx * (by - ay) - dy * (bx - ax))
        through = ex + share * dx, ey + share * dy
        pen.no_stroke()
        pen.fill(INK)
        pen.circle(*eye, 5)
        pen.fill(RED)
        pen.circle(*through, 4)
        pen.fill(INK)
        pen.text_style(**SMALL)
        pen.text("the eye", eye[0] - 21, eye[1] + 25)
        pen.text("the page", corners[1][0] - 28, corners[1][1] + 27)
        numbered(pen, "A", eye[0] - 14, eye[1])
        numbered(pen, "E", through[0] - 15, through[1] + 9)
        if seen is None:
            pen.fill(INK)
            pen.text_style(**SMALL)
            pen.text_align("right")
            pen.text("nothing is on the line", pen.width - 10, 14)
            pen.text_align("left")
            return
        meets = seen[0]
        x, y = at(*on(meets))
        nx, ny = -up * 26, -level * 26
        bar(pen, eye[0] + nx, eye[1] + ny, x + nx, y + ny, f"S  {number(meets)} m along the line", RED)
        low = foot + 0.16 * unit + 10
        bar(pen, eye[0], low, x, low, f"D  {number(meets * level)} m over the ground")
        pen.stroke(HAIR)
        pen.stroke_width(1)
        pen.line(eye[0], eye[1] + 32, eye[0], low)
        half = at(*on(meets * 0.62))
        numbered(pen, "B", half[0], half[1] + 15)
        # The same once more in a round, larger.
        cx, cy, radius = pen.width - self.LENS - 14, self.LENS + 4, self.LENS
        small = radius / self.LARGER
        away = atan2(cy - y, cx - x)
        far, turn = hypot(cx - x, cy - y), acos(max(-1.0, min(1.0, (radius - small) / max(1.0, hypot(cx - x, cy - y)))))
        pen.no_fill()
        pen.stroke(ASH)
        pen.stroke_width(1)
        pen.circle(x, y, small)
        if far > radius + small:
            for side in (away + pi - turn, away + pi + turn):
                pen.line(x + small * cos(side), y + small * sin(side), cx + radius * cos(side), cy + radius * sin(side))
        round_ = Path.polygon([(cx + radius * cos(tau * step / 120), cy + radius * sin(tau * step / 120)) for step in range(120)])
        pen.no_stroke()
        pen.fill("#eeebe2")
        pen.path(round_)
        s0, h0 = on(meets)
        larger = unit * self.LARGER
        with pen.layer(clip=round_):
            self.parts(pen, found, lambda s, h: (cx + larger * (s - s0), cy - larger * (h - h0)), on, seen, (cx, cy, radius))
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(2)
        pen.path(round_)
        nx, ny = seen[2]
        long = max(0.3, hypot(nx, ny))
        numbered(pen, "D", cx + 74 * nx / long * min(1, long), cy - 74 * ny / long * min(1, long) - 13)
        pen.no_stroke()
        pen.fill(INK)
        pen.text_style(**SMALL)
        # Which of them it is, tied to the body itself: a little way in from where it is met.
        name = pen.text_layout(seen[1])
        left = cx - radius - 6 - name.width
        pen.text(name, left, 14)
        pen.fill(ASH)
        pen.text_align("right")
        pen.text(f"{self.LARGER:.0f} times as large", cx - radius - 6, 30)
        pen.text_align("left")
        numbered(pen, "C", left - 12, 10)

    def parts(self, pen: Graphics, found: dict, at, on, seen, within: tuple[float, float, float] | None = None) -> None:
        """What was cut, and the line through it with a mark for each thing it meets."""
        # The ground first, and what stands on it over that.
        for (body, _), runs in sorted(found["solids"].items(), key=lambda each: each[0][0].key != "ground"):
            for run in runs:
                if len(run) == 1:
                    run = [run[0], (run[0][0] + self.FINEST, *run[0][1:])]
                tops = [at(s, top) for s, _, top in run]
                outline = Path.polygon(tops + [at(s, low) for s, low, _ in reversed(run)])
                if body.key == "ground":
                    self.hatched(pen, outline, 5, ASH)
                    pen.no_fill()
                    pen.stroke(INK)
                    pen.stroke_width(2.6)
                    pen.polygon(tops, closed=False)
                    continue
                pen.no_stroke()
                pen.fill(PAPER)
                pen.path(outline)
                self.hatched(pen, outline, 5 if body.key != "glass" else 2.5, INK)
                pen.no_fill()
                pen.stroke(INK)
                pen.stroke_width(1.3)
                pen.path(outline)
        # A line that meets nothing goes on past the yard.
        far = found["met"][-1][0] if seen else found["end"] / found["way"][0]
        meets = seen[0] if seen else 0.0
        pen.stroke(RED)
        pen.stroke_width(1.2)
        pen.stroke_dasharray((5, 4))
        pen.line(*at(*on(meets)), *at(*on(far + 0.25)))
        pen.stroke_dasharray(())
        pen.stroke_width(2.2)
        pen.line(*at(0, found["eye"]), *at(*on(meets)))
        long, tags = 74 if within else 24, []
        for index, (distance, _, (nx, ny)) in enumerate(found["met"][:7]):
            x, y = at(*on(distance))
            color = RED if distance == meets else INK
            if hypot(nx, ny) > 0.05:
                pen.stroke(color)
                pen.stroke_width(1.6)
                pen.line(x, y, x + long * nx, y - long * ny)
            pen.no_stroke()
            pen.fill(color)
            pen.circle(x, y, 4.5 if within else 3)
            tags.append((f"{index + 1}", x, y, color))
        fanned(pen, tags, 16 if within else 26, 44 if within else 52, within)

    @staticmethod
    def hatched(pen: Graphics, outline: Path, gap: float, color: str) -> None:
        x, y, wide, high = outline.bounds()
        pen.stroke(color)
        pen.stroke_width(0.7)
        first_, count = x - high, int((wide + high) / gap) + 1
        first_ = gap * (first_ // gap)
        with pen.layer(clip=outline):
            pen.lines([(first_ + gap * each, y + high, first_ + gap * each + high, y) for each in range(count + 1)])

    def element(self) -> Element:
        return canvas(self.draw, width="100%", height=488)

    def questions(self) -> Element:
        """The five questions of one line, each with the answer it has now."""
        survey, space = self.stage.survey, self.stage.space
        ray = signal(((0, 0, 0), (0, 0, 0)))
        use_frame(lambda _: ray.set(tuple(space.ray(*survey.at.peek()))))

        def of_first(say, otherwise: str = "nothing") -> object:
            return computed(lambda: say(survey.met()[0]) if survey.met() else otherwise)

        def asked(index: int, question: str, code: str, *answers: object) -> Element:
            return row(kit.tag("ABCDE"[index]), box(text(question, font_weight=700, font_size=13), text(code, font_family=kit.MONO, font_size=11, color=ASH),
                       *(text(answer, font_size=13, font_variant_numeric="tabular-nums", color=RED if place == 0 else INK) for place, answer in enumerate(answers)), gap=3, flex_grow=1, width=0),
                       gap=9, align_items="flex-start", border_top=(1, "solid", HAIR), padding_top=9)

        return grid(
            asked(0, "Which line is a point of the page?", "scene.ray(x, y)",
                  computed(lambda: f"from  {three(ray()[0])}"), computed(lambda: f"toward  {three(ray()[1], 3)}")),
            asked(1, "What is on it?", "met = scene.raycast(x, y)",
                  computed(lambda: f"{len(survey.met())} met, first at {number(survey.met()[0].distance)} m" if survey.met() else "nothing")),
            asked(2, "Which of many?", "met[0].body, met[0].instance",
                  of_first(lambda seen: f"{seen.body.key}, " + ("one body, so none" if seen.instance is None else f"{seen.instance}, which is peg {seen.instance + 1}"))),
            asked(3, "Where, and which way does it face?", "met[0].point, met[0].normal",
                  of_first(lambda seen: f"at  {three(seen.point)}"), of_first(lambda seen: f"facing  {three(seen.normal)}", "")),
            asked(4, "Where on the page is that?", "scene.project(met[0].point)",
                  computed(lambda: f"back within {hypot(*self.back()):.4f} of a unit" if survey.met() else "nothing")),
            grid_template_columns="repeat(5, 1fr)", column_gap=20)


class Ground:
    """What the instrument sees of the ground: a ray from its telescope to each place of a net, some of them in every frame."""

    CELL, IN_A_FRAME = 0.08, 60

    def __init__(self, stage: Stage):
        self.stage = stage
        self.xs = np.arange(-BROAD / 2 + 0.04, BROAD / 2, self.CELL)
        self.zs = np.arange(-DEEP / 2 + 0.04, DEEP / 2, self.CELL)
        self.dead = np.zeros((len(self.zs), len(self.xs)), dtype=bool)
        self.next = 0
        self.shown = signal(0)
        self.sight = signal(None)
        use_frame(self.sweep)

    def sweep(self, _: Frame) -> None:
        survey, size = self.stage.survey, self.dead.size
        # The first picture has the whole net, and each after it goes on where the one before left off.
        for _ in range(size if self.shown.peek() == 0 else self.IN_A_FRAME):
            at, self.next = self.next, (self.next + 1) % size
            deep, across = divmod(at, len(self.xs))
            place = (self.xs[across], 0.0, self.zs[deep])
            far = dist(TRUNNION, place)
            way = tuple((b - a) / far for a, b in zip(TRUNNION, place))
            met = next((each for each in survey.cast(TRUNNION, way) if each.body.key not in OWN), None)
            self.dead[deep, across] = met is not None and met.distance < far - 0.02
        self.shown.set(self.shown.peek() + 1)

    def draw(self, pen: Graphics) -> None:
        self.shown()
        survey = self.stage.survey
        unit = pen.width / BROAD
        at = lambda x, z: (unit * (x + BROAD / 2), unit * (z + DEEP / 2))
        pen.no_stroke()
        pen.fill("#fbfaf6")
        pen.rect(0, 0, pen.width, DEEP * unit)
        pen.stroke("#ddd8cb")
        pen.stroke_width(1)
        for line in range(-3, 4):
            pen.line(*at(line, -2), *at(line, 2))
        for line in range(-2, 3):
            pen.line(*at(-3, line), *at(3, line))
        deep, across = np.nonzero(self.dead)
        size = self.CELL * unit
        x, y = across * size, deep * size
        pen.stroke(INK)
        pen.stroke_width(0.75)
        pen.lines(np.column_stack((x, y + size, x + size, y)))
        # What stands there.
        pen.stroke(INK)
        pen.stroke_width(1.4)
        pen.fill(CELL)
        for x, z, width, depth, *_ in [*WALLS.values(), *STEPS]:
            left, top = at(x - width / 2, z - depth / 2)
            pen.rect(left, top, width * unit, depth * unit)
        pen.circle(*at(*TABLE), ROUND * unit)
        for x, _, z in PEGS:
            pen.circle(*at(x, z), 0.05 * unit)
        with pen.state():
            pen.translate(*at(*TABLE))
            pen.rotate(-survey.turned())
            pen.rect(-0.21 * unit, -0.21 * unit, 0.42 * unit, 0.42 * unit)
            pen.fill(RED)
            pen.no_stroke()
            pen.circle(0.19 * unit, 0.19 * unit, 3)
            pen.fill(INK)
            for made in survey.riding():
                pen.circle(made.place[0] * unit, made.place[2] * unit, 3.5)
        pen.fill(INK)
        pen.text_style(**SMALL)
        for made in survey.standing():
            pen.fill(INK)
            pen.circle(*at(made.place[0], made.place[2]), 3.5)
        x, y = at(*STAFF)
        pen.rect(x - 7, y - 3, 14, 5)
        for words, place in (("the staff", (STAFF[0] + 0.1, STAFF[1] + 0.03)), ("dead ground", (0.52, -1.0)), ("the low wall", (-0.62, -0.92)), ("the turntable", (1.38, 1.82))):
            left, foot = at(*place)
            laid = pen.text_layout(words)
            pen.no_stroke()
            pen.fill("#fbfaf6")
            pen.rect(left - 3, foot - 11, laid.width + 6, 15)
            pen.fill(INK)
            pen.text(laid, left, foot)
        for index in range(6):
            left = at(index - 2.53, 0)[0]
            pen.fill("#fbfaf6")
            pen.rect(left - 4, DEEP * unit - 19, 18, 16)
            pen.fill(ASH)
            pen.text("ABCDEF"[index], left, DEEP * unit - 7)
        for index in range(4):
            pen.text(f"{index + 1}", 8, at(0, index - 1.46)[1])
        # The circle of the instrument, and its sight.
        x, y = at(TRUNNION[0], TRUNNION[2])
        pen.stroke(INK)
        pen.no_fill()
        for degree in range(0, 360, 10):
            a, inner = tau * degree / 360, 31 if degree % 90 == 0 else 35
            pen.stroke_width(1.6 if degree % 90 == 0 else 0.8)
            pen.line(x + inner * sin(a), y - inner * cos(a), x + 40 * sin(a), y - 40 * cos(a))
        pen.no_stroke()
        pen.fill(INK)
        pen.text_align("center")
        for degree in range(0, 360, 90):
            a = tau * degree / 360
            pen.text(f"{degree}", x + 53 * sin(a), y - 51 * cos(a) + 4)
        pen.text_align("left")
        read = self.sight()
        if read:
            way, met = read
            end = along(TRUNNION, way, met or 8.0)
            ex, ey = at(end[0], end[2])
            pen.stroke(RED)
            pen.stroke_width(2)
            pen.line(x, y, ex, ey)
            pen.no_stroke()
            pen.fill(RED)
            pen.circle(ex, ey, 4)
            # From the nought of the circle round to the sight, which is what is read there.
            round_ = angles(way)[0]
            pen.no_fill()
            pen.stroke(RED)
            pen.stroke_width(2)
            pen.line(x, y, x, y - 31)
            pen.polygon([(x + 22 * sin(round_ * step / 40), y - 22 * cos(round_ * step / 40)) for step in range(41)], closed=False)
        pen.no_stroke()
        pen.fill(RED)
        pen.circle(x, y, 4)

    def element(self) -> Element:
        return canvas(self.draw, width="100%", aspect_ratio=BROAD / DEEP)


def seen_through(stage: Stage, ground: Ground) -> tuple[Element, Element]:
    """The yard as it is seen through the telescope, and what is read there, by one ray and by the wires."""
    survey, across = stage.survey, 372
    # A body stands in one scene, so the yard is made a second time, and follows the same signals.
    again = Yard(survey)
    view = camera(TRUNNION, fov="3.2deg")
    way = computed(lambda: aimed(survey.yaw(), survey.pitch()))
    view.target = computed(lambda: along(TRUNNION, way(), 5))
    seen = kit.studio(again.all, view, background="#a9a498", width=across, height=across, border_radius=across / 2, **STUDIO)
    half = across / 2
    wire = half * (1 / 200) / np.tan(np.radians(1.6))

    def wires(pen: Graphics) -> None:
        pen.stroke(INK)
        pen.stroke_width(1)
        pen.line(0, half, across, half)
        pen.line(half, 0, half, across)
        for side in (-1, 1):
            pen.line(half - 34, half + side * wire, half + 34, half + side * wire)
        pen.no_fill()
        pen.stroke_width(6)
        pen.circle(half, half, half - 3)

    read = signal([])

    def on_staff(pitch: float) -> float | None:
        """How high up the staff the line at that pitch meets it, by the staff's own measure."""
        there = aimed(survey.yaw.peek(), pitch)
        met = first(survey.cast(TRUNNION, there), OWN)
        return stage.yard.staff.to_local(met.point)[1] if met and met.body.key == "staff" else None

    @use_frame
    def look(_: Frame) -> None:
        there, pitch = way(), survey.pitch.peek()
        met = first(survey.cast(TRUNNION, there), OWN)
        if met is None:
            ground.sight.set((there, None))
            read.set([])
            return
        far = met.distance
        ground.sight.set((there, far))
        round_, zenith = angles(there)
        level, rise = far * sin(zenith), far * cos(zenith)
        upper, middle, lower = (on_staff(pitch + by) for by in (atan(1 / 200), 0, -atan(1 / 200)))
        rows = [("what stops it", name_of(met)), ("round, on the circle", minutes(round_)), ("from the zenith, V", minutes(zenith)), ("S, along the line", f"{number(far, 3)} m"),
                ("D, over the ground: S sin V", f"{number(level, 3)} m"), ("up or down from the axis: S cos V", f"{number(rise, 3)} m")]
        if upper is None or middle is None or lower is None:
            rows += [("by the wires", "all three are to be on the staff"), ("", ""), ("", "")]
        else:
            rows += [("middle wire, on the staff", f"{number(middle, 3)} m"), ("upper less lower", f"{number(upper, 4)} \N{MINUS SIGN} {number(lower, 4)} = {number(upper - lower, 4)}"),
                     ("a hundred times that is D again" if abs(pitch) < 1e-3 else "a hundred times that, if it were level", f"{number(100 * (upper - lower), 2)} m")]
        read.set(rows)

    glass = box(seen, canvas(wires, position="absolute", inset=0), position="relative", width=across, height=across)
    return glass, kit.table(read, min_rows=9)
