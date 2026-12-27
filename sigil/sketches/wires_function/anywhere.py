"""Wherever both ends are: two that change places, one that goes, one under a lid, one fed from itself, one in a turned holder, one on a body."""

from collections.abc import Callable
from math import sin

from sigil import Frame, Graphics, kit, physics, use_frame, use_time
from sigil.elements import Element, Shadow, Tree, box
from sigil.signals import computed, signal, when
from sigil.world import camera, material, plane, texture
from wires_function.cords import Look, Point, Port, cord, hung, straight
from wires_function.fastening import METAL, drawn_over
from wires_function.modules import HEIGHT, MODULES, UNIT, panel

HIGH = 288
SMALL = 0.5             # how large the panels are here


def shown(name: str, **declared) -> tuple[Element, dict[str, Port]]:
    """A panel at half its size, placed by its upper left corner."""
    less = (1 - SMALL) / 2 * UNIT           # it shrinks about its middle, so its corner is as far in as this from where it is laid out
    return panel(name, scale=SMALL, margin_left=-less * MODULES[name].wide, margin_top=-less * HEIGHT,
                 box_shadow=Shadow(3, 5, 8, color="#17130c66"), **declared)


def between(one: Port, other: Port, millimetres: float, look: Look) -> Callable[[Graphics], None]:
    """A cord from port to port, as deep as its length has it hang."""
    def draw(pen: Graphics):
        length = millimetres * UNIT * SMALL
        points = hung(one.place(), other.place(), length)
        cord(pen, straight(one.place(), other.place()) if points is None else points, look, wide=5.5)

    return draw


def changing_places(looks: dict[str, Look]) -> Element:
    """Three panels in a row, two of which change places and go there."""
    time = use_time()
    swapped = computed(lambda: int((time() + 0.62) / 2.5) % 2 == 1)
    wide = {name: MODULES[name].wide * UNIT * SMALL + 1 for name in ("Hand", "Fall", "Walk")}
    lefts = {"Hand": (80, 80 + wide["Fall"]), "Fall": (80 + wide["Hand"], 80), "Walk": (80 + wide["Hand"] + wide["Fall"],) * 2}
    made = {name: shown(name, top=20, left=computed(lambda name=name: lefts[name][swapped()]), transition="left 1.3s ease-in-out")
            for name in lefts}
    first = between(made["Hand"][1]["gate"], made["Fall"][1]["trigger"], 150, looks["gate"])
    second = between(made["Fall"][1]["out"], made["Walk"][1]["in"], 150, looks["slow"])
    return drawn_over(*(thing for thing, _ in made.values()), height=HIGH, draw=lambda pen: (first(pen), second(pen)))


def taken_out(looks: dict[str, Look]) -> Element:
    """A panel is taken away, and the cord hangs by the end that is still in."""
    time, tick = use_time(), signal(0)
    is_in = computed(lambda: (time() + 1.1) % 5 < 2.9)
    strike, strike_ports = shown("Strike", left=70, top=16)
    level, level_ports = shown("Level", left=0, top=16)
    out, into = strike_ports["out"], level_ports["A"]
    holder = box(when(is_in, lambda: level), position="absolute", left=200, top=0)
    empty = box(position="absolute", left=200, top=16, width=MODULES["Level"].wide * UNIT * SMALL, height=HEIGHT * UNIT * SMALL,
                border=f"1px dashed {kit.PALETTE.sky}")
    length = 90 * UNIT * SMALL
    hangs: list[physics.Points] = []        # the rope, while there is one
    last: list[Point] = [(0.0, 0.0)]        # where the port of the panel was seen last

    @use_frame
    def fall(frame: Frame):
        if is_in():
            hangs.clear()
        elif not hangs:
            # The port of a panel that has gone answers nothing, so where it was is what its last picture had.
            points = hung(out.place(), into.place() if into.is_there() else last[0], length)
            rope = physics.rope(*points[0], *points[-1], count=len(points), length=length, iterations=24)
            rope.positions[:] = points
            hangs.append(rope)
        for rope in hangs:
            rope.positions[0] = out.place()
            rope.step(frame.delta, physics.gravity(1500), physics.drag(1.2))
        if into.is_there():
            last[:] = [into.place()]
        tick.set(frame.time)

    def draw(pen: Graphics):
        tick()
        if hangs:
            cord(pen, hangs[0].positions.copy(), looks["slow"], wide=5.5)
        elif into.is_there():
            between(out, into, 90, looks["slow"])(pen)

    return drawn_over(strike, empty, holder, height=HIGH, draw=draw)


