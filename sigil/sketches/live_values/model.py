"""The box cut open on a table, with the line outside: every body of it follows the same values as the sheet."""

from math import atan, cos, pi, radians, sin

from sigil import Graphics, kit, use_frame
from sigil.elements import Element, Tree, box, canvas
from sigil.kit import LightPanel
from sigil.motion import lerp
from sigil.signals import computed, signal
from sigil.world import camera, cuboid, cylinder, directional_light, group, lathe, material, plane, sphere, texture

from live_values import line
from live_values.junction import LEVERS, PAINT, WORKING
from live_values.line import BRACKET, DOWN, INK, IRON, RED, STEEL, UP, Run, dull, pulley
from live_values.works import FACING, UP_POINTS, UP_STOP, Works

LEFT, RIGHT, BACK, FRONT = -10.2, -4.5, -0.95, 2.1       # the walls of the box
FLOOR, ROOF, THICK = 2.6, 6.35, 0.16
LEAN = 15
PIVOT = FLOOR - 0.42
ROW = 0.62                                              # how far off the frame stands
GROUND = "#c9c4b8"
CUT = "#2a2825"                                         # the face of what is cut, as a section is inked

PANELS = {
    "Key": LightPanel("-58deg", "40deg", 5, 2.2, 2.6, "#fff6ea", 3300, shadows=True),
    "Strip": LightPanel("48deg", "16deg", 5, 0.6, 5, "#eaf0ff", 900),
    "Rim": LightPanel("-150deg", "38deg", 6, 1.2, 4, "#ffffff", 900),
    "Over": LightPanel("180deg", "70deg", 5, 5, 2, "#f6f8ff", 900, shadows=True),
    "Fill": LightPanel("14deg", "24deg", 6, 5, 3.4, "#fff1e2", 420),
}


def lamps():
    """The light of the panels as from very far off, so that all of a long model has it alike and its shadows are fine: a rectangle's map of
    what is in its way is of all round it, and is coarse over a thing this large."""
    return [directional_light(tuple(-part for part in panel.direction), color=panel.color, intensity=panel.illuminance, shadows=panel.shadows,
                              shadow_samples=32, angular_size=0.8 * atan(min(panel.width, panel.height) / panel.distance)) for panel in PANELS.values()]


def boards(wide: float, deep: float, color=("#8a6040", "#7d5638", "#93684a", "#84593c")):
    """Planks that run along the floor, a nail's width between them."""
    pen = Graphics(1024, 256)
    pen.clear("#3a271b")
    pen.no_stroke()
    count = max(2, round(deep / 0.17))
    for row in range(count):
        at = -((row * 317) % 500)
        while at < 1024:
            pen.fill(color[(row * 5 + at) % 4])
            pen.rect(at, row * 256 / count + 1.2, 430, 256 / count - 2.4)
            at += 433
    return material(color_texture=texture(pen, density=2), roughness=0.55, specular=0.5)


def place_of(number: int) -> float:
    """How far along the frame a lever is."""
    return LEFT + 0.62 + 0.4 * (number - 1)


def paint(color: str):
    return material(color, roughness=0.4, clearcoat=0.5, clearcoat_roughness=0.08)


def tone(works: Works, number: int, still: str):
    """The colour of what a lever draws: red for the last one pulled, and paler for one that is pointed at anywhere on the sheet."""
    return computed(lambda: RED if works.pulled() == number else "#df857f" if works.meant()[0] == number else still)


