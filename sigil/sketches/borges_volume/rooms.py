"""What is behind the desk: the row of rooms, each like this one, as an eye sees it that is busy with a page.

The building is the one of the section of the same library. The desk is fixed to the rail of a well, on the line that runs through all
the doors of a row, so the reader who looks up has every room of it before him, one within another, with the lamps of each. He does
not look up. The lamps are weak and his pupils wide, and whatever is not at the distance of the page is drawn out to a disc as wide
as the pupil makes it. That is not a blur laid over the picture: the rooms are seen from places all over the pupil, and what is
seen from all of them is added up, turned so that the page stays where it is: what lies at a distance goes round by as much as one part
in that distance is less than one part in the distance of the page.
"""

from math import cos, pi, sin

import numpy as np
from borges_library.numbering import BOOKS, SHELVES

from sigil import Graphics
from sigil.compositor import shader
from sigil.elements import Tree, box
from sigil.world import camera, cuboid, instances, material, model, point_light, scene, sphere, texture

from .surface import sheet

FLOORS, WOOD, WALL = "#5b4a35", "#4a3322", "#6d6654"
DIM, LAMP, MOST = 50.0, 7.0, 8.0                             # how many lux are white here, how many times brighter a lamp is, and the most that is kept

PUPIL = """
fn far(uv: vec2<f32>) -> f32 {
    // How far away what is seen there is: the walls with the books are four planes, and the row through the doors two walls and a floor.
    let way = params.ahead + params.across * (uv.x * 2.0 - 1.0) * params.opening.x + params.up * (1.0 - uv.y * 2.0) * params.opening.y;
    let from_ = params.eye;
    var nearest = select(100.0, -from_.y / way.y, way.y < 0.0);
    if way.y > 0.0 { nearest = (params.high - from_.y) / way.y; }
    for (var side = -1.0; side < 2.0; side += 2.0) {
        let out = vec3(side * 0.8660254, 0.0, -0.5);
        let goes = dot(way, out);
        if goes > 0.0 { nearest = min(nearest, (params.shelves - dot(from_, out)) / goes); }
    }
    let wall = (-params.reach - from_.z) / way.z;
    if way.z < 0.0 && wall < nearest {
        if abs(from_.x + way.x * wall) > params.half { nearest = wall; }
        else { nearest = min(nearest, max(wall, (params.half - sign(way.x) * from_.x) / max(abs(way.x), 0.0001))); }
    }
    return max(nearest, params.page);
}
fn light(uv: vec2<f32>) -> vec3<f32> {
    let shown = sample(input0, uv).rgb;
    if shown.r > 0.995 { return vec3(1.0, 0.80, 0.52) * params.lamp; }
    return select(pow((shown + 0.055) / 1.055, vec3(2.4)), shown / 12.92, shown <= vec3(0.04045));
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let grain = fract(52.9829189 * fract(dot(floor(uv * frame.resolution), vec2(0.06711056, 0.00583715))));
    let widest = params.disc / params.page;
    let size = frame.pixel_ratio / frame.resolution;
    var sum = vec3(0.0); var count = 0.0;
    for (var index = 0; index < 220; index++) {
        // Evenly over a disc, as seeds stand in a sunflower.
        let out = sqrt((f32(index) + 0.5) / 220.0) * widest;
        let turn = f32(index) * 2.3999632 + grain * 6.283;
        let at = clamp(uv + vec2(cos(turn), sin(turn)) * out * size, vec2(0.001), vec2(0.999));
        let own = params.disc * (1.0 / params.page - 1.0 / far(at));
        let share = smoothstep(-0.7, 0.7, own - out) / max(own * own, 1.0);
        sum += light(at) * share; count += share;
    }
    return vec4(sqrt(clamp(sum / max(count, 0.000001) / params.most, vec3(0.0), vec3(1.0))) + (grain - 0.5) / 255.0, 1.0);
}
"""


def back_of():
    """The back of a volume, rounded, about its middle: every one in the library is bound like the one on the desk."""
    around = np.linspace(-1.2, 1.2, 9)
    across, up = np.sin(around) / sin(1.2) * 0.49, np.linspace(0.5, -0.5, 2)
    places = np.array([[(x, y, 0.16 * (cos(turn) - cos(1.2)) * 3) for x, turn in zip(across, around, strict=True)] for y in up])
    return sheet(places)


def dressed():
    """How a back is dressed, seen from across a room: bands, a red label, some gold."""
    pen = Graphics(50, 320)
    pen.no_stroke()
    pen.fill("#4b2c17")
    pen.rect(0, 0, 50, 320)
    for cord in np.linspace(0.14, 0.83, 5):
        pen.fill("#9a6a3e")
        pen.rect(0, cord * 320 - 3, 50, 6)
        pen.fill("#c79a4c")
        for side in (-7, 6):
            pen.rect(0, cord * 320 + side, 50, 1.4)
    pen.fill("#6e1c14")
    pen.rect(3, 0.14 * 320 + 8, 44, 0.1725 * 320 - 16)
    pen.no_fill()
    pen.stroke("#b98b42")
    pen.stroke_width(1.6)
    for start, end in ((0.31, 0.485), (0.485, 0.655), (0.655, 0.83)):
        pen.rect(8, start * 320 + 10, 34, (end - start) * 320 - 20)
    return texture(pen, density=1)


