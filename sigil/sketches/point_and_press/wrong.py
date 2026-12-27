"""Six things that go wrong at first, each beside the way that holds. Every picture is of a small sketch that a pointer really touched."""

from collections.abc import Callable
from math import dist, pi

from sigil import Graphics, Image, kit
from sigil.elements import Element, box, canvas, row, text
from sigil.signals import each, signal
from sigil.testing import mount
from sigil.world import camera, cuboid, lathe, material, plane

from .instrument import knob
from .lines import along, draped, pieces, round_of
from .stage import label
from .yard import FAR, PALE, PEG, dull, net, pole, shade

INK, RED, PAPER = (getattr(kit.PALETTE, name) for name in ("foreground", "warm", "background"))
WIDE, HIGH = 214, 160
RING = 0.24
CLAY = "#dfdbd0"


def still(build: Callable[[], tuple], view, act: Callable | None = None, **words) -> tuple[Image, object]:
    """A picture of what ``build`` makes, seen by ``view``, once ``act`` was done to it. Answers it with what ``act`` answered."""
    def page() -> Element:
        return kit.studio(*build(), view(), reach=1.4, target=(0, 0.3, 0), background=FAR, ground=PALE, width=WIDE, height=HIGH, **words)

    with mount(page, size=(WIDE, HIGH), pixel_ratio=2, fps=30) as shown:
        shown.advance()
        said = act(shown, shown.find(selector="scene")) if act else None
        shown.advance(2)
        return shown.image(), said


def shown_on(picture: Image, marks: Callable[[Graphics], None]) -> Element:
    def draw(pen: Graphics) -> None:
        pen.image(picture, 0, 0, WIDE, HIGH)
        marks(pen)
    return canvas(draw, width=WIDE, height=HIGH)


def pair(index: str, heading: str, wrong: Element, right: Element, codes: tuple[str, str], words: tuple[str, str], caption: str) -> Element:
    def half(which: int, picture: Element) -> Element:
        return box(picture, text(codes[which], font_family=kit.MONO, font_size=10.5, line_height="14px", color=(RED, INK)[which], white_space="pre-wrap", min_height=28), text(words[which], font_size=12, line_height="16px"), gap=5, width=WIDE)
    return box(row(kit.tag(index), text(heading, font_weight=700, font_size=15), gap=8, align_items="center"), row(half(0, wrong), half(1, right), gap=12), text(caption, classes="caption"), gap=9)


def floor(**handlers):
    return plane(12, 12, rotation=(-pi / 2, 0, 0), material=dull(PALE), key="ground", **handlers)


def peg(x: float, z: float, scale: float = 1.4):
    return lathe(PEG, segments=36, position=(x, 0, z), scale=scale, material=material("#efe8d8", roughness=0.42, clearcoat=0.3), key="peg")


def behind_the_eye() -> Element:
    """A walker among five pegs, two of which he has passed."""
    pegs = {"A": (-0.55, -1.6), "B": (0.35, -2.2), "C": (0.75, -0.9), "D": (-1.4, 5.5), "E": (1.6, 6.6)}

    def act(_, space):
        return {name: space.project((x, 0.76, z)) for name, (x, z) in pegs.items()}

    picture, places = still(lambda: (floor(), *(peg(*at, 2.3) for at in pegs.values())), lambda: camera((0, 0.9, 2.2), (0, 0.5, -1), fov="44deg"), act)

    def marks(all_: bool) -> Callable[[Graphics], None]:
        def draw(pen: Graphics) -> None:
            for name, (x, y, in_front) in places.items():
                if in_front or all_:
                    label(pen, name, x - 4, y - 8, color=INK if in_front else "white", on=PAPER if in_front else RED)
        return draw

    return pair("A", "A name for what is behind the eye", shown_on(picture, marks(True)), shown_on(picture, marks(False)), ("x, y, _ = scene.project(peg)", "x, y, in_front = scene.project(peg)"),
                ("D and E are named, where nothing is.", "They are left out until they are before it."),
                "D and E stand behind whoever looks. project gives them a place on the page all the same, which says nothing. It answers so for a thing that something hides as well: there in_front is true.")


