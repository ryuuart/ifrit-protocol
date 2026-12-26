"""The library, from the size of a leaf of paper to what an eye sees of it.

The tale counts and a builder measures. A volume is its leaves and two boards; a shelf is thirty-two of them; a side of the room
is a shelf, its two uprights and what the shelves of the next walls take of the corners; the storey is five shelves and a
floor. Doors, lamps and wells are what those leave. Every room is the same room, so what is worked out of one, the light on
its walls among it, is worked out once.

In a place of its own a room has x across the row, y up from its floor and z along the row, toward the eye.
"""

from collections import namedtuple
from functools import cached_property
from itertools import pairwise
from math import cos, pi, sin, tau

import numpy as np

from sigil import Path, paths

from .board import BARE, CARMINE, HEIGHT, PALE_WOOD, WIDTH, WOOD, stroked
from .numbering import BOOKS, PAGES, SHELVES

PERSON = 1.70
TREADS = 13                                                  # one turn of the stair to a storey, so that every hall is alike
BOUNDS = (0.12, 0.3, 0.7, 1.4, 2.6, 4.0, 5.3)                # lux: a coat goes wherever less falls than each of these
COATS = len(BOUNDS)
NEAR, MIDDLE, FAR = 17.0, 62.0, 700.0                        # metres from the eye: as far a book is drawn, a shelf is, a floor is

#: A flat part of a room: its outline in two measures of its own, how those are put in the room, which way it faces, whether it
#: is lit through the doors, and its pigment.
Surface = namedtuple("Surface", "outline put facing hall pigment", defaults=(False, BARE))


def on_floor(places):
    places = np.asarray(places, float)
    return np.stack([places[..., 0], 0 * places[..., 0], places[..., 1]], -1)


def upright(foot, way):
    """Puts places measured along a wall and up it into the room: the wall is given by its foot and the way it goes."""
    foot, way = np.asarray(foot, float), np.asarray(way, float)
    return lambda places: foot + np.asarray(places)[..., :1] * way + np.asarray(places)[..., 1:2] * np.array([0, 1, 0])


def ring_of(path):
    return [np.array(part.points(0.002)) for part in path.subpaths() if len(part.points(0.002)) > 2]


def rings_over(field, across, along, bound):
    """The closed lines round where a field is over a bound, ``across`` and ``along`` being its axes, by marching squares. A
    contour in the library is one of a picture's cover and is drawn as pixels; these are wanted as places, to be put on a wall
    and seen from afar."""
    padded = np.full((field.shape[0] + 2, field.shape[1] + 2), -1.0)
    padded[1:-1, 1:-1] = field - bound
    xs = np.concatenate([[across[0] - 1e-4], across, [across[-1] + 1e-4]])
    ys = np.concatenate([[along[0] - 1e-4], along, [along[-1] + 1e-4]])
    after, inside = {}, padded > 0
    for row, column in np.argwhere(inside[:-1, :-1] | inside[1:, :-1] | inside[:-1, 1:] | inside[1:, 1:]):
        ring = [(row, column), (row, column + 1), (row + 1, column + 1), (row + 1, column)]
        kinds = [bool(inside[corner]) for corner in ring]
        # Going round a square, a line is entered where inside gives way to outside and left where it begins again.
        leaves = [side for side in range(4) if kinds[side] and not kinds[(side + 1) % 4]]
        enters = [side for side in range(4) if not kinds[side] and kinds[(side + 1) % 4]]
        for out in leaves:
            into = min(enters, key=lambda side: (side - out) % 4)
            edges = [tuple(sorted((ring[side], ring[(side + 1) % 4]))) for side in (out, into)]
            after[edges[0]] = edges[1]

    def place(edge):
        (row, column), (next_row, next_column) = edge
        share = padded[row, column] / (padded[row, column] - padded[next_row, next_column])
        return xs[column] + (xs[next_column] - xs[column]) * share, ys[row] + (ys[next_row] - ys[row]) * share

    rings = []
    while after:
        first, now = after.popitem()
        ring = [place(first)]
        while now != first and now in after:
            ring.append(place(now))
            now = after.pop(now)
        if len(ring) > 3:
            rings.append(np.array(ring))
    return rings


