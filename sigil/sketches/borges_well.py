"""The Library of Babel, straight down its well.

Borges' tale of 1941 is of a library of hexagonal rooms with a low rail round a well in the middle of each, one over another
without end. Whoever leans over the rail sees floors above and floors below. This is what he has under him. Its counts are kept:
six sides, of which two are free, four walls of five shelves with thirty-two books each, 410 pages of forty lines of eighty
signs, and two lamps to a room, whose light is too little and never goes out. What the tale leaves to a builder follows from
those, and the building is the one that the section of the same library is cut through: how thick a volume is makes the wall, the
wall makes the room, and the reach of an arm makes the storey.

One rule makes the picture. The sheet is level, as each floor is, so a floor is nowhere foreshortened and what is B wide and D
down is FOCAL x B / D wide here. Floors a storey apart therefore stand as 1 over n and a remainder, and the whole of the endless
well goes into a hexagon that a hand would cover. What that comes to is worked out and painted on the boards: how large each
ring is, how much light of its lamps comes up, and after how long a thing let go is there.

Each mark of the material has a cause. The iron is painted green against rust and is bare where sleeves lie: along the rail, and
on what is cast to stand up of the edge, which is how the title can be read. The boards are pale where all feet go. The dark
below is dust, which keeps back a share of the light in every metre, over and above what distance takes. Two lamps in so large a
room leave little on the books, and in little light an eye sees by its rods, to which everything is blue-green: hence the
second colour of the sheet, beside that of the flames.

The making is shown. The rings are ruled first, from the corners of the well to the point straight under the eye, and the floors
stand up on them one by one, the iron before the shelves, the shelves before the books, the books before the lamps. Then a volume
is let go; its page that lies open has the word looked for on it. One of the dead goes by, who was put over a rail three floors
up. The red line that measures the well says how deep each of them is. At last the eye goes down one floor, and has before it
what it had.

EDIT THESE FIRST. ``SOUGHT`` is a word and ``ROOM`` and ``PLACE`` (wall, shelf, volume) say which book is let go: it falls open
where most of the word stands, and other books have less of it. ``LEAF`` and ``PAGE`` are the paper, in metres, and ``LUMENS`` is
what one lamp gives; the building and all numbers follow. ``EYE_UP`` and ``LEAN`` put the eye over the floor and out over the
well, ``FOCAL`` is how large everything is, and ``NADIR`` is where on the sheet straight down is. ``DUST`` is the share of light
lost in a metre: at 0 the lamps never go out of sight. ``CAST`` says who stands at the rails, on which floor and in what coat,
and ``LYING`` which volumes were left on the boards.
"""

from functools import cache
from math import atan

import numpy as np
from borges_library.bodies import Dress
from borges_library.building import Library
from borges_library.numbering import COLUMNS, LINES, PAGES, SYMBOLS, Search, number_of, text_of
from borges_well import cases, falling, lettering, people, storey
from borges_well.sight import CORNERS, SIXTHS, UP, Fall, Sight, level

from sigil import Graphics, color, sketch, use_time
from sigil.compositor import shader
from sigil.elements import Tree, box, canvas
from sigil.signals import computed
from sigil.world import camera, group, material, model, scene, texture

SOUGHT, ROOM, PLACE = "babel", 1943, (2, 4, 20)
#: The paper and the lamps, as the section of the library has them, so that this is the same building.
LEAF, PAGE, LUMENS = 0.0002, (0.235, 0.315), 220
EYE_UP, LEAN, FOCAL, NADIR = 1.55, 0.58, 960, (1000, 880)
DUST = 0.085

RULED, BUILT = (0.0, 2.4), (2.2, 9.0)                        # when the rings are ruled, and when the floors stand
LET_GO, PASSES, DOWN = 10.0, 17.0, (22.0, 29.0)              # when a volume is let go, when one of the dead comes by, and when the eye goes down a floor
DARK, CYCLE = 33.6, 35.0                                     # when the floors go again, and when it all begins anew

WIDTH, HEIGHT = 2000, 1440
NEAR, SINGLE, LAST = 5, 12, 70                               # floors with their books, floors each by itself, floors in all
EXPOSURE = 160                                               # how bright a lux is taken: a third of what the sheet shows, since a scene keeps nothing over white
RED = "#d8452e"

