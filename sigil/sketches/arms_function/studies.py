"""Pictures of the lamp that stand still: its parts, what each joint adds, all it reaches, and what else its last arm can hold."""

import gc
from collections.abc import Callable, Sequence
from math import cos, dist, hypot, pi, radians, sin

import numpy as np

from arms_function import linkage
from arms_function.bench import BRACKET, BRACKET_TURN, CLAMP, CLAMP_TURN, WALL, bracket, clamp, strip
from arms_function.lamp import (CLAY, HIGH, LAMP, LOW, bars, bell, bulb, elbow, lamp, neck, of, post, rod, shade, spigot, springs, worn,
                                wrist)
from arms_function.linkage import BULB, LENGTH, OUT, POST, UP, Pose, solve
from sigil import Graphics, Session, curves, kit, sketch, solids, use_frame, use_time
from sigil.elements import box
from sigil.signals import computed, signal, when
from sigil.world import (camera, cuboid, cylinder, directional_light, group, lathe, material, model, plane, rect_light, scene, sphere,
                         spot_light, texture)

BEYOND = "#efe9db"                             # where the ground ends, in the colour that it has there
RED = kit.PALETTE.warm

# What clay stands in: a window, a tall strip and a rim, which are what steel and enamel mirror, and one sun, so that the ground is
# as light at its far edge as it is in front. What is of interest in a study is the form, and which part of it is in the one red.
SOFT = {
    "Window": kit.LightPanel("-48deg", "42deg", 4, 2.6, 2.6, "#ffffff", 2300),
    "Strip": kit.LightPanel("62deg", "24deg", 5, 1, 4, "#ffffff", 620),
    "Rim": kit.LightPanel("-158deg", "34deg", 5, 1, 4, "#ffffff", 900),
}


def still(pose: Pose) -> Callable[[], Pose]:
    """A pose that stays, as the words of a lamp take one."""
    return signal(pose)


def told(post=0, lower=70, upper=-30, spigot=0, shade=0) -> Pose:
    return Pose(*map(radians, (post, lower, upper, spigot, shade)))