def lever(works: Works, number: int):
    """A lever on its pivot under the floor, its tail behind, and the rod that hangs from the tail."""
    stroke = works.stroke[number]
    steel, brass = material("#d9d8d4", metallic=1, roughness=0.2), material("#d3a543", metallic=1, roughness=0.25)
    drawn = material(tone(works, number, "#6d6860"), roughness=0.45)
    lean = computed(lambda: radians(lerp(-LEAN, LEAN, works.lean[number]())))
    handle = lathe([(0, 0.62), (0.036, 0.6), (0.047, 0.52), (0.034, 0.36), (0.045, 0.16), (0.036, 0.02), (0, 0)], position=(0, 1.72, 0), material=steel)
    return group(
        group(
            cuboid(0.085, 1.72, 0.17, radius=0.02, position=(0, 0.86, 0), material=paint(PAINT[LEVERS[number].works])),
            handle, cylinder(0.05, 0.05, position=(0, 1.73, 0), material=steel),
            cuboid(0.03, 0.52, 0.03, radius=0.012, position=(0, 1.96, 0.115), rotation=(0.09, 0, 0), material=steel),
            cylinder(0.011, 1.1, position=(0, 1.22, 0.115), material=steel),
            cuboid(0.13, 0.17, 0.02, radius=0.008, position=(0, 1.42, 0.093), material=brass),
            cuboid(0.07, 0.13, 0.62, radius=0.02, position=(0, 0.0, -0.36), material=drawn),
            cylinder(0.1, 0.1, rotation=(0, 0, pi / 2), material=drawn),
            rotation=computed(lambda: (lean(), 0, 0)), on_click=lambda: works.press(number),
        ),
        cylinder(0.034, 1.62, position=computed(lambda: (0, -0.81 - 0.6 * sin(-lean()), -0.62)), material=drawn),
        position=(place_of(number), PIVOT, ROW),
    )


def crank(works: Works, number: int):
    """A bell crank at the foot of a rod: down becomes along."""
    stroke, iron = works.stroke[number], material(tone(works, number, "#6d6860"), roughness=0.42)
    return group(cuboid(0.4, 0.09, 0.07, radius=0.015, position=(-0.16, 0, 0), material=iron), cuboid(0.09, 0.4, 0.07, radius=0.015, position=(0, -0.16, 0), material=iron),
                 cylinder(0.05, 0.1, rotation=(pi / 2, 0, 0), material=iron),
                 rotation=computed(lambda: (0, 0, radians(lerp(-20, 20, stroke())))), position=(place_of(number) + 0.16, 0.5, ROW - 0.62))


def tappets(works: Works):
    """The locking under the floor: a blade for each lever that goes in and out with it, between bars that lie across."""
    steel, brass, iron = material(STEEL, metallic=1, roughness=0.3), material("#d3a543", metallic=1, roughness=0.3), material("#5b5750", metallic=0.6, roughness=0.5)
    y = FLOOR - 0.62
    return group(
        *(cuboid(0.1, 0.05, 0.95, radius=0.01, position=computed(lambda number=number: (place_of(number), y, 1.32 + 0.24 * works.stroke[number]())), material=steel) for number in WORKING),
        *(cuboid(4.75, 0.09, 0.05, radius=0.01, position=(place_of(6.5), y - 0.01, 1.0 + 0.22 * at), material=iron) for at in range(4)),
        *(cuboid(long, 0.07, 0.1, radius=0.015, position=(place_of(middle), y + 0.015, 1.11 + 0.22 * at), material=brass) for at, middle, long in ((0, 3.5, 1.7), (1, 5, 1.7), (2, 8.5, 1.3), (0, 10.5, 1.2))),
        cuboid(5.0, 0.05, 0.06, position=(place_of(6.5), y - 0.08, 1.75), material=iron),
    )


# The building.

FIRED, LIMED = ("#a4513c", "#9b4a37", "#ad5a43", "#94432f", "#a65440"), ("#ddd6c6", "#d6cebd", "#e2dccd", "#d1c9b7", "#dbd3c2")


def bricks(wide: float, high: float, colors: tuple[str, ...] = FIRED):
    """A wall's bricks as a drawing of their colour and one of how far they stand out."""
    color, relief = Graphics(1024, 512), Graphics(1024, 512)
    across, down = round(wide / 0.22), round(high / 0.1)
    color.clear("#bfb29f")
    relief.clear("black")
    for pen in (color, relief):
        pen.no_stroke()
    for row in range(down):
        for at in range(across + 1):
            x, y = (at - 0.5 * (row % 2)) * 1024 / across, row * 512 / down
            shade = (at * 7 + row * 13) % 5
            color.fill(colors[shade])
            relief.fill("white")
            for pen in (color, relief):
                pen.rect(x + 1.2, y + 1.2, 1024 / across - 2.4, 512 / down - 2.4)
    return dict(color_texture=texture(color, density=2), relief=relief, relief_depth=3, relief_shoulder=1.5, roughness=0.9, specular=0.2)


