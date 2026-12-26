"""What is behind the desk: the row of rooms, each like this one, as an eye sees it that is busy with a page.

The building is the one of the section of the same library. The desk is fixed to the rail of a well, on the line that runs through all
the doors of a row, so the reader who looks up has every room of it before him, one within another, with the lamps of each, and through
the wells of the next ones the storey under his. He does not look up. The lamps are weak and his pupils wide, and whatever is not at
the distance of the page is drawn out to a disc as wide as the pupil makes it. That is not a blur laid over the picture: the rooms are
seen from places all over the pupil, and what is seen from all of them is added up, turned so that the page stays where it is: what
lies at a distance goes round by as much as one part in that distance is less than one part in the distance of the page.

A row without an end can not be built to its end. But the air of the rooms is full of the dust of books, and for every metre some of the
light is lost in it and some of the light of the lamps on the way is sent along instead. So each pair of lamps is dimmer and redder than
the one before, and where the rooms that are built stop, what all the others would send is the light of that air alone.
"""

from math import cos, pi, sin, tau

import numpy as np
from borges_library.building import TREADS
from borges_library.numbering import BOOKS, SHELVES

from sigil import Graphics
from sigil.compositor import shader
from sigil.elements import Tree, box
from sigil.solids import lathe
from sigil.world import camera, cuboid, cylinder, instances, material, model, plane, point_light, scene, texture

from .surface import sheet

FLOORS, WOOD, WALL, PAINT = "#5b4a35", "#4a3322", "#7d745f", "#33493f"   # the walls are limed, and painted in oil as high as shoulders rub
DIM, MOST = 50.0, 3.0                                        # how many lux are white here, and the most that is kept, in that white
LAMP = 0.72                                                  # what an eye that a lamp has blinded makes of its glass, in the same
BUILT, FURNISHED, BELOW = 9, 4, 4                            # rooms: as many as can be told apart, those whose hall is, and those whose well is looked down
DUST = (0.016, 0.027, 0.048)                                 # what a metre of the air takes of red, of green and of blue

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
fn light(uv: vec2<f32>, away: f32) -> vec3<f32> {
    let shown = sample(input0, uv).rgb;
    let comes = exp(-params.dust * away);
    return select(pow((shown + 0.055) / 1.055, vec3(2.4)), shown / 12.92, shown <= vec3(0.04045)) * comes + params.air * (1.0 - comes);
}
// A globe of milk glass with its flame in the middle: toward the rim the light has come through more of the glass, and is dimmer and redder.
fn glass(at: vec2<f32>) -> vec3<f32> {
    let faces = sqrt(max(1.0 - dot(at, at), 0.0));
    return mix(vec3(0.62, 0.27, 0.085), vec3(1.0, 0.74, 0.42), pow(faces, 0.75));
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
        let away = far(at);
        let own = params.disc * (1.0 / params.page - 1.0 / away);
        let share = smoothstep(-0.7, 0.7, own - out) / max(own * own, 1.0);
        sum += light(at, away) * share; count += share;
    }
    var seen = sum / max(count, 0.000001);
    // The lamps, each of which has more light than a picture holds: how much of the pupil has one before it is counted for itself, over
    // whichever of the two is the smaller, so that its rim is as smooth as it is wide. The jambs of a door hide what is behind them.
    let here = uv / size;
    for (var lamp = 0u; lamp < params.lamps_count; lamp++) {
        let globe = params.lamps[lamp]; let door = params.doors[lamp];
        let off = here - globe.xy;
        if length(off) > globe.z + globe.w + 1.0 { continue; }
        var comes = vec3(0.0); var hidden = 0.0;
        let over_pupil = globe.z > globe.w;
        for (var index = 0; index < 160; index++) {
            let out = sqrt((f32(index) + 0.5) / 160.0);
            let turn = f32(index) * 2.3999632 + grain * 6.283;
            let place = vec2(cos(turn), sin(turn)) * out;
            let on_glass = select(place, (off + place * globe.w) / globe.z, over_pupil);
            let on_pupil = select((place * globe.z - off) / globe.w, place, over_pupil);
            let past = here.x + on_pupil.x * door.z;
            if dot(on_glass, on_glass) < 1.0 && dot(on_pupil, on_pupil) < 1.0 && past > door.x && past < door.y { comes += glass(on_glass); hidden += 1.0; }
        }
        let part = select(globe.z * globe.z / (globe.w * globe.w), 1.0, over_pupil) / 160.0;
        let clear = exp(-params.dust * door.w);
        seen = seen * (1.0 - min(hidden * part, 1.0)) + (comes * part * params.lamp) * clear;
    }
    return vec4(sqrt(clamp(seen / params.most, vec3(0.0), vec3(1.0))) + (grain - 0.5) / 255.0, 1.0);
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


