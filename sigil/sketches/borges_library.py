"""The Library of Babel, cut open along a row of its rooms, over the squared notebook of the man who walks it.

THE TALE COUNTS. A room has six sides: four are books from floor to ceiling and two stand free. (As first printed only
one was free; its author freed a second, since a room with one door joins one other room and no more.) A wall has five
long shelves, a shelf thirty-two books of one format, a book 410 pages, a page forty lines of some eighty letters, and
there are twenty-five symbols: the space, the comma, the full stop and twenty-two letters. The shelves are as high as
the storey, and that is hardly more than a librarian. A rail that is very low goes round a wide well. A free side gives
on a narrow hall: a closet at either hand, one to sleep in standing and one for the other need, a stair that winds up
and down out of sight, and a mirror. Two round lamps to a room, set crosswise; what they give is too little and never
stops. The people travel, look for a catalogue, throw books down the wells, die, and are let fall there.

WHAT IT LEAVES A BUILDER. How large a room is: the shelf says it, so the size of a leaf is chosen here and all the rest
follows. How rooms join: rooms that are truly alike turn whoever crosses them by the same angle every time, so free
sides that touch bring him back after three rooms and those with one wall between after six. Only opposite sides go on,
and that is what is built: rows side by side that never meet, each with stairs of its own.

HOW THE REAL THINGS ARE MADE. An architect's section leaves out what stands before a line and washes what the line cuts
in red; it may step aside to pass through a door. A joiner houses fixed boards in uprights, and they give under a load
as beams do. A binder sews on five cords, which stand out under the leather, and letters the second panel. Leather
fades where the lamps reach and rubs at head and tail; brass is bright where coats pass and brown elsewhere; varnish
goes where feet do. A clerk copies in squared paper a letter to a square, and his pen runs dry and is dipped.

A BOOK IS ITS PLACE. Room, wall, shelf and volume are one number. Written in base twenty-five it is as long as a book,
and four rounds of a shuffle that can be undone make the text of it: no two places hold one text, none is missing, and
the shuffle run backwards says where any text stands. The walker opens in every room the volume at the same place,
where most of SOUGHT is found in it, copies that page, writes down how far it got, and goes on. A line inlaid in the
floor is the way he took. After SPAN rooms the eye goes after him, which cannot be seen, since the rooms are alike.

EDIT THESE FIRST
  SOUGHT, PHRASE: the word the walker looks for, and the words whose one address is worked out, in the symbols below.
  START, PLACE: the room he sets out from, and in each the wall, 1 or 2 since the cut leaves those two standing, the
    shelf from the floor and the volume that he opens.
  STAY, GO, SPAN: the seconds he reads in a room and walks to the next, and the rooms he crosses before the eye follows.
  LEAF, PAGE: how thick a leaf of paper is and how wide and high a page, in metres. The library is as large as they say.
  LUMENS, EXPOSURE, DUSK: the light of a lamp, how bright it is seen, and what the distance turns to.
"""

from functools import cache
from hashlib import shake_256
from itertools import pairwise
from math import atan, cos, hypot, log10, pi, radians, sin, tau

import numpy as np

from sigil import Gradient, Graphics, Path, color, fills, paths, shapes, sketch, solids, use_time
from sigil.curves import curve, tube
from sigil.elements import Tree, box, canvas, column, rule, text
from sigil.geometry import Transform
from sigil.signals import computed
from sigil.text import PlacedGlyph
from sigil.world import (Mesh, camera, cuboid, cylinder, group, instances, material, model, plane, point_light, scene,
                         sphere, texture)

WIDTH, HEIGHT = 1600, 1300
SOUGHT, PHRASE = "babel", "la biblioteca de babel"
START, PLACE = 1941, (2, 4, 20)
STAY, GO, SPAN = 9.0, 5.0, 4

LEAF, PAGE = 0.0002, (0.235, 0.315)
LUMENS, EXPOSURE, FLAME = 220, 420, "#ffdca8"
DUSK = "#0b1211"

OAK, DARK, BRASS, WORN_BRASS, WASH = "#7d5f3c", "#3b2a1b", "#6d5a38", "#e6bd6c", "#5f2119"
CALF = ["#a5713c", "#96632f", "#b07f49", "#8a5629", "#a06a3a", "#7b4a26", "#b98d57", "#6d4023", "#5b3a26", "#94673c"]
LABELS = ["#6e1f18", "#1f1a17", "#6e1f18", "#2c3b2c", "#3a2416"]
INK, RED = "#26283f", "#a8321f"

BOOK = "Baskerville, Georgia, serif"
HAND = "Bradley Hand, Noteworthy, cursive"

# What the tale counts.

SIDES, FREE, SHELVES, BOOKS = 6, 2, 5, 32
PAGES, LINES, COLUMNS = 410, 40, 80
SYMBOLS = " abcdefghijlmnoprstuvyz,."
LETTERS = PAGES * LINES * COLUMNS
ROOMFUL = (SIDES - FREE) * SHELVES * BOOKS

# What follows for a builder, in metres. A book is its leaves and two boards; a shelf is thirty-two of them; a side of
# the room is a shelf, its two uprights and what the shelves of the next walls take of the corners.

THICK = PAGES / 2 * LEAF + 0.008
RUN, UPRIGHT, BOARD, PLINTH = BOOKS * THICK * 1.012, 0.034, 0.028, 0.06
FACE, DEEP = RUN + 2 * UPRIGHT, PAGE[0] + 0.045
SIDE = FACE + 2 * DEEP / 3**0.5
REACH = SIDE * 3**0.5 / 2                                    # from the middle of a room to a side
RISE = BOARD + PAGE[1] + 0.006 + 0.024                       # from shelf to shelf: a board, a book, and a finger's room
HIGH = PLINTH + SHELVES * RISE
FLOOR = 0.27
STOREY = HIGH + FLOOR
WELL = REACH - DEEP - 0.62                                   # a man's breadth is left to walk in, and the well has the rest
RIM = WELL * 2 / 3**0.5
RAIL, PERSON = 0.42, 1.70
DOOR, CLOSET, STAIR, GLASS = 0.42, 0.62, 0.62, 0.9           # half the breadth of the hall, and what stands along it
HALL = CLOSET + 2 * STAIR + GLASS + 0.26
PITCH = 2 * REACH + HALL
TREADS = 13                                                  # one turn of the stair to a storey, so that every hall is alike
LAMPS = np.array([(-1.24, HIGH - 0.27, 0.0), (1.24, HIGH - 0.27, 0.0)])

# What the shelf carries, and how far its board gives: a beam on two ends under an even load, and twice that after years.

HEAVY = PAGES / 2 * PAGE[0] * PAGE[1] * LEAF * 800 + 0.45
LOAD = BOOKS * HEAVY
SAG = 2 * 5 * (LOAD * 9.81 / RUN) * RUN**4 / (384 * 10e9 * DEEP * BOARD**3 / 12)

CUT = 1.36                                                   # the section passes here through a room, and at DOOR in a hall
SIXTHS = np.radians(np.arange(0, 360, 60))
CORNERS = np.column_stack([np.cos(SIXTHS), np.sin(SIXTHS)])  # across the row, and along it
FAR_WALLS, NEAR_WALLS = np.radians([120, 60]), np.radians([300, 240])

# The eye, whose frame is drawn larger than the sheet so that what it looks straight at need not be in the middle.
EYE, TURN = np.array([3.4, 1.62, 2.6]), radians(45)
FOCAL, AXIS, FOOT = 820, (520, 420), 876


# The numbering: from a place to a text, and from a text to its place.


def number_of(room, wall, shelf, volume):
    """The one number of a book, from the room, counted from 0, and the rest counted from 1."""
    return ((room * (SIDES - FREE) + wall - 1) * SHELVES + shelf - 1) * BOOKS + volume - 1