def over_an_edge() -> Element:
    """A ring about a place near the edge of a step."""
    def act(shown, space):
        met = space.raycast(108.0, 73.0)[0]
        cast = lambda origin, way: [each for each in space.raycast(origin, way) if each.body.key != "shade"]
        place = lambda points: [space.project(point)[:2] for point in points]
        flat = place([*round_of(along(met.point, met.normal, 0.004), met.normal, RING), round_of(along(met.point, met.normal, 0.004), met.normal, RING)[0]])
        # The same ring let down by a ray for each of its points, as far as the ground.
        laid = draped(cast, met.point, met.normal, RING, 1.0, 144)
        parted = []
        for before, after in zip(laid, [*laid[1:], laid[0]]):
            parted.append(before)
            if before is None or after is None or dist(before, after) > 0.08:
                parted.append(None)
        return [flat], [place(run) for run in pieces([*parted, laid[0] if dist(laid[-1], laid[0]) < 0.08 else None])], space.project(met.point)[:2]

    picture, (flat, laid, at) = still(lambda: (floor(), cuboid(1.7, 0.34, 0.9, radius=0.01, position=(-0.1, 0.17, -0.3), material=dull(CLAY), key="step"),
                                               cuboid(1.7, 0.68, 0.45, radius=0.01, position=(-0.1, 0.34, -0.55), material=dull(CLAY), key="step"), shade(1.7, 0.95, 0.12, position=(-0.1, 0.002, -0.3))),
                                      lambda: camera((0.9, 2.2, 3.2), (-0.05, 0.24, 0), fov="26deg"), act)

    def marks(runs, color) -> Callable[[Graphics], None]:
        def draw(pen: Graphics) -> None:
            pen.no_fill()
            for paint, width in ((INK, 4.4), (color, 2.4)):
                pen.stroke(paint)
                pen.stroke_width(width)
                for run in runs:
                    pen.polygon(run, closed=False)
            pen.no_stroke()
            pen.fill(color)
            pen.circle(*at, 3)
        return draw

    return pair("B", "A ring over an edge", shown_on(picture, marks(flat, "#ff5a6e")), shown_on(picture, marks(laid, "white")), ("round(point, normal)", "raycast(at + normal, \N{MINUS SIGN}normal)[0]\nfor each point of it"),
                ("It hangs in the air past the step.", "It lies on whatever is there."),
                "One normal is true of one place. A ring that is turned by it is flat, so past the edge it is round nothing. Each of its points is let down by a ray of its own.")


def fast_drag() -> Element:
    """A knob on a slide that goes with the pointer, by a hand that is quicker than one picture at the third move."""
    moves = [70, 78, 88, 128, 152, 170]
    found: dict[bool, tuple[Image, float]] = {}
    for keeps in (False, True):
        def build():
            def drag(event) -> None:
                if event.pressed and held[0]:
                    slider.position.x += event.movement_x * per_unit

            def down(event) -> None:
                held[0] = True
                if keeps:
                    event.set_pointer_capture()

            held = [False]
            slider = knob(0.13, 0.12, position=(-0.55, 0.42, 0), rotation=(pi / 2, 0, 0), key="knob", on_pointer_down=down, on_pointer_move=drag)
            per_unit = 1.5 / (HIGH * 0.98)
            return (floor(), cuboid(2.3, 0.05, 0.03, radius=0.01, position=(0.1, 0.42, -0.03), material=material("#33342f", roughness=0.4), key="slide"), slider)

        def act(shown, space):
            y = space.project((0, 0.42, 0.12)).y
            begins = space.project((-0.55, 0.42, 0.12)).x
            shown.pointer(begins, y, True)
            shown.advance()
            for x in moves[1:]:
                shown.pointer(begins + x - moves[0], y)
                shown.advance()
            shown.pointer(begins + moves[-1] - moves[0], y, False)
            shown.advance()
            return begins, y

        found[keeps] = still(build, lambda: camera((0, 0.42, 8), (0, 0.42, 0), orthographic=1.5), act)

    def marks(begins: float, y: float) -> Callable[[Graphics], None]:
        def draw(pen: Graphics) -> None:
            pen.stroke(RED)
            pen.stroke_width(1.4)
            pen.line(begins, y + 34, begins + moves[-1] - moves[0], y + 34)
            pen.no_stroke()
            for index, x in enumerate(moves):
                pen.fill(RED if index == len(moves) - 1 else INK)
                pen.circle(begins + x - moves[0], y + 34, 3)
            pen.fill(INK)
            pen.text_style(font_family="Helvetica Neue", font_size=11)
            pen.text("the hand, move by move", begins - 4, y + 52)
        return draw

    pictures = [shown_on(found[keeps][0], marks(*found[keeps][1])) for keeps in (False, True)]
    return pair("C", "A hand that is quicker than a picture", *pictures, ("on_pointer_down: held = True", "on_pointer_down:\n    event.set_pointer_capture()"), ("Lost at the first move past it.", "It hears every move until the release."),
                "A move is told to what is under the pointer once it is made. One long move ends beside a small thing, which hears nothing of it and of none after.")


