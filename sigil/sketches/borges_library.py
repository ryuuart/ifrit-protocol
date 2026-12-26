"""The Library of Babel, cut open along a row of its rooms, over the squared notebook of the man who walks it.

THE TALE COUNTS. A room has six sides: four are books from floor to ceiling and two stand free. (As first printed, in
1941, only one was free; from the printing of 1956 a second is, since a room with one door joins one other room and no
more.) A wall has five long shelves, a shelf thirty-two books of one format, a book 410 pages, a page forty lines of some
eighty letters, and there are twenty-five symbols: the space, the comma, the full stop and twenty-two letters. The shelves
are as high as the storey, and that is hardly more than a librarian. A rail that is very low goes round a wide well, and
the floors above and below it have no end. A free side gives on a narrow hall: a closet at either hand, one to sleep in
standing and one for the other need, a stair that winds up and down out of sight, and a mirror. Two round lamps to a
room, across from one another; what they give is too little and never stops. The people travel, look for a catalogue,
throw books down the wells, die, and are let fall there.

WHAT IT LEAVES A BUILDER. How large a room is: the shelf says it, so the size of a leaf is chosen here and all the rest
follows. How rooms join: where every hall leads from one free side of a room to the other of the next, whoever crosses
them turns by the same angle every time, so free sides that touch bring him back after three rooms and those with one
wall between after six. Only opposite sides go on, and that is what is built: rows side by side that never meet, each
with stairs of its own.

HOW THE REAL THINGS ARE MADE. An architect's section leaves out what stands before a plane and washes what the plane cuts
in red. This one is a single plane along the row, through every door and every well, so that the wells stand open from
storey to storey. A joiner houses fixed boards in uprights, and they give under a load as beams do, the more the longer
they have carried it. A binder sews on five cords, which stand out under the leather, and letters the second panel.
Leather fades where the lamps reach, is dark where they do not, and rubs at head and tail; a back that came off is made
new and plain. Brass is bright where coats pass and brown elsewhere; varnish goes where feet do. A clerk copies in squared
paper a letter to a square, and his pen runs dry and is dipped.

A BOOK IS ITS PLACE. Room, wall, shelf and volume are one number. Written in base twenty-five it is as long as a book,
and four rounds of a shuffle that can be undone make the text of it: no two places hold one text, none is missing, and
the shuffle run backwards says where any text stands. The walker opens in every room the volume at the same place, finds
where most of the word he looks for stands in it, copies that page, writes down how far it got, and goes on; when a word is
found whole he looks for the next. Strips of red wood let into the floor are the way he took. The eye goes after him from
room to room as one turns a page, and the people it meets there belong to their rooms, by number.

EDIT THESE FIRST
  SOUGHT, PHRASE: the words the walker looks for, one after another, and the words whose one address is worked out, in the
    symbols below: twenty-two small letters, of which k, q, w and x are none, the comma, the full stop and the space.
  START, PLACE: the room he sets out from, and in each the wall, 1 or 2 since the cut leaves those two standing, the
    shelf from the floor and the volume that he opens.
  STAY, GO, LOOK: the seconds he reads in a room, walks to the next, and stands before the mirror on his way.
  LEAF, PAGE: how thick a leaf of paper is and how wide and high a page, in metres. The library is as large as they say,
    and says so where a man could not stand in it or the plane would miss its wells.
  LUMENS, EXPOSURE, FLAME: the light of a lamp, how bright it is seen, and its colour.
"""

from functools import cache
from hashlib import shake_256
from itertools import pairwise
from math import atan, cos, exp, hypot, log10, pi, radians, sin, tau

import numpy as np

from sigil import Gradient, Graphics, Path, color, fills, paths, shapes, sketch, solids, use_time
from sigil.curves import curve, tube
from sigil.elements import Tree, box, canvas, column, rule, text
from sigil.geometry import Transform
from sigil.signals import computed
from sigil.text import PlacedGlyph
from sigil.world import (Mesh, camera, cuboid, cylinder, group, instances, material, model, plane, point_light, scene,
                         sphere, texture, torus)

WIDTH, HEIGHT = 1600, 1300
SOUGHT, PHRASE = ("babel", "orden", "libro"), "la biblioteca de babel"
START, PLACE = 1941, (2, 4, 20)
STAY, GO, LOOK = 9.0, 5.0, 1.4

LEAF, PAGE = 0.0002, (0.235, 0.315)
LUMENS, EXPOSURE, FLAME = 220, 520, "#ffdca8"
DUSK, AMBIENT = "#0b1211", 420                                # what lies past the row, and what the walls give back of the light

OAK, BRASS, WORN_BRASS, WASH = "#7d5f3c", "#6d5a38", "#e6bd6c", "#8a3b26"
CALF = ["#a5713c", "#96632f", "#b07f49", "#8a5629", "#a06a3a", "#7b4a26", "#b98d57", "#6d4023", "#5b3a26", "#94673c"]
OLD_CALF, STRAW, NEW_CALF = "#3a2114", "#dbb678", "#5f2c1b"
LABELS = ["#6e1f18", "#1f1a17", "#6e1f18", "#2c3b2c", "#3a2416"]
INK, RED = "#1f2138", "#a8321f"

BOOK = "Baskerville, Georgia, serif"
HAND = "Bradley Hand, Noteworthy, cursive"

# What the tale counts.

SIDES, FREE, SHELVES, BOOKS = 6, 2, 5, 32
PAGES, LINES, COLUMNS = 410, 40, 80
# The letters are those of Spanish less k and w, which are foreign to it, q and x, which others can write, and the n with a
# tilde: twenty-two, as many as the tale has.
SYMBOLS = " abcdefghijlmnoprstuvyz,."
LETTERS = PAGES * LINES * COLUMNS
ROOMFUL = (SIDES - FREE) * SHELVES * BOOKS

for words in (*SOUGHT, PHRASE):
    if strange := set(words) - set(SYMBOLS):
        raise ValueError(f"no book of this library holds {words!r}: {', '.join(sorted(strange))} is none of {SYMBOLS!r}")
if START < 1 or not all(1 <= chosen <= most for chosen, most in zip(PLACE, (2, SHELVES, BOOKS), strict=True)):
    raise ValueError(f"START {START} and PLACE {PLACE} name no book that he can open here: rooms count from 1, and a place is wall 1 or 2, "
                     f"since the cut takes the others away, shelf 1 to {SHELVES} and volume 1 to {BOOKS}")

# What follows for a builder, in metres. A book is its leaves and two boards; a shelf is thirty-two of them; a side of
# the room is a shelf, its two uprights and what the shelves of the next walls take of the corners.

THICK = PAGES / 2 * LEAF + 0.008
RUN, UPRIGHT, BOARD, PLINTH, CORNICE = BOOKS * THICK * 1.012, 0.034, 0.036, 0.055, 0.035
FACE, DEEP = RUN + 2 * UPRIGHT, PAGE[0] + 0.045
SIDE = FACE + 2 * DEEP / 3**0.5
REACH = SIDE * 3**0.5 / 2                                    # from the middle of a room to a side
RISE = BOARD + PAGE[1] + 0.006 + 0.024                       # from shelf to shelf: a board, a book, and a finger's room
HIGH = PLINTH + SHELVES * RISE + CORNICE
FLOOR = 0.2
STOREY = HIGH + FLOOR
WELL = REACH - DEEP - 0.62                                   # a man's breadth is left to walk in, and the well has the rest
RIM = WELL * 2 / 3**0.5
RAIL, PERSON = 0.42, 1.70
DOOR, CLOSET, STAIR, GLASS = 0.42, 0.62, 0.62, 0.9           # half the breadth of the hall, and what stands along it
HALL = CLOSET + 2 * STAIR + GLASS + 0.26
PITCH = 2 * REACH + HALL
TREADS = 13                                                  # one turn of the stair to a storey, so that every hall is alike
CUT = DOOR                                                   # the plane of the section, along the row through every door
GLOBE = 0.072
LAMPS = np.array([(0.15 * REACH, HIGH - 0.17, 0.63 * REACH), (-0.15 * REACH, HIGH - 0.17, -0.63 * REACH)])

if HIGH < PERSON + 0.1 or WELL < CUT + 0.1:
    raise ValueError(f"with a LEAF of {LEAF} and a PAGE of {PAGE} a room is {HIGH:.2f} m high and its well {2 * WELL:.2f} m wide: "
                     f"it wants {PERSON + 0.1:.2f} and {2 * CUT + 0.2:.2f}, so thicken the LEAF or raise the PAGE")

# What the shelf carries, and how far its boards give: a beam on two ends under an even load, and so many times that after
# years, for the boards of a wall are not of one age. The lowest is first.

HEAVY = PAGES / 2 * PAGE[0] * PAGE[1] * LEAF * 800 + 0.45
LOAD = BOOKS * HEAVY
GIVES = 5 * (LOAD * 9.81 / RUN) * RUN**4 / (384 * 10e9 * DEEP * BOARD**3 / 12)
AGES = np.array([1.2, 3.6, 1.3, 1.7, 1.1])

SIXTHS = np.radians(np.arange(0, 360, 60))
CORNERS = np.column_stack([np.cos(SIXTHS), np.sin(SIXTHS)])  # across the row, and along it
FAR_WALLS, NEAR_WALLS = np.radians([120, 60]), np.radians([300, 240])

# The eye, a little under the ceiling, so that it looks into the wells. Its frame is drawn larger than the sheet, so that
# what it looks straight at need not be in the middle.

EYE, TURN = np.array([3.3, 1.86, 2.25]), radians(42.5)
FOCAL, AXIS, FOOT = 770, (500, 268), 872
FORWARD, ACROSS = np.array([-sin(TURN), 0, -cos(TURN)]), np.array([cos(TURN), 0, -sin(TURN)])


def on_the_sheet(places):
    """Where places are seen on the sheet, and how deep."""
    away = np.asarray(places, float) - EYE
    deep = away @ FORWARD
    return AXIS[0] + FOCAL * (away @ ACROSS) / deep, AXIS[1] - FOCAL * away[..., 1] / deep, deep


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
    """What the walker finds in a room: the word he looks for there, the page, its lines, how many letters of the word stand
    where in it, and which word is next."""
    turn = 0 if room == START else opened(room - 1)[-1]
    word = SOUGHT[turn % len(SOUGHT)]
    symbols = np.frombuffer(SYMBOLS.encode(), np.uint8)
    book = symbols[text_of(number_of(room, *PLACE))].tobytes().decode()
    matched = next(count for count in range(len(word), 0, -1) if word[:count] in book)
    page, place = divmod(book.index(word[:matched]), LINES * COLUMNS)
    leaf = book[page * LINES * COLUMNS:(page + 1) * LINES * COLUMNS]
    lines = [leaf[line * COLUMNS:(line + 1) * COLUMNS] for line in range(LINES)]
    return word, page + 1, lines, matched, divmod(place, COLUMNS), turn + (matched == len(word))


# The way from the place where he reads in one room to that in the next: between the well and the books, through the hall.
# One rounded line is where he walks, what is let into the floor, where the varnish is gone, and what the plan shows.

RING = (WELL + 0.09 + REACH - DEEP) / 3**0.5                 # the corners of the ring that is left to walk in
WAY = [(-0.75 * RING, -0.75 * RING / 3**0.5), (-RING / 2, -RING * 3**0.5 / 2), (-0.09, -REACH - 0.12), (-0.09, -PITCH + REACH + 0.12),
       (-RING / 2, -PITCH + RING * 3**0.5 / 2), (-RING, -PITCH), (-0.75 * RING, -PITCH - 0.75 * RING / 3**0.5)]
HEADING = -0.68                                              # which way he faces while he reads: from the eye, to the shelf


def course(step=0.1):
    """The way as places at even steps along it."""
    run = np.array(shapes.rounded(Path.polygon(WAY, closed=False), 0.42).points(0.002))
    gone = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(run, axis=0).T))])
    even = np.linspace(0, gone[-1], round(gone[-1] / step) + 1)
    return np.column_stack([np.interp(even, gone, part) for part in run.T]), gone[-1]


COURSE, LONG = course()
PANE_X, PANE_Z, PANE_Y, PANE_HIGH, PANE_LEANS = -DOOR + 0.045, -REACH - HALL + GLASS / 2 + 0.06, 1.0, 1.6, 0.035
AT_GLASS = int(np.argmax(COURSE[:, 1] < PANE_Z - 0.2)) / (len(COURSE) - 1)


def story(time):
    """The room he is in counted from the first, how long he has been there, how far on his way to the next he is, from 0 to
    1, and what he does: read, walk, or look at himself."""
    room, since = divmod(time + 1e-6, STAY + GO + LOOK)
    walked, looks = since - STAY, GO * AT_GLASS
    if walked < 0:
        return int(room), since, 0.0, "read"
    if looks <= walked < looks + LOOK:
        return int(room), since, AT_GLASS, "look"
    return int(room), since, min((walked - LOOK * (walked >= looks)) / GO, 1), "walk"


def walked(share):
    """Where he is on the way from room to room, and which way he goes."""
    along = np.linspace(0, 1, len(COURSE))
    x, z = (np.interp(share, along, part) for part in COURSE.T)
    before, after = (np.array([np.interp(min(max(share + ahead, 0), 1), along, part) for part in COURSE.T]) for ahead in (-0.02, 0.02))
    return float(x), float(z), float(np.arctan2(*(after - before)))