class Library:
    """The measures of the building, in metres, and what of it can be seen."""

    def __init__(self, leaf, page, lumens):
        self.leaf, self.page, self.lumens = leaf, page, lumens
        self.thick = PAGES / 2 * leaf + 0.008
        self.run, self.upright, self.board, self.plinth, self.cornice = BOOKS * self.thick * 1.012, 0.034, 0.036, 0.055, 0.035
        self.face, self.deep = self.run + 2 * self.upright, page[0] + 0.045
        self.side = self.face + 2 * self.deep / 3**0.5
        self.reach = self.side * 3**0.5 / 2                  # from the middle of a room to a side
        self.rise = self.board + page[1] + 0.03
        self.high = self.plinth + SHELVES * self.rise + self.cornice
        self.floor = 0.2
        self.storey = self.high + self.floor
        self.well = self.reach - self.deep - 0.62            # a man's breadth is left to walk in, and the well has the rest
        self.rim = self.well * 2 / 3**0.5
        self.rail, self.door, self.closet, self.stair, self.glass = 0.42, 0.42, 0.62, 0.62, 0.9
        self.hall = self.closet + 2 * self.stair + self.glass + 0.26
        self.pitch = 2 * self.reach + self.hall
        self.cut = self.door                                 # the plane of the section, along the row through every door
        self.end = -self.reach - self.hall
        self.globe = 0.07
        self.lamps = np.array([(turn * 0.15 * self.reach, self.high - 0.17, turn * 0.63 * self.reach) for turn in (1, -1)])
        self.shelf_tops = self.plinth + np.arange(SHELVES) * self.rise + self.board
        self.shaft = np.array([-self.door - self.stair, -self.reach - self.closet - 0.1 - self.stair])
        if self.high < PERSON + 0.1 or self.well < self.cut + 0.1:
            raise ValueError(f"with a LEAF of {leaf} and a PAGE of {page} a room is {self.high:.2f} m high and its well {2 * self.well:.2f} m wide: "
                             f"it wants {PERSON + 0.1:.2f} and {2 * self.cut + 0.2:.2f}, so thicken the LEAF or raise the PAGE")
        # How far a board gives in its middle: a beam on two ends under an even load, and so many times that after years, for the
        # boards of a wall are not of one age. The lowest is first.
        heavy = PAGES / 2 * page[0] * page[1] * leaf * 800 + 0.45
        self.gives = 5 * (BOOKS * heavy * 9.81 / self.run) * self.run**4 / (384 * 10e9 * self.deep * self.board**3 / 12) * np.array([1.2, 3.6, 1.3, 1.7, 1.1])
        # The well where the plane leaves it: all the corners of it that stand behind the plane, and where the plane meets its edge.
        corners = np.array([(self.rim * cos(turn), self.rim * sin(turn)) for turn in np.radians(np.arange(0, 360, 60))])
        self.at_cut = min(self.well, (self.rim - self.cut) * 3**0.5)
        self.notch = np.array([(self.cut, self.at_cut), *(corners[index] for index in ((1, 2, 3, 4, 5) if self.cut > self.rim / 2 else (2, 3, 4))), (self.cut, -self.at_cut)])
        self.round = np.vstack([corners, corners[:1]])
        self.ring = (self.well + 0.09 + self.reach - self.deep) / 3**0.5  # the corners of the ring that is left to walk in
        self.washed = {}

    def base(self, n, m):
        return np.array([0, m * self.storey, -n * self.pitch])

    def sag(self, along, shelf):
        """How far the board of a shelf has given at a place along it, as a beam on two ends does."""
        share = np.clip(np.asarray(along) / self.run + 0.5, 0, 1)
        return self.gives[shelf] * 3.2 * (share - 2 * share**3 + share**4)

    # The light, and where each coat ends.

    def lux(self, places, facing, hall=False):
        """What the lamps give a surface: in a room its own two, in a hall those of the rooms at either end, through the doors."""
        places = np.asarray(places, float)
        total = np.zeros(places.shape[:-1])
        for lamp in (*self.lamps, *(self.lamps - (0, 0, self.pitch) if hall else ())):
            toward = lamp - places
            far = np.linalg.norm(toward, axis=-1)
            light = self.lumens / (4 * pi) * np.clip((toward * np.asarray(facing)).sum(-1) / far, 0, None) / far**2
            if hall:
                door = -self.reach if lamp[2] > -self.pitch / 2 else self.end
                share = (door - places[..., 2]) / np.where(abs(toward[..., 2]) < 1e-9, 1e-9, toward[..., 2])
                light = light * np.clip((self.door + 0.03 - abs(places[..., 0] + toward[..., 0] * share)) / 0.06, 0, 1)
            total = total + light
        return total

    def coats(self, lux):
        """How many coats a light leaves a surface: one for each bound that it stays under."""
        return COATS - np.searchsorted(BOUNDS, lux)

    def coated(self, name):
        """A surface as it is washed: its outline with every coat, then what the last coat spares, and so on to bare paper."""
        if name in self.washed:
            return self.washed[name]
        surface = self.surfaces[name]
        x, y, wide, high = surface.outline.bounds()
        across, along = np.linspace(x, x + wide, max(int(wide / 0.07), 4)), np.linspace(y, y + high, max(int(high / 0.07), 4))
        field = self.lux(surface.put(np.stack(np.meshgrid(across, along), -1)), surface.facing, surface.hall)
        made = [(COATS, [surface.put(ring) for ring in ring_of(surface.outline)])]
        for index, bound in enumerate(BOUNDS):
            rings = rings_over(field, across, along, bound)
            if not rings:
                break
            if parts := ring_of(paths.intersect(Path.polygons(rings), surface.outline)):
                made.append((COATS - index - 1, [surface.put(ring) for ring in parts]))
        self.washed[name] = made
        return made

    def case(self, turn):
        """The front of a wall of books: how places on it are put in the room, from its middle at the foot, and which way it faces."""
        facing = np.array([sin(turn), 0, cos(turn)])
        return upright(-facing * (self.reach - self.deep), (cos(turn), 0, -sin(turn))), facing

    @cached_property
    def surfaces(self):
        """Every flat part of a room and its hall, by name; those named for the other side stand before the plane."""
        side, reach, door, end = self.side, self.reach, self.door, self.end
        hexagon = Path.polygon([(side * cos(turn), side * sin(turn)) for turn in np.radians(np.arange(0, 360, 60))])
        past = np.vstack([self.notch, (3, self.notch[-1, 1]), (3, self.notch[0, 1])])
        up, along, out = (0, 1, 0), (0, 0, 1), (1, 0, 0)
        shaft = Path.circle(*self.shaft, self.stair + 0.01)
        made = {
            "room": Surface(paths.subtract(paths.intersect(hexagon, Path.rect(-9, -9, 9 + self.cut, 18)), Path.polygon(past)), on_floor, up, pigment=PALE_WOOD),
            "room whole": Surface(paths.subtract(hexagon, Path.polygon(self.round)), on_floor, up, pigment=PALE_WOOD),
            "hall": Surface(paths.subtract(Path.rect(-1.74, end, 1.74 + self.cut, self.hall), shaft), on_floor, up, True, PALE_WOOD),
            "free": Surface(Path.rect(0, 0, side / 2 - door, self.high), upright((-side / 2, 0, -reach), out), along, pigment=PALE_WOOD),
            "free, other side": Surface(Path.rect(0, 0, side / 2 - door, self.high), upright((door, 0, -reach), out), along, pigment=PALE_WOOD),
            "end": Surface(Path.rect(0, 0, 1.32, self.high), upright((-1.74, 0, end + 0.002), out), along, True),
            "near": Surface(Path.rect(0, 0, side / 2 - door, self.high), upright((-side / 2, 0, reach), out), (0, 0, -1), pigment=PALE_WOOD),
            "back": Surface(Path.rect(0, 0, self.hall, self.high), upright((-1.74, 0, end), along), out, True),
            "mirror": Surface(Path.rect(0, 0, self.glass + 0.12, self.high), upright((-door, 0, end), along), out, True),
            "hall, other side": Surface(Path.rect(0, 0, self.hall, self.high), upright((door, 0, end), along), (-1, 0, 0), True),
        }
        for index, place in enumerate((0.03, self.closet + 0.07, self.closet + 2 * self.stair + 0.13)):
            made[f"partition {index}"] = Surface(Path.rect(0, 0, 1.32, self.high), upright((-1.74, 0, -reach - place), out), along, True)
        for turn in (120, 60, 300, 240):
            put, facing = self.case(np.radians(turn))
            made[f"case {turn}"] = Surface(Path.rect(-self.face / 2, 0, self.face, self.high), put, facing, pigment=WOOD)
        return made

    @cached_property
    def pane(self):
        """The glass of a hall, by its corners: a plane across the row, set in the wall by the door to the next room."""
        return np.array([(-self.door + 0.02, up, self.end + 0.06 + along) for along, up in
                         ((0.03, 0.12), (self.glass - 0.03, 0.12), (self.glass - 0.03, 1.86), (0.03, 1.86))])

    # Which rooms the sheet has before it, and what in them an eye reaches.

    def cells(self, view):
        """The rooms that the sheet has before it, as far as a floor is drawn: along the row, down, and how far each is."""
        deepest, longest = int(FAR / self.storey) + 1, int(FAR / self.pitch) + 1
        n, m = (each.ravel() for each in np.mgrid[-14:longest, -deepest:1])
        middle = np.column_stack([0 * n + self.cut, m * self.storey + 1, -n * self.pitch - self.hall / 2])
        flat, deep = view.seen(middle)
        size = view.focal * self.pitch / np.maximum(deep, 0.3)
        far = np.linalg.norm(middle - view.eye, axis=1)
        shown = (deep > 0.4) & (flat[:, 0] > -size) & (flat[:, 0] < WIDTH + size) & (flat[:, 1] < HEIGHT + size) & (flat[:, 1] > -200) & (far < FAR)
        return n[shown], m[shown], far[shown]

    def reached(self, view, places):
        """Which places the eye has before it: with no floor and no wall between it and them once its look has passed the plane of
        the cut, before which nothing stands. Down a well it looks through the floors."""
        places, eye = np.asarray(places, float).reshape(-1, 3), view.eye
        enters = eye + (places - eye) * ((self.cut - eye[0]) / (places[:, 0] - eye[0]))[:, None]
        flat, deep = view.seen(places)
        seen = (deep > 0.3) & (flat > 0).all(1) & (flat < (WIDTH, HEIGHT)).all(1)
        row = lambda z: np.abs((z + self.pitch / 2) % self.pitch - self.pitch / 2)
        lowest = np.floor(places[:, 1] / self.storey + 1e-6)
        for up in range(1, 4):                               # of the floors over a place only the next few can be crossed behind the plane
            for level in ((lowest + up) * self.storey, (lowest + up) * self.storey - self.floor):
                passes = enters[:, 1] > level
                part = np.where(passes, (level - enters[:, 1]) / np.where(passes, places[:, 1] - enters[:, 1], 1), 0)
                through = enters + (places - enters) * part[:, None]
                along = row(through[:, 2])
                seen &= ~passes | (np.maximum(along, along / 2 + np.abs(through[:, 0]) * 3**0.5 / 2) < self.well)
        seen &= ((enters[:, 1] % self.storey) < self.high) | (row(enters[:, 2]) < self.at_cut)
        for turn in (1, -1):                                 # the free sides stand across the row, on either hand of the door
            wall = turn * self.reach + np.ceil((places[:, 2] - turn * self.reach) / self.pitch) * self.pitch
            passes = enters[:, 2] > wall
            part = np.where(passes, (wall - enters[:, 2]) / np.where(passes, places[:, 2] - enters[:, 2], 1), 0)
            seen &= ~passes | (enters[:, 0] + (places[:, 0] - enters[:, 0]) * part > -self.door)
        return seen