def looking_glass():
    """What the glass of a hall gives back to one who comes along it: the opposite wall, limed above and painted below, and at its far
    end the light of the next room."""
    pen = Graphics(90, 174)
    pen.no_stroke()
    pen.fill("#3a2a17")
    pen.rect(0, 0, 90, 174)
    pen.fill("#1b1a10")
    pen.rect(0, 62, 90, 112)
    pen.fill("#6f5029")
    pen.rect(6, 0, 9, 174)
    return texture(pen, density=1)


def plate(number):
    """The number of the room that a door leads to, on white enamel."""
    pen = Graphics(150, 90)
    pen.no_stroke()
    pen.fill("#e9e4d2")
    pen.rect(0, 0, 150, 90)
    pen.fill("#1d2a44")
    pen.text_align("center")
    pen.text(f"{number}", 75, 63, font_family="Iowan Old Style", font_weight=700, font_size=52)
    return texture(pen, density=2)


class Mason:
    """Puts up bodies that are said from the middle of the well of a room."""

    def __init__(self, z, low):
        self.made, self.z, self.low = [], z, low

    def slab(self, x, y, z, wide, tall, deep, look, turned=0.0, lean=0.0):
        self.made.append(cuboid(wide, tall, deep, position=(x, y + self.low, self.z + z), rotation=(lean, turned, 0), material=look))

    def wall(self, x, z, wide, deep, high, looks):
        """A piece of wall: lime, paint up to the shoulder, the line between the two, and a board along its foot."""
        lime, paint, wood = looks
        self.slab(x, high / 2, z, wide, high, deep, lime)
        self.slab(x, SHOULDER / 2, z, wide + 0.006, SHOULDER, deep + 0.006, paint)
        self.slab(x, SHOULDER, z, wide + 0.012, 0.022, deep + 0.012, wood)
        self.slab(x, 0.07, z, wide + 0.03, 0.14, deep + 0.03, wood)


SHOULDER = 1.05                                              # as high as a wall is painted


def hall(of, mason, looks, number):
    """The passage to the next room, by the measures of the building: a closet on either hand, the stair, which fills the storey with
    one turn, and by the far door the glass."""
    reach, high, half = of.reach, of.high, of.door
    lime, paint, wood = looks
    board, steps, silver, gilt = material("#4a4530", roughness=0.9, specular=0.1), material("#6b4f33", roughness=0.7), material(unlit=True, color_texture=looking_glass()), material("#9a7434", roughness=0.7, specular=0.2)
    side = lambda turn, near, long: mason.wall(turn * (half + 0.05), -reach - near - long / 2, 0.06, long, high, looks)
    for turn in (-1, 1):                                     # the closets, each with a door of boards in a frame
        middle = -reach - 0.04 - of.closet / 2
        mason.slab(turn * (half + 0.05), 0.94, middle, 0.05, 1.88, of.closet - 0.10, board)
        for off in (-0.13, 0.0, 0.13):
            mason.slab(turn * (half + 0.022), 0.94, middle + off, 0.006, 1.80, 0.012, wood)
        for end in (-1, 1):
            mason.slab(turn * (half + 0.03), 0.96, middle + end * (of.closet / 2 - 0.03), 0.09, 1.92, 0.05, wood)
        mason.slab(turn * (half + 0.03), 1.92, middle, 0.09, 0.06, of.closet, wood)
        mason.slab(turn * (half + 0.05), (1.95 + high) / 2, middle, 0.06, high - 1.95, of.closet, lime)
    side(1, of.closet + 0.06, of.hall - of.closet - 0.12)
    side(-1, of.closet + 0.02, 0.08)
    past = of.closet + 0.10 + 2 * of.stair
    side(-1, past, 0.08)
    # The stair: treads round a post, and behind it the wall of its shaft.
    mason.slab(-1.74, high / 2, -reach - of.hall / 2, 0.05, high, of.hall, lime)
    mason.made.append(cylinder(0.04, high, position=(of.shaft[0], high / 2 + mason.low, mason.z + of.shaft[1]), material=wood))
    for index in range(TREADS - 1):
        angle, out = (index + 0.5) * tau / TREADS, of.stair / 2
        mason.slab(of.shaft[0] + cos(angle) * out, (index + 1) * of.storey / TREADS, of.shaft[1] - sin(angle) * out, of.stair, 0.04, 0.27, steps, turned=angle)
    # The glass, in the wall by the far door.
    middle, tall = -reach - of.hall + 0.06 + of.glass / 2, 1.74
    side(-1, of.hall - of.glass - 0.16, of.glass + 0.12)
    mason.made.append(plane(of.glass - 0.06, tall, position=(-half - 0.004, 0.12 + tall / 2 + mason.low, mason.z + middle), rotation=(0, pi / 2, 0), material=silver))
    for end in (-1, 1):
        mason.slab(-half - 0.005, 0.99, middle + end * (of.glass / 2 - 0.02), 0.04, tall + 0.10, 0.05, gilt)
        mason.slab(-half - 0.005, 0.99 + end * (tall / 2 + 0.02), middle, 0.04, 0.05, of.glass, gilt)


