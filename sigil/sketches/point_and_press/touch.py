"""Eight things that are touched, by five kinds of touch, with what heard each and in what order.

Nothing here is asserted. As the sheet opens each thing is put in a small sketch of its own, a pointer goes over it, clicks,
clicks twice, drags off it and turns the wheel, and what was called is written down.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from math import pi

from sigil import Frame, Graphics, Image, kit, use_frame
from sigil.elements import Element, box, canvas, row, text
from sigil.signals import Readable, computed, signal
from sigil.testing import mount
from sigil.world import Body, camera, cuboid, cylinder, group, instances, lathe, material, plane, scene

from .yard import FAR, PALE, PEG, dull, shade

INK, RED, ASH, HAIR, CELL, ROSE = (getattr(kit.PALETTE, name) for name in ("foreground", "warm", "ash", "rule", "cell", "rose"))
#: Each thing, with what is to be seen of it.
THINGS = {
    "a plumb bob": "one body",
    "a clamp": "a group: a stem, a washer and a knob, on one line",
    "three pegs": "one body in three places, one behind the other",
    "behind a hidden lid": "visible=False on the lid: as if it were not there",
    "behind glass": "seen through, and touched all the same",
    "behind glass, let through": "pointer_events=\"none\" on the glass",
    "behind a lid": "a lid that was told nothing",
    "behind a lid that ends it": "event.stop_propagation() in the lid",
}
TOUCHES = {"over": "on_pointer_enter", "click": "on_click", "double click": "on_double_click", "drag": "on_pointer_down, move, up", "wheel": "on_wheel"}
WORDS = {"over": ("on_pointer_enter",), "click": ("on_click",), "double click": ("on_double_click",), "drag": ("on_pointer_down", "on_pointer_move", "on_pointer_up"),
         "wheel": ("on_wheel",)}
LEVELS = "body", "group", "scene", "page"
SMALL = 168, 126                                                # a trial, in units
AT = 0.15                                                       # how far to the right of a thing's middle it is touched, where the lid and the bob both are
TOUCHED = SMALL[0] / 2 + AT * SMALL[1] / (2 * 9 * 0.08397), SMALL[1] / 2 - 2        # the same in the picture of a trial
AWAY = 4, 4                                                     # where a drag ends, off the thing
BRASS, WOOD, MASK = "#e2ba62", "#e7e0d0", "#8d9a86"


@dataclass
class Note:
    """One handler that was called: how far out it is, whether of the front thing, and what the event was."""

    level: int
    front: bool
    word: str
    met: bool = True
    ended: bool = False
    kept: bool = False
    distance: float | None = None


Hears = Callable[[int, int, str, object], None]                 # the level, which part in order from the front, the word, the event


def thing(name: str, hear: Hears, lit: Callable[[int], bool], keeps: Callable[[], bool] = lambda: False, **place) -> Body:
    """One of the eight. ``hear`` is told of whatever is heard, a part that ``lit`` is true of is red, and a press has the pointer kept while ``keeps`` is true."""
    every = [word for words in WORDS.values() for word in words]

    def telling(level: int, part: int, ends: bool = False) -> dict:
        def told(word: str) -> Callable:
            def heard(event) -> None:
                if ends:
                    event.stop_propagation()
                if word == "on_pointer_down" and level == 0 and keeps():
                    event.set_pointer_capture()
                hear(level, part, word, event)
            return heard
        return {word: told(word) for word in every}

    def paint(part: int, color: str, **words):
        return material(computed(lambda: RED if lit(part) else color), **words)

    def bob(part: int = 0) -> Body:
        profile = [(0, -0.62), (0.03, -0.55), (0.24, 0.02), (0.27, 0.14), (0.25, 0.26), (0.13, 0.33), (0.08, 0.36), (0.08, 0.44), (0.11, 0.46), (0.11, 0.52), (0.03, 0.55), (0, 0.55)]
        return group(lathe(profile, segments=72, key="bob", material=paint(part, BRASS, metallic=1, roughness=0.33), **telling(0, part)),
                     cylinder(0.008, 0.6, position=(0, 0.84, 0), key="line", material=dull("#4b4a45"), pointer_events="none"))

    def lid(ends: bool = False, told: bool = True, made=None, **words) -> Body:
        return cuboid(0.62, 0.92, 0.04, radius=0.012, position=(0.33, -0.02, 0.5), key="lid", material=made or paint(0, MASK, roughness=0.45, clearcoat=0.3),
                      **(telling(0, 0, ends) if told else {}), **words)

    if name == "a clamp":
        profile = [(0, 0), (0.33, 0), (0.37, 0.04), (0.37, 0.24), (0.33, 0.28), (0, 0.28)]
        parts = [lathe(profile, segments=26, position=(0, 0, 0.3), rotation=(pi / 2, 0, 0), key="knob", material=paint(0, "#d6d7d4", metallic=1, roughness=0.3), **telling(0, 0)),
                 lathe([(0, 0), (0.46, 0), (0.46, 0.05), (0, 0.05)], segments=64, position=(0, 0, 0.18), rotation=(pi / 2, 0, 0), key="washer", material=paint(1, "#2a2b28", roughness=0.4), **telling(0, 1)),
                 cuboid(0.66, 0.66, 0.5, radius=0.05, position=(0, 0, -0.12), key="stem", material=paint(2, "#66753f", roughness=0.36, clearcoat=0.35), **telling(0, 2))]
        held = [group(*parts, rotation=(0.22, 0.5, 0))]
    elif name == "three pegs":
        places = [(0.27, -0.66, 0.5), (0.15, -0.66, 0.0), (0.03, -0.66, -0.5)]
        scaled = [(3.6 * radius, 2.9 * high) for radius, high in PEG]
        held = [instances(lathe(scaled, segments=44, material=material("white", roughness=0.42, clearcoat=0.3)), places, key="pegs",
                          color=computed(lambda: [RED if lit(index) else WOOD for index in range(3)]), **telling(0, 0))]
    else:
        clear = material("#eaf5f1", transmission=1, roughness=0.02, ior=1.5)
        held = {
            "a plumb bob": lambda: [bob()],
            "behind a hidden lid": lambda: [lid(visible=False), bob(1)],
            "behind glass": lambda: [lid(made=clear), bob(1)],
            "behind glass, let through": lambda: [lid(made=clear, pointer_events="none"), bob(1)],
            "behind a lid": lambda: [lid(told=False), bob(1)],
            "behind a lid that ends it": lambda: [lid(ends=True), bob(1)],
        }[name]()
    foot = shade(0.5, 0.4, 0.3, 0.35, position=(0, -0.698, 0))
    return group(*held, foot, key=name, **telling(1, 0), **place)


def ground(height: float = -0.7) -> Body:
    """What they stand on, which the pointer passes over. The floor of a studio cannot be told that, and the scene would hear of it too."""
    return plane(60, 60, position=(0, height, 0), rotation=(-pi / 2, 0, 0), material=dull(PALE), pointer_events="none", key="ground")


def told(page_or_scene: int, hear: Hears) -> dict:
    """The handlers of a scene or of a page, which hear what their things heard."""
    return {word: (lambda event, word=word: hear(page_or_scene, 0, word, event)) for words in WORDS.values() for word in words}


def noted(level: int, word: str, event) -> Note:
    return Note(level, True, word, event.point is not None or event.distance is not None, distance=event.distance)


@dataclass
class Trial:
    """What came of one thing: its picture, the notes of each touch and what a ray met there."""

    picture: Image
    touches: dict[str, list[list[Note]]] = field(default_factory=dict)
    met: list[str] = field(default_factory=list)

    def calls(self, touch: str) -> int:
        return sum(map(len, self.touches[touch]))


def tried(name: str) -> Trial:
    """The thing in a small sketch, and a real pointer that touches it in five ways."""
    log: list[Note] = []
    dragging = [False]

    def hear(level: int, part: int, word: str, event) -> None:
        log.append(noted(level, word, event))
        log[-1].kept = event.has_pointer_capture()
        log[-1].ended = level == 0 and name.endswith("ends it") and part == 0

    def page() -> Element:
        made = kit.studio(thing(name, hear, lambda _: False, lambda: dragging[0]), ground(), camera((0, 0.75, 9), (0, -0.04, 0), fov="9.6deg"), reach=1, ground=PALE, background=FAR,
                          width=SMALL[0], height=SMALL[1], **told(2, hear))
        return box(made, width=SMALL[0], height=SMALL[1], **told(3, hear))

    def of(word: str) -> list[Note]:
        """What was heard of one word since the last time, the front thing told from the rest by its distance."""
        notes = [note for note in log if note.word == word]
        near = min((note.distance for note in notes if note.distance is not None), default=None)
        for note in notes:
            note.front = near is None or note.distance is None or abs(note.distance - near) < 1e-4
        return notes

    with mount(page, size=SMALL, pixel_ratio=2, fps=30) as shown:
        x, y = TOUCHED
        trial = Trial(shown.image())
        space = shown.find(selector="scene")
        shown.pointer(x, y)
        shown.advance()
        trial.met = [str(each.body.key) + ("" if each.instance is None else f" {each.instance}") for each in space.raycast(x, y) if each.body.key not in ("shade", "line")]
        trial.touches["over"] = [of("on_pointer_enter")]
        log.clear()
        shown.click(x, y)
        shown.advance()
        trial.touches["click"] = [of("on_click")]
        shown.advance(seconds=1)
        log.clear()
        shown.click(x, y)
        shown.click(x, y)
        shown.advance()
        trial.touches["double click"] = [of("on_double_click")]
        shown.advance(seconds=1)
        steps = []
        dragging[0] = True
        for place, pressed, word in (((x, y), True, "on_pointer_down"), ((x - 2, y), None, "on_pointer_move"), (AWAY, None, "on_pointer_move"), (AWAY, False, "on_pointer_up")):
            log.clear()
            shown.pointer(*place, pressed)
            shown.advance()
            steps.append(of(word))
        trial.touches["drag"] = steps
        shown.pointer(x, y)
        shown.advance()
        log.clear()
        shown.wheel(0, 10)
        shown.advance()
        trial.touches["wheel"] = [of("on_wheel")]
    return trial


# How it is written down.

def stave(pen: Graphics, events: list[list[Note]], share: float | None = None, step: float = 9.0, names: bool = False) -> None:
    """Four lines, the thing itself at the foot and the page on top, with a note for each handler that was called, from left to right."""
    left = 44 if names else 6
    top, foot = 12, pen.height - (24 if len(events) > 1 else 14)
    up = lambda level: foot - (foot - top) * level / 3
    pen.stroke(HAIR)
    pen.stroke_width(1)
    for level, name in enumerate(LEVELS):
        pen.line(left - 2, up(level), pen.width - 4, up(level))
        if names:
            pen.no_stroke()
            pen.fill(ASH)
            pen.text_style(font_family="Helvetica Neue", font_size=11)
            pen.text(name, 0, up(level) + 4)
            pen.stroke(HAIR)
    total = sum(map(len, events))
    shown = total if share is None else int(share * (total + 1))
    room = pen.width - left - (14 if names else 34)
    step = min(step, room / max(1, total), (room - 30 * (len(events) - 1)) / max(1, len(events[0]) if events else 1))
    if len(events) > 1:
        step = min(step, (room - 8 * len(events)) / max(1, total))
    x, index = left + 6, 0
    for place, notes in enumerate(events):
        start, before = x, None
        for note in notes:
            now = index < shown
            y = up(note.level)
            color = (RED if note.front else INK) if now else HAIR
            if before is not None and before[2] < note.level:
                pen.stroke(color)
                pen.stroke_width(1.3)
                pen.line(before[0], before[1], x, y)
            pen.no_stroke()
            pen.fill(color)
            if note.met:
                pen.circle(x, y, 3.4)
            else:                                               # it hears, and the pointer is not on it
                pen.fill("#f4f2ed")
                pen.stroke(color)
                pen.stroke_width(1.4)
                pen.circle(x, y, 2.9)
                pen.no_stroke()
            if note.ended:
                pen.fill(color)
                pen.rect(x + 6, top - 3, 3.4, foot - top + 6)
            before = x, y, note.level
            x += step
            index += 1
        if len(events) > 1:
            pen.no_stroke()
            pen.fill(ASH)
            pen.text_style(font_family="Helvetica Neue", font_size=9.5)
            pen.text(("down", "on it", "off", "up")[place], start - 4, pen.height - 5)
            if notes and notes[0].kept and place:
                pen.stroke(RED)
                pen.stroke_width(1.2)
                pen.line(start - 4, foot + 6, x - step + 4, foot + 6)
        if len(events) > 1:
            x = max(x + 8, start + 30)


def ring(pen: Graphics, x: float, y: float) -> None:
    """Where the pointer is, or was."""
    pen.no_fill()
    pen.stroke([("white", 2), (INK, 4)])
    pen.circle(x, y, 6)


def pictured(picture: Image, wide: float, high: float) -> Element:
    """A trial as it was, with a ring where it was touched."""
    def draw(pen: Graphics) -> None:
        pen.image(picture, 0, 0, wide, high)
        ring(pen, TOUCHED[0] * wide / SMALL[0], TOUCHED[1] * high / SMALL[1])
    return canvas(draw, width=wide, height=high)


PLAY = 0.8                                      # how long one touch is played, in seconds


class Bench:
    """The same eight things on a shelf, for a pointer. While there is none the trials are played on them, one touch after another."""

    HIGH = 300

    def __init__(self, trials: dict[str, Trial], start: int = 11):
        self.trials, self.start = trials, start
        self.names = list(THINGS)
        self.lit = signal(frozenset())
        self.playing = signal((None, None, 0.0))
        self.last: Readable = signal(([], "", ""))
        self.touched = signal(None)
        self.over = canvas(lambda pen: self.touched() and ring(pen, *self.touched()), position="absolute", inset=0, pointer_events="none")
        self.until, self.fresh = 0.0, []
        self.there, self.time = False, 0.0
        things = [thing(name, self.hearing(name), lambda part, name=name: (name, part) in self.lit(), position=(1.78 * (index - 3.5), 0, 0)) for index, name in enumerate(THINGS)]
        shelf = cuboid(14.6, 0.12, 2.3, radius=0.03, position=(0, -0.765, 0), key="shelf", material=dull("#d8d3c7"), pointer_events="none")
        self.space = kit.studio(*things, shelf, ground(-0.83), camera((0, 2.6, 30), (0, -0.02, 0), fov="5.98deg"), reach=3.4, ground=PALE, background=FAR, key="bench",
                                width="100%", height=self.HIGH, **told(2, self.hearing("")))
        use_frame(self.go)

    def hearing(self, name: str) -> Hears:
        def hear(level: int, part: int, word: str, event) -> None:
            if not self.there:
                return
            if self.fresh and (self.fresh[-1][0] != word or self.fresh[-1][2] != self.time):
                self.fresh = []
            self.fresh.append((word, noted(level, word, event), self.time))
            if level == 0:
                self.lit.set(self.lit.peek() | {(name, event.instance if name == "three pegs" else part)})
                self.until = self.time + 0.35
            notes = [note for _, note, _ in self.fresh]
            near = min((note.distance for note in notes if note.distance is not None), default=None)
            for note in notes:
                note.front = near is None or note.distance is None or abs(note.distance - near) < 1e-4
            self.last.set(([notes], name or self.last.peek()[1], word))
        return hear

    def go(self, frame: Frame) -> None:
        self.time = frame.time
        self.there = frame.pointer.inside and self.space.contains_point(frame.pointer.x, frame.pointer.y)
        if self.there:
            self.playing.set((None, None, 0.0))
            self.touched.set(None)
            if frame.time > self.until:
                self.lit.set(frozenset())
            return
        touches = list(TOUCHES)
        beat = frame.time / PLAY + self.start
        index, share = int(beat) % (len(self.names) * len(touches)), min(1.0, (beat % 1) / 0.75)
        name, touch = self.names[index // len(touches)], touches[index % len(touches)]
        self.playing.set((name, touch, round(share, 2)))
        events = self.trials[name].touches[touch]
        self.last.set((events, name, TOUCHES[touch]))
        # A part is red from the note at which it hears until the touch is over.
        flat = [note for notes in events for note in notes]
        called = int(share * (len(flat) + 1))
        # The ring is where the pointer was at the note that is played: on the thing, and for the end of a drag off it.
        step = next((place for place in range(len(events)) if called <= sum(map(len, events[:place + 1]))), len(events) - 1)
        x, y, _ = self.space.project((1.78 * (index // len(touches) - 3.5) + AT, 0.0, 0.0))
        unit = self.space.project((1.0, 0.0, 0.0)).x - self.space.project((0.0, 0.0, 0.0)).x
        if step >= 2:
            x, y = (at + (away - on) * unit * 2 * 9 * 0.08397 / SMALL[1] for at, away, on in zip((x, y), AWAY, TOUCHED))
        self.touched.set(self.over.to_local(x, y))
        parts, front = set(), 1 if name in ("behind a hidden lid", "behind glass, let through", "behind a lid") else 0
        seen: list = []
        for note in flat[:called]:
            if note.level == 0 and note.distance is not None:
                if note.distance not in seen and not any(abs(note.distance - far) < 0.02 for far in seen):
                    seen.append(note.distance)
                parts.add((name, front + next(place for place, far in enumerate(seen) if abs(note.distance - far) < 0.02)))
        self.lit.set(frozenset(parts))

    def element(self) -> Element:
        said = computed(lambda: f"{self.last()[1] or 'nothing'}: {self.last()[2]}")
        return box(
            box(self.space, self.over, position="relative", **told(3, self.hearing(""))),
            row(*(text(name, width="12.5%", text_align="center", font_size=12, font_weight=600,
                       color=computed(lambda name=name: RED if self.last()[1] == name else INK)) for name in THINGS)),
            row(box(text("The last touch", font_weight=700, font_size=15), text(said, font_size=13, color=RED), text(computed(
                lambda: f"{sum(map(len, self.last()[0]))} handlers were called"), font_size=13, color=ASH), gap=4, width=300),
                canvas(lambda pen: stave(pen, self.last()[0], None, 38, names=True), height=112, flex_grow=1), gap=24, margin_top=6),
            gap=8)


def crossing(bench: Bench) -> Element:
    """The eight by the five, each cell what was heard in that trial, played over as the bench goes through it."""
    first, high = 300, 84
    columns = f"{first}px repeat(5, 1fr)"
    heads = [text("")] + [box(text(touch, font_weight=700, font_size=13), text(word, font_family=kit.MONO, font_size=10, color=ASH), gap=1) for touch, word in TOUCHES.items()]
    cells: list[Element] = [*heads]
    for index, (name, trial) in enumerate(bench.trials.items()):
        cells.append(row(pictured(trial.picture, high * SMALL[0] / SMALL[1], high),
                         box(row(kit.tag(index + 1), text(name, font_weight=700, font_size=13), gap=7, align_items="center"),
                             text(THINGS[name], font_size=11.5, color=ASH, line_height="15px"), gap=4, flex_grow=1, width=0), gap=12, align_items="center"))
        for touch in TOUCHES:
            share = computed(lambda name=name, touch=touch: bench.playing()[2] if bench.playing()[:2] == (name, touch) else None)
            notes = trial.touches[touch]
            cells.append(box(
                canvas(lambda pen, notes=notes, share=share: stave(pen, notes, share()), width="100%", height=high),
                text(f"{trial.calls(touch)}", position="absolute", right=5, top=1, font_size=11, font_weight=700, font_variant_numeric="tabular-nums"),
                position="relative", background=computed(lambda share=share: "#fbfaf6" if share() is not None else "#eeebe2")))
    return box(*cells, display="grid", grid_template_columns=columns, column_gap=8, row_gap=8, align_items="center")


# Three things that follow from it, each tried as the others were.

def stacked(count: int, ends: bool = False) -> tuple[int, bool, float]:
    """One click and one turn of the wheel by 10 over so many bodies in a line, as what holds them hears them."""
    heard, on, turned = [0], [False], [0.0]

    def flip(event) -> None:
        if ends:
            event.stop_propagation()
        heard[0] += 1
        on[0] = not on[0]

    def turn(event) -> None:
        if ends:
            event.stop_propagation()
        turned[0] += event.delta_y

    def page() -> Element:
        return box(scene(group(*(cuboid(1, 1, 0.1, position=(0, 0, 0.4 * place)) for place in range(count)), on_click=flip, on_wheel=turn), camera((0, 0, 6)), width=64, height=48))

    with mount(page, size=(64, 48), pixel_ratio=1) as shown:
        shown.click(32, 24)
        shown.wheel(0, 10)
        shown.advance()
    return heard[0], on[0], turned[0]


def three_times() -> Element:
    rows = []
    for count in (1, 2, 3, 4):
        heard, on, turned = stacked(count)
        rows.append((f"{count} under the pointer", f"{heard}", "over" if on else "as it was", f"{turned:.0f}"))
    heard, on, turned = stacked(4, ends=True)
    rows.append(("4, and the first call ends it", f"{heard}", "over" if on else "as it was", f"{turned:.0f}"))
    return kit.figure(kit.table(rows, heads=("a clamp of parts in line", "told", "turned", "a wheel of 10"), marked=4), label="One click, many times",
                      caption="What holds several things hears of each that is under the pointer. A clamp of an even number of parts is turned over and back, and stands as it stood.")


def beside() -> tuple[str, str]:
    """What a ray meets, and what hears a click, where there is only ground that lets the pointer through."""
    heard: list[str] = []

    def page() -> Element:
        space = scene(plane(9, 9, key="ground", pointer_events="none"), camera((0, 0, 6)), width=64, height=48, on_click=lambda: heard.append("scene"))
        return box(space, on_click=lambda: heard.append("page"))

    with mount(page, size=(64, 48), pixel_ratio=1) as shown:
        shown.click(32, 24)
        shown.advance()
        met = [str(each.body.key) for each in shown.find(selector="scene").raycast(32, 24)]
    return ", ".join(met), ", ".join(heard)


def two_answers(trials: dict[str, Trial]) -> Element:
    rows = []
    for name in list(THINGS)[3:]:
        trial = trials[name]
        flat = trial.touches["click"][0]
        bodies = [note for note in flat if note.level == 0]
        heard = "both" if len(bodies) == 2 else "neither" if not bodies else "the lid" if bodies[0].ended else "the bob"
        rows.append((name, ", ".join(trial.met).replace("lid", "glass" if "glass" in name else "lid"), heard))
    rows.append(("not there at all", *beside()))
    return kit.figure(kit.table(rows, heads=("the bob is", "raycast meets", "a click is heard by"), left=[1, 2], grid_template_columns="1.35fr 1fr 1fr"), label="Met, and heard, are two questions",
                      caption="A ray goes by what is there. The pointer goes by what lets it through and by what ends it. No word of the scene says what the pointer would meet, so a "
                              "sketch that rings one thing and clicks another keeps a list of what to leave out.")


def kept_peg() -> Element:
    """A peg of five, taken hold of and dragged along its row: which it is said to be, by the event and by what was noted at the press."""
    said, noted_ = [], []
    held = [None]

    def down(event) -> None:
        event.set_pointer_capture()
        held[0] = event.instance

    def move(event) -> None:
        if event.has_pointer_capture():
            said.append(event.instance)
            noted_.append(held[0])

    def page() -> Element:
        pegs = instances(cylinder(0.3, 1), [(index - 2, 0, 0) for index in range(5)], on_pointer_down=down, on_pointer_move=move)
        return box(scene(pegs, camera((0, 0, 10), orthographic=4), width=240, height=160))

    with mount(page, size=(240, 160), pixel_ratio=1) as shown:
        shown.pointer(40, 80, True)
        shown.advance()
        for step in range(17):
            shown.pointer(40 + 10 * step, 80)
            shown.advance()
    pairs = [(step, value) for step, value in enumerate(said) if value is not None]
    chart = kit.chart({"noted at the press": list(enumerate(noted_)), "event.instance": pairs}, curve="step-after", marked="event.instance", height=150, y=(0, 4), y_ticks=5,
                      x_ticks={0: "pressed", len(said) - 1: "let go"})
    return kit.figure(chart, label="A peg that is dragged becomes each peg it passes",
                      caption="What is kept is the body, which is all of the pegs, so event.instance is the one the pointer is over now. Note which it was as the button goes down.")
