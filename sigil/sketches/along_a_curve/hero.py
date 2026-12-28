"""The model on its table: the board with its plan, the track, its train, the banner under the hill, and the light on them."""

from dataclasses import replace
from math import cos, pi, radians, sin, tau

import numpy as np

from sigil import Frame, Graphics, Path, curves, kit, solids, use_frame
from sigil.elements import text
from sigil.kit import LightPanel
from sigil.signals import computed
from sigil.world import camera, cuboid, directional_light, group, instances, material, model, plane, texture

from along_a_curve.layout import BACK
from along_a_curve.ride import AT, COUNT, ENDS, LENGTH, PLACES, RIDE, SPEED, STARTS, beside, felt, lean, reading
from along_a_curve.track import DOWN, INK, RED, SPINE, UNDER, WHITE, car, columns, rods, seated, track

WIDE, HIGH = 1360, 720
MIDDLE = 15.0, 0.0                      # over which point of the line the board is laid
BOARD = 112, 41                         # how wide and how deep it is
DOTS = 18                               # units of the plan to a metre
WALL = "#989389"
SAID = "WHICH WAY IS UP"
CREST = (STARTS["Hill"] + 4 + ENDS["Hill"]) / 2
HANGS = 17.0                            # metres of line the banner hangs along
CLOTH = 1.9                             # how high it is

PANELS = {
    "Key": LightPanel("-52deg", "46deg", 3, .32, .32, "#fff9f2", 3000, shadows=True),
    "Strip": LightPanel("64deg", "14deg", 3, .4, 3, "#e6efff", 900),
    "Rim": LightPanel("-150deg", "24deg", 3, 2.6, .4, "#ffffff", 1900),
    "Over": LightPanel("180deg", "64deg", 3, 3.4, .8, "#f4f6ff", 700),
    "Fill": LightPanel("16deg", "16deg", 4, 5, 2.4, "#fff0e2", 260),
}


def plan() -> Graphics:
    """What is printed on the board: the line from above, with a tick and a figure at every 10 m, and a grid of 5 m."""
    wide, deep = BOARD
    drawn = Graphics(wide * DOTS, deep * DOTS)
    at = lambda x, z: ((x - MIDDLE[0] + wide / 2) * DOTS, (z - MIDDLE[1] + deep / 2) * DOTS)
    drawn.clear("#cdc6b7")
    drawn.stroke("#a8a192")
    drawn.stroke_width(1.6)
    for x in range(5, wide, 5):
        drawn.line(x * DOTS, 0, x * DOTS, deep * DOTS)
    for z in range(3, deep, 5):
        drawn.line(0, z * DOTS, wide * DOTS, z * DOTS)
    drawn.stroke("#1b1b19")
    drawn.no_fill()
    drawn.stroke_width(3.2)
    drawn.path(Path.polygon([at(x, z) for x, _, z in PLACES]))
    drawn.text_style(font_family=kit.SANS, font_size=22, font_weight=500)
    for distance in range(0, int(LENGTH), 10):
        on = RIDE.place(distance)
        x, y = at(on.position[0], on.position[2])
        away = np.array([-on.forward[2], on.forward[0]])
        away /= np.linalg.norm(away)
        long = 22 if distance % 50 == 0 else 12
        drawn.stroke_width(3.2 if distance % 50 == 0 else 2)
        drawn.line(x, y, x + away[0] * long, y + away[1] * long)
    # The names stand before the elements, as high as a car is long.
    drawn.no_stroke()
    drawn.fill("#1b1b19")
    drawn.text_style(font_family=kit.SANS, font_size=2.1 * DOTS, font_weight=700)
    drawn.text_align("center", "alphabetic")
    for name, x in (("DROP", -23), ("LOOP", -1), ("HILL", 25.5), ("HELIX", 54)):
        drawn.text(name, *at(x, 18.4))
    return drawn


def plies() -> Graphics:
    """The edge of a board of birch, glued of thin sheets whose grain runs by turns along and across."""
    drawn = Graphics(400, 90)
    drawn.clear("#d3b486")
    drawn.no_stroke()
    drawn.fill("#8f6b41")
    for sheet in range(4):
        drawn.rect(0, 11 + sheet * 20, 400, 9)
    return drawn