def room(of, number, lamps, slant, address, low=0.0):
    """One room and the hall behind it, the ``number``-th along the row or, with a ``low``, as far under it."""
    side, reach, high, half, z = of.side, of.reach, of.high, of.door, -number * of.pitch
    wood, floor = material(WOOD, roughness=0.7), material(FLOORS, roughness=0.6)
    looks = lime, paint, _ = material(WALL, roughness=0.95), material(PAINT, roughness=0.85, specular=0.3), wood
    mason = Mason(z, low)
    slabs = mason.slab
    for at, faces in ((-reach - 0.04, 1), (-reach - of.hall + 0.04, -1), *(((reach + 0.04, -1),) if number else ())):    # the free sides, with a door in each
        for turn in (-1, 1):
            mason.wall(turn * (half + 0.55), at, 1.1, 0.08, high, looks)
            slabs(turn * (half + 0.045), high / 2, at + faces * 0.045, 0.09, high, 0.03, wood)                          # the frame of the door
            slabs(turn * (half + 0.075), high / 2, at + faces * 0.062, 0.03, high, 0.02, wood)
    if number < FURNISHED:
        hall(of, mason, looks, number)
        mason.made.append(plane(0.15, 0.09, position=(-half - 0.27, 1.30 + low, z - reach + 0.012), material=material(roughness=0.25, color_texture=plate(address + number + 1))))
    else:
        for turn in (-1, 1):
            mason.wall(turn * (half + 0.07), -reach - of.hall / 2, 0.06, of.hall - 0.2, high, looks)
    if not low:
        slabs(0, high + 0.1, -of.hall / 2, 2 * side, 0.2, 2 * reach + of.hall, lime)
    if number or low:                                        # the desk of that room, and what lies open on it
        slabs(0, 0.75, 0.62, 1.44, 0.03, 0.76, material("#3a4144", roughness=0.6), lean=slant)
        for turn in (-1, 1):
            slabs(turn * 0.12, 0.80, 0.65, 0.23, 0.03, 0.31, material("#e8dcbc", roughness=0.9), lean=slant)
    # The floor goes round the well.
    slabs(0, -0.1, -reach - of.hall / 2, 2, 0.2, of.hall, floor)
    for turn in range(6):
        angle = turn * pi / 3
        middle = (of.well + reach) / 2
        slabs(middle * sin(angle), -0.1, middle * cos(angle), side * 1.02, 0.2, reach - of.well, floor, turned=angle)
        slabs(of.well * sin(angle), of.rail, of.well * cos(angle), of.rim + 0.04, 0.04, 0.05, wood, turned=angle)
    places, turned = [], []
    for angle in np.radians([60, 120, 240, 300]):
        facing = np.array([-sin(angle), 0, -cos(angle)])
        front = -facing * (reach - of.deep)
        along = np.array([cos(angle), 0, -sin(angle)])
        at = lambda x, y, deep, front=front, along=along, facing=facing: tuple(front + along * x + (0, y, 0) - facing * deep)
        for top in (*of.shelf_tops, high):
            slabs(*at(0, top - of.board / 2, of.deep / 2), of.face, of.board, of.deep, wood, turned=angle)
        slabs(*at(0, high / 2, of.deep + 0.01), of.face, high, 0.02, wood, turned=angle)
        for end in (-1, 1):
            slabs(*at(end * (of.face - of.upright) / 2, high / 2, of.deep / 2), of.upright, high, of.deep, wood, turned=angle)
        for shelf in range(SHELVES):
            for book in range(BOOKS):
                x, y, deep = at((book + 0.5 - BOOKS / 2) * of.thick * 1.012, of.shelf_tops[shelf] + of.page[1] / 2 + 0.004, 0.045)
                places.append((x, y + low, deep + z))
                turned.append((0, angle + pi, 0))
    cap = lathe(np.array([(0.0, 0.10), (0.014, 0.10), (0.018, 0.075), (0.045, 0.062), (0.052, 0.045), (0.0, 0.045)]), segments=24)
    for x, y, along in lamps:                                # a brass cap on each globe, and the cord that it hangs by
        slabs(x, (high + y + 0.1) / 2, along, 0.012, high - y - 0.1, 0.012, wood)
        mason.made.append(model(cap, position=(x, y + low, z + along), material=material("#7a5c2c", roughness=0.4, metallic=0.7, double_sided=True)))
    return mason.made, places, turned