def ended_as_a_click() -> Element:
    """The ground is pressed, dragged and let go: it was clicked, all the same."""
    found = {}
    for compares in (False, True):
        def build():
            planted, pressed = signal([]), [(0.0, 0.0)]

            def down(event) -> None:
                pressed[0] = event.x, event.y

            def click(event) -> None:
                if not compares or dist(pressed[0], (event.x, event.y)) < 5:
                    planted.set([*planted(), event.point])

            return floor(on_pointer_down=down, on_click=click), each(planted, pole)

        def act(shown, _):
            shown.pointer(46, 118, True)
            shown.advance()
            for x, y in ((80, 116), (120, 122), (158, 118)):
                shown.pointer(x, y)
                shown.advance()
            shown.pointer(158, 118, False)
            shown.advance()

        found[compares] = still(build, lambda: camera((0, 2.6, 4.4), (0, 0.5, 0), fov="26deg"), act)[0]

    def marks(pen: Graphics) -> None:
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(1.6)
        pen.stroke_dasharray((4, 3))
        pen.polygon([(46, 118), (80, 116), (120, 122), (158, 118)], closed=False)
        pen.stroke_dasharray(())
        pen.circle(46, 118, 5)
        pen.no_stroke()
        pen.fill(RED)
        pen.circle(158, 118, 4)

    return pair("D", "A drag that ends as a click", shown_on(found[False], marks), shown_on(found[True], marks), ("on_click: plant(event.point)", "on_click: if moved() < 5:\n    plant(event.point)"),
                ("A pole that nobody wanted.", "Pressed here, let go there: no pole."),
                "Pressed on the ground and let go over the ground is a click of it, however far the hand went. An event does not say how far, so where it went down is noted.")


def through_a_net() -> Element:
    """A ray at a hole of a net, with a peg behind it."""
    def act(_, space):
        x, y, _ = space.project((0.05, 0.42, -0.45))
        answers = {}
        for left_out in ((), ("net", "post")):
            met = next(each for each in space.raycast(x, y) if each.body.key not in left_out)
            answers[bool(left_out)] = (str(met.body.key), met.distance)
        return (x, y), answers

    picture, ((x, y), answers) = still(lambda: (floor(), net(position=(0, 0, 0.35)), peg(0.05, -0.45), shade(0.12, 0.12, 0.1, position=(0.05, 0.002, -0.45))),
                                       lambda: camera((0.5, 1.15, 4.2), (0.02, 0.42, 0), fov="17deg"), act)

    def marks(left_out: bool) -> Callable[[Graphics], None]:
        def draw(pen: Graphics) -> None:
            name, far = answers[left_out]
            pen.no_fill()
            pen.stroke([("white", 2), (INK, 4)])
            pen.circle(x, y, 9)
            label(pen, f"{name}, {far:.2f}", x + 18, y + 4, color="white", on=RED if not left_out else INK)
        return draw

    return pair("E", "A net that is all hole", shown_on(picture, marks(False)), shown_on(picture, marks(True)), ("met[0]", "next(each for each in met\n     if each.body.key != \"net\")"),
                ("The net, where there is no wire.", "The peg that one sees there."),
                "What alpha_mode=\"mask\" leaves out of the picture is met all the same, by a ray and by the pointer: both go by the triangles, and the eye by the drawing on them.")


def twice() -> Element:
    """A double click on the ground, where a click plants a pole."""
    found = {}
    for ends in (False, True):
        heard: list[str] = []

        def build():
            planted = signal([])

            def click(event) -> None:
                stands = ends and any(dist(event.point, each) < 0.05 for each in planted())
                heard.append("click, by the pole" if stands else "click")
                if not stands:
                    planted.set([*planted(), event.point])

            def beside(point):
                # Two that stand at one place are one to the eye, so the second is drawn beside the first, as the caption says.
                shift = 0.16 if planted.peek() and planted.peek()[0] != point else 0.0
                return pole((point[0] + shift, point[1], point[2]))

            return floor(on_click=click, on_double_click=lambda: heard.append("double click")), each(planted, beside)

        def act(shown, _):
            for x in (104, 105):
                shown.click(x, 118)
                shown.advance(3)

        found[ends] = still(build, lambda: camera((0, 2.6, 4.4), (0, 0.5, 0), fov="26deg"), act)[0], list(heard)

    def marks(words: list[str]) -> Callable[[Graphics], None]:
        def draw(pen: Graphics) -> None:
            pen.text_style(font_family="Helvetica Neue", font_size=11, font_weight=600)
            pen.no_stroke()
            pen.fill(INK)
            for index, word in enumerate(words):
                pen.text(f"{index + 1}  {word}", 9, 18 + 14 * index)
        return draw

    return pair("F", "A double click is two clicks first", shown_on(found[False][0], marks(found[False][1])), shown_on(found[True][0], marks(found[True][1])), ("on_click: plant(event.point)", "on_click: if not near(point):\n    plant(event.point)"),
                ("Two poles, before it is a double click.", "The second click finds the first pole."),
                "The two poles would be one to the eye, so the second is drawn a hand aside. A thing hears click, click and then double click, and the first two cannot know of the third: what the first click makes should be what the second meets.")


def six() -> Element:
    return kit.columns(behind_the_eye(), over_an_edge(), fast_drag(), ended_as_a_click(), through_a_net(), twice(), spans=(4, 4, 4, 4, 4, 4), row_gap=26)