# The parts of a room. In a place of its own a room has x across the row, z along it and y up from its floor.


def hexagon(radius):
    return Path.polygon(CORNERS * radius)


def kept(path):
    """What the plane of the section leaves of a shape on the floor."""
    return paths.intersect(path, Path.rect(-9, -9, 9 + CUT, 18))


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


def panelled(width):
    """A wall as joiners frame it: stiles and rails round three sunk panels, dark at the foot and greasy where hands go."""
    pen = Graphics(width * 300, HIGH * 300)
    pen.draw(grain(width * 300, HIGH * 300, upright=True))
    pen.scale(300)
    stile, tops = min(0.1, width / 5), (0.09, 0.62, 1.12, HIGH - 0.09)
    for top, foot in pairwise(tops):
        left, right, foot = stile, width - stile, foot - 0.09
        pen.no_stroke()
        pen.fill("#00000038")
        pen.rect(left, top, right - left, foot - top)
        pen.stroke_width(0.012)
        pen.stroke("#000000a0")                              # the light is above: the upper edge of a sunk panel is in shade
        pen.lines([(left, top, right, top), (left, top, left, foot)])
        pen.stroke("#ffffff50")
        pen.lines([(left, foot, right, foot), (right, top, right, foot)])
    pen.no_stroke()
    pen.fill(Gradient.linear(0, HIGH - 0.35, 0, HIGH, [("#00000000", 0), ("#0000008c", 1)]))
    pen.rect(0, HIGH - 0.35, width, 0.35)
    pen.fill(Gradient.radial(width, HIGH - 1.05, 0.34, [("#00000070", 0), ("#00000000", 1)]))
    pen.rect(0, 0, width, HIGH)
    return pen


def boarded(width):
    """A partition of narrow boards, tongued and grooved, with a skirting."""
    pen = Graphics(width * 260, HIGH * 260)
    pen.draw(grain(width * 260, HIGH * 260, 0.4, upright=True))
    pen.scale(260)
    chance = np.random.default_rng(int(width * 100))
    pen.no_stroke()
    for left in np.arange(0, width, 0.092):
        pen.fill((0, 0, 0, chance.uniform(0, 0.16)))
        pen.rect(left, 0, 0.092, HIGH)
    pen.fill("#000000b0")
    pen.instances(Path.rect(0, 0, 0.004, HIGH), np.column_stack([np.arange(0, width, 0.092), 0 * np.arange(0, width, 0.092)]))
    pen.fill("#00000060")
    pen.rect(0, HIGH - 0.13, width, 0.13)
    pen.fill("#000000c0")
    pen.rect(0, HIGH - 0.136, width, 0.006)
    return pen


def floorboards(left, right, near, far, ways, foot=(), density=300):
    """Boards along the row, nailed to joists, in their colours and in how rough they are. Where he and all before him went
    from door to door the varnish is gone and the wood is grey; under the shelves, where no foot comes, it is dark and shines."""
    drawings = []
    for rough in (False, True):
        chance = np.random.default_rng(int(1000 * (right - left)))
        pen = Graphics((right - left) * density, (far - near) * density)
        pen.scale(density)
        pen.translate(-left, -near)
        pen.no_stroke()
        joints, edges = [], np.arange(left, right + 0.14, 0.14)
        for edge in edges:
            for start in np.arange(near - chance.uniform(0, 1.8), far + 1.8, 1.8):
                tone = chance.uniform(0.66, 1)
                pen.fill((0.3 + 0.08 * tone,) * 3 if rough else (tone * 0.47, tone * 0.32, tone * 0.19))
                pen.rect(edge, start, 0.14, 1.8)
                joints.append((edge, start, edge + 0.14, start))
            joints.append((edge, near, edge, far))
        # Feet do not all fall on one line, so what they take off thins to either side of it.
        pen.no_fill()
        pen.stroke_linejoin("round")
        for blur, width, wear in ((0.05, 0.46, 0.5), (0.03, 0.3, 0.55), (0.02, 0.15, 0.4)):
            with pen.layer(blur=blur):
                pen.stroke((0.96, 0.96, 0.96, wear) if rough else (0.8, 0.7, 0.56, wear))
                pen.stroke_width(width)
                for way in ways:
                    pen.path(Path.polygon(way, closed=False))
        # Dirt stays where no broom reaches: along the foot of the cases and of the curb.
        with pen.layer(blur=0.03):
            pen.stroke((0.75, 0.75, 0.75, 0.6) if rough else (0.05, 0.03, 0.02, 0.75))
            pen.stroke_width(0.09)
            for shape in foot:
                pen.path(shape)
        pen.stroke("#ffffff" if rough else "#120a05")
        pen.stroke_width(0.006)
        pen.lines(np.array(joints))
        pen.no_stroke()
        nails = np.array([(edge + side, along) for edge in edges for side in (0.025, 0.115) for along in np.arange(near + 0.2, far, 0.6)])
        pen.instances(Path.circle(0, 0, 0.0045), nails, fill=np.tile((0.07, 0.05, 0.04, 0.9), (len(nails), 1)))
        pen.fill(fills.turbulence("#00000000", "#00000058", type="fractalNoise",
                                  base_frequency=(0.16 * density / 4, 0.004 * density), num_octaves=3))
        pen.rect(left, near, right - left, far - near)
        drawings.append(texture(pen, density=1))
    return drawings


# A wall of books.


def sag(along, shelf):
    """How far the board of a shelf has given at a place along it, as a beam on two ends does."""
    share = np.clip(np.asarray(along) / RUN + 0.5, 0, 1)
    return GIVES * AGES[shelf] * 3.2 * (share - 2 * share**3 + share**4)


VOLUMES = (np.arange(BOOKS) + 0.5) * RUN / BOOKS - RUN / 2
SHELF_TOPS = PLINTH + np.arange(SHELVES) * RISE + BOARD
CORDS = np.linspace(0.17, 0.86, 5)                           # how far up the back each cord is
OUT = [{(1, 10), (3, 26), (4, 6)}, {(0, 21), (2, 5)}]        # what is out in the hands of readers, in either drawing of a wall
LEANS = 0.15                                                 # what the next volume does then


def lettered(room, wall):
    """What is lettered on the backs of a wall, two lines to a book. It tells nothing of what is inside."""
    chance = np.random.default_rng((room, wall))
    return ["".join(chance.choice(list(SYMBOLS[1:23]), chance.integers(3, 6))).upper() for _ in range(2 * SHELVES * BOOKS)]


def backs(pen, turn, seed, names):
    """A wall as it is seen from the front, book by book: the leather, its cords, its fillets and its label."""
    chance = np.random.default_rng(seed)
    scale = 1000
    pen.no_stroke()
    pen.fill("#130c07")
    pen.rect(0, 0, FACE * scale, HIGH * scale)
    pen.translate(FACE / 2 * scale, HIGH * scale)
    pen.scale(scale, scale)
    shelf, volume = (each.ravel() for each in np.mgrid[:SHELVES, :BOOKS])
    x, foot = VOLUMES[volume], SHELF_TOPS[shelf]
    count, wide, tall = len(x), RUN / BOOKS * 0.965, PAGE[1] + 0.006
    unit = Path.rect(-0.5, -0.5, 1, 1)

    def strips(up, height, paint, across=0.0, width=wide, some=slice(None)):
        size = np.column_stack(np.broadcast_arrays(np.full(count, width), height))
        pen.instances(unit, np.column_stack([x + across, -(foot + up)])[some], scale=size[some],
                      fill=np.clip(np.broadcast_to(paint, (count, np.shape(paint)[-1])), 0, 1)[some])

    def tint(shade):
        return np.array(color.rgba(shade)[:3])

    # Leather is straw where light has reached it for years and nearly black where none does, and it rubs where hands take
    # hold of it: at the shelves they reach first.
    places, _ = against(turn, DEEP, x, foot + tall / 2)
    light = lux(places, np.array([sin(turn), 0, cos(turn)]))[:, None]
    faded = np.clip((light - 6) / 34, 0, 1)**0.8 * chance.uniform(0.35, 1, (count, 1))
    dark = np.clip((9 - light) / 7, 0, 1) * chance.uniform(0.3, 0.9, (count, 1))
    handled = np.exp(-((foot + 0.15 - 1.2) / 0.5)**2)
    skin = np.array([tint(shade) for shade in CALF])[chance.integers(len(CALF), size=count)] * chance.uniform(0.7, 1.05, (count, 1))
    skin = skin * (1 - dark) + tint(OLD_CALF) * dark
    skin = skin * (1 - faded) + tint(STRAW) * faded
    fate = chance.uniform(size=count)
    mended, bare = fate < 0.035, (fate > 0.035) & (fate < 0.09)  # a back made new and plain, and a label that came off
    skin[mended] = tint(NEW_CALF) * chance.uniform(0.7, 1.1, (mended.sum(), 1))
    strips(tall / 2, tall, skin)
    for up, high, amount in ((0.016, 0.03, 0.8), (tall - 0.016, 0.032, 1.0)):
        rubbed = (chance.uniform(0.2, 0.95, count) * (0.3 + 0.7 * handled) * amount * ~mended)[:, None]
        strips(up, high, np.hstack([np.tile((0.80, 0.62, 0.40), (count, 1)), rubbed * 0.8]))
        strips(up, high / 3, np.hstack([np.tile((0.95, 0.85, 0.66), (count, 1)), rubbed]))
    panel, room = (CORDS[-1] + CORDS[-2]) / 2 * tall, (CORDS[1] - CORDS[0]) * tall - 0.016
    label = np.array([tint(shade) for shade in LABELS])[chance.integers(len(LABELS), size=count)]
    strips(panel, room, label, width=wide * 0.96, some=~mended & ~bare)
    strips(panel, room, skin * 0.62, width=wide * 0.96, some=bare)  # the leather under a label never saw the light
    for up in CORDS:
        rub = chance.uniform(0.1, 0.55, (count, 1)) * (0.4 + 0.6 * handled[:, None])
        strips(up * tall - 0.008, 0.005, (0.05, 0.03, 0.01, 0.6))
        strips(up * tall + 0.001, 0.007, np.hstack([np.tile((0.93, 0.78, 0.55), (count, 1)), rub]))
        for side in (-0.014, 0.014):
            strips(up * tall + side, 0.0016, np.hstack([np.tile((0.93, 0.76, 0.40), (count, 1)), chance.uniform(0.15, 0.85, (count, 1))]), some=~mended)
    for side in (-1, 1):                                     # the joint, where the board of the book turns on its back
        strips(tall / 2, tall, (0.06, 0.03, 0.01, 0.42), side * wide * 0.44, wide * 0.09)
    pen.fill("#ecc777")
    pen.text_align("center", "middle")
    for index, letters in enumerate(names):
        book, line = divmod(index, 2)
        if not (mended | bare)[book]:
            pen.text(letters, x[book], -(foot[book] + panel + 0.0105 - 0.021 * line), font_family=BOOK, font_size=0.0145, font_weight=700)
    pen.fill(fills.turbulence("#00000000", "#1a0c0470", type="fractalNoise", base_frequency=(0.09, 0.012), num_octaves=4, seed=seed))
    pen.rect(-FACE / 2, -HIGH, FACE, HIGH)
    # What is seen of the boards and uprights where a far wall is no more than this drawing.
    pen.fill("#4a3522")
    for up in PLINTH + np.arange(SHELVES) * RISE:
        pen.rect(-FACE / 2, -up - BOARD, FACE, BOARD)
    pen.rect(-FACE / 2, -PLINTH, FACE, PLINTH)
    pen.rect(-FACE / 2, -HIGH, FACE, CORNICE)
    for side in (-FACE / 2, FACE / 2 - UPRIGHT):
        pen.rect(side, -HIGH, UPRIGHT, HIGH)


def wall_of(turn, seed, density, names=None):
    """The drawing of a wall, lettered for one room or for the many that it stands in."""
    pen = Graphics(FACE * 1000, HIGH * 1000)
    backs(pen, turn, seed, names or lettered(seed, 0))
    return texture(pen, density=density)


def bound(books, seed=5):
    """The rounded backs of some books, with the cords standing out under the leather, each on a board that has given. A book
    is its shelf, its volume and how far it leans to the left. They wear the drawing of the wall that they stand before."""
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
    points, worn, every = [], [], []
    for index, (shelf, volume, leans) in enumerate(books):
        x, y = np.meshgrid(across * RUN / BOOKS * 0.482, ups)
        foot = -THICK / 2                                    # a book that leans stands on the edge it leans toward
        turned_x, turned_y = foot + (x - foot) * cos(leans) - y * sin(leans), (x - foot) * sin(leans) + y * cos(leans)
        out = DEEP - 0.034 + chance.uniform(-0.006, 0.006) + round_back + raised[:, None]
        points.append(np.stack([VOLUMES[volume] + turned_x, SHELF_TOPS[shelf] + turned_y - sag(VOLUMES[volume], shelf), out], -1).reshape(-1, 3))
        worn.append(np.stack([(VOLUMES[volume] + x) / FACE + 0.5, 1 - (SHELF_TOPS[shelf] + y) / HIGH], -1).reshape(-1, 2))
        every.append(faces + index * rows * columns)
    return Mesh.triangles(np.concatenate(points).tolist(), np.concatenate(every).ravel().tolist(), uvs=np.concatenate(worn).tolist())