def stream(half, turn):
    """As many symbols as half a book holds, which nobody could tell from chance, made of the other half."""
    drawn = shake_256(bytes([turn]) + half.tobytes()).digest(LETTERS // 2)
    return np.frombuffer(drawn, np.uint8) % len(SYMBOLS)


def text_of(number):
    """The text of a book: its number in base twenty-five, each half shuffled by the other four times over."""
    digits = np.zeros(LETTERS, np.uint8)
    for index in range(LETTERS):
        if not number:
            break
        number, digits[index] = divmod(number, len(SYMBOLS))
    one, other = digits[:LETTERS // 2], digits[LETTERS // 2:]
    for turn in range(4):
        one, other = other, (one + stream(other, turn)) % len(SYMBOLS)
    return np.concatenate([one, other])


def digits_of(written):
    """The number of a text, as its digits in base twenty-five from the least: the same shuffle, undone."""
    one, other = written[:LETTERS // 2], written[LETTERS // 2:]
    for turn in reversed(range(4)):
        one, other = (other + len(SYMBOLS) - stream(one, turn)) % len(SYMBOLS), one
    return np.concatenate([one, other])


def address_of(words):
    """Where the book stands that says these words on its first line and nothing more: the room, as the first figures of
    its number and how many it has, then the wall, the shelf and the volume."""
    written = np.zeros(LETTERS, np.uint8)
    written[:len(words)] = [SYMBOLS.index(letter) for letter in words]
    digits = digits_of(written).astype(int)
    powers = [1]
    while (power := powers[-1] * len(SYMBOLS) % ROOMFUL) not in powers:
        powers.append(power)
    first = powers.index(power)                              # from here on the powers go round
    turning = np.resize(powers[first:], LETTERS - first)
    within = int((digits * np.concatenate([powers[:first], turning])).sum() % ROOMFUL)
    top = int(np.flatnonzero(digits)[-1])
    leading = sum(int(digits[top - index]) / len(SYMBOLS)**index for index in range(12))
    size = log10(leading) + top * log10(len(SYMBOLS)) - log10(ROOMFUL)
    wall, rest = divmod(within, SHELVES * BOOKS)
    return 10**(size % 1), int(size), wall + 1, rest // BOOKS + 1, rest % BOOKS + 1


@cache
def opened(room):
    """What the walker finds in a room: the page, its lines, and how many letters of the word stand where in it."""
    symbols = np.frombuffer(SYMBOLS.encode(), np.uint8)
    book = symbols[text_of(number_of(room, *PLACE))].tobytes().decode()
    for matched in range(len(SOUGHT), 0, -1):
        if (at := book.find(SOUGHT[:matched])) >= 0:
            break
    page, place = divmod(at, LINES * COLUMNS)
    leaf = book[page * LINES * COLUMNS:(page + 1) * LINES * COLUMNS]
    return page + 1, [leaf[line * COLUMNS:(line + 1) * COLUMNS] for line in range(LINES)], matched, divmod(place, COLUMNS)


# The search in time.


def story(time):
    """The room he is in, how long he has been there, and how far on his way to the next he is, from 0 to 1."""
    room, since = divmod(time + 1e-6, STAY + GO)
    return int(room), since, min(max((since - STAY) / GO, 0), 1)


SPOT = -0.98, -0.6                                           # where he stands to read, across and along
WAY = [SPOT, (-0.6, -1.22), (-0.05, -1.62), (0, -REACH - 0.4), (0, -PITCH + REACH + 0.4), (-0.05, -PITCH + 1.62),
       (-0.6, -PITCH + 1.22), (-1.06, -PITCH + 0.42), (-1.08, -PITCH - 0.25), (SPOT[0], SPOT[1] - PITCH)]
STEPS = np.array([hypot(b[0] - a[0], b[1] - a[1]) for a, b in pairwise(WAY)])


def walked(share):
    """Where he is on the way from room to room, and which way he goes."""
    gone = share * STEPS.sum()
    index = min(int(np.searchsorted(np.cumsum(STEPS), gone)), len(STEPS) - 1)
    (x, z), (next_x, next_z) = WAY[index], WAY[index + 1]
    part = (gone - STEPS[:index].sum()) / STEPS[index]
    return x + part * (next_x - x), z + part * (next_z - z), np.arctan2(next_x - x, next_z - z)


# The parts of a room. In a place of its own a room has x across the row, z along it and y up from its floor.


def hexagon(radius):
    return Path.polygon(CORNERS * radius)


def against(turn, out=0.0, along=0.0, up=0.0):
    """Places before the walls whose fronts are turned so, ``out`` from the wall, and the rotation of what stands there."""
    turn, out, along, up = np.broadcast_arrays(turn, out, along, up)
    away = REACH - out
    places = np.stack([along * np.cos(turn) - away * np.sin(turn), up, -along * np.sin(turn) - away * np.cos(turn)], -1)
    return places.reshape(-1, 3), np.stack([0 * turn, turn, 0 * turn], -1).reshape(-1, 3)


def in_rooms(cells, body, places=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1), **said):
    """One body at the same places of every room."""
    places = np.asarray(places, float).reshape(-1, 3)
    turned, sized = (np.broadcast_to(each, places.shape) for each in (rotation, scale))
    return instances(body, (cells[:, None] + places).reshape(-1, 3), rotation=np.tile(turned, (len(cells), 1)),
                     scale=np.tile(sized, (len(cells), 1)), **said)


def lux(places, facing):
    """What the two lamps of a room give a surface at a place: candela over the square of the distance, by the slant."""
    total = 0
    for lamp in LAMPS:
        toward = lamp - places
        far = np.linalg.norm(toward, axis=-1)
        total = total + LUMENS / (4 * pi) * np.clip((toward * facing).sum(-1) / far, 0, None) / far**2
    return total


def grain(width, height, shade=1.0, upright=False):
    """Sawn timber: a grain that runs across, or up in a board that stands, over a slow change of tone."""
    pen = Graphics(width, height)
    pen.no_stroke()
    fine, broad = (fills.turbulence("#00000000", (0, 0, 0, dark * shade), type="fractalNoise", num_octaves=4, seed=4,
                                    base_frequency=(across, along) if upright else (along, across))
                   for dark, across, along in ((0.5, 0.16, 0.004), (0.36, 0.02, 0.003)))
    for paint in ("white", fine, broad):
        pen.fill(paint)
        pen.rect(0, 0, width, height)
    return pen


def floorboards(left, right, near, far, way, density=300):
    """Boards along the row, nailed to joists, bare where he and all before him went from door to door."""
    chance = np.random.default_rng(int(1000 * (right - left)))
    pen = Graphics((right - left) * density, (far - near) * density)
    pen.scale(density)
    pen.translate(-left, -near)
    pen.no_stroke()
    edges = np.arange(left, right + 0.14, 0.14)
    joints = []
    for edge in edges:
        ends = np.arange(near - chance.uniform(0, 1.8), far + 1.8, 1.8)
        for start in ends:
            tone = chance.uniform(0.62, 1)
            pen.fill((tone * 0.62, tone * 0.45, tone * 0.29))
            pen.rect(edge, start, 0.14, 1.8)
            joints.append((edge, start, edge + 0.14, start))
        joints.append((edge, near, edge, far))
    with pen.layer(blur=0.07):
        pen.no_fill()
        pen.stroke_linejoin("round")
        for width, wear in ((0.52, 0.2), (0.36, 0.26), (0.2, 0.24)):
            pen.stroke((0.93, 0.83, 0.66, wear))
            pen.stroke_width(width)
            for route in way:
                pen.path(Path.polygon(route, closed=False))
    pen.stroke("#150d06")
    pen.stroke_width(0.006)
    pen.lines(np.array(joints))
    pen.no_stroke()
    nails = np.array([(edge + side, along) for edge in edges for side in (0.025, 0.115) for along in np.arange(near + 0.2, far, 0.6)])
    pen.instances(Path.circle(0, 0, 0.0045), nails, fill=np.tile((0.07, 0.05, 0.04, 0.9), (len(nails), 1)))
    pen.fill(fills.turbulence("#00000000", "#00000060", type="fractalNoise", base_frequency=(0.16 * density / 4, 0.004 * density),
                              num_octaves=3))
    pen.rect(left, near, right - left, far - near)
    return pen


# A wall of books.


def sag(along):
    """How far a board has given at a place along it, as a beam on two ends does."""
    share = np.clip(np.asarray(along) / RUN + 0.5, 0, 1)
    return SAG * 3.2 * (share - 2 * share**3 + share**4)


VOLUMES = (np.arange(BOOKS) + 0.5) * RUN / BOOKS - RUN / 2
SHELF_TOPS = PLINTH + np.arange(SHELVES) * RISE + BOARD
CORDS = np.linspace(0.17, 0.86, 5)                           # how far up the back each cord is


def lettered(seed):
    """What is lettered on the backs of a wall, two lines to a book. It tells nothing of what is inside."""
    chance = np.random.default_rng(seed + 1000)
    return ["".join(chance.choice(list(SYMBOLS[1:23]), chance.integers(3, 6))).upper() for _ in range(2 * SHELVES * BOOKS)]


def backs(turn, seed):
    """A wall as it is seen from the front, book by book: the leather, its cords, its fillets and its label."""
    chance = np.random.default_rng(seed)
    scale = 1000
    pen = Graphics(FACE * scale, HIGH * scale)
    pen.clear("#130c07")
    pen.translate(FACE / 2 * scale, HIGH * scale)
    pen.scale(scale, scale)
    pen.no_stroke()
    shelf, volume = (each.ravel() for each in np.mgrid[:SHELVES, :BOOKS])
    x, foot = VOLUMES[volume], SHELF_TOPS[shelf]
    count, wide, tall = len(x), RUN / BOOKS * 0.965, PAGE[1] + 0.006
    unit = Path.rect(-0.5, -0.5, 1, 1)

    def strips(up, height, paint, across=0.0, width=wide):
        pen.instances(unit, np.column_stack([x + across, -(foot + up)]), scale=np.column_stack(np.broadcast_arrays(np.full(count, width), height)),
                      fill=np.clip(paint, 0, 1))

    # Leather fades by what light has reached it, and rubs where hands take hold of it: at the shelves they reach first.
    places, _ = against(turn, DEEP, x, foot + tall / 2)
    facing = np.array([sin(turn), 0, cos(turn)])
    light = lux(places, facing)
    faded = np.clip(light / 45, 0, 1)[:, None] * 0.62
    handled = np.exp(-((foot + 0.15 - 1.2) / 0.55)**2)
    skin = np.array([color.rgba(shade)[:3] for shade in CALF])[chance.integers(len(CALF), size=count)]
    skin = skin * chance.uniform(0.7, 1.05, (count, 1))
    skin = skin * (1 - faded) + np.array([0.80, 0.62, 0.40]) * faded
    strips(tall / 2, tall, skin)
    for up, amount in ((0.012, 0.7), (tall - 0.012, 1.0)):
        rubbed = (chance.uniform(0.15, 0.8, count) * (0.35 + 0.65 * handled) * amount)[:, None]
        strips(up, 0.022, np.hstack([np.tile((0.86, 0.72, 0.52), (count, 1)), rubbed]))
        strips(up, 0.006, np.hstack([np.tile((0.93, 0.82, 0.63), (count, 1)), rubbed]))
    panel = (CORDS[-1] + CORDS[-2]) / 2 * tall
    label = np.array([color.rgba(shade)[:3] for shade in LABELS])[chance.integers(len(LABELS), size=count)]
    strips(panel, (CORDS[1] - CORDS[0]) * tall - 0.016, label, width=wide * 0.96)
    for up in CORDS:
        rub = chance.uniform(0.1, 0.55, (count, 1)) * (0.4 + 0.6 * handled[:, None])
        strips(up * tall - 0.008, 0.005, np.tile((0.05, 0.03, 0.01, 0.55), (count, 1)))
        strips(up * tall + 0.001, 0.007, np.hstack([np.tile((0.93, 0.78, 0.55), (count, 1)), rub]))
        for side in (-0.014, 0.014):
            strips(up * tall + side, 0.0016, np.hstack([np.tile((0.93, 0.76, 0.40), (count, 1)), chance.uniform(0.15, 0.85, (count, 1))]))
    for side in (-1, 1):                                     # the joint, where the board of the book turns on its back
        strips(tall / 2, tall, np.tile((0.06, 0.03, 0.01, 0.42), (count, 1)), side * wide * 0.44, wide * 0.09)
    pen.fill("#ecc777")
    pen.text_align("center", "middle")
    for index, letters in enumerate(lettered(seed)):
        book, line = divmod(index, 2)
        pen.text(letters, x[book], -(foot[book] + panel + 0.0105 - 0.021 * line), font_family=BOOK, font_size=0.0165, font_weight=700)
    pen.fill(fills.turbulence("#00000000", "#1a0c0470", type="fractalNoise", base_frequency=(0.09, 0.012), num_octaves=4, seed=seed))
    pen.rect(-FACE / 2, -HIGH, FACE, HIGH)
    # What is seen of the boards and uprights where a far wall is no more than this drawing.
    pen.fill("#4a3522")
    for up in PLINTH + np.arange(SHELVES) * RISE:
        pen.rect(-FACE / 2, -up - BOARD, FACE, BOARD)
    pen.rect(-FACE / 2, -PLINTH, FACE, PLINTH)
    for side in (-FACE / 2, FACE / 2 - UPRIGHT):
        pen.rect(side, -HIGH, UPRIGHT, HIGH)
    return pen


def on_the_wall(points, faces):
    """A mesh that wears the drawing of a wall where it stands before it; the board it stands on has given."""
    points = np.asarray(points, float)
    worn = np.column_stack([points[:, 0] / FACE + 0.5, 1 - points[:, 1] / HIGH])
    points = points - np.column_stack([0 * points[:, 0], sag(points[:, 0]), 0 * points[:, 0]])
    return Mesh.triangles(points.tolist(), np.asarray(faces).ravel().tolist(), uvs=worn.tolist())


def bound(shelves, volumes, seed=5):
    """The rounded backs of some books, with the cords standing out under the leather."""
    chance = np.random.default_rng(seed)
    tall = PAGE[1] + 0.006
    ups, raised = [tall, tall - 0.004], [-0.003, 0.0]
    for up in reversed(CORDS * tall):
        ups += [up + 0.007, up + 0.003, up - 0.003, up - 0.007]
        raised += [0, 0.004, 0.004, 0]
    ups, raised = np.array([*ups, 0.004, 0]), np.array([*raised, 0, -0.003])
    across = np.linspace(-1, 1, 7)
    round_back = 0.013 * np.sqrt(1 - 0.92 * across**2)
    rows, columns = len(ups), len(across)
    corner = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
    faces = np.stack([corner, corner + columns, corner + 1, corner + 1, corner + columns, corner + columns + 1], -1)
    points, every = [], []
    for shelf in shelves:
        for volume in volumes:
            pushed = DEEP - 0.034 + chance.uniform(-0.006, 0.006)
            sheet = np.empty((rows, columns, 3))
            sheet[..., 0] = VOLUMES[volume] + across * RUN / BOOKS * 0.482
            sheet[..., 1] = SHELF_TOPS[shelf] + ups[:, None]
            sheet[..., 2] = pushed + round_back + raised[:, None]
            every.append(faces + len(points) * rows * columns)
            points.append(sheet.reshape(-1, 3))
    return on_the_wall(np.concatenate(points), np.concatenate(every))


def bookcases(cells, turns, drawn, whole):
    """The walls of books of some rooms. Close to the eye they are joinery and bindings; far off, the drawing of them."""
    if not whole:
        return [in_rooms(cells, plane(FACE, HIGH, material=skin), *against(turn, DEEP - 0.02, 0, HIGH / 2))
                for turn, skin in zip(turns, drawn)]
    oak = material(OAK, roughness=0.72, specular=0.5, color_texture=grain(1024, 128))
    upright = material(OAK, roughness=0.72, specular=0.5, color_texture=grain(64, 1024, upright=True))
    turns = np.asarray(turns)
    along = np.linspace(-RUN / 2, RUN / 2, 25)
    top = np.column_stack([along, sag(along)])
    board = model(solids.extrude(Path.polygon([*top, *(top + (0, BOARD))[::-1]]), DEEP), material=oak)
    ups = PLINTH + BOARD + np.arange(SHELVES) * RISE
    blocks = np.array([(x, up + PAGE[1] / 2 - float(sag(x)), 0) for up in SHELF_TOPS for x in VOLUMES])
    paper = cuboid(THICK * 0.8, PAGE[1] - 0.004, PAGE[0] - 0.05, material=material("#8d7a58", roughness=0.95))
    parts = [
        in_rooms(cells, plane(FACE, HIGH, material=material("#1b110a", roughness=0.9)), *against(turns, 0.012, 0, HIGH / 2)),
        in_rooms(cells, board, *against(turns[:, None], DEEP / 2, 0, ups)),
        in_rooms(cells, cuboid(FACE, PLINTH, DEEP - 0.03, material=oak), *against(turns, DEEP / 2 - 0.015, 0, PLINTH / 2)),
        in_rooms(cells, cuboid(UPRIGHT, HIGH, DEEP + 0.006, material=upright),
                 *against(turns[:, None], DEEP / 2, np.array([-1, 1]) * (FACE - UPRIGHT) / 2, HIGH / 2)),
        # The post where two cases meet, in the corner of the room.
        in_rooms(cells, cuboid(0.1, HIGH, 0.06, material=oak),
                 *against(np.array([turns.mean()]), REACH - (SIDE - DEEP * 2 / 3**0.5) + 0.02, 0, HIGH / 2)),
        in_rooms(cells, paper, *against(turns[:, None], DEEP / 2 + 0.005, blocks[:, 0], blocks[:, 1])),
    ]
    return parts


# People.


def tailored(rings, folds=0, around=40):
    """A garment from its measures: the height, half the breadth and half the depth of a ring, and how far forward it is."""
    angles = np.linspace(0, tau, around + 1)
    points = []
    for index, (up, wide, deep, forward) in enumerate(rings):
        fold = 1 + folds * (index / len(rings))**3 * np.cos(7 * angles + 0.8 * np.sin(3 * angles))
        points.append(np.column_stack([wide * np.sin(angles) * fold, np.full(around + 1, up), forward + deep * np.cos(angles) * fold]))
    return Mesh.grid(np.array(points).tolist())


def limb(*stations, around=12):
    """A sleeve or a leg from joint to joint: a place and a radius each."""
    places = np.array([place for place, _ in stations], float)
    ways = np.gradient(places, axis=0)
    ways /= np.linalg.norm(ways, axis=1, keepdims=True)
    side = np.cross(ways, (0.12, 0.2, 1.0))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    other = np.cross(ways, side)
    angles = np.linspace(0, tau, around + 1)[:, None, None]
    radii = np.array([radius for _, radius in stations])[:, None]
    points = places + radii * (np.cos(angles) * side + np.sin(angles) * other)
    return Mesh.grid(points.transpose(1, 0, 2)[::-1].tolist())


def person(coat, stride=None, reads=True, bowed=0.12, **placing):
    """A librarian: the long dust coat of a clerk over dark trousers, and a book open in both hands or none."""
    cloth, trousers = material(coat, roughness=0.95), material("#1f1d1c", roughness=0.95)
    skin, hair = material("#a87d58", roughness=0.75), material("#1d1712", roughness=0.8)
    body = model(tailored([(1.475, 0.05, 0.052, -0.008), (1.44, 0.075, 0.062, -0.01), (1.405, 0.15, 0.078, -0.012),
                           (1.36, 0.198, 0.095, -0.01), (1.28, 0.2, 0.112, 0.0), (1.15, 0.184, 0.12, 0.008), (1.02, 0.172, 0.112, 0.006),
                           (0.9, 0.182, 0.12, 0.0), (0.76, 0.196, 0.134, 0.0), (0.6, 0.208, 0.158, 0.0), (0.46, 0.218, 0.178, 0.0)], folds=0.07),
                 material=material(coat, roughness=0.95, double_sided=True))
    hands = [(side * 0.105, 1.1, 0.33) for side in (-1, 1)] if reads else [(side * 0.23, 0.8, 0.06) for side in (-1, 1)]
    elbows = [(side * 0.255, 1.08, 0.06) for side in (-1, 1)] if reads else [(side * 0.25, 1.1, -0.02) for side in (-1, 1)]
    arms = [model(limb(((side * 0.11, 1.39, -0.01), 0.046), ((side * 0.178, 1.35, -0.008), 0.066), ((side * 0.218, 1.27, 0), 0.062),
                       (elbow, 0.052), (hand, 0.04)), material=cloth) for side, elbow, hand in zip((-1, 1), elbows, hands, strict=True)]
    fists = [sphere(0.036, position=(x, y, z + 0.025), scale=(0.85, 0.8, 1.2), material=skin) for x, y, z in hands]
    swing = (lambda side: 0.0) if stride is None else (lambda side: computed(lambda: side * 0.28 * stride()))
    legs = [group(model(limb(((0, 0.02, 0), 0.075), ((0, -0.4, 0.012), 0.058), ((0, -0.8, 0), 0.046)), material=trousers),
                  cuboid(0.085, 0.07, 0.25, radius=0.03, position=(0, -0.835, 0.055), material=material("#15110e", roughness=0.5)),
                  position=(side * 0.085, 0.87, 0), rotation=(swing(side), 0, 0)) for side in (-1, 1)]
    skull = [(0.235, 0.012, 0.016, -0.006), (0.226, 0.044, 0.056, -0.006), (0.2, 0.066, 0.083, -0.006), (0.165, 0.075, 0.095, -0.004),
             (0.13, 0.074, 0.095, 0.0), (0.095, 0.07, 0.089, 0.004), (0.06, 0.063, 0.078, 0.012), (0.03, 0.052, 0.062, 0.02),
             (0.008, 0.034, 0.042, 0.03), (0.0, 0.01, 0.012, 0.034)]
    head = group(model(limb(((0, -0.09, -0.012), 0.05), ((0, 0.05, -0.004), 0.045)), material=skin),
                 model(tailored(skull), material=skin),
                 model(tailored([(up * 1.03, wide * 1.12, deep * 1.09, back) for up, wide, deep, back in skull[:6]]), position=(0, 0.05, 0.078),
                       rotation=(-0.75, 0, 0), material=hair),
                 cuboid(0.022, 0.05, 0.03, radius=0.01, position=(0, 0.1, 0.095), rotation=(-0.35, 0, 0), material=skin),
                 [sphere(0.022, position=(side * 0.076, 0.1, -0.008), scale=(0.35, 1.25, 0.8), material=skin) for side in (-1, 1)],
                 model(tailored([(-0.028, 0.054, 0.054, -0.014), (-0.075, 0.07, 0.066, -0.014)]),
                       material=material("#cfc6b0", roughness=0.9, double_sided=True)),
                 position=(0, 1.462, 0.01), rotation=(bowed * 2, 0, 0))
    held = []
    if reads:
        paper, leather = material("#e4d4a8", roughness=0.9), material("#6d4023", roughness=0.6)
        for side in (-1, 1):
            place, tilt = side * PAGE[0] / 2 * 0.97, (-0.75, 0, side * 0.22)
            held += [cuboid(PAGE[0], 0.018, PAGE[1], position=(place, 1.155, 0.4), rotation=tilt, material=paper),
                     cuboid(PAGE[0] + 0.012, 0.006, PAGE[1] + 0.012, position=(place, 1.139, 0.391), rotation=tilt, material=leather)]
    return group(body, arms, fists, legs, head, held, **placing)


# The building.


def visible_rooms():
    """The rooms the eye has before it: farther down the row it sees more floors, as far as the frame's edges let it."""
    rooms = []
    for along in range(10):
        deep = (EYE[0] + 1) * sin(TURN) + (EYE[2] + PITCH * along + REACH) * cos(TURN)
        above, below = deep * AXIS[1] / FOCAL + EYE[1], deep * (FOOT - AXIS[1]) / FOCAL - EYE[1]
        rooms += [(along, floor) for floor in range(-int(below // STOREY) - 1, int(above // STOREY) + 1)]
    return rooms


ROOMS = visible_rooms()


def places_of(rooms):
    """Where the middles of some rooms are, on their floors."""
    return np.array([(0, floor * STOREY, -PITCH * along) for along, floor in rooms], float)


def around_the_well():
    """The way from door to door, on either side of the well."""
    half = [(0, REACH), (-0.05, 1.62), (-0.6, 1.22), (-1.07, 0.4), (-1.07, -0.4), (-0.6, -1.22), (-0.05, -1.62), (0, -REACH)]
    return [half, [(-x, z) for x, z in half]]


def cut_floor(length, wash):
    """What a cut through a floor shows: the boards, the joists that carry them end on, and the laths of the ceiling."""
    scale = 260
    pen = Graphics(length * scale, FLOOR * scale)
    pen.scale(scale)
    pen.no_stroke()
    pen.fill(wash)
    pen.rect(0, 0, length, FLOOR)
    pen.fill(color.mix(wash, "#160806", 0.62))
    pen.rect(0, 0.032, length, FLOOR - 0.062)
    joists = np.arange(length / 2 % 0.36, length, 0.36)
    for middle in joists:
        pen.fill(wash)
        pen.rect(middle - 0.035, 0.032, 0.07, FLOOR - 0.062)
    pen.stroke(color.mix(wash, "#f0c9a0", 0.42))
    pen.stroke_width(0.0045)
    pen.lines(np.concatenate([[(0, 0.032, length, 0.032), (0, FLOOR - 0.03, length, FLOOR - 0.03)],
                              np.column_stack([joists - 0.035, 0 * joists + 0.032, joists + 0.035, 0 * joists + FLOOR - 0.03]),
                              np.column_stack([joists + 0.035, 0 * joists + 0.032, joists - 0.035, 0 * joists + FLOOR - 0.03])]))
    for side in (-0.035, 0.035):
        pen.lines(np.column_stack([joists + side, 0 * joists + 0.032, joists + side, 0 * joists + FLOOR - 0.03]))
    return pen


def cuts(cells, wash):
    """The floor where the section goes through it: along the well, up the two walls left out, and past the door."""
    half = (SIDE - CUT) * 3**0.5
    ends = np.array([(SIDE / 2, REACH), (CUT, half), (CUT, -half), (SIDE / 2, -REACH)])
    faces = [*pairwise(ends), (np.array([DOOR, -REACH]), np.array([DOOR, -REACH - HALL])),
             (np.array([-SIDE / 2, REACH]), ends[0]), (ends[-1], np.array([DOOR, -REACH]))]
    parts = []
    for start, end in faces:
        way = end - start
        length = float(np.hypot(*way))
        out = np.array([-way[1], way[0]]) / length * 0.004
        middle = (start + end) / 2 + out
        parts.append(in_rooms(cells, plane(length, FLOOR, material=material(unlit=True, color_texture=texture(cut_floor(length, wash), density=1))),
                              [(middle[0], -FLOOR / 2, middle[1])], (0, float(np.arctan2(way[0], way[1])) - pi / 2, 0)))
    return parts


def shell(cells, whole=False):
    """Floors, ceilings, the free sides, the curb and the rail of the well. What the section cuts is washed red."""
    side = SIDE if whole else CUT
    outline = hexagon(SIDE) if whole else paths.intersect(hexagon(SIDE), Path.rect(-9, -9, 9 + CUT, 18))
    slab = paths.subtract(outline, hexagon(RIM))
    boards = material(roughness=0.62, specular=0.6, color_texture=texture(floorboards(-SIDE, side, -REACH, REACH, around_the_well()), density=1))
    plaster = material("#8f7c5c", roughness=0.95, color_texture=grain(512, 512, 0.5))
    wash, panel = material(WASH, unlit=True), material("#6b5236", roughness=0.8, color_texture=grain(256, 512, upright=True))
    dull, bright = material(BRASS, metallic=0.75, roughness=0.55), material(WORN_BRASS, metallic=0.9, roughness=0.24)
    down, flat = (0, -FLOOR / 2, 0), (-pi / 2, 0, 0)
    curb = solids.extrude(paths.subtract(hexagon(RIM + 0.1), hexagon(RIM)), FLOOR + 0.02)
    turns = SIXTHS
    passed = np.isin(np.round(np.degrees(turns)), (60, 120))   # the way goes by on that side, and coats rub the brass there

    def bars(which, metal, heights):
        places, turned = against(turns[which][:, None], REACH - WELL - 0.045, 0, np.array(heights))
        return in_rooms(cells, cuboid(RIM + 0.05, 0.03, 0.045, radius=0.012, material=metal), places, turned)

    corners = [(x * (RIM + 0.05), RAIL / 2, z * (RIM + 0.05)) for x, z in CORNERS]
    between, _ = against(turns[:, None], REACH - WELL - 0.045, np.array([-0.25, 0, 0.25]) * RIM, RAIL / 2)
    ends = [(-(DOOR + SIDE / 2) / 2, HIGH / 2, turn * (REACH + 0.05)) for turn in (-1, 1)]
    parts = [
        in_rooms(cells, model(solids.extrude(slab, FLOOR, parts="front"), material=boards), down, flat),
        in_rooms(cells, model(solids.extrude(slab, FLOOR, parts="back"), material=plaster), down, flat),
        in_rooms(cells, model(solids.extrude(outline, FLOOR, parts="sides"), material=wash), down, flat),
        in_rooms(cells, model(curb, material=material("#5b4027", roughness=0.6, color_texture=grain(512, 128))), down, flat),
        bars(~passed, dull, (RAIL,)), bars(passed, bright, (RAIL,)),
        bars(np.ones(6, bool), dull, (0.21,)),
        in_rooms(cells, cylinder(0.02, RAIL, material=dull), corners),
        in_rooms(cells, cylinder(0.009, RAIL, material=dull), between),
        in_rooms(cells, cuboid(SIDE / 2 - DOOR, HIGH, 0.1, material=panel), ends),
        in_rooms(cells, cuboid(0.012, HIGH, 0.1, material=wash), [(-DOOR + 0.004, HIGH / 2, z) for _, _, z in ends]) if not whole else [],
    ]
    if whole:
        parts.append(in_rooms(cells, cuboid(SIDE / 2 - DOOR, HIGH, 0.1, material=panel), [(-x, y, z) for x, y, z in ends]))
    return parts


def lamps(cells, lit, shadows=()):
    """The two round lamps of each room on their cords. A lamp far down the row is seen and lights nothing that is. One that
    casts no shadow would shine through the floors, so its light is given an end within its own room."""
    globe = sphere(0.062, material=material("black", emissive=FLAME, emissive_strength=2.3 / EXPOSURE))
    return [in_rooms(cells, globe, LAMPS), in_rooms(cells, cylinder(0.004, 0.22, material=material("#1c1712")), LAMPS + (0, 0.16, 0)),
            in_rooms(cells, cylinder(0.013, 0.03, material=material(WORN_BRASS, metallic=0.9, roughness=0.35)), LAMPS + (0, 0.068, 0)),
            [point_light(tuple(cell + lamp), color=FLAME, intensity=LUMENS, range=4.2 if index in shadows else 2.9, shadows=index in shadows)
             for index, cell in enumerate(lit) for lamp in LAMPS]]


def halls(cells, close):
    """The halls after some rooms: the closet to sleep in, the stair and the wall of the mirror, in the order he passes them."""
    middle, hall = -REACH - HALL / 2, np.array([0, 0, -REACH - HALL / 2])
    panel = material("#c4b088", roughness=0.9, color_texture=grain(256, 512, 0.35, upright=True))
    boards = material(roughness=0.65, specular=0.6, color_texture=floorboards(-1.75, DOOR, 0, HALL, [[(0, 0), (0, HALL)]]))
    plaster = material("#8f7c5c", roughness=0.95)
    shaft = (-DOOR - STAIR, CLOSET + 0.1 + STAIR)            # the middle of the stair, along the hall from its beginning
    outline = Path.rect(-1.75, 0, 1.75 + DOOR, HALL)
    slab = paths.subtract(outline, Path.circle(shaft[0], shaft[1], STAIR + 0.01))
    down, flat = hall + (0, -FLOOR / 2, -HALL / 2), (-pi / 2, 0, 0)

    stair_z = -REACH - HALL + shaft[1]
    index = np.arange(TREADS)
    angles = index * tau / TREADS
    tread = solids.extrude(shapes.sector(start=0, end=tau / TREADS + 0.09, inner_radius=0.03, radius=STAIR - 0.03), 0.035)
    iron = material("#2b2823", metallic=0.6, roughness=0.5)
    out = STAIR - 0.05
    turning = np.linspace(0, tau, 25)
    winding = curve(np.column_stack([out * np.cos(turning), turning / tau * STOREY + 0.86, -out * np.sin(turning)]).tolist())
    at_stair = np.array([shaft[0], 0, stair_z])
    parts = [
        in_rooms(cells, model(solids.extrude(slab, FLOOR, parts="front"), material=boards), down, flat),
        in_rooms(cells, model(solids.extrude(slab, FLOOR, parts="back"), material=plaster), down, flat),
        in_rooms(cells, model(solids.extrude(slab, FLOOR, parts="sides"), material=panel), down, flat),
        in_rooms(cells, cuboid(0.05, HIGH + FLOOR, HALL, material=panel), [(-1.74, HIGH / 2, middle)]),
        in_rooms(cells, cuboid(1.32, HIGH, 0.05, material=panel),
                 [(-DOOR - 0.66, HIGH / 2, -REACH - HALL + place) for place in (0.03, CLOSET + 0.07, CLOSET + 2 * STAIR + 0.13)]),
        in_rooms(cells, cylinder(0.045, STOREY, material=iron), [at_stair + (0, HIGH / 2, 0)]),
        in_rooms(cells, model(tread, material=material("#8a6a44", roughness=0.7, color_texture=grain(256, 256))),
                 at_stair + np.column_stack([0 * angles, (index + 1) * STOREY / TREADS - 0.018, 0 * angles]),
                 np.column_stack([0 * angles - pi / 2, angles, 0 * angles])),
    ]
    if close:
        parts += [
            in_rooms(cells, cylinder(0.008, 0.86, material=iron),
                     at_stair + np.column_stack([out * np.cos(angles + 0.2), (index + 1) * STOREY / TREADS + 0.43, -out * np.sin(angles + 0.2)])),
            in_rooms(cells, model(tube(winding, 0.017, radial_segments=8, segments=3),
                                  material=material(WORN_BRASS, metallic=0.9, roughness=0.26)), [at_stair]),
        ]
    return parts


def inlay(time):
    """The way he took, let into the floor strip by strip as he goes: it comes in with him from the rooms before."""
    before = [(x, z + PITCH) for x, z in WAY[4:-1]]
    line = np.array(before + [(x, z - PITCH * room) for room in range(SPAN) for x, z in WAY[:-1]] + [(WAY[0][0], WAY[0][1] - PITCH * SPAN)])
    starts, ways = line[:-1], np.diff(line, axis=0)
    lengths = np.hypot(*ways.T)
    laid = np.cumsum(lengths) - lengths
    whole = sum(STEPS[4:])

    @computed
    def gone():
        room, _, share = story(time())
        return round(whole + (room % SPAN + share) * STEPS.sum(), 3)

    def shares():
        return np.clip((gone() - laid) / lengths, 0, 1)

    def places():
        middle = starts + ways * shares()[:, None] / 2
        return np.column_stack([middle[:, 0], np.full(len(middle), 0.004), middle[:, 1]])

    return instances(cuboid(0.028, 0.006, 1, material=material("#b5432c", roughness=0.5, emissive="#b5432c", emissive_strength=0.12 / EXPOSURE)),
                     computed(places), rotation=np.column_stack([0 * lengths, np.arctan2(ways[:, 0], ways[:, 1]), 0 * lengths]),
                     scale=computed(lambda: np.column_stack([0 * lengths + 1, 0 * lengths + 1, np.maximum(shares() * (lengths + 0.02), 1e-4)])))


CHANCE = np.random.default_rng(7).uniform(size=(6, 12))


def falling(time, depth=5 * STOREY):
    """Where each loose leaf is: down a well for ever, from side to side as paper goes."""
    start, speed, across, along, sway, room = CHANCE
    swing = 0.16 * np.sin((1.6 + sway) * time + tau * start)
    return np.stack([1.0 * across - 0.5 + swing, 2.5 * STOREY - (depth * start + (0.5 + 0.5 * speed) * time) % depth,
                     along * 0.9 - 0.45 - PITCH * np.floor(3 * room**1.6)], -1)


def tumbling(time):
    start, speed, across, along, sway, _ = CHANCE
    return np.stack([1.2 * np.sin((1.6 + sway) * time + tau * start + 1), tau * across + 0.9 * time * (along - 0.5),
                     1.5 * np.sin(speed * time + tau * along)], -1)


def walker(time):
    """The man himself: he stands and reads with the volume in his hands, puts it back, and walks with none."""
    @computed
    def at():
        room, _, share = story(time())
        x, z, heading = walked(share)
        going = 0 < share < 1
        return x, z - PITCH * (room % SPAN), heading if going else -0.45, sin(share * STEPS.sum() / 0.72 * pi), going

    return group(group(person("#6f7680"), visible=computed(lambda: not at()[4])),
                 group(person("#6f7680", stride=computed(lambda: at()[3]), reads=False, bowed=0.06), visible=computed(lambda: at()[4])),
                 position=computed(lambda: (at()[0], 0, at()[1])), rotation=computed(lambda: (0, at()[2], 0)))


# The mirror. A scene mirrors no bodies in a surface of its own, so what the glass shows is a second scene, seen by an eye
# as far behind the glass as the first is before it, and each point of the glass wears what that eye sees through it.

PANE_X, PANE_Z, PANE_Y, PANE_HIGH = -DOOR + 0.02, -REACH - HALL + GLASS / 2 + 0.06, 1.0, 1.55


def framed():
    """The four laths round the glass, by twos, and where they go in a room."""
    wood = material("#4c3520", roughness=0.5)
    return [(cuboid(0.03, PANE_HIGH + 0.08, 0.04, material=wood), [(PANE_X, PANE_Y, PANE_Z + side * GLASS / 2) for side in (-1, 1)]),
            (cuboid(0.03, 0.04, GLASS, material=wood), [(PANE_X, PANE_Y + side * (PANE_HIGH / 2 + 0.02), PANE_Z) for side in (-1, 1)])]


def mirror(time):
    """The glass he passes, silvered and eaten by damp at its edges."""
    behind = np.array([2 * PANE_X - EYE[0], EYE[1], EYE[2]])
    middle = np.array([PANE_X, PANE_Y, PANE_Z])
    forward = (middle - behind) / np.linalg.norm(middle - behind)
    right = np.cross(forward, (0, 1, 0))
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    sheet = [[(PANE_X, PANE_Y + PANE_HIGH * (0.5 - row / 16), PANE_Z + (GLASS - 0.08) * (0.5 - column / 12)) for column in range(13)]
             for row in range(17)]
    seen = np.array(sheet) - behind
    across, high, deep = seen @ right, seen @ up, seen @ forward
    size = 1.04 * max(np.abs(high / deep).max(), np.abs(across / deep).max())
    worn = np.stack([across / deep / size / 2 + 0.5, 0.5 - high / deep / size / 2], -1)
    flat = Mesh.grid(sheet)
    glass = Mesh.triangles(flat.measures[0], flat.measures[3], uvs=worn.reshape(-1, 2).tolist())

    here = places_of([(0, 0), (1, 0), (2, 0)])
    skins = [material(color_texture=texture(backs(turn, 90 + index), density=0.35), roughness=0.55) for index, turn in enumerate(NEAR_WALLS)]
    beyond = Tree(400, 400)
    hall = [(0, -FLOOR / 2, -REACH - HALL / 2), (0, HIGH + FLOOR / 2, -REACH - HALL / 2)]
    panel, plaster = material(DARK, roughness=0.8), material("#8f7c5c", roughness=0.95)
    latrine = -REACH - HALL + CLOSET / 2 + 0.05
    beyond.render(box(scene(
        shell(here, whole=True), bookcases(here, NEAR_WALLS, skins, whole=False), lamps(here, here[:2]),
        in_rooms(here, cuboid(2 * DOOR, FLOOR, HALL, material=plaster), hall),
        in_rooms(here, cuboid(0.05, HIGH, HALL - CLOSET - 0.1, material=panel), [(DOOR + 0.03, HIGH / 2, -REACH - (HALL - CLOSET - 0.1) / 2)]),
        in_rooms(here, cuboid(0.6, HIGH, 0.05, material=panel), [(DOOR + 0.33, HIGH / 2, latrine + side * CLOSET / 2) for side in (-1, 1)]),
        walker(time),
        camera(tuple(behind), tuple(middle), fov=2 * atan(size), near=0.5),
        ambient_intensity=230 / EXPOSURE, ambient_color="#e8d3a6", exposure=EXPOSURE, tonemap="aces", background=DUSK,
        width=400, height=400, samples=4)))
    spots = Graphics(200, 360)
    spots.no_stroke()
    chance = np.random.default_rng(3)
    edge = chance.beta(0.22, 0.22, (700, 2)) * (200, 360)    # damp comes in from the edge and eats the silver there
    spots.instances(Path.circle(0, 0, 1), edge, scale=0.4 + 2.4 * chance.uniform(size=700)**3, fill=np.tile((0.05, 0.045, 0.035, 0.5), (700, 1)))
    return [
        model(glass, material=material("#cdd6c8", unlit=True, color_texture=beyond)),
        plane(GLASS - 0.08, PANE_HIGH, position=(PANE_X + 0.002, PANE_Y, PANE_Z), rotation=(0, pi / 2, 0),
              material=material(unlit=True, alpha_mode="blend", color_texture=texture(spots, density=1))),
        [in_rooms(here[:1], body, places) for body, places in framed()],
    ]


def library(time):
    close = [(along, floor) for along, floor in ROOMS if along < 2]
    distant = [each for each in ROOMS if each not in close]
    near, far, every = places_of(close), places_of(distant), places_of(ROOMS)
    skins = [[material(color_texture=texture(backs(turn, 10 * wall + variant), density=0.8), roughness=0.5, specular=0.6)
              for wall, turn in enumerate(FAR_WALLS)] for variant in range(2)]
    all_books = bound(range(SHELVES), range(BOOKS))
    walls = []
    for variant in range(2):                                 # two drawings of each wall, laid by turns
        some, others = (np.array([place for place, (along, floor) in zip(places, rooms, strict=True)
                                  if (along + floor) % 2 == variant and (along, floor) != (0, 0)])
                        for places, rooms in ((near, close), (far, distant)))
        walls += [in_rooms(some, model(all_books, material=skin), *against(turn)) for turn, skin in zip(FAR_WALLS, skins[variant], strict=True)]
        walls.append(bookcases(others, FAR_WALLS, skins[variant], whole=False))

    # In his own room one volume of a wall comes and goes: it is out while he reads, and the one beside it leans into the gap.
    home, shelf, volume = places_of([(0, 0)]), PLACE[1] - 1, PLACE[2] - 1
    beside_it = [volume + 1] if volume + 1 < BOOKS else []
    turn, skin = FAR_WALLS[PLACE[0] - 1], skins[0][PLACE[0] - 1]
    out = computed(lambda: story(time())[0] % SPAN == 0 and story(time())[2] == 0)
    walls += [in_rooms(home, model(all_books, material=skins[0][2 - PLACE[0]]), *against(FAR_WALLS[2 - PLACE[0]])),
              in_rooms(home, model(bound([each for each in range(SHELVES) if each != shelf], range(BOOKS)), material=skin), *against(turn)),
              in_rooms(home, model(bound([shelf], [each for each in range(BOOKS) if each not in (volume, *beside_it)]), material=skin),
                       *against(turn))]
    loose = [group(model(bound([shelf], [volume]), material=skin), visible=computed(lambda: not out()))]
    for each in beside_it:
        foot = np.array([VOLUMES[each] + THICK / 2, SHELF_TOPS[shelf] - float(sag(VOLUMES[each])), 0])
        loose.append(group(model(bound([shelf], [each]), position=tuple(-foot), material=skin), position=tuple(foot),
                           rotation=(0, 0, computed(lambda: 0.15 if out() else 0.0))))
    walls.append(group(loose, position=tuple(against(turn)[0][0]), rotation=(0, float(turn), 0)))

    # Dust in the air. A scene has no fog of its own, so a veil of the dark stands across the row twice to a room.
    last = max(along for along, _ in ROOMS)
    veil = material((*color.rgba(DUSK)[:3], 0.13), unlit=True, alpha_mode="blend")
    dust = [plane(60, 60, position=(8, 0, -PITCH * along - part), material=veil) for along in range(1, last + 1) for part in (0.0, PITCH / 2)]
    leaves = instances(plane(PAGE[0], PAGE[1], material=material("#e0cfa0", roughness=0.9, double_sided=True)),
                       computed(lambda: falling(time())), rotation=computed(lambda: tumbling(time())))
    # The mirrors of the other halls are too far off to look into: each wears the wall that stands before it.
    halls_beyond = every[[index for index, each in enumerate(ROOMS) if each != (0, 0)]]
    worn = material("#7d7358", unlit=True, color_texture=texture(backs(NEAR_WALLS[0], 90), density=0.35))
    glass = [in_rooms(halls_beyond, plane(GLASS - 0.08, PANE_HIGH, material=worn), [(PANE_X, PANE_Y, PANE_Z)], (0, pi / 2, 0)),
             [in_rooms(halls_beyond, body, places) for body, places in framed()]]
    lit = [each for each in ROOMS if each[0] < 5]
    people = [
        person("#5d6157", reads=False, bowed=0.3, position=(-DOOR - 0.2, 0, -REACH - 0.47), rotation=(-0.05, pi / 2, 0)),
        person("#7d7468", position=(-1.0, STOREY, 0.45 - PITCH), rotation=(0, 1.9, 0)),
        person("#5b6874", position=(-0.96, -STOREY, -0.62), rotation=(0, -0.6, 0)),
        person("#6b6458", reads=False, position=(0.02, STOREY, -PITCH * 2 + REACH + 0.6), rotation=(0, 0.1, 0)),
        person("#64707c", position=(-1.0, -STOREY, -PITCH * 2 - 0.5), rotation=(0, -0.5, 0)),
        person("#74695a", position=(-1.05, 2 * STOREY, -PITCH * 3 + 0.3), rotation=(0, 1.2, 0)),
    ]
    forward = np.array([-sin(TURN), 0, -cos(TURN)])
    width, height = 2 * max(AXIS[0], WIDTH - AXIS[0]), 2 * max(AXIS[1], FOOT - AXIS[1])
    return scene(
        bookcases(near, FAR_WALLS, None, whole=True), walls, shell(every), halls(near, True), halls(far, False),
        lamps(every, places_of(lit), shadows=[lit.index((0, 0))]),
        cuts(near, WASH), cuts(far, "#43201a"), inlay(time), walker(time), people, leaves, glass, mirror(time), dust,
        camera(tuple(EYE), tuple(EYE + forward), fov=2 * atan(height / 2 / FOCAL)),
        ambient_intensity=230 / EXPOSURE, ambient_color="#e8d3a6", exposure=EXPOSURE, tonemap="aces", background=DUSK,
        position="absolute", left=AXIS[0] - width / 2, top=AXIS[1] - height / 2, width=width, height=height, samples=4), len(people) + 1


# The arithmetic of the numbering, and of the floor.

FIGURES = int(LETTERS * log10(len(SYMBOLS))) + 1             # how many figures the count of all the books has
ROOM_FIGURES = int(LETTERS * log10(len(SYMBOLS)) - log10(ROOMFUL)) + 1
LAST_ROOM = pow(len(SYMBOLS), LETTERS, ROOMFUL)              # the rooms do not come out even, and one is not full


def joined(turn, limit=60):
    """The rooms of a walker who goes in by one free side and out by the other, so far round, until he is back."""
    x, z, heading, rooms = 0.0, 0.0, 0.0, []
    while len(rooms) < limit:
        rooms.append((x, z, heading))
        heading += pi - turn
        x, z = x + PITCH * sin(heading), z - PITCH * cos(heading)
        if hypot(x, z) < 1e-6:
            return rooms, True
    return rooms, False


def books_to_read(letters):
    """How many books are opened, one with another, until a word of so many letters is met."""
    return len(SYMBOLS)**letters / LETTERS


def grouped(number):
    """A whole number with its figures in threes, from ten thousand on."""
    return f"{number:.0f}" if number < 10000 else f"{number:,.0f}".replace(",", "\N{NO-BREAK SPACE}")


# The notebook: squared paper, one hand, and a pen that is dipped.

SQUARE = 8.4
LEFT, RIGHT, TOP = 38, 806, 874
COPIED = RIGHT + 7 * SQUARE, TOP + 7 * SQUARE                # where the first letter of a copied page goes


class Hand:
    """A pen in one man's hand. A letter leans and sits a little otherwise each time, and the ink is full after a dip and
    thins until the next."""

    def __init__(self, pen, seed):
        self.pen, self.chance, self.left, self.held = pen, np.random.default_rng(seed), 0, 1

    def shade(self, ink):
        if self.left <= 0:
            self.left = self.held = int(self.chance.integers(90, 170))
        self.left -= 1
        spent = 1 - self.left / self.held
        return color.with_alpha(ink, 1 - 0.55 * spent**1.6)

    def write(self, words, x, y, size=12.5, ink=INK, align="left"):
        layout = self.pen.text_layout(words, font_family=HAND, font_size=size)
        x -= {"left": 0, "center": layout.width / 2, "right": layout.width}[align]
        placed = []
        for glyph in layout.glyphs:
            lean, drop, large = self.chance.normal(0, (0.035, 0.02 * size, 0.03))
            where = Transform.translate(glyph.x, glyph.y + drop) @ Transform.rotate(lean) @ Transform.scale(1 + large)
            placed.append(PlacedGlyph(glyph.run, glyph.index, where, self.shade(ink)))
        self.pen.glyphs(layout, placed, x, y - layout.baseline)
        return x + layout.width

    def line(self, *points, ink=INK, width=1.0, slack=0.35):
        """A line drawn along a ruler that is not held quite still."""
        run = []
        for (x, y), (next_x, next_y) in pairwise(points):
            steps = max(int(hypot(next_x - x, next_y - y) / 14), 1)
            for step in range(steps):
                share = step / steps
                off_x, off_y = self.chance.normal(0, slack / 2, 2)
                run.append((x + (next_x - x) * share + off_x, y + (next_y - y) * share + off_y))
        run.append(points[-1])
        self.pen.no_fill()
        self.pen.stroke(ink)
        self.pen.stroke_width(width)
        self.pen.path(shapes.curve(run))
        self.pen.no_stroke()


def paper(pen):
    """The open book: the leaves under the two pages, the ruling, and the hollow where they are sewn."""
    pen.no_stroke()
    pen.fill("#14100b")
    pen.rect(0, TOP - 14, WIDTH, HEIGHT)
    for depth in range(9, -1, -1):
        pen.fill("#b3a27c" if depth % 2 else "#ded0ab")
        pen.rect(LEFT - 1.6 * depth, TOP - 0.5 * depth, 2 * (RIGHT - 6 - LEFT) + 3.2 * depth, HEIGHT)
    middle = RIGHT - 6
    edges = LEFT, 2 * middle - LEFT
    pen.fill(Gradient.linear(edges[0], 0, edges[1], 0, [("#d3c398", 0), ("#e6d9b4", 0.03), ("#e8dcb8", 0.40), ("#d9caa1", 0.47), ("#9d8a62", 0.4985),
                                                       ("#5d4c31", 0.5), ("#c9b88d", 0.503), ("#efe4c3", 0.53), ("#e6d9b4", 0.96), ("#cdbc8f", 1)]))
    pen.rect(edges[0], TOP, edges[1] - edges[0], HEIGHT)
    pen.fill(fills.turbulence("#6b4a1800", "#6b4a182e", type="fractalNoise", base_frequency=(0.012, 0.016), num_octaves=5, seed=8))
    pen.rect(edges[0], TOP, edges[1] - edges[0], HEIGHT)
    down = np.arange(TOP + SQUARE, HEIGHT, SQUARE)
    for start, end, first in ((edges[0], middle - 3, edges[0]), (middle + 6, edges[1], COPIED[0] - 7 * SQUARE)):
        across = np.arange(first + SQUARE, end, SQUARE)
        pen.stroke("#5f86a03c")
        pen.stroke_width(0.6)
        pen.lines(np.concatenate([np.column_stack([0 * down + start, down, 0 * down + end, down]),
                                  np.column_stack([across, 0 * across + TOP, across, 0 * across + HEIGHT])]))
    pen.stroke("#a8321f50")
    pen.line(COPIED[0] - SQUARE, TOP, COPIED[0] - SQUARE, HEIGHT)
    pen.no_stroke()
    pen.fill("#6a5836")
    for y in (TOP + 70, TOP + 190, TOP + 310):               # the thread shows where it passes through the fold
        pen.rect(middle - 0.8, y, 1.6, 34)


def floor_plan(pen, x, y, width, height):
    """A floor cut at the height of the chest: what is built is black. Answers how many rooms are drawn whole or in part."""
    hand = Hand(pen, 4)
    unit = width / (4.25 * PITCH)
    beside = 1.75 + SIDE + 0.12                              # from row to row, so that a room fills the corner by a hall
    pen.no_stroke()
    rooms = [(row, place) for row in range(-3, 4) for place in range(-4, 5)
             if abs(row * beside) < height / unit / 2 + SIDE and abs((place + row % 2 / 2) * PITCH) < width / unit / 2 + REACH]
    turned = CORNERS[:, ::-1]                                # the rows run across the page
    cut = Path()
    for row, place in rooms:
        across, down = (place + row % 2 / 2) * PITCH, row * beside
        parts = [Path.polygon(turned * (SIDE - 0.05)), Path.rect(REACH - 0.2, -DOOR, HALL + 0.4, 2 * DOOR),
                 Path.rect(REACH + 0.06, -1.7, CLOSET, 1.22),
                 Path.circle(REACH + CLOSET + 0.1 + STAIR, -DOOR - STAIR, STAIR), Path.rect(REACH + HALL - CLOSET - 0.06, DOOR + 0.06, CLOSET, 0.6),
                 Path.rect(REACH + HALL - CLOSET / 2 - 0.26, 0, 0.4, DOOR + 0.2),
                 Path.rect(REACH + 0.17, -DOOR - 0.2, 0.4, 0.3), Path.rect(REACH + CLOSET + 0.4, -DOOR - 0.3, 0.8, 0.4)]
        for part in parts:
            cut.extend(part.transformed([1, 0, 0, 1, across, down]))
    with pen.state():
        pen.translate(x + width / 2, y + height / 2)
        pen.scale(unit)
        with pen.layer(clip=Path.rect(-width / unit / 2, -height / unit / 2, width / unit, height / unit)):
            pen.fill(INK)
            pen.rect(-width, -height, 2 * width, 2 * height)
            pen.fill("#e6dab6")
            pen.path(cut)
            books, wells, stairs = [], [], []
            for row, place in rooms:
                at = np.array([(place + row % 2 / 2) * PITCH, row * beside])
                for turn in SIXTHS[[1, 2, 4, 5]]:
                    way, out = np.array([-sin(turn), cos(turn)]), np.array([cos(turn), sin(turn)])
                    foot = at + out * (REACH - 0.05)
                    along = VOLUMES[::2, None] * way
                    books.append(np.hstack([foot + along, foot + along - out * PAGE[0]]))
                wells.append(at)
                middle = at + (REACH + CLOSET + 0.1 + STAIR, -DOOR - STAIR)
                spokes = np.arange(TREADS) * tau / TREADS
                stairs.append(np.hstack([np.tile(middle, (TREADS, 1)), middle + STAIR * np.column_stack([np.cos(spokes), np.sin(spokes)])]))
            pen.stroke(INK)
            pen.stroke_width(0.05)
            pen.lines(np.concatenate(books))
            pen.stroke_width(0.03)
            pen.lines(np.concatenate(stairs))
            pen.stroke("#7fa6b8")
            pen.stroke_width(0.12)
            pen.lines([(at[0] - PANE_Z - GLASS / 2, at[1] - DOOR, at[0] - PANE_Z + GLASS / 2, at[1] - DOOR) for at in wells])
            pen.stroke(INK)
            pen.stroke_width(0.03)
            for at in wells:
                pen.fill("#b9a67c")
                pen.polygon(turned * RIM + at)
            pen.no_stroke()
            pen.fill("#c8842a")
            for at in wells:
                for lamp in LAMPS:
                    pen.circle(at[0], at[1] + lamp[0], 0.11)
            pen.no_fill()
            pen.stroke(RED)
            pen.stroke_width(0.13)
            pen.stroke_linejoin("round")
            line = [(-z + PITCH * room, across) for room in range(-4, 5) for across, z in WAY[:-1]]
            pen.path(shapes.rounded(Path.polygon(line, closed=False), 0.3))
            # Where the picture over the notebook is cut: beside the well in a room, along the way in a hall.
            section = [(point, across) for room in range(-3, 4) for point, across in
                       ((room * PITCH - REACH, DOOR), (room * PITCH - REACH, CUT), (room * PITCH + REACH, CUT), (room * PITCH + REACH, DOOR))]
            pen.stroke_width(0.07)
            pen.stroke_dasharray((0.42, 0.16, 0.08, 0.16))
            pen.path(Path.polygon(section, closed=False))
            pen.stroke_dasharray(None)
            pen.no_stroke()
    hand.line((x, y), (x + width, y), (x + width, y + height), (x, y + height), (x, y), width=0.9)
    return len(rooms)


def three_ways(pen, x, y, width):
    """The three ways two free sides can lie, each walked by the program from room to room."""
    hand = Hand(pen, 6)
    for index, (turn, name) in enumerate(((pi / 3, "side by side"), (2 * pi / 3, "one wall between"), (pi, "opposite"))):
        rooms, back = joined(turn)
        shown = rooms if back else rooms[:4]
        spots = np.array([(across, along) for across, along, _ in shown])
        middle, unit = (spots.max(0) + spots.min(0)) / 2, {3: 5.2, 6: 3.7}.get(len(rooms), 4.6)
        with pen.state():
            pen.translate(x + width * (index + 0.5) / 3, y + 34)
            if not back:
                pen.rotate(pi / 2)
            for across, along, heading in shown:
                with pen.state():
                    pen.translate((across - middle[0]) * unit, (along - middle[1]) * unit)
                    pen.rotate(heading)
                    corners = CORNERS * SIDE * unit
                    # He came in from below, and goes out by the side so far round from it.
                    pen.stroke(INK)
                    pen.stroke_width(1.6)
                    out = np.array([sin(pi - turn), -cos(pi - turn)])
                    for start, end in zip(range(6), (1, 2, 3, 4, 5, 0)):
                        side = (corners[start] + corners[end]) / 2 / (REACH * unit)
                        if side @ (0, 1) < 0.9 and side @ out < 0.9:
                            pen.line(*corners[start], *corners[end])
                    pen.stroke(RED)
                    pen.stroke_width(0.9)
                    pen.line(0, PITCH / 2 * unit, 0, 0)
                    pen.line(0, 0, *(out * PITCH / 2 * unit))
                    pen.no_stroke()
        hand.write(name, x + width * (index + 0.5) / 3, y + 86, 11.5, align="center")
        told = f"back after {len(rooms)} rooms" if back else f"not back in {len(rooms)}, goes on"
        hand.write(told, x + width * (index + 0.5) / 3, y + 100, 11.5, RED, "center")


def one_shelf(pen, x, y, width):
    """The shelf he opens in every room, measured: its books with what is lettered on them, and the board as it hangs."""
    hand = Hand(pen, 9)
    unit = width / FACE
    base = y + (PAGE[1] + 0.02) * unit
    left = x + UPRIGHT * unit
    names = lettered(10 * (PLACE[0] - 1))[2 * BOOKS * (PLACE[1] - 1):]
    chance = np.random.default_rng(3)
    for index in range(BOOKS):
        taken = index == PLACE[2] - 1
        start, wide = left + index * RUN / BOOKS * unit, RUN / BOOKS * unit
        low, tall = base + float(sag(VOLUMES[index])) * unit, PAGE[1] * unit
        ink = RED if taken else INK
        pen.stroke(color.with_alpha(ink, 1.0 if taken else chance.uniform(0.55, 0.95)))
        pen.stroke_width(1.1 if taken else 0.7)
        pen.rect(start + 0.4, low - tall, wide - 0.8, tall)
        for up in CORDS:
            pen.line(start + 0.6, low - up * tall, start + wide - 0.6, low - up * tall)
        pen.no_stroke()
        with pen.state():
            pen.translate(start + wide / 2 + 2.6, low - 0.2 * tall)
            pen.rotate(-pi / 2)
            hand.write(names[2 * index].lower(), 0, 0, 8.2, ink)
    board = [(x + (UPRIGHT + share * RUN) * unit, base + 1 + float(sag((share - 0.5) * RUN)) * unit) for share in np.linspace(0, 1, 16)]
    hand.line(*board, width=1.3)
    hand.line(*[(across, down + BOARD * unit) for across, down in board], width=1.0)
    for side in (x, x + (FACE - UPRIGHT) * unit):
        hand.line((side, y - 4), (side, base + 8), width=1)
        hand.line((side + UPRIGHT * unit, y - 4), (side + UPRIGHT * unit, base + 8), width=1)
    return base + BOARD * unit


def studies(pen):
    """The left page: what he has measured and worked out."""
    hand = Hand(pen, 1)
    x, y = LEFT + 2 * SQUARE, TOP + 3 * SQUARE
    hand.write("Cuaderno del viajero", x, y, 21)
    y += 2 * SQUARE
    shown = floor_plan(pen, x, y, 45 * SQUARE, 25 * SQUARE)
    base = y + 25 * SQUARE + 14
    hand.write(f"A floor, {shown} rooms in part. Red: my way, and where the view is cut.", x, base, 12.5)
    hand.write("The next rows touch mine, but no door leads to them.", x, base + 15, 12.5)
    three_ways(pen, x, base + 26, 45 * SQUARE)

    x += 48 * SQUARE
    wide = 39 * SQUARE
    end = one_shelf(pen, x, y - 6, wide)
    wall, shelf, volume = PLACE
    hand.write(f"Shelf {shelf} of wall {wall}: {RUN:.2f} m of books, {LOAD:.0f} kg. It gives {SAG * 1000:.0f} mm.", x, end + 17, 12.5)
    leading, size, *place = address_of(PHRASE)
    rows = [
        ("in a book", f"{PAGES} pages × {LINES} lines × {COLUMNS} letters = {grouped(LETTERS)}"),
        ("in a room", f"{SIDES - FREE} walls × {SHELVES} × {BOOKS} = {ROOMFUL} books, {ROOMFUL * HEAVY / 1000:.2f} tonnes"),
        ("all the books", f"{len(SYMBOLS)} symbols, so {len(SYMBOLS)} to the power {grouped(LETTERS)}"),
        ("", f"a number of {grouped(FIGURES)} figures"),
        ("all the rooms", f"a number of {grouped(ROOM_FIGURES)} figures"),
        ("", f"and in one of them only {LAST_ROOM} books, not {ROOMFUL}"),
    ]
    y = end + 38
    for name, value in rows:
        hand.write(name, x, y, 12.5, RED)
        hand.write(value, x + 9 * SQUARE, y, 12.5)
        y += 2 * SQUARE
    y += 4
    hand.write("a word of", x, y, 12.5, RED)
    hand.write("is met, one time with another, in", x + 9 * SQUARE, y, 12.5)
    for letters in range(4, 9):
        y += 2 * SQUARE - 1.5
        books = books_to_read(letters)
        hand.write(f"{letters} letters", x, y, 12.5)
        told = f"{books:.1f} books" if books < 100 else f"{grouped(books)} books"
        hand.write(told + (f", all of {grouped(books / ROOMFUL)} rooms" if books > ROOMFUL else ""), x + 9 * SQUARE, y, 12.5)
    y += 2 * SQUARE + 4
    hand.write(f"The book that says only “{PHRASE}”:", x, y, 12.5, RED)
    after = hand.write(f"wall {place[0]}, shelf {place[1]}, volume {place[2]}, in room {leading:.6f} × 10", x, y + 2 * SQUARE, 12.5)
    hand.write(grouped(size), after + 1, y + 2 * SQUARE - 5, 8.5)


WRITING = 0.72                                               # the share of his stay in which he copies the page


def copied_page(time):
    """The right page: where he is, the page he found there a letter to a square, and how far the word got."""
    measure = Graphics(10, 10).text_layout(SYMBOLS[1:], font_family=HAND, font_size=11.5)
    marks = {SYMBOLS[1 + glyph.character]: (measure.outline(glyph), glyph.advance) for glyph in measure.glyphs}

    @computed
    def written():
        room, since, _ = story(time())
        count = min(max((since - 0.4) / (STAY * WRITING), 0), 1) * LINES * COLUMNS
        return room, int(count // 16) * 16, since > STAY * WRITING + 0.8

    @cache
    def laid(room):
        page, lines, _, _ = opened(START + room)
        leaf = "".join(lines)
        chance = np.random.default_rng(room + 30)
        spent = np.concatenate([np.linspace(0, 1, chance.integers(150, 260)) for _ in range(40)])[:len(leaf)]
        index = np.arange(len(leaf))
        letters = np.array(list(leaf))
        places = np.column_stack([COPIED[0] + (index % COLUMNS + 0.5) * SQUARE, COPIED[1] + (index // COLUMNS + 0.76) * SQUARE])
        places = places + chance.normal(0, (0.35, 0.3), places.shape)
        ink = np.column_stack([np.tile(color.rgba(INK)[:3], (len(leaf), 1)), 1 - 0.6 * spent**1.6])
        return [(marks[letter], index[letters == letter], places, chance.normal(0, 0.06, len(leaf)), chance.normal(0.97, 0.05, len(leaf)), ink)
                for letter in SYMBOLS[1:]]

    def draw(pen):
        room, count, judged = written()
        page, lines, matched, (line, place) = opened(START + room)
        hand = Hand(pen, room)
        wall, shelf, volume = PLACE
        x = hand.write(f"Room {grouped(START + room)}, wall {wall}, shelf {shelf}, volume {volume}", COPIED[0], TOP + 3 * SQUARE, 21)
        hand.write(f"page {page}", COPIED[0] + COLUMNS * SQUARE, TOP + 3 * SQUARE, 21, align="right")
        hand.write(f"I look for “{SOUGHT}”. What follows is the page as it stands, {LINES} lines of {COLUMNS}.",
                   COPIED[0], TOP + 5.6 * SQUARE, 12.5, RED)
        pen.no_stroke()
        for (mark, advance), index, places, lean, large, ink in laid(room):
            index = index[:np.searchsorted(index, count)]
            pen.instances(mark, places[index] - (advance / 2, 0), rotate=lean[index], scale=large[index], fill=ink[index])
        for number in range(5, LINES + 1, 5):
            if number * COLUMNS <= count:
                hand.write(str(number), COPIED[0] - 1.6 * SQUARE, COPIED[1] + (number - 0.2) * SQUARE, 10, align="right")
        if judged:
            x, y = COPIED[0] + place * SQUARE, COPIED[1] + (line + 1) * SQUARE
            for drop in (0.6, 1.9):
                hand.line((x - 2, y + drop), (x + matched * SQUARE + 2, y + drop), ink=RED, width=1.3)
            hand.line((COPIED[0] + COLUMNS * SQUARE + 6, y - 3), (COPIED[0] + COLUMNS * SQUARE + 26, y - 3), ink=RED, width=1.3)
        foot = COPIED[1] + (LINES + 1.7) * SQUARE
        x = hand.write("Till now: ", COPIED[0], foot, 12.5)
        for earlier in range(max(room - 5, 0), room + judged):
            page, _, matched, _ = opened(START + earlier)
            x = hand.write(f"{START + earlier} {SOUGHT[:matched]} p. {page}   ", x, foot, 12.5, RED if matched == len(SOUGHT) else INK)

    return canvas(draw, classes="whole")


# The words in the dark, and the room measured.


def measured_room(pen):
    """One wall of the room as a builder draws it, with a man before it, and how much light comes to each shelf."""
    unit, left, base = 104, 4, HIGH * 104 + 14
    pale, faint = "#cdb98e", "#8f7f5e"
    pen.no_fill()
    pen.stroke(faint)
    pen.stroke_width(0.7)
    pen.rect(left, base - HIGH * unit, FACE * unit, HIGH * unit)
    for up in SHELF_TOPS:
        pen.line(left, base - (up - BOARD) * unit, left + FACE * unit, base - (up - BOARD) * unit)
    x = left + (VOLUMES + FACE / 2) * unit
    for up in SHELF_TOPS:
        pen.lines(np.column_stack([x, 0 * x + base - up * unit, x, 0 * x + base - (up + PAGE[1]) * unit]))
    pen.stroke("#e0502f")
    pen.stroke_width(2)
    up = SHELF_TOPS[PLACE[1] - 1]
    pen.line(x[PLACE[2] - 1], base - up * unit, x[PLACE[2] - 1], base - (up + PAGE[1]) * unit)
    pen.no_stroke()
    man = Path.from_svg("M -8 0 L -7 -26 L -14 -28 L -13 -62 C -20 -66 -19 -76 -17 -86 C -15 -92 -7 -92 -4 -94 L -4 -97 C -9 -103 -7 -113 0 -113"
                        " C 7 -113 9 -103 4 -97 L 4 -94 C 7 -92 15 -92 17 -86 C 19 -76 20 -66 13 -62 L 14 -28 L 7 -26 L 8 0 L 1 0 L 0 -26 L -1 0 Z")
    pen.fill("#1a2320")
    pen.stroke(pale)
    pen.stroke_width(0.9)
    with pen.state():
        pen.translate(left + 0.42 * unit, base)
        pen.scale(PERSON * unit / 113)
        pen.path(man)
    pen.no_stroke()
    pen.fill(pale)
    pen.text_style(BOOK, 10.5)
    right = left + FACE * unit + 12
    turn = FAR_WALLS[1]
    for index, up in enumerate(SHELF_TOPS):
        places, _ = against(turn, DEEP, VOLUMES, up + PAGE[1] / 2)
        light = lux(places, np.array([sin(turn), 0, cos(turn)]))
        pen.text(f"{index + 1}", right, base - (up + 0.1) * unit)
        pen.text_align("right")
        pen.text(f"{light.min():.0f}–{light.max():.0f} lux", right + 80, base - (up + 0.1) * unit)
        pen.text_align("left")
    pen.stroke(faint)
    end = left + FACE * unit
    pen.lines([(left, base + 9, end, base + 9), (left, base + 5, left, base + 13), (end, base + 5, end, base + 13)])
    pen.no_stroke()
    pen.text_align("center")
    pen.text(f"{FACE:.2f} m", left + FACE * unit / 2, base + 22)
    pen.text_align("left")
    pen.text(f"{HIGH:.2f} m high", right, base + 6)
    pen.text(f"a man {PERSON:.2f} m", right, base + 20)


STYLESHEET = [
    rule(":root", background=DUSK, color="#d8c5a0", font_family=BOOK, line_height=1),
    rule(".whole", position="absolute", inset=0),
    rule(".placed", position="absolute"),
    rule(".fact", font_size=13, line_height="17px", color="#b9a67f"),
    rule(".now", font_size=15, line_height="20px", color="#e5d4ac"),
]


def beside(time, people):
    """What stands in the dark at the end of the row: the name of the piece, what is counted in the picture, the room."""
    standing = len(ROOMS)

    def now():
        room, since, share = story(time())
        opened_books = room + (since > STAY * WRITING + 0.8)
        return (f"Room {grouped(START + room)}\n{(room + share) * STEPS.sum():.0f} m walked, {opened_books} book{'s' * (opened_books != 1)} read\n"
                f"“{SOUGHT}” is in one book of {books_to_read(len(SOUGHT)):.1f}")

    years = int(LETTERS * log10(len(SYMBOLS)) - log10(ROOMFUL) + log10((STAY + GO) / 31557600)) + 1
    return column(
        text("JORGE LUIS BORGES, 1941", font_size=11, letter_spacing=1.8),
        text("La Biblioteca", font_size=43, letter_spacing=-0.5, color="#e5d4ac", margin_top=16),
        text("de Babel", font_size=43, letter_spacing=-0.5, color="#c9a468", margin_top=2),
        text("Una galería es una medida.\nLa búsqueda no tiene término.", font_size=16, line_height="22px", color="#c4b590", margin_top=16),
        text(f"{standing} rooms stand in this view, with {grouped(standing * ROOMFUL)} books and {2 * standing} lamps. "
             f"At a man to every three rooms, as it once was, there would be {round(standing / 3)} people. "
             f"There\N{NO-BREAK SPACE}are\N{NO-BREAK SPACE}{people}.", classes="fact", margin_top=34),
        text(f"To cross every room once at his pace takes a number of years that has {grouped(years)} figures.", classes="fact", margin_top=10),
        text(computed(now), classes="now", margin_top=26),
        canvas(measured_room, width=262, height=HIGH * 104 + 40, margin_top=24),
        text(f"The two lamps give {LUMENS} lumens each. Shelves are now lit to 200 lux and a page to 500; at his place the page has "
             f"{float(lux(np.array([SPOT[0], 1.15, SPOT[1] + 0.35]), np.array([0, 1, 0]))):.0f}.", classes="fact", margin_top=8),
        classes="placed", left=1306, top=40, width=262)


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=8, tags=("Studies/Literature", "Diagrams/Architecture"))
def borges_library():
    time = use_time()
    seen, people = library(time)
    return box(seen, beside(time, people), canvas(paper, classes="whole"), canvas(studies, classes="whole"), copied_page(time), stylesheet=STYLESHEET)