def building():
    wide, deep = RIGHT - LEFT, FRONT - BACK
    cream, inked = material("#e9e2cf", roughness=0.6), material(CUT, roughness=0.7, specular=0.2)
    # The wall behind the rods is limed, so that whoever works there sees them.
    brick, thin = material(**bricks(wide, FLOOR, LIMED)), material(**bricks(1.23, FLOOR))
    middle, half = (LEFT + RIGHT) / 2, 0.28             # where the walls at the sides are cut
    side = half - BACK

    def cut(width, height, depth, x, y, z):
        """The face the saw left: a skin of ink on what it went through."""
        return cuboid(width, height, depth, position=(x, y, z), material=inked)

    def window(x: float, y: float, wide: float, high: float, panes: int):
        bar = material("#f3efe3", roughness=0.5)
        return group(
            cuboid(wide, 0.07, 0.1, position=(0, high / 2, 0), material=bar), cuboid(wide, 0.07, 0.1, position=(0, -high / 2, 0), material=bar),
            *(cuboid(0.06, high, 0.1, position=(-wide / 2 + wide * at / panes, 0, 0), material=bar) for at in range(panes + 1)),
            cuboid(wide, 0.035, 0.06, position=(0, 0.1 * high, 0), material=bar), position=(x, y, BACK),
        )

    sill, head = FLOOR + 0.95, ROOF - 0.32
    ends = []
    for x in (LEFT, RIGHT):
        ends += [cuboid(THICK, FLOOR, side, position=(x, FLOOR / 2, BACK + side / 2), material=thin), cut(THICK + 0.004, FLOOR, 0.02, x, FLOOR / 2, half),
                 cuboid(THICK, ROOF - FLOOR, side, position=(x, (ROOF + FLOOR) / 2, BACK + side / 2), material=cream), cut(THICK + 0.004, ROOF - FLOOR, 0.02, x, (ROOF + FLOOR) / 2, half)]
    return group(
        # The wall by the line: brick below, boards to the sill, windows over them.
        cuboid(wide + THICK, FLOOR, THICK, position=(middle, FLOOR / 2, BACK), material=brick),
        cuboid(wide + THICK, sill - FLOOR, 0.12, position=(middle, (sill + FLOOR) / 2, BACK), material=cream),
        cuboid(wide + THICK, ROOF - head, 0.12, position=(middle, (ROOF + head) / 2, BACK), material=cream),
        window(middle, (sill + head) / 2, wide, head - sill, 9), *ends,
        # The floor he stands on, with the slot the levers come through.
        cuboid(wide, THICK, ROW - 0.32 - BACK, position=(middle, FLOOR - THICK / 2, (BACK + ROW - 0.32) / 2), material=boards(wide, 1.3)),
        cuboid(wide, THICK, FRONT - ROW - 0.34, position=(middle, FLOOR - THICK / 2, (FRONT + ROW + 0.34) / 2), material=boards(wide, 1.2)),
        cut(wide, THICK + 0.004, 0.02, middle, FLOOR - THICK / 2, FRONT),
        *(cut(0.02, THICK + 0.004, FRONT - half, x, FLOOR - THICK / 2, (FRONT + half) / 2) for x in (LEFT, RIGHT)),
        # The quadrant plates over the slot, and the beam that carries the frame.
        *(cuboid(0.05, 0.05, 0.66, radius=0.01, position=(place_of(number + 0.5), FLOOR + 0.03, ROW), material=material(STEEL, metallic=1, roughness=0.3)) for number in range(0, 13)),
        *(cuboid(wide - 0.3, 0.2, 0.12, position=(middle, PIVOT - 0.16, ROW + side_), material=material(IRON, **dull)) for side_ in (0.2,)),
        *(cuboid(0.14, FLOOR - THICK, 0.14, position=(x, (FLOOR - THICK) / 2, ROW + 0.24), material=material(IRON, **dull)) for x in (LEFT + 0.25, RIGHT - 0.25)),
        # What is left of the roof.
        cuboid(wide + 0.7, 0.1, 1.55, position=(middle, ROOF + 0.24, BACK + 0.42), rotation=(-0.32, 0, 0), material=material("#5d6166", roughness=0.7)),
        cuboid(wide + 0.6, 0.02, 1.5, position=(middle, ROOF + 0.18, BACK + 0.42), rotation=(-0.32, 0, 0), material=cream),
        cut(wide + 0.7, 0.104, 0.02, middle, ROOF + 0.24 + 0.775 * sin(0.32), BACK + 0.42 + 0.775 * 0.95),
        # What it stands on.
        cuboid(wide + 0.5, 0.14, deep + 0.3, radius=0.03, position=(middle, 0.05, (FRONT + BACK) / 2), material=material("#b7b0a2", roughness=0.9)),
    )