def standing(out):
    """The books of a wall but for those that are out, each beside a gap leaning into it."""
    return [(shelf, volume, LEANS if (shelf, volume - 1) in out else 0.0) for shelf in range(SHELVES) for volume in range(BOOKS)
            if (shelf, volume) not in out]


def bookcases(cells, turns, drawn=None):
    """The walls of books of some rooms: the drawings of them, or, close to the eye, the joinery that holds the bindings."""
    if drawn:
        return [in_rooms(cells, plane(FACE, HIGH, material=skin), *against(turn, DEEP - 0.02, 0, HIGH / 2))
                for turn, skin in zip(turns, drawn, strict=True)]
    oak = material(OAK, roughness=0.6, specular=0.5, color_texture=grain(1024, 128))
    upright = material(OAK, roughness=0.6, specular=0.5, color_texture=grain(64, 1024, upright=True))
    turns = np.asarray(turns)
    along = np.linspace(-RUN / 2, RUN / 2, 25)
    parts = []
    paper = cuboid(THICK * 0.8, PAGE[1] - 0.004, PAGE[0] - 0.05, material=material("#6b5b3f", roughness=0.95))
    for shelf, up in enumerate(PLINTH + np.arange(SHELVES) * RISE):
        top = np.column_stack([along, sag(along, shelf)])
        board = model(solids.extrude(Path.polygon([*top, *(top + (0, BOARD))[::-1]]), DEEP), material=oak)
        parts.append(in_rooms(cells, board, *against(turns, DEEP / 2, 0, up + BOARD)))
    gaps = OUT[0] | OUT[1] | {(PLACE[1] - 1, PLACE[2] - 1)}
    blocks = np.array([(VOLUMES[volume], up + PAGE[1] / 2 - sag(VOLUMES[volume], shelf)) for shelf, up in enumerate(SHELF_TOPS)
                       for volume in range(BOOKS) if not {(shelf, volume), (shelf, volume - 1)} & gaps])
    # The plinth and the cornice carry nothing and are straight: by them the boards are seen to have given.
    return parts + [
        in_rooms(cells, paper, *against(turns[:, None], DEEP / 2 + 0.005, blocks[:, 0], blocks[:, 1])),
        in_rooms(cells, plane(FACE, HIGH, material=material("#1b110a", roughness=0.9)), *against(turns, 0.012, 0, HIGH / 2)),
        in_rooms(cells, cuboid(FACE, PLINTH, DEEP - 0.02, material=oak), *against(turns, DEEP / 2 - 0.01, 0, PLINTH / 2)),
        in_rooms(cells, cuboid(FACE + 0.02, CORNICE, DEEP + 0.03, material=oak), *against(turns, DEEP / 2 + 0.015, 0, HIGH - CORNICE / 2)),
        in_rooms(cells, cuboid(UPRIGHT, HIGH, DEEP + 0.006, material=upright),
                 *against(turns[:, None], DEEP / 2, np.array([-1, 1]) * (FACE - UPRIGHT) / 2, HIGH / 2)),
        # The post where two cases meet, in the corner of the room.
        in_rooms(cells, cuboid(0.1, HIGH, 0.06, material=oak),
                 *against(np.array([turns.mean()]), REACH - (SIDE - DEEP * 2 / 3**0.5) + 0.02, 0, HIGH / 2)),
    ]


# People.


def tailored(rings, folds=0, around=40):
    """A garment from its measures: the height, half the breadth and half the depth of a ring, and how far forward it is."""
    angles = np.linspace(0, tau, around + 1)
    points = []
    for index, (up, wide, deep, forward) in enumerate(rings):
        fold = 1 + folds * (index / len(rings))**3 * np.cos(7 * angles + 0.8 * np.sin(3 * angles))
        points.append(np.column_stack([wide * np.sin(angles) * fold, np.full(around + 1, up), forward + deep * np.cos(angles) * fold]))
    return Mesh.grid(np.array(points).tolist())


def limb(*stations, around=12, creased=0.0):
    """A sleeve or a leg from joint to joint, a place and a radius each. Cloth creases at the joint in the middle."""
    along = np.linspace(0, len(stations) - 1, 1 + (len(stations) - 1) * (6 if creased else 1))
    known = np.arange(len(stations))
    places = np.column_stack([np.interp(along, known, part) for part in np.array([place for place, _ in stations], float).T])
    bend = np.exp(-((along - (len(stations) - 2)) / 0.75)**2)
    radii = np.interp(along, known, [radius for _, radius in stations]) * (1 + creased * bend * np.cos(tau * along * 2.6))
    ways = np.gradient(places, axis=0)
    ways /= np.linalg.norm(ways, axis=1, keepdims=True)
    side = np.cross(ways, (0.12, 0.2, 1.0))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    other = np.cross(ways, side)
    angles = np.linspace(0, tau, around + 1)[:, None, None]
    points = places + radii[:, None] * (np.cos(angles) * side + np.sin(angles) * other)
    return Mesh.grid(points.transpose(1, 0, 2)[::-1].tolist())


# The dust coat of a clerk, from the collar to the hem.
COAT = [(1.475, 0.05, 0.052, -0.008), (1.44, 0.075, 0.062, -0.01), (1.405, 0.15, 0.078, -0.012), (1.36, 0.198, 0.095, -0.01),
        (1.28, 0.2, 0.112, 0.0), (1.15, 0.184, 0.12, 0.008), (1.02, 0.172, 0.112, 0.006), (0.9, 0.182, 0.12, 0.0),
        (0.76, 0.196, 0.134, 0.0), (0.6, 0.208, 0.158, 0.0), (0.46, 0.218, 0.178, 0.0)]


def cut_and_sewn(coat):
    """The cloth of the coat, laid flat from the front edge round to it: seams, a half belt, a vent, pockets that have hung
    full for years, creases that run from the belt, and a hem that has swept the floors."""
    wide, high = 640, 640
    pen = Graphics(wide, high)
    heights = [up for up, *_ in COAT]

    def down(up):
        return float(np.interp(-up, [-each for each in heights], np.arange(len(COAT)))) / (len(COAT) - 1) * high

    pen.no_stroke()
    pen.fill(coat)
    pen.rect(0, 0, wide, high)
    chance = np.random.default_rng(4)
    with pen.layer(blur=5):
        for _ in range(44):
            x, y, long = chance.uniform(0, wide), chance.uniform(down(1.25), high), chance.uniform(40, 170)
            for shade, off in (("#00000048", 0), ("#ffffff26", 7)):
                pen.stroke(shade)
                pen.stroke_width(chance.uniform(3, 8))
                pen.line(x + off, y, x + off + chance.normal(0, 14), y + long)
        pen.stroke("#00000060")
        pen.stroke_width(12)
        pen.line(0, high - 5, wide, high - 5)
    seam, light = color.mix(coat, "#000000", 0.62), color.mix(coat, "#ffffff", 0.22)
    pen.no_fill()
    for x, top, foot, width in ((0.5, 1.47, 0.86, 1.6), (0.25, 1.30, 0.46, 1.1), (0.75, 1.30, 0.46, 1.1), (0.503, 0.86, 0.46, 4), (0.03, 1.42, 0.46, 3)):
        for shade, off in ((light, width), (seam, 0)):
            pen.stroke(shade)
            pen.stroke_width(width)
            pen.line(x * wide + off, down(top), x * wide + off, down(foot))
    pen.stroke(seam)
    pen.stroke_width(1.4)
    pen.fill(color.mix(coat, "#ffffff", 0.06))
    pen.rect(0.4 * wide, down(1.045), 0.2 * wide, down(0.985) - down(1.045))
    for x in (0.13, 0.87):
        pen.rect((x - 0.055) * wide, down(0.93), 0.11 * wide, down(0.74) - down(0.93))
        pen.line((x - 0.055) * wide, down(0.905), (x + 0.055) * wide, down(0.905))
    pen.no_stroke()
    pen.fill("#17130f")
    for x, y in ((0.42, 1.015), (0.58, 1.015), *((0.012, up) for up in (1.34, 1.2, 1.06, 0.92, 0.78))):
        pen.circle(x * wide, down(y), 4.2)
    pen.fill(fills.turbulence("#00000000", "#00000040", type="fractalNoise", base_frequency=(0.5, 0.3), num_octaves=2))
    pen.rect(0, 0, wide, high)
    return pen


def person(coat, does="read", stride=None, bowed=0.12, glasses=False, gray="#75604e", **placing):
    """A librarian: the long coat over dark trousers. Who reads holds a book open in both hands."""
    reads = does == "read"
    cloth, trousers = material(color.mix(coat, "#000000", 0.14), roughness=1, specular=0.3), material("#1f1d1c", roughness=1, specular=0.3)
    skin, hair = material("#a87d58", roughness=0.8, specular=0.6), material(gray, roughness=1, specular=0.0, color_texture=grain(128, 128, 0.9, upright=True))
    worn = material(roughness=1, specular=0.3, double_sided=True, color_texture=texture(cut_and_sewn(coat), density=1))
    body = [model(tailored(COAT, folds=0.07), material=worn),
            model(tailored([(1.452, 0.07, 0.066, -0.012), (1.492, 0.064, 0.064, -0.012), (1.497, 0.069, 0.07, -0.014), (1.44, 0.1, 0.09, -0.016)]),
                  material=material(coat, roughness=1, specular=0.3, double_sided=True))]
    hands = [(side * 0.225, 1.125, 0.36) if reads else (side * 0.23, 0.8, 0.06) for side in (-1, 1)]
    elbows = [(side * 0.265, 1.06, 0.03) if reads else (side * 0.25, 1.1, -0.02) for side in (-1, 1)]
    arms = [model(limb(((side * 0.11, 1.39, -0.01), 0.046), ((side * 0.178, 1.35, -0.008), 0.066), ((side * 0.218, 1.27, 0), 0.062),
                       (elbow, 0.054), (hand, 0.042), creased=0.09), material=cloth) for side, elbow, hand in zip((-1, 1), elbows, hands, strict=True)]
    fists = [sphere(0.036, position=(x, y, z + 0.025), scale=(0.85, 0.8, 1.2), material=skin) for x, y, z in hands]
    swing = (lambda side: 0.0) if stride is None else (lambda side: computed(lambda: side * 0.28 * stride()))
    legs = [group(model(limb(((0, 0.02, 0), 0.075), ((0, -0.4, 0.012), 0.058), ((0, -0.8, 0), 0.05), creased=0.05), material=trousers),
                  cuboid(0.085, 0.07, 0.25, radius=0.03, position=(0, -0.835, 0.055), material=material("#15110e", roughness=0.5)),
                  position=(side * 0.085, 0.87, 0), rotation=(swing(side), 0, 0)) for side in (-1, 1)]
    skull = [(0.235, 0.012, 0.016, -0.006), (0.226, 0.044, 0.056, -0.006), (0.2, 0.066, 0.083, -0.006), (0.165, 0.075, 0.095, -0.004),
             (0.13, 0.074, 0.095, 0.0), (0.095, 0.07, 0.089, 0.004), (0.06, 0.063, 0.078, 0.012), (0.03, 0.052, 0.062, 0.02),
             (0.008, 0.034, 0.042, 0.03), (0.0, 0.01, 0.012, 0.034)]
    lid = material("#6f4c33", roughness=1, specular=0.0)
    head = group(model(limb(((0, -0.09, -0.012), 0.05), ((0, 0.05, -0.004), 0.045)), material=skin),
                 model(tailored(skull), material=skin),
                 model(tailored([(up * 1.03, wide * 1.12, deep * 1.09, back) for up, wide, deep, back in skull[:6]]), position=(0, 0.05, 0.078),
                       rotation=(-0.84, 0, 0), material=hair),
                 cuboid(0.022, 0.05, 0.03, radius=0.01, position=(0, 0.1, 0.095), rotation=(-0.35, 0, 0), material=skin),
                 [(sphere(0.022, position=(side * 0.076, 0.1, -0.008), scale=(0.35, 1.25, 0.8), material=skin),
                   sphere(0.014, position=(side * 0.03, 0.117, 0.083), scale=(1.1, 0.55, 0.5), material=lid)) for side in (-1, 1)],
                 cuboid(0.036, 0.006, 0.01, radius=0.003, position=(0, 0.052, 0.09), material=lid),
                 [torus(0.021, 0.0018, position=(side * 0.027, 0.115, 0.102), rotation=(pi / 2, 0, 0), material=material("#1a1512", roughness=0.4))
                  for side in (-1, 1)] if glasses else [],
                 position=(0, 1.462, 0.01), rotation=(bowed * 2, 0, 0))
    held = []
    if reads:
        paper, leather = material("#e4d4a8", roughness=0.9), material("#6d4023", roughness=0.6)
        opens = 0.22                                         # each half rises from the hinge, and the whole is then held aslant
        for side in (-1, 1):
            place, up, tilt = side * PAGE[0] / 2 * cos(opens), PAGE[0] / 2 * sin(opens), (0, 0, side * opens)
            held += [cuboid(PAGE[0] - 0.004, 0.018, PAGE[1], position=(place, up, 0), rotation=tilt, material=paper),
                     cuboid(PAGE[0], 0.006, PAGE[1] + 0.012, position=(place + side * 0.006, up - 0.014, 0), rotation=tilt, material=leather)]
        held = [group(held, position=HELD, rotation=(-HELD_AT, 0, 0))]
    return group(body, arms, fists, legs, head, held, **placing)