#: Who stands at the rails: the floor, what he does, his dress, at which angle of the sheet, how far from the axis, and how far
#: he is turned aside from it. The nearest are on the third floor, where a body is small enough to be only that.
CAST = [
    (3, "leans", Dress("cropped", coat="umber"), 152, 1.17, 12), (3, "reads", Dress("grey", coat="slate", long=1.2, collar="up"), 208, 1.20, 60),
    (4, "lets go", Dress("thin", coat="dust", belt=False, stout=1.12), 70, 1.08, 0), (5, "sits", Dress("parted", coat="umber", long=0.62, belt=False), 146, 1.24, 50),
    (5, "leans", Dress("cropped", True, "brown", 0.55, belt=False, stout=1.1), 14, 1.17, -15), (6, "carries", Dress("grey", coat="slate", long=1.2, collar="up"), 100, 1.20, 90),
    (7, "leans", Dress("parted", coat="slate"), 75, 1.17, 8), (8, "stands", Dress("cropped", True, "slate"), 160, 1.10, 0), (9, "leans", Dress("thin", coat="dust"), 40, 1.17, 0),
    (11, "leans", Dress("cropped", coat="dust"), 118, 1.17, 0),
]
#: The floor that one of them goes round for ever, and his dress.
WALKS = (4, Dress("cropped", True, "umber", 1.1))
#: Volumes that lie on the boards, by floor: the side, how far along it, and how each is turned.
LYING = {1: [(0, -0.42, (1.45,)), (300, -0.36, (1.66, 1.5))], 2: [(0, 0.28, (1.5, 1.72, 1.4)), (240, -0.35, (1.62, 1.5))], 3: [(300, 0.1, (1.5, 1.7))]}

SEEING = """
fn light(shown: vec3<f32>) -> vec3<f32> {
    return select(pow((shown + 0.055) / 1.055, vec3(2.4)), shown / 12.92, shown <= vec3(0.04045));
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    // What lies far aside is looked at slantwise through the pupil, so less of its light comes in.
    let off = (uv - params.under) * params.sheet / params.aside;
    // Three times, for the scene was taken a third as bright as it is.
    let lit = 3.0 * light(sample(input0, uv).rgb) / (1.0 + dot(off, off));
    // Under little light the rods of an eye see, and they know no colours and take blue-green for the brightest.
    let rods = dot(lit, vec3(0.05, 0.58, 0.37));
    let cones = dot(lit, vec3(0.2126, 0.7152, 0.0722));
    let share = 1.0 - smoothstep(params.rods.x, params.rods.y, log2(max(cones, 0.00001)));
    var seen = mix(lit, rods * vec3(0.62, 1.02, 1.22) * 1.25, share * params.rods.z);
    // Bright light is brought into range by a shoulder; what is dark stays as it is.
    seen = select(vec3(1.0) - 0.5 * exp(-2.0 * (seen - 0.5)), seen, seen <= vec3(0.5));
    let color = select(1.055 * pow(seen, vec3(1.0 / 2.4)) - 0.055, seen * 12.92, seen <= vec3(0.0031308));
    let at = uv * frame.resolution;
    let grain = fract(52.9829189 * fract(dot(floor(at), vec2(0.06711056, 0.00583715)))) - 0.5;
    return vec4(color + grain / 255.0, 1.0);
}
"""


def share(time, hours):
    """How much of a stretch of time has gone by."""
    return min(max((time - hours[0]) / (hours[1] - hours[0]), 0.0), 1.0)