def shelf(works: Works, board: Tree):
    """Over the levers: the track diagram, and on the shelf a block instrument for each line, the repeater of 3 and a bell."""
    wood, brass = material("#8a4f2b", roughness=0.35, clearcoat=0.6, clearcoat_roughness=0.1), material("#d8aa48", metallic=1, roughness=0.18)
    middle, y, z = (LEFT + RIGHT) / 2, FLOOR + 2.32, -0.42

    def instrument(x: float, face, needle, size: float = 1.0):
        return group(
            cuboid(0.5, 0.62, 0.3, radius=0.03, position=(0, 0.31, 0), material=wood),
            cylinder(0.19, 0.03, position=(0, 0.34, 0.16), rotation=(pi / 2, 0, 0), material=brass),
            plane(0.33, 0.33, position=(0, 0.34, 0.178), material=material(color_texture=texture(face, density=2), alpha_mode="mask", roughness=0.5)),
            cuboid(0.018, 0.26, 0.01, position=(0, 0.34, 0.19), rotation=computed(lambda: (0, 0, needle())), material=material(INK)), position=(x, y, z), scale=size)

    def face(*sectors):
        pen = Graphics(120, 120)
        pen.no_stroke()
        pen.fill("#f6f2e6")
        pen.circle(60, 60, 59)
        for start, end, color in sectors:
            pen.fill(color)
            pen.arc(60, 60, 50, 50, start, end)
        pen.fill("#f6f2e6")
        pen.circle(60, 60, 32)
        return pen

    ahead = face((-2.36, -1.75, "#c8102e"), (-1.39, -0.78, "#1f8a63"))
    repeats = face((-2.75, -2.2, "#c8102e"), (-0.95, -0.4, "#1f8a63"))
    return group(
        cuboid(RIGHT - LEFT - 0.35, 0.07, 0.42, radius=0.015, position=(middle, y - 0.035, z), material=wood),
        *(cylinder(0.018, ROOF - y, position=(x, (ROOF + y) / 2, z - 0.1), material=brass) for x in (LEFT + 0.12, RIGHT - 0.4)),
        *(instrument(LEFT + x, ahead, lambda way=way: -0.5 if works.line_clear[way]() else 0.5, 0.7) for way, x in (("down", 0.47), ("up", 0.84))),
        instrument(RIGHT - 0.75, repeats, lambda: radians(45 - 2 * works.arm[3]())),
        group(lathe([(0, 0.2), (0.1, 0.18), (0.165, 0.09), (0.18, 0), (0.165, 0)], material=brass), sphere(0.03, position=(0, 0.21, 0), material=brass),
              cylinder(0.04, 0.12, position=(0, -0.06, 0), material=wood), position=(RIGHT - 1.3, y + 0.12, z)),
        # The board leans out a little at its top, toward who reads it.
        group(cuboid(3.12, 1.02, 0.05, radius=0.012, position=(0, 0, -0.03), material=wood),
              plane(3.0, 3.0 * board.height / board.width, material=material(color_texture=texture(board, density=2.4), roughness=0.55, clearcoat=0.25, clearcoat_roughness=0.08)),
              position=(middle - 0.25, y + 0.62, z), rotation=(0.1, 0, 0)),
    )


#: Where along the line each of them turns off, and how far across it goes, and where the arm is that it moves.
ENDS = {2: (BRACKET - 0.2, DOWN - 1.05), 3: (BRACKET + 0.2, DOWN - 1.05), 5: (FACING + 0.55, DOWN), 7: (FACING + 0.1, DOWN), 8: (UP_POINTS + 0.1, UP), 10: (UP_STOP + 0.2, UP + 0.95)}
HEADS = {2: (BRACKET - 0.39, 4.4, DOWN - 1.7), 3: (BRACKET + 0.39, 3.8, DOWN - 0.4), 10: (UP_STOP, 3.4, UP + 0.95)}