def lettered(words=SAID, long=HANGS, high=CLOTH) -> Graphics:
    """The banner as it is drawn: as long for its height as the line it hangs along, so that its letters keep their shape."""
    drawn = Graphics(1600, round(1600 * high / long))
    drawn.clear("#f2efe8")
    drawn.no_stroke()
    drawn.fill("#d4122b")
    drawn.rect(0, 0, drawn.width, 9)
    drawn.rect(0, drawn.height - 9, drawn.width, 9)
    drawn.fill("#161614")
    size = drawn.height * .82
    drawn.text_style(font_family=kit.SANS, font_size=size, font_weight=700)
    drawn.text_align("center", "alphabetic")
    drawn.text(words, drawn.width / 2, drawn.height / 2 + size * .36)
    return drawn


def banner():
    """The banner on an upright curve of its own, a little before the spine and under it, and the cords it hangs by."""
    along = np.linspace(CREST - HANGS / 2, CREST + HANGS / 2, 40)
    drop = UNDER + SPINE + .55 + CLOTH / 2
    under = [np.add(RIDE.place(distance).position, (0, -drop, .5)) for distance in along]
    cords = [((x, y + CLOTH / 2, z), (x, y + CLOTH / 2 + .75, z)) for x, y, z in under[1::4]]
    return [model(curves.ribbon(curves.curve(under, upright=True), CLOTH, segments=2),
                  material=material(color_texture=texture(lettered(), density=1), double_sided=True, roughness=.8)),
            rods(cords, .035, INK)]


def paper(floor, reach=1.0, x=0.0, color=WALL):
    """What a thing stands on and before: one sheet that lies at a height, and bends up behind. It is a flat band along a curve.

    ``reach`` is how far behind the middle it bends up, against 44 m. ``kit.studio``'s own floor has no wall, and ends in the dark where
    a wide table is seen from low down.
    """
    line = [(x, floor + max(0, up) * reach, -back * reach) for back, up in ((-400, 0), (-20, 0), (44, 0), (60, 4.6), (66, 15.6), (66, 130))]
    return model(curves.ribbon(curves.curve(line, up=(0, 1, .02)), 1200 * reach, roll="-90deg"), cast_shadow=False,
                 material=material(color, emissive=color, emissive_strength=.32, roughness=1, specular=0, double_sided=True))


def ground():
    """The board, on its sheet of paper."""
    x, z = MIDDLE
    wide, deep = BOARD
    return [
        cuboid(wide, 1.3, deep, radius=.06, position=(x, -.68, z), material=material(color_texture=plies(), roughness=.55)),
        plane(wide - .4, deep - .4, position=(x, 0, z), rotation=(-pi / 2, 0, 0),
              material=material(color_texture=texture(plan(), density=1), roughness=.75)),
        paper(-1.6, x=x),
    ]


# A tree as a turner makes one for a model: cones on a pin, cut from one piece.
FIR = solids.lathe([(0, 1), (.1, .7), (.06, .7), (.155, .42), (.09, .42), (.21, .12), (.03, .12), (.03, 0)], segments=20)


def grove():
    """Turned trees where nothing runs over them, thicker by the first turn and round the helix."""
    chance = np.random.default_rng(11)
    wide, deep = BOARD
    stood = []
    for _ in range(1400):
        x, z = (chance.random(2) - .5) * (wide - 5, deep - 5) + MIDDLE
        near = min(np.hypot(x + 26, z + 2) / 9, np.hypot(x - 54, z - 3) / 5, np.hypot(x - 24, z + 1) / 13)
        clear = np.hypot(PLACES[:, 0] - x, PLACES[:, 2] - z).min()
        apart = min((np.hypot(x - a, z - b) for a, b, _ in stood), default=9)
        if clear > 2.6 and apart > 2.3 and chance.random() < .5 * np.exp(-near ** 2) and z < 8 and not (9 < x < 27 and z < -8):
            stood.append((x, z, 1.8 + 2.8 * chance.random() ** 1.8))
    at = np.array(stood)
    return instances(model(FIR, material=material("#8c7a60", roughness=.6)), np.stack([at[:, 0], 0 * at[:, 0], at[:, 1]], 1), scale=at[:, 2])


def station():
    """A platform beside the track and a roof on four posts, and the chain that draws the train up the lift."""
    x, z = 17.5, BACK
    posts = [((x + dx, 0, z + dz), (x + dx, 5.3, z + dz)) for dx in (-6, 0, 6) for dz in (-2.9, 2.9)]
    links = [RIDE.place(distance) for distance in np.arange(22, 57, .42)]
    return [
        [cuboid(15, 1.5, 1.7, radius=.05, position=(x, .75, z + side * 2.2), material=WHITE) for side in (-1, 1)],
        cuboid(16, .3, 7.4, radius=.08, position=(x, 5.45, z), material=WHITE), rods(posts, .13, INK),
        instances(cuboid(.3, .1, .16, radius=.03, material=INK), np.array([beside(on, up=-DOWN - .06) for on in links]),
                  rotation=np.array([on.rotation for on in links])),
    ]