class Mason:
    """Draws the library on a board, room by room. ``people`` are those in it, by room, each with a ``place`` and a way to
    ``draw`` itself, and ``way`` is the line that one of them walks through every room of a row."""

    def __init__(self, library, board, people, way):
        self.of, self.board, self.people = library, board, people
        self.ribbon, self.in_room = way.ribbon()
        self.lamps = []                                      # each lamp drawn: where it is, where on the sheet, and how large

    def build(self):
        """The whole of it, what is farther first."""
        of, board = self.of, self.board
        n, m, far = of.cells(board.view)
        order = np.argsort(-n * 10000 + m)
        n, m, far = n[order], m[order], far[order]
        columns = sorted(set(n.tolist()), key=lambda along: -abs(along * of.pitch + board.view.eye[2]))
        # What is seen of a room lies within the opening that the plane makes of it, or of one nearer than it; so all that is far can
        # be drawn before all that is not.
        for least, most in ((250, FAR), (MIDDLE, 250), (0, MIDDLE)):
            for along in columns:
                here = (n == along) & (far >= least) & (far < most)
                if least and here.any():
                    # Where the look goes down through one well after another each floor is laid by itself, the lowest first;
                    # elsewhere what is alike on all floors is laid at once.
                    steep = here & (np.abs(n * of.pitch + board.view.eye[2]) < np.minimum(0.45 * -m * of.storey, 40 - 0.035 * far))
                    if (here & ~steep).any():
                        self.column(along, m[here & ~steep])
                    for storey in m[steep].tolist():
                        self.column(along, np.array([storey]))
                elif not least:
                    for storey, away in zip(m[here].tolist(), far[here].tolist(), strict=True):
                        self.cell(along, storey, 2 if away < NEAR else 1)
            if least:
                board.go_on()
        board.floors = 0
        # Level with the eye runs the floor over the first, and by that the drawing is cut off: of it there is the edge of the wells
        # and what the plane goes through.
        for along in sorted(set(n[far < 150].tolist()), reverse=True):
            self.start(along, 1, 2 if along < 2 else 1)
            self.edge()
            self.section()
        self.counted = len(n), int((far < MIDDLE).sum()), int((far < NEAR).sum())

    def start(self, n, m, close):
        """Turns to a room: where it is, how large it comes on the sheet, and so how heavy its lines are."""
        self.at, self.close = self.of.base(n, m), close
        self.scale = scale = self.board.view.scale(self.at + (0, 1, -1.5))
        self.board.floors = max(-m, 0)
        # Three weights by cause: what the plane goes through, where a form ends against depth, and what is within a form.
        self.cut, self.form, self.within = (float(np.clip(each * (scale / 110)**power, least, most)) for each, power, least, most in
                                            ((1.5, 0.62, 0.22, 1.8), (0.5, 0.5, 0.14, 0.6), (0.24, 0.5, 0.09, 0.3)))
        self.ink = float(np.clip(0.30 + scale / 120, 0.3, 1))
        self.chance = np.random.default_rng((n + 50) * 1000 - m)

    # What the tools of the board are given is of a room, and these set it down where the room is.

    def wash(self, rings, pigment, coats, **said):
        rings = rings if isinstance(rings, list) else [rings]
        self.board.wash([np.asarray(ring, float) + self.at for ring in rings], pigment, coats, **said)

    def surface(self, name, pigment=None):
        surface = self.of.surfaces[name]
        pigment = surface.pigment if pigment is None else pigment
        if (self.eye() - surface.put(np.array((0.0, 0.0)))) @ surface.facing < 0:
            self.wash(self.of.coated(name)[0][1], pigment, 4)  # a wall from behind
            return
        for coats, rings in self.of.coated(name):
            self.wash(rings, pigment, coats)

    def rule(self, ends, weight, dark=1.0, past=0.0):
        self.board.rule(np.asarray(ends, float).reshape(-1, 2, 3) + self.at, weight, dark * self.ink, past * min(self.scale / 90, 1.2))

    def outline(self, name, weight, past=1.6):
        """The sides and the foot of an upright surface, whose top the floor over it hides."""
        x, y, wide, high = self.of.surfaces[name].outline.bounds()
        put = self.of.surfaces[name].put
        corners = [put(np.array(corner)) for corner in ((x, y), (x + wide, y), (x + wide, y + high), (x, y + high))]
        self.rule([(corners[0], corners[1]), (corners[1], corners[2]), (corners[3], corners[0])], weight, 0.85, past)

    def eye(self):
        """Where the eye is as this room counts."""
        return self.board.view.stands() - self.at

    def cell(self, n, m, close):
        """A room and the hall after it, from the far end of the hall to the plane."""
        self.start(n, m, close)
        self.board.ways = m == 0 and n <= 4
        who = self.people.get((n, m), [])
        parts = [lambda: self.hall(n, m, [each for each in who if each.place[1] < -self.of.reach]),
                 lambda: self.room((120, 60), self.of.notch, "room", [each for each in who if each.place[1] >= -self.of.reach], ("near",) if n <= 0 else ())]
        for part in parts if self.eye()[2] > -self.of.reach else reversed(parts):
            part()
        self.section()
        self.board.ways = False

    def hall(self, n, m, who):
        """The hall, whatever stands across it in the order of how far that is."""
        of, close = self.of, self.close
        self.surface("hall")
        self.trod(~self.in_room)
        self.trod(self.ribbon[:, 0, 2] > of.reach - 0.02, -of.pitch)  # his first steps on, which are still in this hall
        if close > 1:
            self.rule([((x, 0, -of.reach), (x, 0, of.end)) for x in np.arange(-of.door + 0.14, of.cut, 0.14)], self.within, 0.6)
        self.surface("back")
        shaft = of.shaft[1]
        across = [(of.end, lambda: self.surface("end")), (of.end + of.glass / 2, lambda: self.looking_glass(n, m)), (shaft - of.stair, lambda: self.partition(2)),
                  (shaft + of.stair, lambda: self.partition(1)), (-of.reach - 0.05, self.doorway)]
        if close > 1 or self.scale > 24:
            across.append((shaft - 0.3, lambda: self.winding(m)))  # whoever climbs is on the side that is turned to the eye
        across += [(each.place[1], lambda each=each: each.draw(self.board, self.at, of, hall=True)) for each in who]
        for _, draw in sorted(across, key=lambda part: -abs(part[0] - self.eye()[2])):
            draw()

    def trod(self, where, along=0.0):
        """The line that is walked here, on the floor, for whatever is drawn after it to hide."""
        if self.board.ways:
            flat, deep = self.board.view.seen(self.ribbon[where] + self.at + (0, 0, along))
            if (before := deep.min(1) > 0.3).any():
                self.board.way.fill("white")
                self.board.way.path(Path.polygons(flat[before]))

    def looking_glass(self, n, m):
        self.surface("mirror")
        self.outline("mirror", self.form)
        self.mirror(n, m)

    def partition(self, index):
        self.surface(f"partition {index}")
        self.outline(f"partition {index}", self.form)
        if index == 1 and self.close > 1:                    # the door of the closet is of boards
            along = -self.of.reach - self.of.closet - 0.07
            self.rule([((x, 0, along), (x, self.of.high, along)) for x in np.arange(-1.6, -self.of.door, 0.11)], self.within, 0.5)

    def doorway(self):
        """The free side with its door, and what is seen of the thickness of the wall there."""
        of = self.of
        jamb = np.array([(-of.door, 0, -of.reach), (-of.door, 0, -of.reach - 0.1), (-of.door, of.high, -of.reach - 0.1), (-of.door, of.high, -of.reach)])
        self.surface("free")
        self.outline("free", self.form)
        self.wash(jamb, PALE_WOOD, 4)
        self.rule([(jamb[1], jamb[2]), (jamb[0], jamb[3])], self.form, 0.8)
        if self.close > 1 and self.eye()[2] > -of.reach:
            for foot, top in ((0.12, 0.9), (1.0, of.high - 0.14)):
                left, right = -of.side / 2 + 0.1, -of.door - 0.1
                corners = [(left, foot, -of.reach), (right, foot, -of.reach), (right, top, -of.reach), (left, top, -of.reach)]
                self.rule([(corners[index], corners[index - 1]) for index in range(4)], self.within, 0.8)
                self.rule([(corners[2], corners[3]), (corners[3], corners[0])], self.within * 2.0, 0.8)  # a sunk panel is in shade under its upper edge

    def mirror(self, n, m):
        """The glass, and in the nearest ones what it gives back: the half of the building that the plane takes away, worked out by
        an eye that stands as far behind the glass as ours does before it."""
        of, board = self.of, self.board
        pane = of.pane + self.at
        self.wash(of.pane, BARE, 1)
        if self.close > 1 and board.view.mirror is None:
            place, scale = self.at, self.scale
            flat, _ = board.view.seen(pane)
            with board.glass(of.pane[0, 0], Path.polygon(flat)):
                self.start(n + 1, m, 2)
                self.room((240, 300), of.round, "room whole", self.people.get((n + 1, m), []), sides=("free, other side", "free"))
                self.start(n, m, 2)
                self.surface("hall, other side")
                self.outline("hall, other side", self.form)
                shut = np.array([(of.door, up, of.end + along) for along, up in ((0.1, 0.02), (of.closet, 0.02), (of.closet, 1.88), (0.1, 1.88))])
                self.rule(np.stack([shut, np.roll(shut, 1, 0)], 1), self.form)
                for each in self.people.get((n, m), []):
                    if each.place[1] < -of.reach and each.place[0] > -of.door:
                        each.draw(board, self.at, of, hall=True)
            self.start(n, m, 2)
            self.at, self.scale = place, scale
        self.rule(np.stack([of.pane, np.roll(of.pane, 1, 0)], 1), self.form * 1.3, 0.9)
        if self.close > 1:                                   # the frame of the glass
            around = of.pane + np.array([(0, -0.04, -0.03), (0, -0.04, 0.04), (0, 0.04, 0.04), (0, 0.04, -0.03)])
            self.rule(np.stack([around, np.roll(around, 1, 0)], 1), self.within)

    def winding(self, m):
        """The stair: thirteen treads to one turn of it and one storey, and as much of the turn as the floor over it leaves."""
        of, board, stair = self.of, self.board, self.of.stair
        centre = np.array([of.shaft[0], 0, of.shaft[1]])
        spot = lambda angle, up, out=stair - 0.05: centre + np.stack([np.cos(angle) * out, np.broadcast_to(np.asarray(up, float), np.shape(angle)), -np.sin(angle) * out], -1)
        rim = np.linspace(0, tau, 40)
        self.wash(spot(rim, -0.02, stair + 0.01), BARE, COATS)
        board.run(spot(rim, 0, stair + 0.01) + self.at, self.form, self.ink)
        steps = np.arange(TREADS + 1) * tau / TREADS
        pole = self.at + centre
        for index in sorted(range(TREADS), key=lambda index: -np.linalg.norm(spot(steps[index] + 0.24, 0) - self.eye() * (1, 0, 1))):
            up = (index + 1) * of.storey / TREADS
            if up > of.high - 0.02:
                continue
            edge = spot(np.linspace(steps[index], steps[index + 1] + 0.09, 6), up)
            tread = np.vstack([edge, centre + (edge[::-1] - centre) * (0.06, 0, 0.06) + (0, up, 0)])
            self.wash(np.vstack([edge, edge[::-1] - (0, 0.035, 0)]), WOOD, 6)
            self.wash(tread, WOOD, 3 if sin(steps[index] + 0.24) < 0 else 5)
            self.rule(np.stack([tread, np.roll(tread, 1, 0)], 1), self.within * 1.3, 0.9)
            if index == TREADS // 2:
                board.bar([pole, pole + (0, of.high, 0)], 0.06, BARE, 2, self.form, self.ink)
            if self.close > 1:
                self.rule([(spot(steps[index] + 0.24, up), spot(steps[index] + 0.24, min(up + 0.86, of.high)))], self.within * 1.3, 0.9)
        turning = np.linspace(0, tau, 60)
        high = turning / tau * of.storey + 0.9
        board.bar(spot(turning[high < of.high], high[high < of.high]) + self.at, 0.03, WOOD, 2, self.form * 0.8, self.ink)

    def room(self, turns, rim, floor, who, sides=()):
        """The room itself: the walls that are turned to the eye, the floor to the edge of the well, and what stands on it."""
        of, close = self.of, self.close
        for name in sides:
            self.surface(name)
            self.outline(name, self.form * (1 if name != "near" else 0.6))
        for turn in turns:                                   # the corners that the shelves leave free
            put, facing = of.case(np.radians(turn))
            for side in (-1, 1):
                corners = [put((side * of.face / 2, up)) - facing * out for up, out in ((0, 0), (0, of.deep), (of.high, of.deep), (of.high, 0))]
                self.wash(np.array(corners), WOOD, 6)
        self.surface(floor)
        if floor == "room":
            self.trod(self.in_room)
        if close > 1:
            self.boards(rim)
        for turn in turns:
            self.bookcase(turn)
        things = [(lamp, "lamp") for lamp in of.lamps] + [((each.place[0], 0.6, each.place[1]), each) for each in who]
        out = 1 + 0.05 / of.rim                              # the rail stands a little back from the edge
        rail = [np.array([(x * out, 0, z * out) for x, z in ends]) for ends in pairwise(rim)]
        things += [(piece.mean(0) + (0, 0.3, 0), piece) for piece in rail]
        self.edge(rim)
        eye = self.eye()
        things = sorted(things, key=lambda thing: -np.linalg.norm(np.array(thing[0]) - eye))
        # How far two things are does not say which hides which where one is long; a rail between somebody and the eye does.
        for where, each in [thing for thing in things if not isinstance(thing[1], (str, np.ndarray))]:
            parts = [index for index, (middle, what) in enumerate(things) if isinstance(what, np.ndarray)
                     and (np.array(where) - middle)[[0, 2]] @ middle[[0, 2]] > 0 > (eye - middle)[[0, 2]] @ middle[[0, 2]]]
            here = next(index for index, thing in enumerate(things) if thing[1] is each)
            if parts and parts[0] < here:
                things.insert(parts[0], things.pop(here))
        for _, what in things:
            if isinstance(what, np.ndarray):
                self.railing(what)
            elif not isinstance(what, str):
                what.draw(self.board, self.at, of)
        for lamp in of.lamps:
            self.lamp(lamp)

    def lamp(self, place):
        """A lamp is paper that no coat has touched, under a cap of brass on the stem it hangs by. Round the globe the coats are led
        only up to a little way from it, each stopping farther off than the one before, so that light seems to come from it."""
        of, board = self.of, self.board
        flat, deep = board.view.seen(place + self.at)
        if deep < 0.3 or (board.inked is not None and board.past(flat) < 0):
            return
        wide = max(board.view.focal * of.globe / float(deep), 0.7)
        if self.scale > 20:
            with board.coat.layer(blend_mode="darken"):      # of two numbers of coats the smaller stays
                for coats, far in ((3, 3.6), (2, 2.9), (1, 2.2), (0, 1.55)):
                    board.coat.fill((coats / 10, 1, 1))
                    board.coat.path(Path.circle(*flat.tolist(), wide * far))
            if board.view.mirror is None:
                self.lamps.append((place + self.at, *flat.tolist(), wide))
        # What the eye has of a globe is a disc across its look, which comes longer on the sheet the farther it is from the middle.
        look = (place + self.at - board.view.stands()) / np.linalg.norm(place + self.at - board.view.stands())
        level = np.cross(look, (0, 1, 0)) / np.linalg.norm(np.cross(look, (0, 1, 0)))
        turn = np.linspace(0, tau, 40, endpoint=False)[:, None]
        disc = Path.polygon(board.view.seen(place + self.at + of.globe * (np.cos(turn) * level + np.sin(turn) * np.cross(level, look)))[0]) if self.scale > 40 else Path.circle(*flat.tolist(), wide)
        board.lay(disc, BARE, 0)
        stem = np.array([place + (0, of.high - place[1], 0), place + (0, of.globe * 1.5, 0)])
        if self.scale > 40:
            board.bar(stem + self.at, 0.013, WOOD, 4, self.within, self.ink)
        else:
            self.rule(stem[None], self.within * 1.5)
        board.line.no_fill()
        board.line.stroke(board.shade(self.ink * 0.8))
        board.line.stroke_width(self.form * 0.8)
        board.line.path(disc)
        board.line.no_stroke()
        if self.scale > 40:                                  # the cap, turned of brass: rings one over the other, with one outline
            turn = np.linspace(0, tau, 17)
            rings = [place + np.column_stack([np.cos(turn) * out, 0 * turn + up, np.sin(turn) * out]) * of.globe for up, out in ((0.66, 0.80), (0.98, 0.66), (1.18, 0.30), (1.6, 0.24))]
            pieces = [np.vstack([one[index:index + 2], other[index:index + 2][::-1]]) for one, other in pairwise(rings) for index in range(16)]
            flats = [board.view.seen(piece + self.at)[0] for piece in (*pieces, rings[-1][:-1], rings[1][:-1])]
            flats = [ring if (ring[:, 0] * np.roll(ring[:, 1], -1) - ring[:, 1] * np.roll(ring[:, 0], -1)).sum() > 0 else ring[::-1] for ring in flats]
            whole = Path.polygons(flats)
            stroked(board.line, whole, board.shade(self.ink), self.form * 1.6)
            board.lay(whole, (0.25, 0.9, 0), 4)

    def boards(self, rim):
        """The boards of the floor: along the row, from the foot of the cases to the edge of the well, and where each ends."""
        of, whole = self.of, len(rim) > 6
        inner, ends = (of.reach - of.deep) * 2 / 3**0.5, []
        for x in np.arange(-of.side + 0.14, of.side if whole else of.cut, 0.14):
            limit = min(of.reach, (inner - abs(x)) * 3**0.5) if abs(x) < inner else 0
            hole = min(of.well, (of.rim - abs(x)) * 3**0.5) if abs(x) < of.rim else 0
            if limit > 0:
                ends += [((x, 0, limit), (x, 0, hole)), ((x, 0, -hole), (x, 0, -limit))]
        self.rule(ends, self.within, 0.6)
        if self.scale > 30 and not whole:
            self.rule([((x, 0, z), (x + 0.14, 0, z)) for x in np.arange(-of.side + 0.14 * 4, of.cut - 0.1, 0.14)
                       for z in (self.chance.uniform(-1.6, -0.9), self.chance.uniform(0.9, 1.6)) if abs(x) < 0.6 or abs(z) < 0.9], self.within, 0.6)

    def edge(self, rim=None):
        """The edge of the well, as thick as a floor, on the sides where the eye looks at it over the well."""
        of, eye = self.of, self.eye()
        for one, two in pairwise(of.notch if rim is None else rim):
            inward = np.array([one[1] - two[1], two[0] - one[0]])
            inward = inward * np.sign(inward @ -(one + two))
            if inward @ (eye[[0, 2]] - (one + two) / 2) > 0:
                face = np.array([(one[0], 0, one[1]), (two[0], 0, two[1]), (two[0], -of.floor, two[1]), (one[0], -of.floor, one[1])])
                self.wash(face, *((PALE_WOOD, 1) if rim is None else (WOOD, 4)))  # the edge over the eye is not to be the first thing seen
                self.rule([(face[0], face[1]), (face[2], face[3])], self.form)
                self.rule([(face[1], face[2])], self.within, 0.8)

    def railing(self, piece):
        """The rail along one side of the well: two bars on their posts."""
        of = self.of
        for up, thick in ((of.rail / 2, 0.016), (of.rail, 0.034)):
            self.board.bar(piece + (0, up, 0) + self.at, thick, PALE_WOOD, 2 if up < of.rail else 1, self.form * 0.8, self.ink)
        posts = np.linspace(piece[0], piece[1], 5 if self.close > 1 else 3)
        self.rule(np.stack([posts, posts + (0, of.rail, 0)], 1), self.form * (1.3 if self.close > 1 else 0.8))

    def section(self):
        """What the plane goes through: the floor, from the near end of the room to the well and from the well past the hall, with
        its joists end on, crossed as sawn timber is, and the carmine over them all."""
        of = self.of
        for start, end in ((of.reach, of.at_cut), (-of.at_cut, of.end)):
            self.wash(np.array([(of.cut, 0, start), (of.cut, 0, end), (of.cut, -of.floor, end), (of.cut, -of.floor, start)]), (0, 0, 0.62), 0)
            if self.scale > 9:                               # a stronger touch along the edge that is turned from the light
                self.wash(np.array([(of.cut, -of.floor * 0.86, start), (of.cut, -of.floor * 0.86, end), (of.cut, -of.floor, end), (of.cut, -of.floor, start)]), CARMINE, 0)
            if self.close > 1:
                joists = np.arange(np.floor(end / 0.36) * 0.36 + 0.36, start - 0.05, 0.36)
                ends = [np.array([(of.cut, -0.03, z - 0.034), (of.cut, -0.03, z + 0.034), (of.cut, -of.floor + 0.03, z + 0.034), (of.cut, -of.floor + 0.03, z - 0.034)]) for z in joists]
                self.wash(ends, (0.5, 0, 0.62), 3)
                self.rule([(each[one], each[other]) for each in ends for one, other in ((0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 3))], self.within * 1.1, 0.9)
                self.rule([((of.cut, y, start), (of.cut, y, end)) for y in (-0.026, -of.floor + 0.026)], self.within, 0.9)
            self.rule([((of.cut, y, start), (of.cut, y, end)) for y in (0, -of.floor)], self.cut)
            lip = start if start < 0 else end
            self.rule([((of.cut, 0, lip), (of.cut, -of.floor, lip))], self.cut)

    def bookcase(self, turn):
        """A wall of books: five boards between two uprights, thirty-two backs to a board."""
        of, name = self.of, f"case {turn}"
        put, facing = of.surfaces[name].put, of.surfaces[name].facing
        if (self.eye() - put((0.0, 1.0))) @ facing < 0.02:
            return
        if self.close > 1:
            self.wash(of.coated(name)[0][1], WOOD, COATS)    # the shadow behind the books
            self.backs(put, facing)
        else:
            self.surface(name, (0.2, 0.45, 0))
        middle = of.coats(of.lux(put(np.column_stack([0 * of.shelf_tops, of.shelf_tops])), facing))
        across = np.linspace(-of.face / 2, of.face / 2, 11 if self.close > 1 else 2)
        for shelf, up in enumerate(of.shelf_tops):           # the front of each board, lower in its middle than at its ends
            top = put(np.column_stack([across, up - of.sag(across, shelf)]))
            if self.close > 1:
                self.wash(np.vstack([top, top[::-1] - (0, of.board, 0)]), WOOD, int(middle[shelf]))
                self.rule(np.stack([top[:-1], top[1:]], 1) - (0, of.board, 0), self.form, 0.9)
            self.rule(np.stack([top[:-1], top[1:]], 1), self.within if self.close > 1 else self.form * 0.8, 0.9)
        if self.close > 1:
            for left in (-of.face / 2, of.face / 2 - of.upright):
                strip = put(np.array([(left, 0), (left + of.upright, 0), (left + of.upright, of.high), (left, of.high)]))
                self.wash(strip, WOOD, 3)
                self.rule([(strip[0], strip[3]), (strip[1], strip[2])], self.form, 0.9)
            foot = put(np.array([(-of.face / 2, 0), (of.face / 2, 0), (of.face / 2, of.plinth), (-of.face / 2, of.plinth)]))
            self.wash(foot, WOOD, 5)
            self.rule([(foot[0], foot[1]), (foot[2], foot[3])], self.form, 0.9)
        else:
            x = np.linspace(-of.run / 2, of.run / 2, 17 if self.scale > 16 else 9)[1:-1]
            self.rule(np.stack([put(np.column_stack([x, 0 * x + of.plinth])), put(np.column_stack([x, 0 * x + of.high - of.cornice]))], 1), self.within, 0.7)
            self.rule([(put((side, 0)), put((side, of.high))) for side in (-of.face / 2, of.face / 2)] + [(put((-of.face / 2, 0)), put((of.face / 2, 0)))], self.form)

    def backs(self, put, facing):
        """The backs of the books of a wall, all of one format: by the light on each so many coats, and of calf half a coat more or less."""
        of, chance = self.of, self.chance
        shelf, volume = (each.ravel() for each in np.mgrid[:SHELVES, :BOOKS])
        x = (volume + 0.5) * of.run / BOOKS - of.run / 2
        foot = of.shelf_tops[shelf] - of.sag(x, shelf)
        lots = of.coats(of.lux(put(np.column_stack([x, foot + of.page[1] / 2])), facing))
        kind = chance.choice(4, len(x), p=(0.42, 0.3, 0.2, 0.08))
        here = chance.uniform(size=len(x)) > 0.025           # some are out
        tall = of.page[1] + chance.uniform(-0.004, 0.004, len(x))
        left, right = x - of.run / BOOKS / 2 + 0.002, x + of.run / BOOKS / 2 - 0.002
        # A volume beside one that is out leans into its place, as far as that leaves it room.
        leans = np.zeros(len(x))
        for index in np.flatnonzero(here[:-1] & ~here[1:] & (shelf[1:] == shelf[:-1])):
            leans[index] = 0.92 * of.thick * chance.uniform(0.6, 1)
        tall = tall * np.sqrt(1 - (leans / of.page[1])**2)
        across = np.stack([left, right, right + leans, left + leans], 1)
        up = np.stack([foot, foot, foot + tall, foot + tall], 1)
        backs = put(np.stack([across, up], -1))
        on_back = lambda share, inset=0.0: put(np.stack([np.stack([left + inset, right - inset], 1) + (leans * share)[:, None], np.repeat((foot + tall * share)[:, None], 2, 1)], -1))
        for lot in np.unique(lots):
            for index, pigment in enumerate(((0.0, 0.3, 0), (0.0, 0.6, 0), (0.18, 0.7, 0), (0.6, 0.5, 0))):
                some = (lots == lot) & (kind == index) & here
                if some.any():
                    self.wash(list(backs[some]), pigment, int(lot))
        self.rule(np.stack([backs[here, 1], backs[here, 2]], 1), self.within, 0.85)
        self.rule(np.stack([backs[here, 2], backs[here, 3]], 1), self.within, 0.9)
        if self.scale > 60:                                  # the cords that it is sewn on, and between the upper two of them the label
            low, high = on_back(0.70, 0.007), on_back(0.83, 0.007)
            labels = np.stack([low[:, 0], low[:, 1], high[:, 1], high[:, 0]], 1)
            bound = np.searchsorted(np.cumsum(chance.integers(2, 9, len(x))), np.arange(len(x)), "right") % 5  # what was bound together has one kind of label
            for kinds, pigment, coats in (((0,), (0.75, 0.8, 0), 4), ((1, 3), (0.35, 1.0, 0), 2)):
                some = here & np.isin(bound, kinds) & (chance.uniform(size=len(x)) < 0.85)
                if some.any():                               # and some have lost it
                    self.wash(list(labels[some]), pigment, coats)
            self.rule(np.concatenate([on_back(share, 0.003)[here] for share in (0.10, 0.30, 0.50, 0.68, 0.85)]), self.within * 0.7, 0.42)

    def points(self):
        """Where the pools of light come that lie beyond the last floor that is drawn and that the eye has before it, with no floor
        between: of each there is a point of bare paper, smaller and fainter the farther it is, and of those that would run
        together one. Where they are, how large and how bright."""
        of, view = self.of, self.board.view
        n, m = (each.ravel() for each in np.mgrid[0:int(2200 / of.pitch), -int(2200 / of.storey):1])
        places = np.column_stack([0 * n - 0.3, m * of.storey, -n * of.pitch + of.lamps[1, 2]])
        flat, deep = view.seen(places)
        beyond = (deep > 170) & of.reached(view, places + (0, 0.02, 0))
        flat, deep = flat[beyond], deep[beyond]
        free = np.clip(2.6 + deep / 260, 3.0, 8.0)           # so far from each other
        taken, kept = {}, []
        for index in np.random.default_rng(2).permutation(len(flat)).tolist():
            (x, y), room = flat[index], free[index]
            column, row = int(x // 8), int(y // 8)
            if all((x - a)**2 + (y - b)**2 > room**2 for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in taken.get((column + i, row + j), ())):
                taken.setdefault((column, row), []).append((x, y))
                kept.append(index)
        hand = np.random.default_rng(3).uniform(0.55, 1.15, len(kept))  # a brush that goes round a point leaves none like the next
        return np.column_stack([flat[kept], hand * np.clip(view.focal * 0.38 / deep[kept], 0.2, 0.65), hand * np.clip(1.0 - deep[kept] / 900, 0.10, 1)])

    def column(self, n, storeys):
        """The rooms of one column that are too far to be drawn one by one: their floors with the light on them, their walls, and the
        cut, all storeys at once, since of what is alike only its place is worked out again."""
        of, board = self.of, self.board
        self.start(n, 0, 0)
        bases = np.array([of.base(n, storey) for storey in storeys])
        _, deep = board.view.seen(bases + (of.cut, 0, 0))
        fine = float(board.view.focal / deep.min()) > 5      # what is under a unit wide is left to the coats of the whole

        def laid(ring, pigment, coats):
            flat, far = board.view.seen(np.asarray(ring, float) + bases[:, None])
            if (far.min(1) > 0.3).any():
                board.lay(Path.polygons(flat[far.min(1) > 0.3]), pigment, coats)

        def ruled(one, two, weight, dark):
            board.rule(np.stack([bases + one, bases + two], 1), weight, dark)

        for name in ("back", "mirror", "free", "case 120", "case 60", "hall", "room"):
            made = of.coated(name)
            for coats, rings in made if fine else [made[index] for index in sorted({0, len(made) // 2, len(made) - 1})]:
                for ring in rings:
                    laid(ring[::2] if len(ring) > 24 else ring, (0.2, 0.45, 0) if name.startswith("case") else of.surfaces[name].pigment, coats)
        for one, two in zip(of.notch, of.notch[1:], strict=False):
            if one[0] < of.cut and two[0] < of.cut and one[1] >= two[1] and (one[1] + two[1]) / 2 < 0:
                laid([(one[0], 0, one[1]), (two[0], 0, two[1]), (two[0], -of.floor, two[1]), (one[0], -of.floor, one[1])], WOOD, 5)
        near = deep < 200
        dark = float(np.clip(0.75 - deep.min() / 420, 0.12, 0.6))
        for start, end in ((of.reach, of.at_cut), (-of.at_cut, of.end)):
            laid([(of.cut, 0, start), (of.cut, 0, end), (of.cut, -of.floor, end), (of.cut, -of.floor, start)], (0, 0, 0.55), 1)
            ruled((of.cut, 0, start), (of.cut, 0, end), 0.16, dark)
            if near.any():
                ruled((of.cut, -of.floor, start), (of.cut, -of.floor, end), 0.12, dark * 0.8)
        if fine:
            for one, two in zip(of.notch, of.notch[1:], strict=False):
                ruled((one[0], of.rail, one[1]), (two[0], of.rail, two[1]), 0.12, dark)