def wires(works: Works):
    """What leaves the box: a wire for each signal that is near and a rod for each pair of points, side by side at the foot of the wall."""
    foot, made = ROW - 0.62, []
    for number, (x, z) in ENDS.items():
        lane = foot + 0.55 - 0.09 * number
        color = tone(works, number, "#5b5750")
        stroke, start = works.stroke[number], place_of(number) + 0.16
        thick = 0.028 if LEVERS[number].works in ("points", "bolt") else 0.016
        made += [Run(stroke, [(start, 0.32, lane), (x, 0.32, lane)], color, thick).element, Run(stroke, [(x, 0.31, lane), (x, 0.31, z)], color, thick).element,
                 pulley(x, 0.32, lane, stroke)]
        made.append(cuboid(0.05, 0.06, abs(foot - lane) + 0.06, position=(start, 0.33, (foot + lane) / 2), material=material(IRON, **dull)))
    return group(*made)


def stage(works: Works, board: Tree, height: float) -> Element:
    """The model in its light, and over it the numbers that follow a pull across the picture."""
    facing = -1.02
    space = kit.studio(
        cuboid(26, 0.5, 11.5, radius=0.04, position=(0.4, -0.27, -0.6), material=material("#c4bdad", roughness=0.85, specular=0.3)),
        plane(500, 500, position=(0, -0.52, 0), rotation=(-pi / 2, 0, 0), material=material("#9d9b95", roughness=1, specular=0)),
        line.permanent_way(), line.blades(works, 7, DOWN, FACING), line.blades(works, 8, UP, UP_POINTS),
        line.bracket(works, facing), line.post(works, 10, UP_STOP, UP + 0.95, 3.7, 2.1),
        *line.down_train(works), line.up_train(works),
        building(), shelf(works, board), tappets(works), *(lever(works, number) for number in LEVERS), *(crank(works, number) for number in (2, 3, 5, 7, 8, 10)), wires(works),
        camera((-14.6, 9.4, 20.2), (-1.75, 2.35, -0.9), fov="24deg"),
        panels=PANELS, reach=7.5, lamps=lamps(), target=(-2, 2, 0), ground=GROUND, background=GROUND,
        width="100%", height=height,
    )
    return box(space, follow(works, space), position="relative", width="100%", height=height)


#: What follows a pull across the picture, in the order it does.
STEPS = ("the lever is pulled over", "its tail draws down a rod", "a crank turns down into along", "the wire takes up its slack", "a wheel turns it to the post", "and the arm goes up")


def follow(works: Works, space: Element) -> Element:
    """Six numbers, each by the thing it is about, wherever the model has that by now."""
    marks = signal(())

    def places() -> list[tuple[float, float, float]]:
        number = works.pulled.peek()
        x, stroke = place_of(number), works.stroke[number].peek()
        lean = radians(lerp(-LEAN, LEAN, stroke))
        points = [(x, PIVOT + 2.3 * cos(lean), ROW + 2.3 * sin(lean)), (x, 1.05, ROW - 0.62), (x + 0.16, 0.5, ROW - 0.62)]
        if number in ENDS:
            to_x, to_z = ENDS[number]
            lane = ROW - 0.62 + 0.55 - 0.09 * number
            points += [((RIGHT + to_x) / 2, 0.32, lane), (to_x, 0.34, lane)]
            points.append(HEADS.get(number, (to_x, 0.3, to_z)))
        return points

    @use_frame
    def look(_):
        room = space.bounds
        seen = [space.project(point) for point in places()]
        marks.set(tuple((round(x - room.x, 1), round(y - room.y, 1)) for x, y, _ in seen))

    def draw(pen: Graphics):
        pen.text_style(kit.SANS, 12, font_weight=700)
        pen.text_align("center")
        lever, _, step = works.meant()
        for index, (x, y) in enumerate(marks()):
            across, up = AWAY[index]
            to_x, to_y = x + across, y + up
            pen.stroke(RED_INK)
            pen.stroke_width(1.4)
            pen.line(x, y, to_x, to_y)
            pen.no_stroke()
            pen.fill(RED_INK)
            pen.circle(x, y, 2.6)
            pen.circle(to_x, to_y, 10)
            if step == index and lever == works.pulled():       # the piece of the bench that is pointed at is this one
                pen.no_fill()
                pen.stroke(RED_INK)
                pen.stroke_width(2)
                pen.circle(to_x, to_y, 15)
                pen.no_stroke()
            pen.fill("white")
            pen.text(str(index + 1), to_x, to_y + 4.2)

    return canvas(draw, position="absolute", inset=0, pointer_events="none")


RED_INK = kit.PALETTE.warm
AWAY = ((-14, -46), (-40, -8), (-34, 30), (14, 44), (30, 36), (44, -30))