def taken(width: int, height: int, made: Sequence[Callable], asked: Sequence[Callable] | None = None) -> list:
    """A picture of each scene, all by one renderer that is let go at the end, and what is asked of a scene while it stands there.

    ``asked`` is told what was made and answers of it. A thing says where it is once its scene has been laid out, so each scene is
    on for two frames and is asked in the second.
    """
    answers = [None] * len(made)

    @sketch(size=(width, height), pixel_ratio=2)
    def one():
        seconds = use_time()

        def shown(at: int):
            if asked:
                use_frame(lambda _: answers.__setitem__(at, asked[at]()) if int(seconds()) % 2 else None)
            return made[at]()
        return box([when(computed(lambda at=at: int(seconds()) // 2 == at), lambda at=at: shown(at)) for at in range(len(made))],
                   width=width, height=height)

    session, pictures = Session(one), []
    for at in range(len(made)):
        session.frame(2 * at)
        pictures.append(session.frame(2 * at + 1).draw("device", pixel_ratio=2).image())
    del session
    gc.collect()
    return list(zip(pictures, answers)) if asked else pictures


def on_clay(*things, seen, floor: float | None = 0.0, **said):
    """A scene in soft light on a ground of paper that has no end."""
    ground = plane(60, 60, position=(0, floor, 0), rotation=(-pi / 2, 0, 0), material=material("#dad7ce", roughness=1, specular=0)) if floor is not None else None
    return scene(*things, ground, seen, directional_light((0.52, -1, -0.62), intensity=1750, angular_size=0.09, shadows=True),
                 **{"environment": kit.studio_surroundings(SOFT, ground="#d8d3c6", ceiling="#8f8b82", wall="#8f8b82", diffuse=0.8, specular=0.9),
                    "tonemap": "neutral", "background": BEYOND} | said)


# The parts.

def parts() -> list:
    """Each part by itself, in the order that they hold one another in."""
    with worn(LAMP):
        held = [(clamp(), (CLAMP[0], CLAMP[1] - 0.05, CLAMP[2]), 0.27), (post(), (0, 0.08, 0), 0.24),
                (group(bars(LOW), group(rod(LOW), position=(*LOW.beside, 0)), springs(computed(lambda: 0.0))), (0.21, 0, 0), 0.40),
                (elbow(), (-0.005, 0.015, 0), 0.17),
                (group(bars(HIGH), group(rod(HIGH), position=(*HIGH.beside, 0)), springs(computed(lambda: 0.0))), (0.21, 0, 0), 0.40),
                (wrist(), (0.012, 0.012, 0), 0.15), (spigot(0.0), (OUT - 0.02, UP, 0), 0.17), (shade(0.0), (0, -0.01, 0), 0.32),
                (sphere(0.026, material=material("#fff6e6", emissive="#ffe9c9", emissive_strength=1500)), (0, 0, 0), 0.16)]

    def alone(thing, middle, wide):
        x, y, z = middle
        far = wide * 3.3
        return lambda: on_clay(thing, seen=camera((x + 0.42 * far, y + 0.36 * far, z + 0.83 * far), middle, fov="15deg"), floor=None)
    return taken(148, 118, [alone(*each) for each in held])


# What the second rod does.

def leaning(level: bool):
    """The lamp in five leans of its lower arm, the last in its colours."""
    made = []
    for at, lower in enumerate((104, 90, 76, 62, 48)):
        last = at == 4
        made.append(lamp(still(told(0, lower, -36)), finish=LAMP if last else CLAY, level=level, lit=900 if last else 0).whole)
    return on_clay(made, seen=camera((0.40, 0.72, 3.1), (0.36, 0.50, 0), fov="22.5deg"))


# Three turns in three groups, or in one.

YAW, ROLL, TILT = (radians(turned) for turned in (-35, -40, -30))


def head(nested: bool):
    """The head by itself over a floor of squares, turned three times by three holders, or once by one that is told all three."""
    grid = Graphics(1000, 1000)
    grid.clear("#ded9cc")
    grid.stroke("#a49e90")
    for at in range(0, 1001, 50):
        grid.stroke_width(1.6 if at % 250 == 0 else 0.6)
        grid.line(at, 0, at, 1000)
        grid.line(0, at, 1000, at)
    # The light goes in a narrow beam here, for its middle to be seen.
    narrow = [sphere(0.026, position=(0, -BULB, 0), material=LAMP.glass, cast_shadow=False),
              spot_light((0, -BULB, 0), (0, -1, 0), radius=0.01, intensity=2600, color="#ffe4c0", inner_cone_angle="13deg", outer_cone_angle="16deg", shadows=True)]
    with worn(LAMP):
        mount = lambda *held, roll: group(spigot(roll, *held), position=(-OUT, -UP, 0))
        thing = (group(mount(shade(TILT, narrow), roll=ROLL), rotation=(0, YAW, 0)) if nested else
                 group(mount(shade(0.0, narrow), roll=0.0), rotation=(ROLL, YAW, TILT)))
    floor = plane(2, 2, rotation=(-pi / 2, 0, 0), material=material(color_texture=texture(grid, density=2), roughness=1, specular=0))
    marks = [lathe([(0, 0.004), (0.016, 0.004), (0.016, 0)] if filled else [(0.013, 0), (0.013, 0.004), (0.016, 0.004), (0.016, 0)], segments=40, position=(0.42 * x, 0, 0.42 * z), cast_shadow=False,
                   material=material(RED, unlit=True)) for filled, (x, z) in ((nested, lands(True)), (not nested, lands(False)))]
    line = cylinder(0.0016, 0.42, position=(0, 0.21, 0), material=material("#66625a", unlit=True), cast_shadow=False)
    return scene(group(thing, position=(0, 0.42, 0)), floor, marks, line, camera((0.70, 1.35, 1.95), (-0.14, 0.12, 0.26), fov="25deg"),
                 directional_light((0.52, -1, -0.62), intensity=520, angular_size=0.09, shadows=True), tonemap="neutral", background="#8b877d",
                 environment=kit.studio_surroundings(SOFT, ceiling="#8f8b82", wall="#8f8b82", diffuse=0.2, specular=0.6))


def lands(nested: bool) -> tuple[float, float]:
    """Where the middle of the pool is for a lamp at a height of 1, by the turns themselves."""
    x, y, z = 0.0, -1.0, 0.0
    turns = (("z", TILT), ("x", ROLL), ("y", YAW)) if nested else (("x", ROLL), ("y", YAW), ("z", TILT))
    for axis, by in turns:
        if axis == "x":
            y, z = y * cos(by) - z * sin(by), y * sin(by) + z * cos(by)
        elif axis == "y":
            x, z = x * cos(by) + z * sin(by), z * cos(by) - x * sin(by)
        else:
            x, y = x * cos(by) - y * sin(by), x * sin(by) + y * cos(by)
    return x / -y, z / -y


# What each holder adds.

def red_line(points, wide: float = 2.2):
    """A line through some places, in metres, that takes no light and gives no shadow."""
    return model(curves.tube(curves.curve([tuple(1000 * part for part in at) for at in points]), wide, radial_segments=8, segments=4), scale=0.001,
                 material=material(RED, unlit=True), cast_shadow=False)


def strobe(word: str, turned: Sequence[float], eye, middle, fov: str, **rest):
    """A lamp that one joint is turned of, in clay at each step and in its colours at the last, with the way of its bulb in red."""
    poses = [told(**rest | {word: at}) for at in turned]
    ghosts = [lamp(still(pose), finish=CLAY, lit=0).whole for pose in poses[:-1]]
    whole = lamp(still(poses[-1]), lit=700).whole
    way = [bulb_of(told(**rest | {word: float(at)})) for at in np.linspace(turned[0], turned[-1], 60)]
    if word == "post":                              # on the ground, where no lamp hides it, with a line down to it from each bulb
        drawn = [red_line([(x, 0.002, z) for x, _, z in way]), [red_line([(x, 0.002, z), (x, y - 0.075, z)], 1.2) for x, y, z in map(bulb_of, poses)]]
    else:
        drawn = red_line([(x, y, z + 0.1) for x, y, z in way])
    return on_clay(ghosts, whole, drawn, seen=camera(eye, middle, fov=fov))


def rolled(turned: Sequence[float], eye, middle, fov: str, **rest):
    """The same for the spigot, which leaves the bulb nearly where it is: where the light goes in red, and the shade in outline at all turns but the last."""
    x, y, _ = bulb_of(told(**rest))
    y += BULB
    side = [(0, 0.098), (0.018, 0.0955), (0.0198, 0.091), (0.0205, 0.058), *neck(), *bell()]
    edge = curves.tube(curves.curve([(0, 1000 * up, 1000 * r * way) for way, run in ((1, side), (-1, side[:0:-1])) for r, up in run], closed=True), 1.1, radial_segments=8, segments=3)
    outlines = [model(edge, scale=0.001, position=(x, y, 0), rotation=(radians(at), 0, 0), material=material("#6f6b61", unlit=True), cast_shadow=False)
                for at in turned[:-1]]
    ends = lambda at: (x, y - 0.29 * cos(radians(at)), -0.29 * sin(radians(at)))
    rays = [red_line([(x, y - 0.13 * cos(radians(at)), -0.13 * sin(radians(at))), ends(at)], 1.6) for at in turned]
    return on_clay(lamp(still(told(**rest, spigot=turned[-1])), lit=500).whole, outlines, rays, red_line([ends(at) for at in np.linspace(turned[0], turned[-1], 40)]),
                   seen=camera(eye, middle, fov=fov))


def bulb_of(pose: Pose) -> tuple[float, float, float]:
    """Where the bulb is, with the foot at the middle of the scene."""
    x = LENGTH * (cos(pose.lower) + cos(pose.upper)) + OUT + BULB * sin(pose.shade)
    y = POST + UP + LENGTH * (sin(pose.lower) + sin(pose.upper)) - BULB * cos(pose.shade) * cos(pose.spigot)
    z = -BULB * cos(pose.shade) * sin(pose.spigot)
    return x * cos(pose.post) + z * sin(pose.post), y, z * cos(pose.post) - x * sin(pose.post)


def added() -> list:
    return taken(330, 300, [
        lambda: strobe("post", (100, 65, 30, -5, -40), (0.75, 1.75, 2.35), (0.23, 0.20, 0.06), "21.5deg", lower=66, upper=-38),
        lambda: strobe("lower", (118, 100, 82, 64, 46), (0.52, 0.62, 3.0), (0.31, 0.33, 0), "21deg", upper=-30),
        lambda: strobe("upper", (50, 25, 0, -25, -50), (0.45, 0.62, 3.0), (0.27, 0.47, 0), "22deg", lower=75),
        lambda: rolled((-60, 60), (2.9, 0.80, 0.9), (0.42, 0.29, 0), "15deg", lower=66, upper=-30),
    ])


# All that it reaches, cut open.

def reached():
    """What the lamp reaches with the pin of its yoke, as a body with a piece taken out, and the lamp in the gap in three of its poses."""
    outline = linkage.section().transformed(lambda x, y: (1000 * x, 1000 * y))
    pale = material("#cfc9bb", roughness=0.85, specular=0.3, double_sided=True)
    from_, to = 62, 62 + 258
    shell = model(solids.lathe(outline, start=f"{from_}deg", end=f"{to}deg", segments=120), scale=0.001, material=pale)
    # A lathe leaves the two ends of a part of a turn open, so each is closed by the section itself, thin and in the red of a cut.
    faces = [group(model(solids.extrude(outline, 1.2), scale=0.001, material=material(RED, roughness=0.8, specular=0.2, double_sided=True)),
                   rotation=(0, radians(at - 90), 0)) for at in (from_, to)]
    lamps = [lamp(still(told(yaw, lower, upper)), finish=finish, lit=0).whole
             for yaw, lower, upper, finish in ((-62, 44, -2, LAMP), (-98, 72, 42, CLAY))]
    return on_clay(shell, faces, lamps, seen=camera((0.55, 1.75, 3.35), (0, 0.36, 0), fov="27deg"))


# Balance.

DROPS = {}, {"more": 0.1}, {"free": 0.02}       # a lamp as it was made, one with too heavy a head, and one whose springs are slack


def dropped(said, seconds: float = 6):
    """A lamp that a hand lets go of level, at four places of its way, the last in its colours."""
    leans, pose = linkage.let_go(linkage.UPPER, radians(8), seconds, **said), told(0, 78)
    way = np.linspace(leans[0], leans[-1], 4) if abs(leans[-1] - leans[0]) > 0.02 else leans[-1:]
    made = [lamp(still(pose._replace(upper=float(lean))), finish=CLAY, lit=0).whole for lean in way[:-1]]
    made.append(lamp(still(pose._replace(upper=float(way[-1]))), lit=500).whole)
    if "more" in said:
        x, y, _ = bulb_of(pose._replace(upper=float(way[-1])))
        made.append(cylinder(0.028, 0.017, position=(x, y + BULB + 0.107, 0), material=material("#c9a24e", metallic=1, roughness=0.3)))
    return on_clay(made, seen=camera((0.42, 0.62, 3.0), (0.29, 0.31, 0), fov="17.5deg"))


# Handing over.

def handed(at: Pose, led: Pose) -> list[tuple[object, tuple[float, float]]]:
    """The lamp given from the clamp to the bracket five ways, and by how many millimetres its bulb is then not where it was."""
    where = tuple(end + start for end, start in zip(bulb_of(at), CLAMP))
    own = at.post - CLAMP_TURN

    def turned_back(point, holder, by):
        x, y, z = (end - start for end, start in zip(point, holder))
        return x * cos(by) - z * sin(by), y, x * sin(by) + z * cos(by)

    foot = turned_back(CLAMP, BRACKET, BRACKET_TURN)
    given = [
        ("clamp", at, {"yaw": own}),
        ("bracket", at, {"yaw": own}),
        ("bracket", at, {"yaw": own, "position": foot}),
        ("bracket", at, {"yaw": at.post - BRACKET_TURN, "position": foot}),
        ("bracket", led, {"yaw": led.post - BRACKET_TURN}),
    ]
    made = {}

    def shown(index):
        holder, pose, said = given[index]
        made[index] = lamp(still(pose), **said, lit=900)
        ghost = lamp(still(at), finish=CLAY, lit=0, yaw=at.post, position=CLAMP).whole if index in (1, 2) else None
        ring = lathe([(0.110, 0), (0.114, 0.004), (0.118, 0), (0.114, -0.004), (0.110, 0)], segments=40, position=where, rotation=(0.6, 0, 0),
                     material=material(RED, unlit=True), cast_shadow=False)
        whole = made[index].whole
        return on_clay(clamp(whole if holder == "clamp" else None), bracket(whole if holder == "bracket" else None), ghost, ring,
                       strip(0.4, 0.05),
                       plane(6, 4, position=(0, 1, WALL), material=material("#d3cec1", roughness=1, specular=0)),
                       seen=camera((0.4, 1.05, 3.1), (-0.22, 0.34, -0.3), fov="23.5deg"), floor=-0.09)

    def ask(index):
        """How far the bulb is from its place, and the foot from the socket of its holder."""
        lamp_, socket = made[index], CLAMP if given[index][0] == "clamp" else BRACKET
        return 1000 * dist(lamp_.shade.to_global((0, -BULB, 0)), where), 1000 * dist(lamp_.whole.to_global(), socket)

    return taken(262, 194, [lambda index=index: shown(index) for index in range(5)], [lambda index=index: ask(index) for index in range(5)])


def walked(stages: Sequence[tuple[Pose, tuple[float, float, float]]], way):
    """The lamp at stages of being led from the one socket to the other, over one another: a foot that goes its way and a head that stays."""
    # They meet in one head, so all but the first are given nothing at the end.
    made = [lamp(still(pose), *([group()] if at else []), yaw=pose.post, position=foot, finish=CLAY if 0 < at < len(stages) - 1 else LAMP).whole
            for at, (pose, foot) in enumerate(stages)]
    return on_clay(made, red_line(way), clamp(), bracket(),
                   strip(0.5, 0.05),
                   plane(60, 40, position=(0, 1, WALL), material=material("#dad7ce", roughness=1, specular=0)),
                   seen=camera((0.42, 1.15, 2.9), (-0.02, 0.30, -0.3), fov="18deg"), floor=-0.09)


# Anything at the end.

def viewer(*held):
    """A small camera: a case, a barrel with a dark glass, and what is given it, at the front of that."""
    black = of("black")
    return group(cuboid(0.09, 0.058, 0.066, radius=0.006, position=(0, 0.012, 0), material=black),
                 cuboid(0.036, 0.012, 0.05, radius=0.003, position=(0, 0.045, 0), material=of("steel")),
                 lathe([(0, -0.062), (0.017, -0.062), (0.0185, -0.066), (0.022, -0.066), (0.0225, -0.05), (0.0205, -0.049), (0.0205, -0.032), (0.0235, -0.031), (0.0235, -0.017)],
                       segments=48, material=black),
                 lathe([(0.0195, -0.0668), (0.0215, -0.0668)], segments=48, material=material(RED, emissive=RED, emissive_strength=300)),
                 sphere(0.02, position=(0, -0.0475, 0), material=material("#0c1420", roughness=0.03, clearcoat=1, clearcoat_roughness=0.02)), *held)


def pencil(*held):
    side = [(0, -0.128), (0.0009, -0.126), (0.0016, -0.119), (0.0052, -0.098), (0.0054, 0.055), (0.0045, 0.06), (0, 0.06)]
    return group(lathe(side[3:], segments=6, material=material(RED, roughness=0.35, clearcoat=0.8)),
                 lathe(side[1:4], segments=24, material=material("#d2ab78", roughness=0.8)),
                 lathe(side[:3], segments=16, material=material("#26262a", metallic=0.6, roughness=0.4)),
                 cylinder(0.011, 0.03, material=of("steel")), *held)


LENS, STEM = 0.066, 0.106                       # how large the glass is, and how far its middle is from what holds it


def reading_glass(*held):
    """A lens in a ring, out on a stem.

    Glass here bends what is seen through it by how thick it says it is, and not by how far behind it a thing is, which is what has
    a lens enlarge. So this one says it is as thick as it stands off the paper.
    """
    # Two shallow bowls, whose lean grows evenly from the middle, so that it enlarges as much everywhere.
    side = [(LENS * at, 0.013 * (1 - at * at)) for at in np.linspace(0, 1, 24)]
    faces = [*side, *((r, -y) for r, y in side[-2::-1])]
    ring = [(LENS + 0.0005, 0.0045), (LENS + 0.004, 0.0045), (LENS + 0.0045, 0), (LENS + 0.004, -0.0045), (LENS + 0.0005, -0.0045)]
    glass = material("white", transmission=1, roughness=0, thickness=0.16, ior=1.6)
    stem = STEM - LENS
    return group(group(lathe(faces, segments=96, material=glass, cast_shadow=False), lathe(ring, segments=96, material=of("steel")), position=(STEM, -0.03, 0)),
                 cylinder(0.0045, 0.05, position=(0, -0.012, 0), material=of("steel")),
                 cylinder(0.0045, stem, position=(stem / 2, -0.032, 0), rotation=(0, 0, pi / 2), material=of("steel")), *held)


ENDS = {
    "shade(tilt, bulb())": lambda: shade(0.06, bulb(1100)),
    "camera(…)": lambda: viewer(),
    "pencil()": lambda: pencil(),
    "reading_glass()": lambda: reading_glass(),
}


def things_to_see(sheet: Graphics):
    """A drawing on a table with a few solids on it, for what is at the end of the arm to light, take, mark or enlarge."""
    clay = material("#cfc9bb", roughness=0.85)
    return [plane(0.841, 0.594, position=(0.42, 0.001, 0.02), rotation=(-pi / 2, 0, 0), material=material(color_texture=texture(sheet, density=3), roughness=0.9, specular=0.3)),
            cuboid(0.07, 0.07, 0.07, position=(0.62, 0.035, -0.15), rotation=(0, 0.5, 0), material=clay), sphere(0.04, position=(0.50, 0.04, -0.19), material=clay),
            lathe([(0, 0.11), (0.045, 0)], segments=64, position=(0.71, 0, -0.05), material=clay)]


ROUND, WIDE = (0.43, 0.14), 0.1                 # the circle that a pencil is led round, by its middle on the table and its radius
LED = radians(20), radians(300)                 # of it is drawn, from the further end


def on_table(x: float, z: float) -> tuple[float, float]:
    """A place of the table on the sheet that lies there, in its own millimetres."""
    return 1000 * (x - 0.42) + 420.5, 1000 * (z - 0.02) + 297


def ends(sheet: Callable[[], Graphics]) -> tuple[list, list]:
    """One arm with each of four things at its end, and the picture that the camera takes from there."""
    clean, marked = sheet(), sheet()
    with marked.state():
        marked.no_fill()
        marked.stroke(RED)
        marked.stroke_width(2.4)
        marked.stroke_dasharray([])
        marked.arc(*on_table(*ROUND), 1000 * WIDE, 1000 * WIDE, *LED)
    round_ = [(ROUND[0] + WIDE * cos(at), 0.13, ROUND[1] + WIDE * sin(at)) for at in np.linspace(*LED[::-1], 3)]
    # The glass is out past what holds it, so that is as much nearer than the row it is to be over.
    row = 0.627, 0.128
    short = 1 - STEM / hypot(*row)
    held_at = {"shade(tilt, bulb())": (0.50, 0.30, 0.05), "camera(…)": (0.50, 0.40, 0.0), "pencil()": round_[-1], "reading_glass()": (short * row[0], 0.155, short * row[1])}

    def shown(name, look):
        pose = solve(held_at[name], (0, -1, 0) if name != "camera(…)" else (0.10, -1, -0.12), (0, 0, 0))
        before = [lamp(still(solve(at, (0, -1, 0), (0, 0, 0))), group(), finish=CLAY).whole for at in round_[:-1]] if name == "pencil()" else []
        with worn(LAMP):
            end = ENDS[name]() if look else group(camera((0, -0.07, 0), (0, -1, 0), up=(0, 0, -1), fov="58deg"))
        return on_clay(before, lamp(still(pose), end).whole, things_to_see(marked if name == "pencil()" else clean), seen=look and camera(**look))

    before = {"position": (0.50, 0.80, 2.1), "target": (0.36, 0.25, 0), "fov": "24deg"}
    near = {"position": (0.66, 0.92, 0.30), "target": (0.655, 0.0, 0.118), "fov": "15deg"}
    return (taken(330, 330, [lambda name=name: shown(name, before) for name in ENDS]),
            taken(330, 160, [lambda: shown("camera(…)", None), lambda: shown("reading_glass()", near)]))


# What a holder says, by what it holds.

SAID = {
    "group(thing)": {},
    "position=(0.5, 0, 0)": {"position": (0.5, 0, 0)},
    "rotation=(0, 0, 0.6)": {"rotation": (0, 0, 0.6)},
    "scale=1.5": {"scale": 1.5},
    "scale=(1.8, 1, 1)": {"scale": (1.8, 1, 1)},
    "scale=(-1, 1, 1)": {"scale": (-1, 1, 1)},
    "visible=False": {"visible": False},
}
HELD = ("cuboid", "cuboid, turned", "spot_light", "rect_light", "camera")


def crossing() -> dict[tuple[str, str], object]:
    """What every word of a holder comes to for every kind of thing that it may hold."""
    grid = Graphics(512, 512)
    grid.clear("#cfcabd")
    grid.stroke("#8f897b")
    for at in range(0, 513, 64):
        grid.line(at, 0, at, 512)
        grid.line(0, at, 512, at)
    ink, red, chalk = material("#26251f", roughness=0.7), material(RED, roughness=0.5), material("#f4f1e8", unlit=True)
    held = {
        "cuboid": lambda: cuboid(0.7, 0.24, 0.24, position=(0.25, 0, 0), material=red),
        "cuboid, turned": lambda: cuboid(0.7, 0.24, 0.24, position=(0.25, 0, 0), rotation=(0, 0, 0.6), material=red),
        "spot_light": lambda: spot_light((0, 0.9, 0), (0, -0.5, 0), radius=0.05, intensity=26000, inner_cone_angle="21deg", outer_cone_angle="25deg", color="#ffb9a8", shadows=True),
        "rect_light": lambda: [rect_light((0, 0.1, 0), (0, -0.5, 0), width=0.9, height=0.08, intensity=3800, color="#ffb9a8", shadows=True),
                               [cuboid(*size, position=at, material=chalk) for size, at in (
                                   ((0.94, 0.012, 0.012), (0, 0.11, -0.05)), ((0.94, 0.012, 0.012), (0, 0.11, 0.05)),
                                   ((0.012, 0.012, 0.1), (-0.464, 0.11, 0)), ((0.012, 0.012, 0.1), (0.464, 0.11, 0)))]],
        "camera": lambda: None,
    }

    def cell(kind, words):
        lit_by_it = kind.endswith("light")
        eye = camera((1.6, 1.5, 2.8), (0.1, -0.05, 0), fov="32deg")
        return scene(plane(4, 4, position=(0, -0.5, 0), rotation=(-pi / 2, 0, 0), material=material(color_texture=grid, roughness=0.22 if kind == "rect_light" else 1, specular=1 if kind == "rect_light" else 0)),
                     cuboid(0.09, 0.5, 0.09, position=(0.35, -0.25, 0.35), material=ink),
                     group(eye if kind == "camera" else held[kind](), **words), None if kind == "camera" else eye,
                     None if lit_by_it else directional_light((-0.6, -1, -0.5), intensity=4200, shadows=True),
                     ambient_intensity=110 if lit_by_it else 420, tonemap="neutral", background="#b9b3a4")

    pairs = [(said, kind) for said in SAID for kind in HELD]
    return dict(zip(pairs, taken(176, 116, [lambda said=said, kind=kind: cell(kind, SAID[said]) for said, kind in pairs])))