HELD, HELD_AT = (0, 1.155, 0.4), 0.75                        # where whoever reads holds the book before him, and how steep


def on_his_page():
    """How much light the two lamps give the page in his hands, from where he stands, the way he faces and how he holds it."""
    x, z, _ = walked(0.0)
    turned = np.array([[cos(HEADING), 0, sin(HEADING)], [0, 1, 0], [-sin(HEADING), 0, cos(HEADING)]])
    return float(lux(np.array([x, 0, z]) + turned @ HELD, turned @ (0, cos(HELD_AT), -sin(HELD_AT))))


# Who is met, by the number of the room counted from the first: a coat, the floor over his, what is done there, and where,
# across the row and along it. After so many rooms they are met again.

ROUND = 12
MET = [
    (2, 0, "#8a907c", "sleep", (-DOOR - 0.2, -REACH - 0.45), 1.35), (3, 0, "#b3a88f", "read", (0.16, 0.84 * REACH), 0.5),
    (2, -1, "#5b6874", "read", (-0.72 * RING, -0.42 * RING), -0.6), (3, 1, "#7d7468", "read", (-0.8 * RING, 0.35 * RING), 2.2),
    (3, -1, "#958c80", "walk", (-0.1, -REACH - 1.9), 0.0), (4, 1, "#7f8d9b", "read", (-0.72 * RING, -0.42 * RING), -0.6),
    (5, 0, "#74695a", "read", (-0.8 * RING, 0.4 * RING), 2.4), (0, 1, "#6b6458", "read", (-0.72 * RING, -0.42 * RING), -0.5),
    (1, 0, "#65696a", "walk", (-0.05, -REACH - 0.5), 3.1), (6, 2, "#5d6157", "read", (0.2, 0.8 * REACH), 0.4),
    (7, -2, "#6b6458", "read", (-0.72 * RING, -0.42 * RING), -0.6), (9, 1, "#5b6874", "walk", (-0.05, -REACH - 1.0), 0.1),
]


# The building.


def visible_rooms(deepest=64):
    """The rooms whose cut the eye has before it: farther down the row it sees more floors, as far as the sheet lets it."""
    rooms = []
    for along in range(deepest):
        ends = np.array([(CUT, up, -PITCH * along + turn * REACH) for turn in (1, -1) for up in (0, HIGH)])
        for floor in range(-3 * along - 3, 3 * along + 4):
            x, y, _ = on_the_sheet(ends + (0, floor * STOREY, 0))
            if x.max() > 0 and y.min() < FOOT and y.max() > 0:
                rooms.append((along, floor))
    return rooms


ROOMS = visible_rooms()
NEAR, BUILT = 2, 24                                          # rooms he walks in, and those built whole behind them


def places_of(rooms):
    """Where the middles of some rooms are, on their floors."""
    return np.array([(0, floor * STOREY, -PITCH * along) for along, floor in rooms], float)