def air(of):
    """What the dust between the rooms sends of the light of their lamps, in the white of the picture: the light that is under way in a
    room is as much as its lamps give for as long as it goes free, and half of what a mote of brown dust stops it sends on."""
    room = 6 * of.side**2 * 3**0.5 / 4 + of.hall * 2 * of.door
    free = 4 * room * of.high / (2 * room + 6 * of.side * of.high)
    under_way = 2 * of.lumens * free / (room * of.high)
    return tuple(np.array([1.0, 0.62, 0.30]) * 0.5 * under_way / 4 / DIM)


def globes(of, sight, lamps, wide, high, disc):
    """The lamps as they are seen: where on the sheet each is, how large and how far drawn out, and then the door that it is seen
    through: between which jambs, how far those are drawn out, and how far away the lamp is."""
    seen, doors = [], []
    focal = high / 2 / sight.opening[1]
    across, up, ahead = (sight.in_room(way) for way in (sight.across, sight.up, sight.ahead))
    drawn_out = lambda deep: disc * (1 / sight.away - 1 / deep)

    def on_sheet(*place):
        way = np.array(place) - sight.place
        deep = way @ ahead
        return wide / 2 + way @ across / deep * focal, high / 2 - way @ up / deep * focal, deep
    for number in range(BUILT):
        for x, y, z in lamps:
            left, down, deep = on_sheet(x, y, z - number * of.pitch)
            if deep < 0.5:
                continue
            seen.append((left, down, of.globe / deep * focal, drawn_out(deep)))
            if number:
                one, other = (on_sheet(side * of.door, y, of.end - (number - 1) * of.pitch) for side in (-1, 1))
                doors.append((one[0], other[0], drawn_out(one[2]), deep))
            else:
                doors.append((-1e5, 1e5, 0.0, deep))
    return seen, doors


def glares(of, sight, lamps):
    """For each lamp that is before the eye, which way it is on the desk and how bright a veil it lays over what is a degree from it, in
    the white of paper under one lux: what reaches the eye, and ten times that over the square of the degrees."""
    made = []
    for number in range(BUILT):
        for x, y, z in lamps:
            way = np.array([x, y, z - number * of.pitch]) - sight.place
            far = np.linalg.norm(way)
            if way @ sight.in_room(sight.ahead) > 0.5:
                made.append((way / far @ sight.turned.T, 10 * of.lumens / (4 * pi) / far**2 * float(np.exp(-DUST[1] * far)) * pi))
    return made


def seen(of, sight, lamps, wide, high, pupil, address):
    """The rooms behind a sheet of ``wide`` by ``high``, as light and not as a picture: what is there is the root of it, ``MOST`` being
    white, and 1 the light of white paper under ``DIM`` lux. ``address`` is the number of the room the desk is in."""
    across, up, ahead = (sight.in_room(way) for way in (sight.across, sight.up, sight.ahead))
    parts, places_of, turned_of, lights = [], [], [], []
    for number, low in (*((number, 0.0) for number in range(BUILT)), *((number, -of.storey) for number in range(1, BELOW))):
        made, at, turned = room(of, number, lamps, sight.slant, address, low)
        parts, places_of, turned_of = parts + made, places_of + at, turned_of + turned
        # A lamp lights its own room and what of the next its doors let through.
        lights += [point_light((x, y + low, -number * of.pitch + z), color="#ffc98a", intensity=of.lumens, radius=0 if number > 1 else 0.05, shadows=number < 5, range=7) for x, y, z in lamps]
    book = model(back_of(), material=material(roughness=0.5, color_texture=dressed()))
    parts.append(instances(book, np.array(places_of), rotation=np.array(turned_of), scale=np.tile((of.thick, of.page[1], of.thick), (len(places_of), 1))))
    sharp = Tree(wide, high)
    sharp.render(box(scene(*parts, *lights, camera(tuple(sight.place), tuple(sight.place + ahead), up=tuple(up), fov=sight.opens, near=0.05), exposure=998 * pi / DIM, tonemap="none",
                           ambient_intensity=0.25, ambient_color="#b5a78f", samples=4, background="#000000", position="absolute", inset=0), width=wide, height=high, position="relative"))
    drawn, disc = Tree(wide, high), pupil / 2 / sight.opening[1] / 2 * high
    where_, doors = globes(of, sight, lamps, wide, high, disc)
    drawn.render(box(width=wide, height=high, background=shader(
        PUPIL, sharp, eye=tuple(sight.place), across=tuple(across), up=tuple(up), ahead=tuple(ahead), opening=tuple(sight.opening), page=sight.away, disc=disc,
        most=MOST, lamp=LAMP, reach=of.reach, shelves=of.reach - of.deep, half=of.door, high=of.high, dust=DUST, air=air(of), lamps=where_, doors=doors)))
    return drawn