def smooth(part):
    """The same, begun and ended slowly."""
    return part * part * (3 - 2 * part)


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=10.62, tags=("Studies/Literature",))
def borges_well():
    time = use_time()
    of = Library(LEAF, PAGE, LUMENS)
    sight = Sight(of, EYE_UP, LEAN, FOCAL, NADIR, DUST)
    now = computed(lambda: time() % CYCLE)
    _, page, _, _, (line, _), *_ = Search((SOUGHT,), ROOM, PLACE).opened(ROOM)
    volume = Fall(PAGES / 2 * PAGE[0] * PAGE[1] * LEAF * 800 + 0.45, PAGE[0] * PAGE[1])   # rag paper, and two boards in leather
    man = Fall(64, 0.55)
    starts = 0.62                                            # how far under the eye the volume is let go

    # A floor stands once its ring has long been ruled, the lowest last; and what a floor is made of comes in its order.
    stands = lambda floor: BUILT[0] + (BUILT[1] - BUILT[0]) * (1 - sight.below(1) / sight.below(floor + 0.0)) / (1 - sight.below(1) / sight.below(SINGLE)) * 0.86
    # They go dark from the lowest up. The one that the eye has come down to stays till all begins anew.
    goes = lambda floor: DARK + 1.1 * sight.below(0) / sight.below(floor) if floor > 1 else CYCLE
    lit = computed(lambda: smooth(share(now(), (0, 0.6))) * (1 - smooth(share(now(), (CYCLE - 0.6, CYCLE)))))

    @cache
    def shown(floor, after=0.0):
        floor = min(floor, SINGLE)
        return computed(lambda: float(stands(floor)) + after < now() < goes(floor))

    went = computed(lambda: of.storey * smooth(share(now(), DOWN)))
    parts = building(of, sight, shown, went, lit, volume, starts, page, line + 1)
    folk = [people.at_rails(of, CAST, lambda floor: shown(floor, 0.7)), people.walker(of, *WALKS, time, shown(WALKS[0], 0.7))]
    library = group(parts, folk, position=computed(lambda: (0, went(), 0)))
    let_go = group(falling.open_volume(of, facing(page)), visible=computed(lambda: now() > LET_GO),
                   position=computed(lambda: tuple(level(0.30, 0.02, EYE_UP - starts - volume.after(now() - LET_GO)))),
                   rotation=computed(lambda: (0.35 + 0.8 * max(now() - LET_GO, 0), 2.3 + 1.3 * max(now() - LET_GO, 0), 0.15 - 0.9 * max(now() - LET_GO, 0))))
    above = 3 * of.storey + 1.0                              # he was put over a rail three floors up
    since = computed(lambda: now() - PASSES + man.takes(above))
    dead = group(falling.shrouded(), visible=computed(lambda: since() > 0),
                 position=computed(lambda: tuple(level(0.34, -0.10, EYE_UP + above - man.after(since())))),
                 rotation=computed(lambda: (0.25 + 0.5 * since(), 0.4 + 0.7 * since(), 0.2)))
    stage = Tree(WIDTH, HEIGHT)
    high, wide = 2 * max(NADIR[1], HEIGHT - NADIR[1]), 2 * max(NADIR[0], WIDTH - NADIR[0])
    stage.render(box(scene(
        library, falling.sounding(sight, 40, lambda floor: shown(floor, 0.4)), let_go, dead,
        camera(tuple(sight.eye), tuple(sight.eye - (0, 1, 0)), up=tuple(UP), fov=2 * atan(high / 2 / FOCAL), near=0.2),
        ambient_intensity=0, exposure=EXPOSURE, tonemap="none", samples=4, background="#030505",
        position="absolute", left=NADIR[0] - wide / 2, top=NADIR[1] - high / 2, width=wide, height=high),
        width=WIDTH, height=HEIGHT, overflow="hidden", position="relative", background="#030505"))
    whole = dict(position="absolute", inset=0)
    return box(box(background=shader(SEEING, stage, rods=(-7.5, -2.5, 0.9), aside=FOCAL, under=(NADIR[0] / WIDTH, NADIR[1] / HEIGHT), sheet=(WIDTH, HEIGHT)), **whole), canvas(setting_out(sight, now), **whole),
               canvas(reading(sight, ((LET_GO, volume, starts), (PASSES - man.takes(above), man, -above)), now), **whole), background="#030505")


def facing(page):
    """What stands on the two pages that lie open together where a page is: one of an even number is on the left."""
    letters = np.frombuffer(SYMBOLS.encode(), np.uint8)[text_of(number_of(ROOM, *PLACE))].tobytes().decode()
    left, long = page - page % 2, LINES * COLUMNS
    return [letters[(number - 1) * long:number * long] for number in (left, left + 1)]