def still(run=RIDE, made=RED):
    """Everything that does not move, made anew for each scene: a thing stands in one scene, and a scene is one view of it."""
    return [*track(run, made), *columns(run), *banner(), *ground(), grove(), *station()]


def lit(*things, turned=0.0, **said):
    """Things in the studio the model stands in, whose panels are turned so many radians to the right.

    The key is mirrored as the panel it is and lights as a sun from the same side: a lamp that lights so wide a table has one picture
    of the shadows for all of it, too coarse for a rail, where a sun's is made for what the camera sees.
    """
    panels = {name: replace(panel, azimuth=panel.azimuth + turned) for name, panel in PANELS.items()}
    key = panels["Key"]
    lamps = [directional_light(tuple(-part for part in key.direction), intensity=key.illuminance, color=key.color, angular_size="2deg", shadows=True),
             *kit.studio_lamps({name: panel for name, panel in panels.items() if name != "Key"}, reach=50, target=(MIDDLE[0], 4, 0))]
    return kit.studio(*things, **{"panels": panels, "lamps": lamps, "ground": "#b9b3a6", "background": WALL, **said})


# The large picture.

CARS, COUPLED = 5, 2.75                 # how many cars there are, and how far one is from the next
EYE, SIGHT = (-32, 14.5, 57), (2.1, 5.4, 0)
SWING, ROUND = 4, 48                    # degrees the camera goes to each side, and the seconds of a swing


def picture(time, distance, shown_at):
    """The model with its train running, and what the first car is doing written beside it."""
    def swung():
        turn = radians(SWING) * sin(tau * (time() - shown_at) / ROUND)
        x, z = EYE[0] - SIGHT[0], EYE[2] - SIGHT[2]
        return SIGHT[0] + x * cos(turn) + z * sin(turn), EYE[1], SIGHT[2] - x * sin(turn) + z * cos(turn)

    def coupled(index):
        at = computed(lambda: seated(distance() - COUPLED * index))
        return group(car(INK if index else RED), position=computed(lambda: at().position), rotation=computed(lambda: at().rotation))

    train = [coupled(index) for index in range(CARS)]
    space = lit(*still(), train, camera(computed(swung), SIGHT, fov="39.6deg"))
    said = text(computed(lambda: f"{reading(SPEED, distance()):.1f} m/s"), position="absolute", left=0, top=0, font_size=13, font_weight=700,
                font_variant_numeric="tabular-nums", color=kit.PALETTE.background)

    @use_frame
    def beside_it(frame: Frame):
        # The words stand over the heads of those in the car, wherever over is: inside a loop, and above everything on a hill.
        out = np.add(train[0].to_global(), np.multiply(3.4, seated(distance()).up))
        x, y, in_front = space.project(tuple(out))
        corner = field.bounds
        said.translate_x, said.translate_y, said.opacity = min(x - corner.x - 26, WIDE - 70), y - corner.y - 8, 1 if in_front else 0

    field = kit.well(space, said, place="stretch", position="relative", height=HIGH)
    return field


def cars(distance):
    """Where each car is and how it stands there, live."""
    def row(index):
        at = lambda: distance() - COUPLED * index
        seat, side = felt(RIDE.ups)
        leans = np.unwrap(lean(RIDE.ups), period=360)
        return (f"{index + 1}", computed(lambda: f"{at() % LENGTH:.0f} m"), computed(lambda: f"{reading(PLACES[:, 1], at()):.1f} m"),
                computed(lambda: f"{abs((reading(leans, at()) + 180) % 360 - 180):.0f}°"), computed(lambda: f"{reading(seat, at()):.1f} g"),
                computed(lambda: f"{abs(reading(side, at())):.1f} g"))
    return kit.table([row(index) for index in range(CARS)], heads=("car", "along", "high", "leaned", "by the seat", "to a side"), marked=0)


def pace(distance):
    """How high the line is and how fast the train goes there, all the way round, and where it is now."""
    many = [*range(0, COUNT, 4), COUNT - 1]
    series = {"height, m": [(float(AT[at]), float(PLACES[at, 1])) for at in many], "speed, m/s": [(float(AT[at]), float(SPEED[at])) for at in many]}
    return kit.chart(series, at=computed(lambda: distance() % LENGTH), marked="speed, m/s", names_at={"height, m": 283, "speed, m/s": 118}, height=170,
                     x_ticks={0: "0", 100: "100", 200: "200", 300: "300 m"}, y_ticks=(0, 10, 20))