def reached(places):
    """Which places the eye has before it: on the sheet, and with no floor and no wall between it and them once its look has
    passed the plane of the cut, before which nothing stands. Down or up a well it looks through the floors."""
    places = np.asarray(places, float).reshape(-1, 3)
    x, y, _ = on_the_sheet(places)
    share = (CUT - EYE[0]) / (places[:, 0] - EYE[0])
    enters = EYE + (places - EYE) * share[:, None]
    seen = (x > 0) & (x < WIDTH) & (y > 0) & (y < FOOT)
    for floor in range(int(min(enters[:, 1].min(), places[:, 1].min()) // STOREY), int(max(enters[:, 1].max(), places[:, 1].max()) // STOREY) + 2):
        for up in (floor * STOREY, floor * STOREY - FLOOR):
            passes = (enters[:, 1] - up) * (places[:, 1] - up) < 0
            part = np.where(passes, (up - enters[:, 1]) / np.where(passes, places[:, 1] - enters[:, 1], 1), 0)
            through = enters + (places - enters) * part[:, None]
            along = np.abs((through[:, 2] + PITCH / 2) % PITCH - PITCH / 2)
            seen &= ~passes | (np.maximum(along, along / 2 + np.abs(through[:, 0]) * 3**0.5 / 2) < WELL)
    seen &= (enters[:, 1] % STOREY < HIGH) | (np.abs((enters[:, 2] + PITCH / 2) % PITCH - PITCH / 2) < WELL)
    for wall in (side * REACH - PITCH * along for along in range(-1, int(-places[:, 2].min() // PITCH) + 2) for side in (1, -1)):
        passes = (enters[:, 2] > wall) & (places[:, 2] < wall)
        part = np.where(passes, (wall - enters[:, 2]) / np.where(passes, places[:, 2] - enters[:, 2], 1), 0)
        seen &= ~passes | (enters[:, 0] + (places[:, 0] - enters[:, 0]) * part > -DOOR)
    return seen


def cut_floor(length, wash):
    """What the cut through a floor shows, washed as a draughtsman does it: the boards, the joists that carry them end on, with
    the rings of the tree in them, and the laths of the ceiling. A wash dries a little uneven, and darkest at its edge."""
    scale = 260
    pen = Graphics(length * scale, FLOOR * scale)
    pen.no_stroke()
    pen.fill(wash)
    pen.rect(0, 0, length * scale, FLOOR * scale)
    pen.fill(fills.turbulence("#00000000", "#1c0a0890", type="fractalNoise", base_frequency=(0.012, 0.03), num_octaves=4, seed=2))
    pen.rect(0, 0, length * scale, FLOOR * scale)
    pen.scale(scale)
    under, over, high = 0.03, FLOOR - 0.024, FLOOR - 0.054
    pen.fill("#1c0b0a70")
    pen.rect(0, under, length, high)
    joists = np.arange(length / 2 % 0.36, length, 0.36)
    pen.fill(color.mix(wash, "#1c0b0a", 0.2))
    pen.instances(Path.rect(-0.032, under, 0.064, high), np.column_stack([joists, 0 * joists]))
    pen.no_fill()
    pen.stroke("#1c0b0ac0")
    pen.stroke_width(0.003)
    for middle in joists:
        with pen.layer(clip=Path.rect(middle - 0.032, under, 0.064, high)):
            for ring in range(1, 8):
                pen.circle(middle + 0.012, FLOOR + 0.03, 0.026 * ring)
        pen.rect(middle - 0.032, under, 0.064, high)
    pen.lines([(0, under, length, under), (0, over, length, over)])
    pen.stroke_width(0.006)
    pen.lines([(0, 0.002, length, 0.002), (0, FLOOR - 0.002, length, FLOOR - 0.002)])
    return texture(pen, density=1)


def cuts(cells, wash):
    """The floor where the plane goes through it: from the well to the next well, by the door, the hall and the door."""
    well = min(WELL, (RIM - CUT) * 3**0.5) + 0.004
    return [in_rooms(cells, plane(length, FLOOR, material=material(unlit=True, color_texture=cut_floor(length, wash))),
                     [(CUT + 0.004, -FLOOR / 2, middle)], (0, pi / 2, 0))
            for length, middle in ((REACH - well, (REACH + well) / 2), (HALL + REACH - well, -(REACH + HALL + well) / 2))]


def shell(cells, whole=False):
    """Floors, ceilings, the free sides, the curb and the rail of the well."""
    left = (lambda path: path) if whole else kept
    ring = CORNERS if whole else CORNERS[CORNERS[:, 0] * RIM < CUT]
    slab, side = left(paths.subtract(hexagon(SIDE), hexagon(RIM))), SIDE if whole else CUT
    ways = [COURSE, COURSE + (0, PITCH), COURSE * (-1, 1), COURSE * (-1, 1) + (0, PITCH)] if whole else [COURSE, COURSE + (0, PITCH)]
    colours, rough = floorboards(-SIDE, side, -REACH, REACH, ways, [hexagon(RIM + 0.1), hexagon((REACH - DEEP) * 2 / 3**0.5)])
    boards = material(roughness=1, specular=0.8, color_texture=colours, roughness_texture=rough)
    plaster = material("#8f7c5c", roughness=0.95, color_texture=grain(512, 512, 0.5))
    frame = material("#6b5236", roughness=0.7, color_texture=panelled(SIDE / 2 - DOOR))
    dull, bright = material(BRASS, metallic=0.75, roughness=0.55), material(WORN_BRASS, metallic=0.9, roughness=0.24)
    down, flat = (0, -FLOOR / 2, 0), (-pi / 2, 0, 0)
    curb = solids.extrude(left(paths.subtract(hexagon(RIM + 0.1), hexagon(RIM))), FLOOR + 0.02)
    passed = np.isin(np.round(np.degrees(SIXTHS)), (60, 120))  # the way goes by on those sides, and coats rub the brass there

    def bars(which, metal, up):
        """A rail along some sides of the well, as far as the plane leaves it."""
        runs = []
        for turn in SIXTHS[which]:
            ends = np.array([(sin(angle), cos(angle)) for angle in (turn - pi / 6, turn + pi / 6)]) * -(RIM + 0.05)
            ends = ends[np.argsort(ends[:, 0])]
            if ends[0, 0] >= side - 0.05:
                continue
            if ends[1, 0] > side:
                ends[1] = ends[0] + (ends[1] - ends[0]) * (side - ends[0, 0]) / (ends[1, 0] - ends[0, 0])
            runs.append(((*ends.mean(0),), float(np.hypot(*(ends[1] - ends[0]))), float(np.arctan2(*(ends[1] - ends[0])))))
        return in_rooms(cells, cylinder(0.021, 1, material=metal), [(x, up, z) for (x, z), _, _ in runs],
                        [(pi / 2, turned, 0) for _, _, turned in runs], [(1, long, 1) for _, long, _ in runs])

    between, _ = against(SIXTHS[:, None], REACH - WELL - 0.045, np.array([-0.25, 0, 0.25]) * RIM, RAIL / 2)
    ends = [(-(DOOR + SIDE / 2) / 2, HIGH / 2, turn * (REACH + 0.05)) for turn in (-1, 1)]
    return [
        in_rooms(cells, model(solids.extrude(slab, FLOOR, parts="front"), material=boards), down, flat),
        in_rooms(cells, model(solids.extrude(slab, FLOOR, parts="back"), material=plaster), down, flat),
        in_rooms(cells, model(solids.extrude(hexagon(SIDE), FLOOR, parts="sides"), material=plaster), down, flat) if whole else [],
        in_rooms(cells, model(curb, material=material("#5b4027", roughness=0.6, color_texture=grain(512, 128))), down, flat),
        bars(~passed, dull, RAIL), bars(passed, bright, RAIL), bars(passed | True, dull, 0.21),
        in_rooms(cells, sphere(0.032, material=bright), [(x * (RIM + 0.05), RAIL + 0.01, z * (RIM + 0.05)) for x, z in ring]),
        in_rooms(cells, cylinder(0.02, RAIL, material=dull), [(x * (RIM + 0.05), RAIL / 2, z * (RIM + 0.05)) for x, z in ring]),
        in_rooms(cells, cylinder(0.009, RAIL, material=dull), between[between[:, 0] < side]),
        in_rooms(cells, cuboid(SIDE / 2 - DOOR, HIGH, 0.1, material=frame), ends),
        # The board of the doorway, which every sole has rubbed pale.
        in_rooms(cells, cuboid(CUT + DOOR - 0.01, 0.024, 0.17, radius=0.01, material=material("#a48a66", roughness=0.85, color_texture=grain(256, 64, 0.8))),
                 [((CUT - DOOR) / 2 - 0.005, 0, turn * (REACH + 0.05)) for turn in (-1, 1)]),
        in_rooms(cells, cuboid(SIDE / 2 - DOOR, HIGH, 0.1, material=frame), [(-x, y, z) for x, y, z in ends]) if whole else [],
    ]


def globe():
    """A lamp as it is seen: opal glass, whitest before the flame, and darker toward its rim, where the look goes through more
    of the glass; dark again at the neck, where the brass gallery holds it."""
    pen = Graphics(96, 96)
    pen.no_stroke()
    pen.fill(Gradient.radial(48, 50, 47, [("#fffdf2", 0), ("#fff3cf", 0.3), ("#ffdf9f", 0.62), ("#eab45f", 0.86), ("#a8692a", 0.97), ("#7a4517", 1)]))
    pen.circle(48, 48, 47)
    pen.fill(Gradient.linear(0, 1, 0, 20, [("#5a3210", 0), ("#5a321000", 1)]))
    with pen.layer(clip=Path.circle(48, 48, 47)):
        pen.rect(0, 0, 96, 20)
    return texture(pen, density=1)


def lamps(cells, eye=EYE, plain=False):
    """The two round lamps of each room, on their cords. A sphere that gives off light is as bright at its rim as in its middle,
    which no lamp is, so each is its own likeness, turned to the eye. It is as bright at the end of the row as at its beginning."""
    hung = (cells[:, None] + LAMPS).reshape(-1, 3)
    toward = eye - hung
    turned = np.column_stack([-np.arctan2(toward[:, 1], np.hypot(toward[:, 0], toward[:, 2])), np.arctan2(toward[:, 0], toward[:, 2]), 0 * hung[:, 0]])
    glass = plane(2 * GLOBE, 2 * GLOBE, material=material(unlit=True, alpha_mode="mask", color_texture=globe()))
    brass = material(WORN_BRASS, metallic=0.9, roughness=0.35)
    return [instances(glass, hung, rotation=turned)] + ([] if plain else [
        in_rooms(cells, cylinder(0.004, 0.17 - GLOBE, material=material("#1c1712")), LAMPS + (0, (0.17 + GLOBE) / 2, 0)),
        in_rooms(cells, cylinder(0.03, 0.022, material=brass), LAMPS + (0, GLOBE + 0.004, 0)),
        in_rooms(cells, cylinder(0.035, 0.012, material=brass), LAMPS + (0, 0.165, 0))])


def lit(cells, shadows=False):
    """The light of the lamps of some rooms. What casts no shadow would shine through the floors, so its light is given an end
    within its own room."""
    return [point_light(tuple(cell + lamp), color=FLAME, intensity=LUMENS, range=5.5 if shadows else 3.0, shadows=shadows) for cell in cells for lamp in LAMPS]


def halls(cells):
    """The halls after some rooms: the closet to sleep in, the stair and the wall of the mirror, in the order he passes them."""
    middle, hall = -REACH - HALL / 2, np.array([0, 0, -REACH - HALL / 2])
    colours, rough = floorboards(-1.75, CUT, 0, HALL, [[(-0.09, 0), (-0.09, HALL)]])
    boards = material(roughness=1, specular=0.8, color_texture=colours, roughness_texture=rough)
    plaster, paint = material("#8f7c5c", roughness=0.95), "#8b7a58"
    shaft = (-DOOR - STAIR, CLOSET + 0.1 + STAIR)            # the middle of the stair, along the hall from its beginning
    slab = paths.subtract(Path.rect(-1.75, 0, 1.75 + CUT, HALL), Path.circle(shaft[0], shaft[1], STAIR + 0.01))
    down, flat = hall + (0, -FLOOR / 2, -HALL / 2), (-pi / 2, 0, 0)
    index = np.arange(TREADS)
    angles = index * tau / TREADS
    tread = solids.extrude(shapes.sector(start=0, end=tau / TREADS + 0.09, inner_radius=0.03, radius=STAIR - 0.03), 0.035)
    iron = material("#3a352d", metallic=0.5, roughness=0.5)
    out = STAIR - 0.05
    turning = np.linspace(0, tau, 25)
    winding = curve(np.column_stack([out * np.cos(turning), turning / tau * STOREY + 0.86, -out * np.sin(turning)]).tolist())
    at_stair = np.array([shaft[0], 0, -REACH - HALL + shaft[1]])
    # The laths of the mirror, by twos. It hangs from the top and leans out a little at it, as large mirrors are hung.
    wood = material("#4d361f", roughness=0.9, specular=0.2)
    laths = [(cuboid(0.035, PANE_HIGH + 0.1, 0.05, material=wood), [(PANE_X, PANE_Y, PANE_Z + side * GLASS / 2) for side in (-1, 1)]),
             (cuboid(0.035, 0.05, GLASS, material=wood),
              [(PANE_X + side * PANE_HIGH / 2 * PANE_LEANS, PANE_Y + side * (PANE_HIGH / 2 + 0.02), PANE_Z) for side in (-1, 1)])]
    return [
        in_rooms(cells, model(solids.extrude(slab, FLOOR, parts="front"), material=boards), down, flat),
        in_rooms(cells, model(solids.extrude(slab, FLOOR, parts="back"), material=plaster), down, flat),
        in_rooms(cells, cuboid(0.05, HIGH + FLOOR, HALL, material=material(paint, roughness=0.9, color_texture=boarded(HALL))), [(-1.74, HIGH / 2, middle)]),
        in_rooms(cells, cuboid(1.32, HIGH, 0.05, material=material(paint, roughness=0.9, color_texture=boarded(1.32))),
                 [(-DOOR - 0.66, HIGH / 2, -REACH - HALL + place) for place in (0.03, CLOSET + 0.07, CLOSET + 2 * STAIR + 0.13)]),
        in_rooms(cells, cuboid(0.04, HIGH, GLASS + 0.1, material=material(paint, roughness=0.9, color_texture=boarded(GLASS + 0.1))),
                 [(-DOOR - 0.01, HIGH / 2, PANE_Z)]),
        in_rooms(cells, cylinder(0.045, STOREY, material=iron), [at_stair + (0, HIGH / 2, 0)]),
        in_rooms(cells, model(tread, material=material("#a47d50", roughness=0.6, color_texture=grain(256, 256))),
                 at_stair + np.column_stack([0 * angles, (index + 1) * STOREY / TREADS - 0.018, 0 * angles]),
                 np.column_stack([0 * angles - pi / 2, angles, 0 * angles])),
        in_rooms(cells, cylinder(0.008, 0.86, material=iron),
                 at_stair + np.column_stack([out * np.cos(angles + 0.2), (index + 1) * STOREY / TREADS + 0.43, -out * np.sin(angles + 0.2)])),
        in_rooms(cells, model(tube(winding, 0.017, radial_segments=8, segments=3), material=material(WORN_BRASS, metallic=0.9, roughness=0.26)), [at_stair]),
        [in_rooms(cells, body, places, (0, 0, -PANE_LEANS)) for body, places in laths],
    ]


def inlay(time):
    """The way he took, let into the boards behind him: strips of red wood in a dark joint, from the room before and through this."""
    line = np.concatenate([COURSE[:-1] + (0, PITCH), COURSE])
    starts, ways = line[:-1], np.diff(line, axis=0)
    lengths = np.hypot(*ways.T)
    laid = np.cumsum(lengths) - lengths - LONG

    @computed
    def shares():
        room, _, share, _ = story(time())
        shares = np.clip((round(share * LONG, 3) - laid) / lengths, 0, 1)
        return shares if room else shares * (laid > -1e-6)   # he comes into the first room from nowhere that is known

    def places(up):
        middle, under = starts + ways * shares()[:, None] / 2, shares() <= 0
        return np.column_stack([middle[:, 0], np.where(under, -0.1, up), middle[:, 1]])

    turned = np.column_stack([0 * lengths, np.arctan2(ways[:, 0], ways[:, 1]), 0 * lengths])
    return [instances(cuboid(wide, 0.004, 1, material=material(shade, roughness=0.45)), computed(lambda up=up: places(up)), rotation=turned,
                      scale=computed(lambda: np.column_stack([0 * lengths + 1, 0 * lengths + 1, np.maximum(shares() * (lengths + 0.006), 1e-4)])))
            for shade, wide, up in (("#150a06", 0.058, 0.001), ("#b03320", 0.036, 0.003))]


def walker(time):
    """The man himself: he stands and reads with the volume in his hands, puts it back, walks with none, and looks at himself."""
    @computed
    def at():
        _, _, share, does = story(time())
        x, z, heading = walked(share)
        return x, z, {"read": HEADING, "look": -pi / 2}.get(does, heading), sin(share * LONG / 0.72 * pi) * (does == "walk"), does == "read"

    return group(group(person("#7d858e", glasses=True), visible=computed(lambda: at()[4])),
                 group(person("#7d858e", "walk", stride=computed(lambda: at()[3]), bowed=0.04, glasses=True), visible=computed(lambda: not at()[4])),
                 position=computed(lambda: (at()[0], 0, at()[1])), rotation=computed(lambda: (0, at()[2], 0)))


def people(room, first, last):
    """Those who are met in the rooms from one to another down the row, each where his room is now."""
    made = []
    for number, floor, coat, does, (x, z), turned in MET:
        def along(number=number):
            return (number - room()) % ROUND
        made.append(group(person(coat, "read" if does == "read" else "walk", bowed=0.4 if does == "sleep" else 0.12),
                          rotation=(-0.05 if does == "sleep" else 0, turned, 0), visible=computed(lambda along=along: first <= along() < last),
                          position=computed(lambda along=along, x=x, z=z, floor=floor: (x, floor * STOREY, z - PITCH * along()))))
    return made


def found(room):
    """How many people the eye can find in the picture, the walker with them: by the head, or by either
    side of the breast or of the skirt of the coat."""
    x, z, _ = walked(0.0)
    all_of_them = [(x, 0, z)] + [(x, floor * STOREY, z - PITCH * ((number - room) % ROUND)) for number, floor, _, _, (x, z), _ in MET]
    parts = np.array([(0, 1.55, 0)] + [side * 0.17 * ACROSS + (0, up, 0) for up in (1.2, 0.8) for side in (-1, 1)])
    return int(reached((np.array(all_of_them)[:, None] + parts).reshape(-1, 3)).reshape(-1, len(parts)).any(1).sum())


THROWN = 7.02                                               # so long after he came to a room a volume falls past it


def thrown(time):
    """A volume that somebody has thrown down the well, from the floor above: it falls as things fall, and has no floor."""
    @computed
    def fallen():
        since = story(time())[1] - THROWN
        return since if 0 <= since < 1.5 else None

    leather, paper = material("#7b4a26", roughness=0.6), material("#e4d4a8", roughness=0.9)
    volume = [group(cuboid(PAGE[0] + 0.01, 0.008, PAGE[1] + 0.012, position=(PAGE[0] / 2, 0, 0), material=leather),
                    [plane(PAGE[0], PAGE[1], position=(PAGE[0] / 2 * cos(lift), PAGE[0] / 2 * sin(lift) - side * THICK * 0.4, 0), rotation=(-pi / 2, 0, lift),
                           material=material("#e4d4a8", roughness=0.9, double_sided=True)) for lift in (-side * 0.2,)],
                    cuboid(PAGE[0] - 0.01, THICK * 0.4, PAGE[1], position=(PAGE[0] / 2 - 0.005, -side * THICK * 0.24, 0), material=paper),
                    rotation=(0, 0, side * 0.42)) for side in (1, -1)]
    return group(volume, visible=computed(lambda: fallen() is not None),
                 position=computed(lambda: (0.2, STOREY + RAIL + 0.3 - 4.9 * (fallen() or 0)**2, -0.5 * WELL)),
                 rotation=computed(lambda: (0.2 + 0.4 * (fallen() or 0), 0.35, 1.0 + 0.6 * (fallen() or 0))))


# The mirror. A scene mirrors no bodies in a surface of its own, so what the glass shows is a second scene, seen by an eye
# as far behind the glass as the first is before it, and each point of the glass wears what that eye sees through it.


def mirror(time, room, passed_by):
    """The glass of a hall, answered as what hangs it in some rooms: silvered and eaten by damp at its edges. It shows the whole
    building, with the half of it that the picture leaves out; whoever passes is in the one that he passes and in no other."""
    middle, normal = np.array([PANE_X, PANE_Y, PANE_Z]), np.array([cos(PANE_LEANS), -sin(PANE_LEANS), 0])
    middle = middle + normal * 0.02
    behind = EYE - 2 * ((EYE - middle) @ normal) * normal
    forward = (middle - behind) / np.linalg.norm(middle - behind)
    right = np.cross(forward, (0, 1, 0))
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    steep = np.array([normal[1] * -1, normal[0], 0])
    sheet = np.array([[middle + steep * PANE_HIGH * (0.5 - row / 16) + (0, 0, (GLASS - 0.06) * (0.5 - column / 12)) for column in range(13)]
                      for row in range(17)])
    seen = sheet - behind
    across, high, deep = seen @ right, seen @ up, seen @ forward
    size = 1.04 * max(np.abs(high / deep).max(), np.abs(across / deep).max())
    worn = np.stack([across / deep / size / 2 + 0.5, 0.5 - high / deep / size / 2], -1)
    flat = Mesh.grid(sheet.tolist())
    glass = Mesh.triangles(flat.measures[0], flat.measures[3], uvs=worn.reshape(-1, 2).tolist())

    here = places_of([(0, 0), (1, 0), (2, 0)])
    skins = [material(color_texture=wall_of(turn, 90 + index, 0.35), roughness=0.55) for index, turn in enumerate(NEAR_WALLS)]
    far = [material(color_texture=wall_of(turn, 94 + index, 0.25), roughness=0.55) for index, turn in enumerate(FAR_WALLS)]
    hall = [(0, -FLOOR / 2, -REACH - HALL / 2), (0, HIGH + FLOOR / 2, -REACH - HALL / 2)]
    panel, plaster = material("#8a7753", roughness=0.9, color_texture=boarded(HALL)), material("#8f7c5c", roughness=0.95)
    latrine = -REACH - HALL + CLOSET / 2 + 0.05
    beyond = Tree(400, 400)
    beyond.render(box(scene(
        shell(here, whole=True), bookcases(here, NEAR_WALLS, skins), bookcases(here, FAR_WALLS, far), lamps(here, behind), lit(here),
        in_rooms(here, cuboid(2 * DOOR, FLOOR, HALL, material=plaster), hall),
        in_rooms(here, cuboid(0.05, HIGH, HALL - CLOSET - 0.1, material=panel), [(DOOR + 0.03, HIGH / 2, -REACH - (HALL - CLOSET - 0.1) / 2)]),
        in_rooms(here, cuboid(0.6, HIGH, 0.05, material=panel), [(DOOR + 0.33, HIGH / 2, latrine + side * CLOSET / 2) for side in (-1, 1)]),
        [walker(time), inlay(time), people(room, 0, 2)] if passed_by else [],
        camera(tuple(behind), tuple(middle), fov=2 * atan(size), near=0.5),
        ambient_intensity=AMBIENT / EXPOSURE, ambient_color="#e8d3a6", exposure=EXPOSURE, tonemap="aces", background=DUSK,
        width=400, height=400, samples=4)))
    spots = Graphics(200, 360)
    spots.no_stroke()
    chance = np.random.default_rng(3)
    edge = chance.beta(0.22, 0.22, (700, 2)) * (200, 360)    # damp comes in from the edge and eats the silver there
    spots.instances(Path.circle(0, 0, 1), edge, scale=0.4 + 2.4 * chance.uniform(size=700)**3, fill=np.tile((0.05, 0.045, 0.035, 0.5), (700, 1)))
    silver = material("#d3dccf", unlit=True, color_texture=beyond)
    damp = material(unlit=True, alpha_mode="blend", color_texture=texture(spots, density=1))
    return lambda cells: [in_rooms(cells, model(glass, material=silver)),
                          in_rooms(cells, plane(GLASS - 0.06, PANE_HIGH, material=damp), [middle + normal * 0.002], (0, pi / 2, -PANE_LEANS))]


def library(time, room):
    """The building in two scenes. A row of rooms seen from one end never has a farther one before a nearer, so those that he
    does not walk in are drawn on a sheet of their own, once to a room, and those that he does on another over it."""
    ambient = dict(ambient_intensity=AMBIENT / EXPOSURE, ambient_color="#e8d3a6", exposure=EXPOSURE, tonemap="aces", samples=4)
    skins = [[material(color_texture=wall_of(turn, 10 * wall + variant, 0.8), roughness=0.5, specular=0.6)
              for wall, turn in enumerate(FAR_WALLS)] for variant in range(2)]
    near, built, painted = ([each for each in ROOMS if first <= each[0] < last] for first, last in ((0, NEAR), (NEAR, BUILT), (BUILT, 1000)))
    # The well and the stair show what is over the topmost room and under the lowest, and the row what is beside it.
    near += [(along, end(floor for each, floor in near if each == along) + step) for along in range(NEAR) for end, step in ((max, 1), (min, -1))]
    view = {"position": "absolute", "top": AXIS[1] - max(AXIS[1], FOOT - AXIS[1]), "height": 2 * max(AXIS[1], FOOT - AXIS[1])}

    def seen(width):
        eye = camera(tuple(EYE), tuple(EYE + FORWARD), fov=2 * atan(view["height"] / 2 / FOCAL))
        return {"camera": eye, "left": AXIS[0] - width / 2, "width": width, **view, **ambient}

    # The volume that he opens is out of its place while he reads, and the one beside it leans into the gap.
    wall, shelf, volume = PLACE[0] - 1, PLACE[1] - 1, PLACE[2] - 1
    taken = [each for each in standing(OUT[0]) if each[:2] not in ((shelf, volume), (shelf, volume + 1))]
    own_skin = material(color_texture=computed(lambda: wall_of(FAR_WALLS[wall], 10 * wall, 0.8, lettered(START + room(), wall + 1))),
                        roughness=0.5, specular=0.6)
    reads = computed(lambda: story(time())[3] == "read")
    loose = [group(model(bound([(shelf, volume, 0.0)]), material=own_skin), visible=computed(lambda: not reads()))]
    if volume + 1 < BOOKS:
        loose += [group(model(bound([(shelf, volume + 1, leans)]), material=own_skin), visible=computed(lambda leans=leans: reads() == bool(leans)))
                  for leans in (0.0, LEANS)]
    home = against(FAR_WALLS[wall])
    walls = [group(model(bound(taken), material=own_skin), loose, position=tuple(home[0][0]), rotation=tuple(home[1][0]))]
    for variant in range(2):                                 # two drawings of each wall, laid by turns
        some = places_of([(along, floor) for along, floor in near if (along + floor) % 2 == variant] or [(0, 0)])
        others = places_of([(along, floor) for along, floor in built if (along + floor) % 2 == variant])
        for index, (turn, skin) in enumerate(zip(FAR_WALLS, skins[variant], strict=True)):
            here = some if variant or index != wall else some[np.abs(some).max(1) > 1e-6]
            walls.append(in_rooms(here, model(bound(standing(OUT[variant])), material=skin), *against(turn)))
        skins[variant].append(others)

    empty_glass = mirror(time, room, False)
    cells = places_of(near)
    beside = places_of([(NEAR, floor) for floor in range(-3, 4)])
    front = scene(
        bookcases(cells, FAR_WALLS), walls, shell(cells), halls(cells), lamps(cells),
        lit(places_of([(0, 0)]), shadows=True), lit(cells[np.abs(cells).max(1) > 1e-6]), lit(beside),
        cuts(cells, WASH), inlay(time), walker(time), people(room, 0, NEAR), thrown(time),
        mirror(time, room, True)(places_of([(0, 0)])), empty_glass(cells[np.abs(cells).max(1) > 1e-6]),
        **seen(2 * AXIS[0]), background=None)

    cells, ends = places_of(built), places_of(painted)
    back = scene(
        [bookcases(others, FAR_WALLS, two) for *two, others in skins], shell(cells), halls(cells), lamps(cells),
        lit(cells), lit(places_of([(NEAR - 1, floor) for floor in range(-3, 4)])), cuts(cells, color.mix(WASH, "#1c0b0a", 0.3)),
        people(room, NEAR, ROUND), empty_glass(cells), end_of_the_row(ends),
        **seen(2 * max(AXIS[0], WIDTH - AXIS[0])), background=DUSK)
    return [back, front]


def end_of_the_row(cells):
    """The rooms so far down that a wall of books is a few points of the sheet: two walls, a floor and a ceiling, each a drawing
    of what its lamps give it, and the lamps."""
    def pool(width, height, spots, paint, bright):
        pen = Graphics(width, height)
        pen.no_stroke()
        pen.fill(paint)
        pen.rect(0, 0, width, height)
        for x, y in spots:
            pen.fill(Gradient.radial(x * width, y * height, 0.5 * width, [(bright, 0), (color.with_alpha(bright, 0), 1)]))
            pen.rect(0, 0, width, height)
        return material(unlit=True, color_texture=texture(pen, density=1))

    long, wide, middle = PITCH - 2 * (REACH - WELL), CUT + REACH, -REACH - HALL / 2
    lamp = [(0.6, 0.25), (0.6, 0.75)]
    return [
        [in_rooms(cells, plane(FACE, HIGH, material=pool(32, 32, [(0.5, 0.1)], "#2c1b0e", "#d6a660")), *against(turn, DEEP, 0, HIGH / 2))
         for turn in FAR_WALLS],
        in_rooms(cells, plane(wide, long, material=pool(32, 64, lamp, "#1a0f07", "#8a5a2f")), [((CUT - REACH) / 2, 0, middle)], (-pi / 2, 0, 0)),
        in_rooms(cells, plane(wide, long, material=pool(32, 64, lamp, "#3a2b18", "#ffe6b4")), [((CUT - REACH) / 2, -FLOOR, middle)], (pi / 2, 0, 0)),
        in_rooms(cells, plane(HALL, HIGH, material=pool(32, 32, [(0.1, 0.4), (0.9, 0.4)], "#1c1209", "#6b5433")), [(-DOOR, HIGH / 2, middle)], (0, pi / 2, 0)),
        in_rooms(cells, plane(long, FLOOR, material=material("#43201a", unlit=True)), [(CUT + 0.004, -FLOOR / 2, middle)], (0, pi / 2, 0)),
        lamps(cells, plain=True),
    ]


# The arithmetic of the numbering, and of the floor.

FIGURES = int(LETTERS * log10(len(SYMBOLS))) + 1             # how many figures the count of all the books has
ROOM_FIGURES = int(LETTERS * log10(len(SYMBOLS)) - log10(ROOMFUL)) + 1
LAST_ROOM = pow(len(SYMBOLS), LETTERS, ROOMFUL)              # the rooms do not come out even, and one is not full


def joined(turn, limit=60):
    """The rooms of a walker who goes in by one free side and out by the other, so far round, until he is back. Every hall leads
    from the one side of a room to the other of the next, so he always turns the same way."""
    x, z, heading, rooms = 0.0, 0.0, 0.0, []
    while len(rooms) < limit:
        rooms.append((x, z, heading))
        heading += pi - turn
        x, z = x + PITCH * sin(heading), z - PITCH * cos(heading)
        if hypot(x, z) < 1e-6:
            return rooms, True
    return rooms, False


def one_book_of(letters):
    """In one book of how many a word of so many letters stands, once or more: in a book it has as many places to begin at as
    there are letters, and at each it is as likely as any other word."""
    return 1 / (1 - exp(-LETTERS / len(SYMBOLS)**letters))


def grouped(number):
    """A whole number with its figures in threes, from ten thousand on."""
    return str(number) if number < 10000 else f"{number:,}".replace(",", "\N{NO-BREAK SPACE}")


def in_short(number):
    """A room as he writes it where there is little place: of a long number the last three figures, for those before stay."""
    return grouped(number) if number < 10**7 else f"\N{HORIZONTAL ELLIPSIS}{number % 1000:03}"


# The notebook: squared paper, one hand, and a pen that is dipped.

SQUARE = 8.6
LEFT, RIGHT, TOP = 38, 806, FOOT
COPIED = RIGHT + 6.6 * SQUARE, TOP + 6.5 * SQUARE            # where the first letter of a copied page goes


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
        return color.with_alpha(ink, 1 - 0.3 * spent**2)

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
    """The notebook, open on a table: a red cloth cover, the leaves under the two pages, which arch and dive to the fold where
    they are sewn, and the ruling."""
    middle = RIGHT - 6
    pen.no_stroke()
    pen.fill("#241509")
    pen.rect(0, TOP - 8, WIDTH, HEIGHT)
    pen.fill(fills.turbulence("#00000000", "#0a0402c0", type="fractalNoise", base_frequency=(0.004, 0.09), num_octaves=4, seed=6))
    pen.rect(0, TOP - 8, WIDTH, HEIGHT)
    with pen.layer(shadow=(0, 4, 14, "#000000e0")):
        pen.fill("#5d1a14")
        pen.path(Path.rounded_rect(LEFT - 25, TOP - 5, 2 * (middle - LEFT) + 50, HEIGHT, 7))
    pen.fill(fills.turbulence("#00000000", "#1a000070", type="fractalNoise", base_frequency=(0.7, 0.7), num_octaves=2, seed=3))
    pen.path(Path.rounded_rect(LEFT - 25, TOP - 5, 2 * (middle - LEFT) + 50, HEIGHT, 7))

    def leaf(side, out, up):
        """The outline of a page and what is under it, from the fold outward."""
        edge = middle + side * (middle - LEFT + out)
        page = Path()
        page.move_to(middle, HEIGHT + 20)
        page.line_to(middle, TOP + 17)
        page.bezier_curve_to(middle + side * 22, TOP + 4 - up, middle + side * 90, TOP + 1 - up, middle + side * 230, TOP + 1 - up)
        page.bezier_curve_to(middle + side * 480, TOP + 1 - up, edge - side * 60, TOP + 3 - up, edge, TOP + 6 - up)
        page.line_to(edge, HEIGHT + 20)
        page.close()
        return page

    for side in (-1, 1):
        for depth in range(9, 0, -1):
            pen.fill("#a8976f" if depth % 2 else "#ded0ab")
            pen.path(leaf(side, 1.7 * depth, 0.35 * depth))
        ends = middle, middle + side * (middle - LEFT)
        shades = [("#7d6b48", 0), ("#c2b086", 0.012), ("#dccea6", 0.05), ("#ebe0be", 0.16), ("#e6dab5", 0.7), ("#dccfa8", 0.96), ("#cdbc8f", 1)]
        page = leaf(side, 0, 0)
        pen.fill(Gradient.linear(ends[0], 0, ends[1], 0, shades))
        pen.path(page)
        pen.fill(fills.turbulence("#6b4a1800", "#6b4a182e", type="fractalNoise", base_frequency=(0.012, 0.016), num_octaves=5, seed=8))
        pen.path(page)
        with pen.layer(clip=page):
            down = np.arange(TOP + SQUARE / 2, HEIGHT, SQUARE)
            first = COPIED[0] - 60 * SQUARE if side > 0 else LEFT
            across = np.arange(first, WIDTH, SQUARE)
            across = across[(across - middle) * side > 6]
            pen.stroke("#5f86a038")
            pen.stroke_width(0.6)
            pen.lines(np.concatenate([np.column_stack([0 * down + min(ends), down, 0 * down + max(ends), down]),
                                      np.column_stack([across, 0 * across + TOP, across, 0 * across + HEIGHT])]))
            if side > 0:
                pen.stroke("#a8321f50")
                pen.line(COPIED[0] - SQUARE, TOP, COPIED[0] - SQUARE, HEIGHT)
            pen.no_stroke()
    pen.fill("#d9cba4")
    for y in (TOP + 60, TOP + 180, TOP + 300):               # the thread shows where it passes through the fold
        pen.rect(middle - 0.7, y, 1.4, 34)


PLAN = LEFT + 2 * SQUARE, TOP + 4.6 * SQUARE, 43 * SQUARE, 24 * SQUARE
SHOWN = 3                                                    # the rooms of his own row on one plan; after them he draws the next
SCALE = PLAN[2] / (2.72 * PITCH)
BESIDE = 1.75 + SIDE + 0.12                                  # from row to row, so that a room fills the corner by a hall


def on_the_plan(across, along):
    """Where on the notebook a place of the floor is, across the row and along it from the first room shown."""
    return PLAN[0] + (0.42 * PITCH - np.asarray(along)) * SCALE, PLAN[1] + PLAN[3] / 2 + np.asarray(across) * SCALE


def floor_plan(pen):
    """A floor cut at the height of the chest: what is built is hatched. Answers how many rooms are drawn whole or in part."""
    x, y, width, height = PLAN
    frame, turned = Path.rect(x, y, width, height), CORNERS[:, ::-1]  # the rows run across the page
    rooms = []
    for row in range(-2, 3):
        for place in range(-1, SHOWN + 1):
            across, along = row * BESIDE, -(place + row % 2 / 2) * PITCH
            left, top = on_the_plan(across, along)
            if x - REACH * SCALE < left < x + width + REACH * SCALE and y - SIDE * SCALE < top < y + height + SIDE * SCALE:
                rooms.append((float(left), float(top)))
    halls = [(left - PITCH * SCALE, top) for left, top in rooms if left < x + 1.5 * PITCH * SCALE] + rooms
    room = [Path.polygon(turned * (SIDE - 0.05)), Path.rect(REACH - 0.2, -DOOR, HALL + 0.4, 2 * DOOR),
            Path.rect(REACH + 0.06, -1.7, CLOSET, 1.22), Path.circle(REACH + CLOSET + 0.1 + STAIR, -DOOR - STAIR, STAIR),
            Path.rect(REACH + HALL - CLOSET - 0.06, DOOR + 0.06, CLOSET, 0.6), Path.rect(REACH + HALL - CLOSET / 2 - 0.26, 0, 0.4, DOOR + 0.2),
            Path.rect(REACH + 0.17, -DOOR - 0.2, 0.4, 0.3), Path.rect(REACH + CLOSET + 0.4, -DOOR - 0.3, 0.8, 0.4)]
    free = paths.union(*(part.transformed([SCALE, 0, 0, SCALE, left, top]) for left, top in halls for part in room))
    walls = paths.subtract(frame, free)
    pen.no_stroke()
    pen.fill("#efe6c880")
    pen.path(paths.intersect(frame, free))
    pen.fill(color.with_alpha(INK, 0.10))
    pen.path(walls)
    with pen.layer(clip=walls):
        pen.stroke(color.with_alpha(INK, 0.55))
        pen.stroke_width(0.55)
        starts = np.arange(x - height, x + width, 3.1)
        pen.lines(np.column_stack([starts, 0 * starts + y + height, starts + height, 0 * starts + y]))
    pen.no_fill()
    with pen.layer(clip=frame):
        pen.stroke(INK)
        pen.stroke_width(1.0)
        pen.path(free)
        for left, top in halls:
            at = np.array([left, top])
            pen.stroke_width(0.6)
            for turn in SIXTHS[[1, 2, 4, 5]]:
                way, out = np.array([-sin(turn), cos(turn)]), np.array([cos(turn), sin(turn)])
                foot = at + (out * (REACH - 0.05) + VOLUMES[::2, None] * way) * SCALE
                pen.lines(np.hstack([foot, foot - out * PAGE[0] * SCALE]))
            middle, spokes = at + np.array([REACH + CLOSET + 0.1 + STAIR, -DOOR - STAIR]) * SCALE, np.arange(TREADS) * tau / TREADS
            pen.lines(np.hstack([np.tile(middle, (TREADS, 1)), middle + STAIR * SCALE * np.column_stack([np.cos(spokes), np.sin(spokes)])]))
            pen.polygon(turned * RIM * SCALE + at)
            pen.polygon(turned * (RIM - 0.12) * SCALE + at)
            pen.stroke("#3f7f9a")
            pen.stroke_width(2)
            pen.line(left - (PANE_Z + GLASS / 2) * SCALE, top - DOOR * SCALE, left - (PANE_Z - GLASS / 2) * SCALE, top - DOOR * SCALE)
            pen.stroke(INK)
        pen.no_stroke()
        pen.fill("#c8842a")
        for left, top in rooms:
            for across, _, along in LAMPS:
                pen.circle(left - along * SCALE, top + across * SCALE, 2.0)
        # Where the picture over the notebook is cut.
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(0.8)
        pen.stroke_dasharray((9, 3, 1.5, 3))
        level = on_the_plan(CUT, 0)[1]
        pen.line(x, level, x + width, level)
        pen.stroke_dasharray(None)
        pen.no_stroke()
    hand = Hand(pen, 4)
    hand.line((x, y), (x + width, y), (x + width, y + height), (x, y + height), (x, y), width=0.9)
    at, top = on_the_plan(0, 0)
    for name, along, across in (("1", REACH + 0.37, -1.05), ("2", REACH + CLOSET + 0.1 + STAIR, -0.62), ("3", -PANE_Z, -0.72),
                                ("4", REACH + HALL - 0.37, 0.98)):
        for hall in range(SHOWN):
            place = at + (along + hall * PITCH) * SCALE
            if place < x + width - 5:
                pen.fill("#e9dfbd")
                pen.circle(place, top + across * SCALE, 5.6)
                hand.write(name, place, top + across * SCALE + 3.6, 11, align="center")
    return sum(x < left + REACH * SCALE and left - REACH * SCALE < x + width for left, _ in rooms)


def way_on_the_plan(time):
    """What he adds to the plan as he goes: the number of each room he has come to, and his way as far as he has walked it."""
    @computed
    def gone():
        room, _, share, _ = story(time())
        return room, round(share * (len(COURSE) - 1))

    def draw(pen):
        room, steps = gone()
        first, shown = room - room % SHOWN, room % SHOWN
        way = [COURSE - (0, PITCH * place) for place in range(-1 if first else 0, shown)] + [COURSE[:steps + 1] - (0, PITCH * shown)]
        across, along = np.concatenate(way).T
        with pen.layer(clip=Path.rect(*PLAN)):
            pen.no_fill()
            pen.stroke_linejoin("round")
            left, top = on_the_plan(across, along)
            pen.stroke(RED)
            pen.stroke_width(2.2)
            pen.path(Path.polygon(np.column_stack([left, top]), closed=False))
            pen.no_stroke()
            pen.fill(RED)
            pen.circle(float(left[-1]), float(top[-1]), 3.4)
        hand = Hand(pen, first)
        for place in range(shown + 1):
            left, top = on_the_plan(0, -PITCH * place)
            hand.write(in_short(START + first + place), float(left), float(top) + 4, 12, RED if place == shown else INK, "center")

    return canvas(draw, classes="whole")


def four_ways(pen, x, y, width):
    """The ways the free sides of a room can lie, each walked by the program from room to room: one, as first printed, and two."""
    hand = Hand(pen, 6)
    every = ((None, ("one, as printed", "in 1941:"), "stops after 2 rooms"), (pi / 3, ("two, side by side:", ""), "back after"),
             (2 * pi / 3, ("two, one wall", "between them:"), "back after"), (pi, ("two, opposite,", "as they are here:"), "goes on"))
    for index, (turn, name, told) in enumerate(every):
        rooms, back = joined(turn) if turn else ([(0, 0, 0), (0, -PITCH, pi)], False)
        shown = rooms if back or not turn else rooms[:3]
        spots = np.array([(across, along) for across, along, _ in shown])
        middle, unit = (spots.max(0) + spots.min(0)) / 2, {3: 5.0, 6: 3.5}.get(len(rooms), 5.0)
        with pen.state():
            pen.translate(x + width * (index + 0.5) / 4, y + 30)
            if not back:
                pen.rotate(pi / 2)
            for place, (across, along, heading) in enumerate(shown):
                with pen.state():
                    pen.translate((across - middle[0]) * unit, (along - middle[1]) * unit)
                    pen.rotate(heading)
                    corners = CORNERS * SIDE * unit
                    # He came in from below, and goes out by the side so far round from it.
                    pen.stroke(INK)
                    pen.stroke_width(1.5)
                    out = np.array([sin(pi - turn), -cos(pi - turn)]) if turn else np.array([0, 0])
                    door = 1 if turn else -1
                    for start, end in zip(range(6), (1, 2, 3, 4, 5, 0)):
                        side = (corners[start] + corners[end]) / 2 / (REACH * unit)
                        if side @ (0, door) < 0.9 and side @ out < 0.9:
                            pen.line(*corners[start], *corners[end])
                    pen.stroke(RED)
                    pen.stroke_width(0.9)
                    pen.line(0, door * PITCH / 2 * unit, 0, 0)
                    pen.line(0, 0, *(out * PITCH / 2 * unit))
                    pen.no_stroke()
                    if not turn:
                        pen.fill(RED)
                        pen.circle(0, 0, 1.8)
        centre = x + width * (index + 0.5) / 4
        hand.write(name[0], centre, y + 74, 11, align="center")
        hand.write(name[1] or (f"{told} {len(rooms)} rooms" if back else told), centre, y + 87, 11, INK if name[1] else RED, "center")
        if name[1]:
            hand.write(f"{told} {len(rooms)} rooms" if back else told, centre, y + 100, 11, RED, "center")
    hand.write("A second side of every room is free since the printing of 1956.", x, y + 117, 11.5)


SHELF = PLAN[0] + 45.6 * SQUARE, TOP + 2.2 * SQUARE, 39.2 * SQUARE  # where he draws the shelf, and how wide


def one_shelf(time):
    """The shelf he opens in every room, measured: its books with what is lettered on them there, and the board as it hangs."""
    room = computed(lambda: story(time())[0])

    def draw(pen):
        hand = Hand(pen, 9)
        x, y, width = SHELF
        wall, shelf, volume = PLACE
        unit = width / FACE
        base, left = y + (PAGE[1] + 0.02) * unit, x + UPRIGHT * unit
        names = lettered(START + room(), wall)[2 * BOOKS * (shelf - 1):]
        for index in range(BOOKS):
            taken = index == volume - 1
            start, wide = left + index * RUN / BOOKS * unit, RUN / BOOKS * unit
            low, tall = base + float(sag(VOLUMES[index], shelf - 1)) * unit, PAGE[1] * unit
            ink = RED if taken else INK
            pen.no_fill()
            pen.stroke(color.with_alpha(ink, 1.0 if taken else 0.6))
            pen.stroke_width(1.1 if taken else 0.7)
            pen.rect(start + 0.4, low - tall, wide - 0.8, tall)
            pen.lines([(start + 0.6, low - up * tall, start + wide - 0.6, low - up * tall) for up in CORDS])
            pen.no_stroke()
            with pen.state():
                pen.translate(start + wide / 2 + 2.6, low - 0.2 * tall)
                pen.rotate(-pi / 2)
                hand.write(names[2 * index].lower(), 0, 0, 8.6, ink)
        board = [(x + (UPRIGHT + share * RUN) * unit, base + 1 + float(sag((share - 0.5) * RUN, shelf - 1)) * unit) for share in np.linspace(0, 1, 16)]
        hand.line(*board, width=1.3)
        hand.line(*[(across, down + BOARD * unit) for across, down in board], width=1.0)
        for side in (x, x + (FACE - UPRIGHT) * unit):
            hand.line((side, y - 4), (side, base + 10), width=1)
            hand.line((side + UPRIGHT * unit, y - 4), (side + UPRIGHT * unit, base + 10), width=1)
        hand.write(f"Shelf {shelf} of wall {wall} in room {in_short(START + room())}: {RUN:.2f} m of books,", x, base + 30, 12.5)
        hand.write(f"{LOAD:.0f} kg. The board gives {GIVES * AGES[shelf - 1] * 1000:.0f} mm, "
                   f"the worst of the wall {GIVES * AGES.max() * 1000:.0f} mm.", x, base + 45, 12.5)

    return canvas(draw, classes="whole")


def studies(pen):
    """The left page: what he has measured and worked out."""
    hand = Hand(pen, 1)
    x, y, width, height = PLAN
    hand.write("Notebook of a traveller", x, TOP + 3.4 * SQUARE, 21)
    shown = floor_plan(pen)
    base = y + height + 14
    hand.write(f"A floor, {shown} rooms whole or in part. Broken red: the picture is cut here.", x, base, 12)
    hand.write("1 to sleep, standing   2 stair   3 mirror   4 the other closet", x, base + 14.5, 12)
    hand.write("The next rows touch mine, but no door leads to them.", x, base + 29, 12)
    metres = 3
    end = x + width
    hand.line((end - metres * SCALE, base + 26), (end, base + 26), width=1)
    for place in range(metres + 1):
        hand.line((end - place * SCALE, base + 22), (end - place * SCALE, base + 26), width=0.8, slack=0)
    hand.write(f"{metres} m", end - metres * SCALE - 4, base + 28, 11, align="right")
    four_ways(pen, x, base + 32, width)

    x, y, wide = SHELF
    leading, size, *place = address_of(PHRASE)
    y += (PAGE[1] + 0.02) * wide / FACE + 68
    for name, value in (
        ("in a book", f"{PAGES} pages × {LINES} lines × {COLUMNS} letters = {grouped(LETTERS)}"),
        ("in a room", f"{SIDES - FREE} walls × {SHELVES} × {BOOKS} = {ROOMFUL} books, {ROOMFUL * HEAVY / 1000:.2f} tonnes"),
        ("all the books", f"{len(SYMBOLS)} symbols, so {len(SYMBOLS)} to the power {grouped(LETTERS)}:"),
        ("", f"a number of {grouped(FIGURES)} figures"),
        ("all the rooms", f"a number of {grouped(ROOM_FIGURES)} figures,"),
        ("", f"and the last holds only {LAST_ROOM} books, not {ROOMFUL}"),
    ):
        hand.write(name, x, y, 12.5, RED)
        hand.write(value, x + 8.8 * SQUARE, y, 12.5)
        y += 16.4
    y += 5
    hand.write("a word of", x, y, 12.5, RED)
    hand.write("stands, on average, in one book", x + 8.8 * SQUARE, y, 12.5)
    for letters in range(4, 9):
        y += 15.4
        books = one_book_of(letters)
        hand.write(f"{letters} letters", x, y, 12.5)
        told = f"of {books:.2f}" if books < 2 else f"of {books:.1f}" if books < 100 else f"of {grouped(round(books))}"
        hand.write(told + (f", all of {grouped(round(books / ROOMFUL))} rooms" if books > ROOMFUL else ""), x + 8.8 * SQUARE, y, 12.5)
    y += 21
    hand.write(f"The book that says only “{PHRASE}”:", x, y, 12.5, RED)
    after = hand.write(f"wall {place[0]}, shelf {place[1]}, volume {place[2]}, in room {leading:.6f} × 10", x, y + 16, 12.5)
    hand.write(grouped(size), after + 1, y + 11, 8.5)
    y += 37
    past = [(2 * 9.81 * (RAIL + 0.3 + STOREY * floors))**0.5 for floors in (1, 11)]
    hand.write("A volume thrown from the floor above me falls past mine", x, y, 12.5)
    hand.write(f"at {past[0]:.0f} m a second, and ten floors down at {past[1]:.0f}, but for the air.", x, y + 15.4, 12.5)


WRITING = 0.72                                               # the share of his stay in which he copies the page


def copied_page(time):
    """The right page: where he is, the page he found there a letter to a square, and how far the word got."""
    measure = Graphics(10, 10).text_layout(SYMBOLS[1:], font_family=HAND, font_size=9.8, font_weight=700)
    marks = {SYMBOLS[1 + glyph.character]: (measure.outline(glyph), glyph.advance) for glyph in measure.glyphs}

    @computed
    def written():
        room, since, _, _ = story(time())
        count = min(max((since - 0.4) / (STAY * WRITING), 0), 1) * LINES * COLUMNS
        return room, int(count // 16) * 16, since > STAY * WRITING + 0.8

    @cache
    def laid(room):
        leaf = "".join(opened(START + room)[2])
        chance = np.random.default_rng(room + 30)
        spent = np.concatenate([np.linspace(0, 1, chance.integers(150, 260)) for _ in range(40)])[:len(leaf)]
        index = np.arange(len(leaf))
        letters = np.array(list(leaf))
        places = np.column_stack([COPIED[0] + (index % COLUMNS + 0.5) * SQUARE, COPIED[1] + (index // COLUMNS + 0.72) * SQUARE])
        places = places + chance.normal(0, (0.3, 0.2), places.shape)
        ink = np.column_stack([np.tile(color.rgba(INK)[:3], (len(leaf), 1)), 1 - 0.22 * spent**2])
        return [(marks[letter], index[letters == letter], places, chance.normal(0, 0.05, len(leaf)), chance.normal(0.98, 0.04, len(leaf)), ink)
                for letter in SYMBOLS[1:]]

    def draw(pen):
        room, count, judged = written()
        word, page, lines, matched, (line, place), _ = opened(START + room)
        hand = Hand(pen, room)
        wall, shelf, volume = PLACE
        whole = matched == len(word)
        hand.write(f"Room {grouped(START + room)}, wall {wall}, shelf {shelf}, volume {volume}", COPIED[0], TOP + 3.4 * SQUARE, 21)
        hand.write(f"page {page}", COPIED[0] + COLUMNS * SQUARE, TOP + 3.4 * SQUARE, 21, align="right")
        end = hand.write(f"I look for “{word}”. This is the page as it stands, {LINES} lines of {COLUMNS}.", COPIED[0], TOP + 5.5 * SQUARE, 12.5, RED)
        if judged:
            told = f"Here it is, whole. Next: “{opened(START + room + 1)[0]}”." if whole else f"It holds “{word[:matched]}” and no more."
            hand.write(told, end + 8, TOP + 5.5 * SQUARE, 12.5, RED)
        pen.no_stroke()
        for (mark, advance), index, places, lean, large, ink in laid(room):
            index = index[:np.searchsorted(index, count)]
            pen.instances(mark, places[index] - (advance / 2, 0), rotate=lean[index], scale=large[index], fill=ink[index])
        for number in range(5, LINES + 1, 5):
            if number * COLUMNS <= count:
                hand.write(str(number), COPIED[0] - 1.6 * SQUARE, COPIED[1] + (number - 0.25) * SQUARE, 10, align="right")
        if judged:
            # The rules go between the feet of these letters, none of which hangs, and the heads of the next line.
            x, y = COPIED[0] + place * SQUARE, COPIED[1] + (line + 0.72) * SQUARE
            for drop in (1.5, 3.2)[:1 + whole]:
                hand.line((x - 1, y + drop), (x + matched * SQUARE + 1, y + drop), ink=RED, width=1.0, slack=0.2)
            for edge in (COPIED[0] - 6, COPIED[0] + COLUMNS * SQUARE + 1):
                hand.line((edge, y - 3), (edge + 5, y - 3), ink=RED, width=1.6, slack=0.2)
        foot = COPIED[1] + (LINES + 1.6) * SQUARE
        x = hand.write("Till now: ", COPIED[0], foot, 12.5)
        for earlier in range(max(room - 5, 0), room + judged):
            sought, page, _, matched, *_ = opened(START + earlier)
            x = hand.write(f"{in_short(START + earlier)} {sought[:matched]} p. {page}    ", x, foot, 12.5, RED if matched == len(sought) else INK)

    return canvas(draw, classes="whole")


# The words in the dark, and the room measured.


def measured_room(pen):
    """One wall of the room as a builder draws it, with a man before it, and how much light comes to each shelf."""
    room, base = 62, pen.height - 26                         # what the figures beside it take, and where its floor is
    unit = min((pen.width - room) / FACE, (base - 2) / HIGH)
    left, end = 1, 1 + FACE * unit
    pale, faint = "#cdb98e", "#8f7f5e"
    pen.no_fill()
    pen.stroke(faint)
    pen.stroke_width(0.7)
    pen.rect(left, base - HIGH * unit, FACE * unit, HIGH * unit)
    pen.line(left, base - (HIGH - CORNICE) * unit, end, base - (HIGH - CORNICE) * unit)
    middles = left + (VOLUMES + FACE / 2) * unit
    for shelf, up in enumerate(SHELF_TOPS):
        given = sag(VOLUMES, shelf)
        for thick in (0, BOARD):
            pen.path(Path.polygon(np.column_stack([middles, base - (up - thick - given) * unit]), closed=False))
        pen.lines(np.column_stack([middles, base - (up - given) * unit, middles, base - (up - given + PAGE[1]) * unit]))
    wall, shelf, volume = PLACE
    pen.stroke("#e0502f")
    pen.stroke_width(2.4)
    foot = SHELF_TOPS[shelf - 1] - float(sag(VOLUMES[volume - 1], shelf - 1))
    pen.line(middles[volume - 1], base - foot * unit, middles[volume - 1], base - (foot + PAGE[1]) * unit)
    pen.no_stroke()
    man = Path.from_svg("M -8 0 L -7 -26 L -14 -28 L -13 -62 C -20 -66 -19 -76 -17 -86 C -15 -92 -7 -92 -4 -94 L -4 -97 C -9 -103 -7 -113 0 -113"
                        " C 7 -113 9 -103 4 -97 L 4 -94 C 7 -92 15 -92 17 -86 C 19 -76 20 -66 13 -62 L 14 -28 L 7 -26 L 8 0 L 1 0 L 0 -26 L -1 0 Z")
    pen.fill("#141c1a")
    pen.stroke(pale)
    pen.stroke_width(0.8)
    with pen.state():
        pen.translate(left + 0.3 * FACE * unit, base)
        pen.scale(PERSON * unit / 113)
        pen.path(man)
    pen.no_stroke()
    pen.fill(pale)
    pen.text_style(BOOK, 10.5)
    turn = FAR_WALLS[wall - 1]
    for up in SHELF_TOPS:
        light = lux(against(turn, DEEP, VOLUMES, up + PAGE[1] / 2)[0], np.array([sin(turn), 0, cos(turn)]))
        pen.text(f"{light.min():.0f}–{light.max():.0f} lux", end + 8, base - (up + 0.12) * unit)
    pen.stroke(faint)
    pen.lines([(left, base + 9, end, base + 9), (left, base + 5, left, base + 13), (end, base + 5, end, base + 13)])
    pen.no_stroke()
    pen.text(f"{HIGH:.2f} m high", end + 8, base)
    pen.text(f"a man {PERSON:.2f}", end + 8, base + 13)
    pen.text_align("center")
    pen.text(f"{FACE:.2f} m", (left + end) / 2, base + 22)


STYLESHEET = [
    rule(":root", background=DUSK, color="#d8c5a0", font_family=BOOK, line_height=1),
    rule(".whole", position="absolute", inset=0),
    rule(".placed", position="absolute"),
    rule(".fact", font_size=13, line_height="17px", color="#b9a67f"),
    rule(".now", font_size=15, line_height="20px", color="#e5d4ac"),
]


def beside(time, room):
    """What stands in the dark at the end of the row: the name of the piece, what is counted in the picture, the room."""
    standing_there = len(ROOMS)
    burning = int(reached((places_of(ROOMS)[:, None] + LAMPS).reshape(-1, 3)).sum())

    years = int(LETTERS * log10(len(SYMBOLS)) - log10(ROOMFUL) + log10((STAY + GO + LOOK) / 31557600)) + 1

    def now():
        at, _, share, _ = story(time())
        word, read = opened(START + at)[0], at + 1           # he has the volume of a room in his hands from when he is in it
        return (f"Room {grouped(START + at)}\n{(at + share) * LONG:.0f} m walked, {read} book{'s' * (read != 1)} opened\n"
                f"“{word}” is in one book of {one_book_of(len(word)):.1f}")

    def met():
        return (f"At one man to three rooms, as it is told of older days, {grouped(round(standing_there / 3))} would be here. "
                f"{found(room())} can be found.")

    return column(
        text("JORGE LUIS BORGES, 1941", font_size=11, letter_spacing=1.8),
        text("La Biblioteca", font_size=43, letter_spacing=-0.5, color="#e5d4ac", margin_top=14),
        text("de Babel", font_size=43, letter_spacing=-0.5, color="#c9a468", margin_top=2),
        text("Una galería es una medida.\nLa búsqueda no tiene término.", font_size=16, line_height="22px", color="#c4b590", margin_top=14),
        text(f"{grouped(standing_there)} rooms are cut open here. The cut leaves each of them two walls, "
             f"{grouped(standing_there * ROOMFUL // 2)} books in all, "
             f"and the eye reaches {grouped(burning)} of their {grouped(2 * standing_there)} lamps.", classes="fact", margin_top=26),
        text(computed(met), classes="fact", margin_top=8),
        text(f"To cross every room once at his pace takes a number of years that has {grouped(years)} figures.", classes="fact", margin_top=8),
        text(computed(now), classes="now", margin_top=22),
        canvas(measured_room, width=262, height=FOOT - 595, margin_top=20),
        text(f"A lamp gives {LUMENS} lumens. A library today lights its shelves to 200 lux and a page to 500; the page in his hands has "
             f"{on_his_page():.0f}.", classes="fact", margin_top=12),
        classes="placed", left=1306, top=32, width=262)


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=38.65, tags=("Studies/Literature", "Diagrams/Architecture"))
def borges_library():
    time = use_time()
    room = computed(lambda: story(time())[0])
    return box(library(time, room), beside(time, room), canvas(paper, classes="whole"), canvas(studies, classes="whole"),
               one_shelf(time), way_on_the_plan(time), copied_page(time), stylesheet=STYLESHEET)