def building(of, sight, shown, went, lit, fall, starts, page, line):
    """All the floors: the nearest with every book, those under them each by itself, and the rest at once. How bright a glass is
    seen does not change as the eye goes down; how bright a floor is does."""
    still = lambda floor: sight.clear(np.maximum(sight.below(floor) - sight.below(1), 0))
    seen = lambda floor: lit() * sight.clear(max(float(sight.below(floor)) - went() - sight.below(1), 0))
    boards, edge = storey.boards(of, 1000), storey.kerb(of, 1400)
    scale = sight.focal / sight.up                           # units of the sheet to a metre of the floor that the eye stands on
    near = (of.rim + storey.KERB) * 3**0.5 / 2
    wide, high = 1040, int((of.reach - of.deep - near) * scale)
    hidden = 22 + under_rail(sight, near, scale)
    pen = Graphics(wide, high)
    pen.translate(wide / 2, 0)
    lettering.painted(pen, sight, fall, starts, (ROOM, *PLACE), page, line, hidden)
    pen.translate(-wide / 2, 0)
    lettering.worn(pen, wide, high)
    sheet, white = storey.flat(wide / scale, high / scale, level(0, -near - high / scale / 2, 0.003)), material(roughness=1, specular=0.1, alpha_mode="blend", color_texture=texture(pen, density=1))
    written = lambda floor: storey.on_floors(of, [floor], model(sheet, material=white), cast_shadow=False, receive_shadow=False)
    frame, books = cases.cases(of, [0], 3)
    parts = [storey.storeys(of, [0], boards, edge), storey.halls(of, [0]), frame, books, storey.light(of, sight, [0], seen, True), written(0)]
    for floor in range(1, NEAR):
        frame, books = cases.cases(of, [floor], 20 * floor, ((1, 9 + floor), (0, 20 - floor), (2, 4), (3, 27 - 3 * floor)))
        parts += [group(storey.storeys(of, [floor], boards, edge), storey.halls(of, [floor]) if floor < 3 else [], written(floor), visible=shown(floor)), group(frame, visible=shown(floor, 0.25)),
                  group(books, cases.piles(of, floor, LYING.get(floor, [])), visible=shown(floor, 0.5)),
                  group(storey.lamps(of, sight, [floor], still), storey.light(of, sight, [floor], seen, floor < 4), visible=shown(floor, 0.7))]
    for floor in range(NEAR, SINGLE):
        parts += [group(storey.storeys(of, [floor], boards, edge, False), visible=shown(floor)), group(storey.lamps(of, sight, [floor], still), storey.light(of, sight, [floor], seen), visible=shown(floor, 0.7))]
    rest = range(SINGLE, LAST)
    parts += [group(storey.storeys(of, rest, boards, edge, False), storey.lamps(of, sight, rest, still), storey.light(of, sight, rest, seen), visible=shown(SINGLE))]
    return parts


def under_rail(sight, near, scale):
    """How far beyond the edge of the iron the rail, which stands higher, is seen to reach, in units of the sheet."""
    rail = (sight.of.rim + storey.RAIL) * 3**0.5 / 2 + 0.019
    return (rail - sight.lean) * sight.focal / (sight.up - sight.of.rail) - (near - sight.lean) * scale


def setting_out(sight, now):
    """The drawing goes before the building: lines from the corners of the well to the nadir, and the rings ruled on them."""
    of = sight.of

    def draw(pen):
        at = now()
        fade = 1 - share(at, (BUILT[1] - 0.4, BUILT[1] + 0.6))
        if fade <= 0:
            return
        done = share(at, RULED)
        pen.no_fill()
        pen.stroke(color.with_alpha(RED, 0.9 * fade))
        pen.stroke_width(1.0)
        run = min(done / 0.3, 1)
        x, y, _ = sight.seen(np.column_stack([CORNERS[:, 0] * of.rim, 0 * SIXTHS, CORNERS[:, 1] * of.rim]))
        pen.lines(np.column_stack([x, y, x + (NADIR[0] - x) * run, y + (NADIR[1] - y) * run]))
        for floor in range(0, int(min(max(done - 0.25, 0) / 0.75, 1)**2.2 * 34)):
            deep = float(sight.below(floor)) - storey.LIP
            pen.stroke(color.with_alpha(RED, fade * min(0.9, FOCAL * storey.KERB / deep / 24)))   # the closer the lines, the lighter the hand
            pen.path(sight.ring(of.rim, deep))
            pen.path(sight.ring(of.rim + storey.KERB, deep))
    return draw


def reading(sight, falls, now):
    """The line is held where the eye is, so it goes down with it. Before that it says how deep each thing that falls is, and how fast, read off on the line as long as it can be told where on it that is."""
    hangs = level(*falling.HANGS)

    def draw(pen):
        for begins, fall, start in falls:
            since = now() - begins
            deep = fall.after(since) + start
            if since > 0 and 1.3 < deep < 90 and now() < DOWN[0]:
                x, y, _ = sight.seen(hangs + (0, sight.up - deep, 0))
                pen.no_stroke()
                pen.fill(RED)
                pen.polygon([(x - 4, y), (x - 16, y - 6), (x - 16, y + 6)])
                pen.fill("#ff9a78")
                pen.text_align("right", "alphabetic")
                pen.text(f"{deep:.1f} m   {fall.speed(since):.1f} m a second", x - 24, y + 6, font_family=lettering.PAINTED, font_size=19, font_weight=600)
    return draw