def under_a_lid(looks: dict[str, Look]) -> Element:
    """A panel runs up under a lid, and the cord goes under it as well."""
    time = use_time()
    moving, ports = shown("Mix", left=84, top=70, translate_y=computed(lambda: -60 + 84 * sin(0.9 * time() + 2.6)))
    still, other = shown("Out", left=216, top=88)
    lid = box(position="absolute", left=0, right=0, top=0, height=76, background=METAL, border_width=(0, 0, 1, 0),
              border_color=kit.PALETTE.sky, box_shadow=Shadow(0, 5, 9, color="#17130c70"))
    lying = drawn_over(moving, still, height=HIGH, draw=between(ports["out"], other["left"], 150, looks["sound"]))
    return box(lying, lid, position="relative", overflow="hidden")


def from_itself(looks: dict[str, Look]) -> Element:
    """What a filter gives is its own pitch: both ends are on one panel, and the cord is a loop."""
    time = use_time()
    thing, ports = shown("Filter", left=125, top=26, rotate=computed(lambda: 0.35 * sin(0.8 * time())))
    return drawn_over(thing, height=HIGH, draw=between(ports["band"], ports["1V/oct"], 150, looks["sound"]))


def in_a_holder(looks: dict[str, Look]) -> Element:
    """A panel turned one way in a holder that is turned the other, leaned and made smaller."""
    time = use_time()
    inner, ports = shown("Clock", left=20, top=10, rotate=computed(lambda: 0.5 + 0.2 * sin(time())))
    holder = box(inner, position="absolute", left=150, top=34, width=190, height=200, border="1.5px dashed #8f897b", scale=0.86, skew_x="-12deg",
                 rotate=computed(lambda: -0.42 + 0.12 * sin(0.7 * time())))
    still, other = shown("Hand", left=36, top=20)
    return drawn_over(still, holder, height=HIGH, draw=between(other["gate"], ports["reset"], 150, looks["gate"]))


def on_a_body(looks: dict[str, Look]) -> Element:
    """A panel that a body in a small room wears, with a cord to it from a panel that lies flat on the page.

    By hand: a port of the page a body wears is told of from the corner of that page, so it is carried from there to the
    body, from the body to the room and from the room to where it is seen.
    """
    seen = signal((0.0, 0.0))
    wide, high = MODULES["Walk"].wide * UNIT, HEIGHT * UNIT
    front, ports = panel("Walk", left=0, top=0)
    page = Tree(round(wide), round(high))
    page.render(box(front, width=wide, height=high))
    across, up = 2.2 * wide / high, 2.2
    board = plane(across, up, material=material("#ffffff", color_texture=texture(page), unlit=True), rotation=(0.12, 0, 0))
    space = kit.studio(board, camera((0, 0, 4.4), fov="38deg"), reach=1.3, position="absolute", left=130, top=0, width=240, height=HIGH)
    still, other = shown("Noise", left=24, top=40)

    @use_frame
    def turn(frame: Frame):
        board.rotation.y = 0.75 * sin(0.7 * frame.time - 0.6)
        x, y = ports["in"].place()
        seen.set(tuple(space.project(board.to_global(((x / wide - 0.5) * across, (0.5 - y / high) * up, 0)))[:2]))

    def draw(pen: Graphics):
        points = hung(other["white"].place(), seen(), 150 * UNIT * SMALL)
        if points is not None:
            cord(pen, points, looks["sound"], wide=5.5)

    return drawn_over(space, still, height=HIGH, draw=draw)