def room(of, z, lamps, near, slant):
    """One room and the hall behind it, from the middle of its well."""
    side, reach, high, half = of.side, of.reach, of.high, of.door
    wood, wall, floor = material(WOOD, roughness=0.7), material(WALL, roughness=0.95), material(FLOORS, roughness=0.6)
    made = []
    slabs = lambda x, y, zz, wide, tall, deep, look: made.append(cuboid(wide, tall, deep, position=(x, y, z + zz), material=look))
    for at in (-reach - 0.04, -reach - of.hall + 0.04, *((reach + 0.04,) if near else ())):     # the free sides, with a door in each
        for turn in (-1, 1):
            slabs(turn * (half + 0.55), high / 2, at, 1.1, high, 0.08, wall)
    for turn, off in ((-1, 0.02), (1, 0.02)):                # the hall
        slabs(turn * (half + off + 0.05), high / 2, -reach - of.hall / 2, 0.06, high, of.hall - 0.2, wall)
    slabs(0, high + 0.1, -of.hall / 2, 2 * side, 0.2, 2 * reach + of.hall, wall)
    if not near:                                             # the desk of that room, and what lies open on it
        slabs(0, 0.75, 0.62, 1.44, 0.03, 0.76, material("#3a4144", roughness=0.6))
        made[-1].rotation = (slant, 0, 0)
        for turn in (-1, 1):
            slabs(turn * 0.12, 0.80, 0.65, 0.23, 0.03, 0.31, material("#e8dcbc", roughness=0.9))
            made[-1].rotation = (slant, 0, 0)
    # The floor goes round the well.
    slabs(0, -0.1, -reach - of.hall / 2, 2, 0.2, of.hall, floor)
    for turn in range(6):
        angle = turn * pi / 3
        middle = (of.well + reach) / 2
        made.append(cuboid(side * 1.02, 0.2, reach - of.well, position=(middle * sin(angle), -0.1, z + middle * cos(angle)), rotation=(0, angle, 0), material=floor))
        made.append(cuboid(of.rim + 0.04, 0.04, 0.05, position=(of.well * sin(angle), of.rail, z + of.well * cos(angle)), rotation=(0, angle, 0), material=wood))
    places, turned = [], []
    for angle in np.radians([60, 120, 240, 300]):
        facing = np.array([-sin(angle), 0, -cos(angle)])
        front = -facing * (reach - of.deep)
        along = np.array([cos(angle), 0, -sin(angle)])
        at = lambda x, y, deep, front=front, along=along, facing=facing: tuple(front + along * x + (0, y, 0) - facing * deep + (0, 0, z))
        for top in (*of.shelf_tops, high):
            made.append(cuboid(of.face, of.board, of.deep, position=at(0, top - of.board / 2, of.deep / 2), rotation=(0, angle, 0), material=wood))
        made.append(cuboid(of.face, high, 0.02, position=at(0, high / 2, of.deep + 0.01), rotation=(0, angle, 0), material=wood))
        for end in (-1, 1):
            made.append(cuboid(of.upright, high, of.deep, position=at(end * (of.face - of.upright) / 2, high / 2, of.deep / 2), rotation=(0, angle, 0), material=wood))
        for shelf in range(SHELVES):
            for book in range(BOOKS):
                places.append(at((book + 0.5 - BOOKS / 2) * of.thick * 1.012, of.shelf_tops[shelf] + of.page[1] / 2 + 0.004, 0.045))
                turned.append((0, angle + pi, 0))
    for x, y, zz in lamps:
        made += [sphere(of.globe, position=(x, y, z + zz), material=material("#fff1d8", unlit=True)), cuboid(0.012, high - y, 0.012, position=(x, (high + y) / 2, z + zz), material=wood)]
    return made, places, turned


def seen(of, sight, lamps, wide, high, pupil):
    """The rooms behind a sheet of ``wide`` by ``high``, as light and not as a picture: what is there is the root of it, ``MOST`` being
    white, and 1 the light of white paper under ``DIM`` lux. Of a lamp no picture holds the brightness, so what is all white is one."""
    across, up, ahead = (sight.in_room(way) for way in (sight.across, sight.up, sight.ahead))
    parts, places_of, turned_of = [], [], []
    for number in range(9):                                  # as many as can be told apart
        made, at, turned = room(of, -number * of.pitch, lamps, number == 0, sight.slant)
        parts, places_of, turned_of = parts + made, places_of + at, turned_of + turned
    book = model(back_of(), material=material(roughness=0.5, color_texture=dressed()))
    parts.append(instances(book, np.array(places_of), rotation=np.array(turned_of), scale=np.tile((of.thick, of.page[1], of.thick), (len(places_of), 1))))
    # A lamp lights its own room and what of the next its doors let through.
    lights = [point_light((x, y, -number * of.pitch + z), color="#ffc98a", intensity=of.lumens, radius=0 if number > 1 else 0.05, shadows=number < 5, range=7) for number in range(9) for x, y, z in lamps]
    sharp = Tree(wide, high)
    sharp.render(box(scene(*parts, *lights, camera(tuple(sight.place), tuple(sight.place + ahead), up=tuple(up), fov=sight.opens, near=0.05), exposure=998 * pi / DIM, tonemap="none",
                           ambient_intensity=0.25, ambient_color="#8fa3b8", samples=4, background="#000000", position="absolute", inset=0), width=wide, height=high, position="relative"))
    drawn = Tree(wide, high)
    drawn.render(box(width=wide, height=high, background=shader(
        PUPIL, sharp, eye=tuple(sight.place), across=tuple(across), up=tuple(up), ahead=tuple(ahead), opening=tuple(sight.opening), page=sight.away, disc=pupil / 2 / sight.opening[1] / 2 * high,
        most=MOST, lamp=LAMP, reach=of.reach, shelves=of.reach - of.deep, half=of.door, high=of.high, pitch=of.pitch, hall=of.hall)))
    return drawn
