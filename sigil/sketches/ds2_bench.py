"""The upgrade bench of Dead Space 2: a machine in a dark room that throws three circuits into the air above it.

THE GAME'S LANGUAGE. A bench takes power nodes and nothing else. Each thing it can better, the tool, the suit (the
R.I.G.) and the stasis module, is a circuit of round sockets. Current comes in at one end. A node is welded into a socket
beside one that has current, never further off, and holding the key does it. A socket that is named raises the one figure
it names by a step; most are empty links that raise nothing, cost a node all the same, and are paid only to get past. A
weld stays, unless all are bought back at once for credits. The Contact Beam has 26 sockets, 4 for its alternate fire, 3
for shots, 4 for reload, 2 for charge and 1 that gives it stasis, so 12 are links; it holds 4 shots and 7 when full, and
charges in 0.8 seconds, less 0.2 a node. Nothing of the interface lies over the view: it is light thrown into the
room, pale blue on the dark, in few weights of line and a wide square capital, a colour standing only for what a
socket raises. It opens out of a line, goes on while the room does, and says one thing at a time.

HOW IT IS MADE. The circuits are laid on a grid and walked: what has current, what may be welded next and the
fewest nodes to each figure's next step are found from the sockets, and every figure is its base with a step for each
node. The tool is a table of parts, blocks and turned pieces, in millimetres. Its two elevations, dimensions, balloons,
parts list and volume are worked out from the table, and so is the steel one on the bench; a node that raises a figure fits
the part that does it. The picture hangs in sheets at different depths over one lens. Every pixel is followed from the eye to
each sheet, so they slide over one another as the eye moves; and the haze is lit where the way from the lens to a sheet
goes through what is drawn there. Light only adds: where a sheet is dark the room shows, and the room has little other
light than this.

In one round of 20 seconds the sheets open, every weld is made again in the order it was made, the two nodes in the tray
are spent, one on a link and one on the socket past it, and it all folds away.

`bench.json` beside this file holds the circuits, the parts, the words and the times. The counts of the Contact Beam's
sockets, its shots and its charge are the game's; its other figures, both the other circuits' and how all three are laid
out are this sketch's own, and so is the tool's shape.

EDIT THESE FIRST
  bench.json: `grid` is a circuit, a kind or an `o` to each cell; `welded` is the order its nodes went in; `spends` is
    what the hand does; `parts` is the tool, the parts with `raised` growing with that kind.
  KINDS: the colour of each kind of socket.
  SHEETS: where each sheet of light hangs in the room, how large, and how far it is turned.
  LENS, SWAY: where the light comes from, and how far the eye moves.
  LIGHT, WHITE: the colour of the throw, and what it is where it is brightest.
"""

import json
from collections import deque
from math import atan, cos, pi, sin, tau
from pathlib import Path as File

import numpy as np

from sigil import Gradient, Graphics, Path, motion, shapes, sketch, solids, use_time
from sigil.color import mix, with_alpha
from sigil.compositor import shader, stack
from sigil.curves import curve, tube
from sigil.elements import Tree, box, canvas, image
from sigil.signals import computed
from sigil.world import (camera, cuboid, cylinder, group, instances, lathe, lumens, material, model, plane, point_light,
                         rect_light, scene, sphere, spot_light, texture)

BENCH = json.loads((File(__file__).with_suffix("") / "bench.json").read_text(encoding="utf-8"))
WORDS = BENCH["words"]

WIDTH, HEIGHT = 1200, 800
LOOP = 20

VOID, LIGHT, WHITE = "#020508", "#86d9f2", "#e8fbff"
RED, BLUE, GREEN, AMBER, HEALTH = "#ff8f76", "#8fc4ff", "#b8ee74", "#ffc862", "#8ff0d2"
# What a socket raises: red what is done to others, blue what is held, green how soon it is ready, amber how long.
KINDS = {"ALT": RED, "DMG": RED, "CAP": BLUE, "ENG": BLUE, "AIR": BLUE, "CHR": GREEN, "REL": AMBER, "DUR": AMBER,
         "HP": HEALTH, "SPC": WHITE}
NAMES, SMALL = "Transducer, DIN Alternate, Helvetica Neue, sans-serif", "DIN Alternate, Helvetica Neue, sans-serif"

# The room, in metres: x to the right, y up from the floor, z toward the eye.
FOCAL = 1395                                   # how many units of the frame a metre is, a metre from the eye
EYE, SWAY, TOWARD = (0.06, 1.95, 4.2), (0.30, 0.05), (0, 1.60, -0.15)
TOP = 0.90                                     # the bench's top
LENS = (0, TOP + 0.06, 0.30)
TURN = 0.46                                    # how far the two wings are turned in, in radians
PAGE, WING = (900, 700), (300, 640)            # a sheet's own units
METRE = 2.0 / PAGE[0]
HINGE = 1.05
# Each sheet: its middle, its size in metres and its turn. Those before and behind the page are as much smaller or larger
# as they are nearer or further, so that to an eye in the middle they cover one another.


def beside(side):
    """The middle of a wing that hangs from the page's edge and is turned in toward the eye."""
    half = WING[0] * METRE / 2
    return side * (HINGE + half * cos(TURN)), 1.975, -0.15 + half * sin(TURN)


def sized(across, down, z=-0.15):
    share = METRE * (EYE[2] - z) / (EYE[2] + 0.15)
    return across * share, down * share


SHEETS = {
    "behind": ((0, 2.012, -0.40), sized(*PAGE, -0.40), 0),
    "page": ((0, 2.015, -0.15), sized(*PAGE), 0),
    "before": ((0, 2.017, 0.02), sized(*PAGE, 0.02), 0),
    "rig": (beside(-1), sized(*WING), TURN),
    "stasis": (beside(1), sized(*WING), -TURN),
}


def light(alpha):
    return with_alpha(LIGHT, alpha)


def white(alpha):
    return with_alpha(WHITE, alpha)


# The circuits.


class Circuit:
    """Sockets on a grid and the traces between them: what has current, what may be welded, what each figure is."""

    def __init__(self, said, spends=()):
        self.name, self.statistics = said["name"], said["statistics"]
        self.kinds = {(column, row): kind for row, line in enumerate(said["grid"])
                      for column, kind in enumerate(line.split()) if kind != "."}
        self.runs = dict(run for trace in said["traces"] for run in self.between(trace))
        self.beside = {socket: {other for run in self.runs if socket in run for other in run if other != socket}
                       for socket in self.kinds}
        self.order = [tuple(socket) for socket in (*said["welded"], *spends)]
        for place, socket in enumerate(self.order[1:], 1):
            if not self.beside[socket] & set(self.order[:place]):
                raise ValueError(f"{self.name}: no current reaches {self.called(socket)} when it is welded")

    def between(self, trace):
        """Each run of a trace from one socket to the next, by its two ends, with the cells it goes through."""
        cells = [tuple(trace[0])]
        for column, row in trace[1:]:
            while cells[-1] != (column, row):
                x, y = cells[-1]
                cells.append((x + int(np.sign(column - x)), y + int(np.sign(row - y))))
        ends = [place for place, cell in enumerate(cells) if cell in self.kinds]
        for start, end in zip(ends, ends[1:]):
            yield (cells[start], cells[end]), cells[start:end + 1]

    @staticmethod
    def called(socket):
        return f"{'ABCDEFGH'[socket[1]]}{socket[0] + 1}"

    def welded(self, count):
        return self.order[:count]

    def far(self, count):
        """How many sockets each that has current is from where it comes in."""
        welded, reached, waiting = set(self.welded(count)), {self.order[0]: 0} if count else {}, deque(self.order[:1])
        while waiting and count:
            here = waiting.popleft()
            for other in self.beside[here] & welded - reached.keys():
                reached[other] = reached[here] + 1
                waiting.append(other)
        return reached

    def open_to(self, count):
        """The sockets a node may be welded into now: those beside one that has current."""
        welded = set(self.welded(count))
        return {other for socket in welded for other in self.beside[socket]} - welded or ({self.order[0]} - welded)

    def route_to(self, kind, count):
        """The links and the socket itself on the shortest way from what has current to a socket of a kind."""
        welded = set(self.welded(count))
        came, waiting = {socket: None for socket in self.open_to(count)}, deque(sorted(self.open_to(count)))
        while waiting:
            here = waiting.popleft()
            if self.kinds[here] == kind:
                route = [here]
                while came[route[-1]]:
                    route.append(came[route[-1]])
                return route[::-1]
            for other in self.beside[here] - welded - came.keys():
                came[other] = here
                waiting.append(other)
        return []

    def fitted(self, count):
        """How many nodes of each kind are in."""
        kinds = [self.kinds[socket] for socket in self.welded(count)]
        return {kind: kinds.count(kind) for kind in set(self.kinds.values())}

    def all_of(self, kind):
        return list(self.kinds.values()).count(kind)


def figure(statistic, nodes):
    """A figure with so many nodes in, to as many places as its step has."""
    places = 0 if statistic["step"] == int(statistic["step"]) else 2 if statistic["step"] * 10 % 1 else 1
    return f"{statistic['base'] + nodes * statistic['step']:.{places}f}"


SPENDS = BENCH["spends"]
TOOL = Circuit(BENCH["circuits"]["tool"], [spend["socket"] for spend in SPENDS])
RIG, STASIS = Circuit(BENCH["circuits"]["rig"]), Circuit(BENCH["circuits"]["stasis"])
FOUND = len(TOOL.order) - len(SPENDS)          # how many of the tool's nodes were in before the hand came


# The tool.


class Part:
    """One line of the parts list: a block cut to an outline, or a piece turned about the axis, and its copies."""

    def __init__(self, item, said):
        self.item, self.name, self.raised = item, said["name"], said.get("raised")
        self.count, self.round, self.pushed = said.get("count", 1), said.get("round"), said.get("pushed", False)
        self.at, self.apart = np.array(said.get("at", (0, 0))), np.array(said.get("apart", (0, 0)))
        self.turned = "turned" in said
        self.corners = np.array(said["turned" if self.turned else "outline"], float)
        self.wide = said.get("wide", 0)
        self.most = self.count + (TOOL.all_of(self.raised) if self.raised else 0)
        # How far it stands toward the viewer of the side elevation, and toward that of the end elevation.
        self.near = self.corners[:, 1].max() if self.turned else self.wide / 2 + (self.round or 0)
        self.front = self.at[0] + self.corners[:, 0].max()

    def quantity(self, fitted):
        return self.count + fitted.get(self.raised, 0)

    def places(self, fitted):
        """Where each copy stands: along, up, and across toward the viewer."""
        on = PUSH * fitted["ALT"] if self.pushed else 0
        for copy in range(self.quantity(fitted)):
            if self.round:
                turn = pi / 2 + copy * tau / self.quantity(fitted)
                yield on, self.round * sin(turn), self.round * cos(turn)
            else:
                along, up = self.at + copy * self.apart
                yield along + on, up, 0.0

    def side(self):
        """Its outline from the side, y running down as a drawing's does."""
        corners = self.corners
        if self.turned:
            corners = np.concatenate([corners, corners[::-1] * (1, -1)])
            if self.corners[:, 1].min() > 0:                                # a ring, which is seen as a whole band
                low, high = corners[:, 0].min(), corners[:, 0].max()
                reach = self.near
                corners = np.array([(low, -reach), (low, reach), (high, reach), (high, -reach)])
        return Path.polygon(corners * (1, -1))

    def end(self):
        """Its outline from the muzzle."""
        if self.turned:
            return Path.circle(0, 0, self.near)
        low, high = self.corners[:, 1].min(), self.corners[:, 1].max()
        return Path.rect(-self.wide / 2, -high, self.wide, high - low)

    def volume(self):
        """What one copy of it would fill, in litres."""
        x, y = self.corners.T
        across = x * np.roll(y, -1) - np.roll(x, -1) * y
        if self.turned:
            return abs(np.sum(across * (y + np.roll(y, -1)))) * pi / 3 / 1e6
        return abs(np.sum(across)) / 2 * self.wide / 1e6

    def mesh(self):
        if self.turned:
            return solids.lathe([(radius, along) for along, radius in self.corners], segments=48)
        return solids.extrude(self.side(), self.wide, bevel_size=min(5, self.wide / 8), bevel_segments=2)


PARTS = [Part(item, said) for item, said in enumerate(BENCH["parts"], 1)]
PUSH = next(part.apart[0] for part in PARTS if part.raised == "ALT")     # each ring puts what is before it on by this


# The pen on the sheets.


def say(pen, words, x, y, size=11, color=None, align="left", family=SMALL, spacing=1.3):
    pen.no_stroke()
    pen.fill(color or light(0.8))
    pen.text_align(align, "alphabetic")
    pen.text(str(words), x + (spacing if align == "right" else spacing / 2 if align == "center" else 0), y,
             font_size=size, font_family=family, letter_spacing=spacing)


def kept(draw, size=PAGE):
    """A drawing that is recorded, and recorded again only once a value it reads is another.

    A canvas in the sketch's own tree is followed so by itself. One in a tree that a shader reads is run for every frame.
    """
    def recorded():
        pen = Graphics(*size)
        draw(pen)
        return pen.finish()

    record = computed(recorded)
    return lambda pen: pen.draw(record())


def hair(pen, *ends, alpha=0.35, width=1.0):
    pen.no_fill()
    pen.stroke_width(width)
    pen.stroke(light(alpha))
    for start in range(0, len(ends), 4):
        pen.line(*ends[start:start + 4])


def corners(pen, x, y, width, height, arm, color, weight=1.4):
    """An angle at each corner of a box and nothing between."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(weight)
    for left, down, across, up in ((x, y, 1, 1), (x + width, y, -1, 1), (x, y + height, 1, -1),
                                   (x + width, y + height, -1, -1)):
        pen.polygon([(left + arm * across, down), (left, down), (left, down + arm * up)], closed=False)


def octagon(x, y, reach):
    """A socket's collar, whose flats face the ways a trace may come in."""
    return shapes.xywh(x - reach, y - reach, 2 * reach, 2 * reach, corner_radius=reach * 0.58, corner_shape="bevel")


def chevron(x, y, width, height):
    notch = height * 0.45
    return Path.polygon([(x, y), (x + width - notch, y), (x + width, y + height / 2), (x + width - notch, y + height),
                         (x, y + height), (x + notch, y + height / 2)])


class Board:
    """A circuit laid on a sheet: where its cells are and how large its sockets."""

    def __init__(self, circuit, origin, pitch, size):
        self.circuit, self.origin, self.pitch, self.size = circuit, np.array(origin), np.array(pitch), size
        self.traces = {run: [self.at(cell) for cell in cells] for run, cells in circuit.runs.items()}

    def at(self, cell):
        x, y = self.origin + np.array(cell) * self.pitch
        return float(x), float(y)

    def reach(self, socket):
        return self.size * (0.74 if self.circuit.kinds[socket] == "o" else 1)

    def draw(self, pen, count):
        """The traces as conduits, hollow until both ends have current, and every socket with what is in it."""
        circuit, size = self.circuit, self.size
        live, may, order = circuit.far(count), circuit.open_to(count), circuit.welded(count)
        pen.stroke_linejoin("miter")
        pen.no_fill()
        dead = [run for run in self.traces if not (run[0] in live and run[1] in live)]
        for runs, strokes in ((dead, [(VOID, size * 0.2), (light(0.42), size * 0.36)]),
                              ([run for run in self.traces if run not in dead],
                               [(WHITE, size * 0.12), (VOID, size * 0.26), (light(0.85), size * 0.42)])):
            pen.stroke(strokes)
            for run in runs:
                pen.polygon(self.traces[run], closed=False)
        for socket, kind in circuit.kinds.items():
            self.draw_socket(pen, socket, kind, socket in live, order)
        for socket in may:                                   # the sockets a node may go into now, and no others
            x, y = self.at(socket)
            around = self.reach(socket) + size * 0.34
            corners(pen, x - around, y - around, 2 * around, 2 * around, size * 0.36, white(0.95), 1.3)

    def draw_socket(self, pen, socket, kind, live, order):
        x, y = self.at(socket)
        reach, color = self.reach(socket), KINDS.get(kind, LIGHT)
        pen.no_stroke()
        pen.fill(VOID)
        pen.path(octagon(x, y, reach + 1.5))
        pen.no_fill()
        pen.stroke(color if live else with_alpha(color, 0.62))
        pen.stroke_width(1.7 if live else 1.2)
        pen.path(octagon(x, y, reach))
        if kind != "o":                                      # a collar with contacts all round: it raises something
            pen.stroke(with_alpha(color, 0.95 if live else 0.45))
            pen.stroke_width(1.1)
            around = np.arange(24) * tau / 24
            ways = np.column_stack([np.cos(around), np.sin(around)])
            pen.lines(np.hstack([ways * reach * 1.14, ways * reach * 1.3]) + (x, y, x, y))
        bore = reach * 0.6
        if live:                                             # a node: its cap, its core and the pin that keys it
            heart = color if kind != "o" else LIGHT
            pen.no_stroke()
            pen.fill(Gradient.radial(x, y, bore * 1.25, [(WHITE, 0), (heart, 0.45), (mix(heart, "black", 0.55), 1)]))
            pen.circle(x, y, bore * 1.08)
            pen.fill(VOID)
            pen.rect(x - bore * 0.13, y - bore * 1.1, bore * 0.26, bore * 0.5)
            say(pen, order.index(socket) + 1, x - reach * 1.2, y - reach * 1.2, self.size * 0.56, white(0.75), "right",
                spacing=0.2)
        else:
            pen.stroke_width(1)
            pen.stroke(with_alpha(color, 0.4))
            pen.circle(x, y, bore)
        if kind != "o":
            say(pen, kind, x + self.size * 1.75, y - self.size * 0.62, self.size * 0.74, color if live else with_alpha(color, 0.8),
                spacing=1.2)

    def draw_current(self, pen, count, time):
        """Charge that runs down every live trace from where it comes in, as fast on one as on another."""
        live = self.circuit.far(count)
        marks = []
        for run, line in self.traces.items():
            if run[0] in live and run[1] in live:
                start, end = np.array(line[0]), np.array(line[-1])
                if live[run[1]] < live[run[0]]:
                    start, end = end, start
                long = np.abs(end - start).sum()
                way = (end - start) / max(long, 1)
                # Counted from where the current comes in, so that a charge goes on from one run into the next.
                first, clear = min(live[run[0]], live[run[1]]) * self.pitch.mean(), self.size + 8
                marks += [(*(start + way * along), way[1] != 0)
                          for along in np.arange((time * 120 - first) % 47, long, 47) if clear < along < long - clear]
        if marks:
            marks = np.array(marks)
            pen.no_stroke()
            pen.fill(WHITE)
            pen.instances(Path.rect(-6, -self.size * 0.15, 12, self.size * 0.3), marks[:, :2], rotate=marks[:, 2] * pi / 2)


TOOL_BOARD = Board(TOOL, (150, 142), (95, 66), 17)
RIG_BOARD = Board(RIG, (54, 104), (61, 47), 12)
STASIS_BOARD = Board(STASIS, (54, 104), (61, 62), 12)


def table(pen, circuit, count, x, y, columns, pitch, size):
    """A circuit's figures: the nodes in and to come, what it is now, what one more makes it and how many that costs."""
    fitted = circuit.fitted(count)
    marker, load, now, after, cost = (x + column for column in columns)
    for row, statistic in enumerate(circuit.statistics):
        kind, base = statistic["kind"], y + row * pitch
        color, all_of, has = KINDS[kind], circuit.all_of(kind), fitted[kind]
        pen.no_stroke()
        pen.fill(color)
        pen.path(octagon(x + 5, base - size * 0.36, 4))
        say(pen, statistic["name"], marker, base, size, WHITE, family=NAMES, spacing=0.8)
        for step in range(all_of):
            pen.no_stroke()
            pen.fill(color if step < has else VOID)
            if step >= has:
                pen.stroke(with_alpha(color, 0.55))
                pen.stroke_width(1)
            pen.path(chevron(load + step * size * 1.46, base - size * 0.86, size * 1.38, size))
        say(pen, figure(statistic, has), now, base, size * 1.35, WHITE, "right", NAMES, 0.3)
        say(pen, statistic["unit"], now + 5, base, size * 0.82, light(0.7), spacing=0.8)
        if has < all_of:
            say(pen, figure(statistic, has + 1), after, base, size * 1.1, color, "right", NAMES, 0.3)
            say(pen, len(circuit.route_to(kind, count)), cost, base, size * 1.1, WHITE, "right", NAMES, 0.3)
        else:
            say(pen, "FULL", cost, base, size * 0.86, light(0.7), "right")
        hair(pen, x, base + pitch * 0.32, cost, base + pitch * 0.32, alpha=0.16)


def headings(pen, x, y, columns, words, size=9.5):
    load, now, after, cost = (x + column for column in columns[1:])
    for name, at, align in zip(words, (x, load, now, after, cost), ("left", "left", "right", "right", "right")):
        say(pen, name, at, y, size, light(0.62), align, spacing=1.4)


# The sheet behind: what frames the picture and never changes.

OUTLINE = Path.from_svg("M4 54 L30 28 L176 28 L200 4 L700 4 L724 28 L870 28 L896 54 L896 670 L870 696 L30 696 L4 670 Z")
INNER = Path.from_svg("M14 58 L34 38 L180 38 L204 14 L696 14 L720 38 L866 38 L886 58 L886 666 L866 686 L34 686 L14 666 Z")


def draw_behind(pen: Graphics):
    pen.no_stroke()
    pen.fill(Gradient.radial(450, 300, 620, [(light(0.17), 0), (light(0.11), 0.6), (light(0.07), 1)]))
    pen.path(OUTLINE)
    pen.no_fill()
    pen.stroke(light(0.4))
    pen.stroke_width(1)
    pen.path(INNER)
    pen.stroke(WHITE)
    pen.stroke_width(2.4)
    pen.path(OUTLINE)
    pen.stroke_width(4.5)
    pen.line(214, 9, 300, 9)
    pen.line(600, 9, 686, 9)
    # The grid the circuit is laid on: a cross at every quarter of a cell, longer where a socket could be and is not.
    # None is where the current comes in and the card opens: light behind it would be added to its words.
    x, y = np.meshgrid(np.arange(-2, 31) / 4, np.arange(-2, 15) / 4)
    places = np.column_stack([x.ravel(), y.ravel()]) * TOOL_BOARD.pitch + TOOL_BOARD.origin
    whole = (x.ravel() % 1 == 0) & (y.ravel() % 1 == 0)
    taken = [(across, down) in TOOL.kinds for across, down in zip(x.ravel(), y.ravel())]
    whole, fine = whole & ~np.array(taken) & (x.ravel() > 0.9), ~whole & (x.ravel() > 0.9)
    for chosen, arm, alpha in ((fine, 1.0, 0.24), (whole, 4, 0.5)):
        at, across, down = places[chosen], np.array([arm, 0]), np.array([0, arm])
        pen.stroke(light(alpha))
        pen.stroke_width(1)
        pen.lines(np.vstack([np.hstack([at - across, at + across]), np.hstack([at - down, at + down])]))


# The page: the tool's circuit, its specification and its drawing.

SPECIFICATION = (30, 448)
COLUMNS = (16, 142, 268, 352, 392)
FOOT = 662


def draw_words(pen: Graphics):
    """What is said on the page and never changes."""
    say(pen, WORDS["bench"], 34, 66, 15, light(0.95), family=NAMES, spacing=2)
    say(pen, WORDS["repair"], 34, 84, 10.5, light(0.7), spacing=2.2)
    say(pen, WORDS["nodes"], 742, 66, 11, light(0.8), "right", spacing=1.8)
    hair(pen, 30, 96, 870, 96, alpha=0.5)
    for column in range(8):
        say(pen, column + 1, TOOL_BOARD.at((column, 0))[0], 110, 9, light(0.55), "center", spacing=0)
    for row in range(4):
        say(pen, "ABCD"[row], 876, TOOL_BOARD.at((0, row))[1] + 3, 9, light(0.55), "center", spacing=0)
    # Where the current comes in.
    x, y = TOOL_BOARD.at((0, 1))
    corners(pen, x - 82, y - 30, 56, 60, 12, light(0.8), 1.4)
    pen.no_stroke()
    pen.fill(light(0.9))
    pen.polygon([(x - 112, y - 9), (x - 97, y), (x - 112, y + 9)])
    for bar in range(5):
        pen.rect(x - 78 + 10 * bar, y - 2, 6, 4)
    say(pen, "CURRENT", x - 54, y - 12, 9, light(0.75), "center", spacing=0.6)
    # The key: each kind of socket in the circuit, and how many there are.
    left = 238
    for kind, words in (("ALT", "ALTERNATE FIRE"), ("CAP", "CAPACITY"), ("REL", "RELOAD"), ("CHR", "CHARGE"),
                        ("SPC", "SPECIAL"), ("o", "EMPTY LINK")):
        pen.no_fill()
        pen.stroke(KINDS.get(kind, LIGHT))
        pen.stroke_width(1.3)
        pen.path(octagon(left + 5, 381, 5 if kind != "o" else 3.6))
        say(pen, f"{TOOL.all_of(kind)}  {words}", left + 15, 385, 9.5, light(0.75), spacing=0.9)
        left += 34 + 6.5 * len(f"{TOOL.all_of(kind)}  {words}")
    hair(pen, 30, 398, 870, 398, 430, 410, 430, FOOT, alpha=0.35)
    headings(pen, SPECIFICATION[0], 422, COLUMNS, ("SPECIFICATION", "LOAD", "NOW", "NEXT", "VIA"))
    hair(pen, 30, 670, 870, 670, alpha=0.35)
    for x, hint, align in ((30, WORDS["hints"][0], "left"), (870, WORDS["hints"][1], "right")):
        say(pen, hint, x, 684, 10, light(0.85), align, spacing=1.6)


def draw_ledger(pen, count):
    """The count of the whole circuit, along the foot of its specification."""
    fitted, kinds = TOOL.fitted(count), len(TOOL.kinds)
    links = fitted["o"]
    counts = (("SOCKETS", kinds), ("WELDED", count), ("RAISE", count - links), ("LINKS", links),
              ("OPEN", len(TOOL.open_to(count))), ("TO FULL", kinds - count))
    route = TOOL.route_to("SPC", count)
    for y, words, said in ((598, f"TO STASIS, {len(route)} NODES", "  ".join(map(TOOL.called, route))),
                           (616, f"BUY BACK ALL {count}", f"{BENCH['respec']:,} CREDITS")):
        say(pen, words, 30, y, 9.5, light(0.7), spacing=1.2)
        say(pen, said, 422, y, 9.5, WHITE, "right", spacing=1)
    for place, (words, number) in enumerate(counts):
        x = 30 + place * 66
        say(pen, number, x, FOOT - 14, 20, WHITE, family=NAMES, spacing=0)
        say(pen, words, x, FOOT, 9, light(0.65), spacing=1.2)


DRAWN = 0.335                                    # units of the sheet to a millimetre of the tool
SIDE, END, AXIS = 452, 830, 520                  # where the side elevation begins, the end one's middle, and their axis


def draw_tool(pen, count, coming, blink):
    """The tool in two elevations with its dimensions, its parts numbered and listed, the part to come drawn in dashes.

    What is nearer is drawn over what is further, and its face is filled with no light, which is how an edge that is
    hidden is left out.
    """
    fitted = TOOL.fitted(count)
    ahead = {**fitted, coming: fitted.get(coming, 0) + 1} if coming in KINDS else fitted
    pen.stroke_linejoin("round")

    def piece(path, x, y, part, new):
        shown = path.transformed((DRAWN, 0, 0, DRAWN, x, y))
        color = KINDS[part.raised] if part.raised else LIGHT
        if new:
            pen.no_fill()
            pen.stroke(with_alpha(color, 0.35 + 0.65 * blink))
            pen.stroke_dasharray((4, 3))
        else:
            pen.fill(mix(VOID, color, 0.13))
            pen.stroke(WHITE if not part.raised else mix(color, WHITE, 0.35))
        pen.stroke_width(1.2)
        pen.path(shown)
        pen.stroke_dasharray(None)

    for part in sorted(PARTS, key=lambda part: part.near):
        for along, up, toward in part.places(fitted):
            piece(part.side(), SIDE + DRAWN * along, AXIS - DRAWN * up, part, False)
    for part in sorted(PARTS, key=lambda part: part.front):
        for along, up, toward in part.places(fitted):
            piece(part.end(), END + DRAWN * toward, AXIS - DRAWN * up, part, False)
    if coming in KINDS:
        for part in PARTS:
            if part.raised == coming:
                along, up, toward = list(part.places(ahead))[-1]
                piece(part.side(), SIDE + DRAWN * along, AXIS - DRAWN * up, part, True)
                piece(part.end(), END + DRAWN * toward, AXIS - DRAWN * up, part, True)
    pen.no_fill()                                 # the glass, and the three lamps that aim it
    pen.stroke(light(0.8))
    pen.stroke_width(1)
    pen.circle(END, AXIS, 62 * DRAWN)
    pen.no_stroke()
    pen.fill(WHITE)
    for lamp in (-34, 0, 34):
        pen.circle(END, AXIS + lamp * DRAWN, 1.8)

    # The axis runs through both, a long dash and a short.
    pen.no_fill()
    pen.stroke(light(0.6))
    pen.stroke_width(0.8)
    pen.stroke_dasharray((12, 3, 2, 3))
    pen.line(SIDE - 8, AXIS, END + 48, AXIS)
    pen.line(END, AXIS - 48, END, AXIS + 48)
    pen.stroke_dasharray(None)

    standing = [(part, place) for part in PARTS for place in part.places(fitted)]
    long = max(place[0] + part.corners[:, 0].max() for part, place in standing)
    across = 2 * max(part.near for part, _ in standing if part.turned)
    low = min(place[1] + part.corners[:, 1].min() for part, place in standing)
    high = max(place[1] + part.corners[:, 1].max() for part, place in standing)
    dimension(pen, (SIDE, 604), (SIDE + long * DRAWN, 604), f"{long:.0f}", (AXIS + 26, AXIS + 6))
    dimension(pen, (END - across / 2 * DRAWN, 604), (END + across / 2 * DRAWN, 604), f"Ø {across:.0f}", (AXIS + 4, AXIS + 4))
    dimension(pen, (440, AXIS - high * DRAWN), (440, AXIS - low * DRAWN), f"{high - low:.0f}", (SIDE + 20, SIDE + 14))
    balloons(pen, fitted)
    parts_list(pen, fitted, sum(part.volume() * part.quantity(fitted) for part in PARTS))


def dimension(pen, start, end, words, reach):
    """A dimension line with an arrow at each end, a line down to each from what it measures, and the figure on it."""
    start, end = np.array(start, float), np.array(end, float)
    level = start[1] == end[1]
    way = (end - start) / np.abs(end - start).sum()
    pen.no_fill()
    pen.stroke(light(0.55))
    pen.stroke_width(0.8)
    pen.line(*start, *end)
    for point, to in zip((start, end), reach):
        pen.line(*point + ((0, 4) if level else (-4, 0)), *((point[0], to) if level else (to, point[1])))
    pen.no_stroke()
    pen.fill(light(0.9))
    for point, back in (start, way), (end, -way):
        side = np.array([-back[1], back[0]]) * 2
        pen.polygon([point, point + back * 8 + side, point + back * 8 - side])
    middle = (start + end) / 2
    wide = 7 * len(words) + 6
    with pen.state():
        pen.translate(*middle)
        if not level:
            pen.rotate(-pi / 2)
        pen.fill(VOID)
        pen.rect(-wide / 2, -6, wide, 12)
        say(pen, words, 0, 3.6, 10.5, WHITE, "center", spacing=0.6)


ABOVE = {"ENERGY CELL": 444, "FORE HANDLE": 444, "CHARGE COIL": 444, "HEAD": 444, "STRIKE RING": 444, "TINE": 444,
         "GUIDE RAIL": 594, "RECEIVER": 594, "REAR GRIP": 594, "TUBE": 594, "EMITTER": 594, "STASIS COIL": 594}


def balloons(pen, fitted):
    """A number at the end of a line for each part that is on the tool, those of a row pushed clear of one another."""
    for row in set(ABOVE.values()):
        marks = []
        for part in PARTS:
            if ABOVE[part.name] == row and part.quantity(fitted):
                along, up, _ = list(part.places(fitted))[-1 if part.pushed else 0]
                low, high = part.corners.min(0), part.corners.max(0)
                x = SIDE + DRAWN * (along + low[0] + (high[0] - low[0]) * (0.16 if part.name == "RECEIVER" else 0.7))
                edge = (up + high[1]) if row < AXIS else (up + (-high[1] if part.turned else low[1]))
                marks.append([x, x, AXIS - DRAWN * edge, part])
        marks.sort(key=lambda mark: mark[0])
        for before, after in zip(marks, marks[1:]):
            after[1] = max(after[1], before[1] + 19)
        for x, at, edge, part in marks:
            inward = 5 if row < AXIS else -5
            pen.stroke(light(0.5))
            pen.stroke_width(0.8)
            pen.line(at, row, x, edge + inward)
            pen.no_stroke()
            pen.fill(light(0.9))
            pen.circle(x, edge + inward, 1.5)
            pen.fill(VOID)
            pen.stroke(KINDS[part.raised] if part.raised else light(0.9))
            pen.circle(at, row, 7.4)
            say(pen, part.item, at, row + 3.4, 9.5, WHITE, "center", spacing=0)


def parts_list(pen, fitted, litres):
    say(pen, "ELEVATIONS, MILLIMETRES", 446, 422, 9.5, light(0.62), spacing=1.4)
    say(pen, f"{sum(part.quantity(fitted) for part in PARTS)} PARTS", 706, 422, 9.5, light(0.62), "right", spacing=1.4)
    say(pen, f"{litres:.2f} LITRES", 870, 422, 9.5, light(0.62), "right", spacing=1.4)
    for part in PARTS:
        column, row = divmod(part.item - 1, 4)
        x, y, has = 446 + column * 146, 626 + row * 12.2, part.quantity(fitted)
        color = KINDS[part.raised] if part.raised and has else light(0.85 if has else 0.4)
        say(pen, part.item, x + 12, y, 9.5, color, "right", spacing=0)
        say(pen, part.name, x + 20, y, 9.5, color, spacing=0.9)
        say(pen, has, x + 128, y, 9.5, WHITE if has else light(0.4), "right", spacing=0)


def draw_nodes(pen, left):
    """The nodes still in hand, each as the turned brass piece that it is, and their number."""
    for place in range(BENCH["held"]):
        y = 78 - 13 * place
        pen.fill(VOID)
        pen.stroke("#ffd873" if place < left else light(0.4))
        pen.stroke_width(1.3)
        pen.path(Path.from_svg(f"M756 {y - 8} L756 {y} A20 7 0 0 0 796 {y} L796 {y - 8} A20 7 0 0 0 756 {y - 8} Z"))
        if place < left:
            pen.fill(Gradient.linear(756, 0, 796, 0, [("#7a5b14", 0), ("#ffdf86", 0.45), ("#6a4d10", 1)]))
        pen.ellipse(776, y - 8, 20, 7)
        pen.fill(VOID)
        pen.ellipse(776, y - 8, 8, 2.8)
    say(pen, f"{left:02d}", 868, 82, 34, WHITE, "right", NAMES, 0)


# The two wings.


def draw_wing(pen, circuit, board, count, place):
    """A sheet of its own at the page's side: a circuit, how much of it is welded and its figures."""
    outline = Path.from_svg("M4 4 L236 4 L256 24 L296 24 L296 616 L276 636 L4 636 Z" if place
                            else "M296 4 L64 4 L44 24 L4 24 L4 616 L24 636 L296 636 Z")
    pen.no_stroke()
    pen.fill(light(0.09))
    pen.path(outline)
    pen.no_fill()
    pen.stroke(light(0.9))
    pen.stroke_width(1.8)
    pen.path(outline)
    say(pen, circuit.name, 20 if place else 52, 34, 15, WHITE, family=NAMES, spacing=1)
    say(pen, f"{count} OF {len(circuit.kinds)}", 280, 56, 10.5, light(0.8), "right", spacing=1.2)
    say(pen, WORDS["repair"].split("·")[0].strip(), 20, 56, 9.5, light(0.62), spacing=1.6)
    hair(pen, 20, 66, 280, 66, alpha=0.45)
    x, y = board.at(board.circuit.order[0])
    pen.no_stroke()
    pen.fill(light(0.9))
    pen.polygon([(x - 34, y - 6), (x - 24, y), (x - 34, y + 6)])
    board.draw(pen, count)
    headings(pen, 20, 382, WING_COLUMNS, ("FIGURE", "LOAD", "NOW", "NEXT", "VIA"), 8.5)
    table(pen, circuit, count, 20, 406, WING_COLUMNS, 27, 9.6)


WING_COLUMNS = (13, 92, 184, 234, 260)


def draw_spine(pen, count, time):
    """The suit's health as the suit shows it, a row of cells as long as its hit points, the last of them failing."""
    statistic = RIG.statistics[0]
    whole = float(figure(statistic, RIG.fitted(count)["HP"]))
    cells, has = round(whole / 12.5), whole * BENCH["healthy"]
    wide = 256 / 16
    say(pen, "HEALTH", 20, 510, 9.5, light(0.62), spacing=1.4)
    say(pen, f"{has:.0f} OF {whole:.0f}", 280, 510, 11, WHITE, "right", spacing=1)
    for cell in range(cells):
        x, full = 22 + cell * wide, has / 12.5 - cell
        pen.no_stroke()
        shape = Path.polygon([(x + 5, 522), (x + wide - 1, 522), (x + wide - 6, 556), (x, 556)])
        if full >= 1:
            pen.fill(HEALTH)
        elif full > 0:
            pen.fill(with_alpha(AMBER, motion.clamp(motion.noise(time, 0.1, 1.3, frequency=3, seed=29), 0.15, 1)))
        else:
            pen.fill(VOID)
            pen.stroke(light(0.45))
            pen.stroke_width(1)
        pen.path(shape)
    air = figure(RIG.statistics[1], RIG.fitted(count)["AIR"])
    say(pen, "AIR", 20, 586, 9.5, light(0.62), spacing=1.4)
    say(pen, f"{air} SEC", 280, 586, 11, WHITE, "right", spacing=1)
    ticks = np.arange(0, int(air) + 1, 5)
    x = 20 + ticks * 260 / 150
    pen.stroke(BLUE)
    pen.stroke_width(1.2)
    pen.lines(np.column_stack([x, np.full(len(x), 610.0), x, np.where(ticks % 30, 603.0, 594.0)]))


def draw_charges(pen, count, since):
    """Stasis as an arc with a part to each shot, filling as fast as the module's own figure says it does."""
    fitted = STASIS.fitted(count)
    shots, seconds = (float(figure(statistic, fitted[statistic["kind"]])) for statistic in
                      (STASIS.statistics[0], STASIS.statistics[2]))
    has = min(max(since, 0) / seconds, 1) * shots
    x, y, turn = 82, 566, tau * 0.75 / shots
    for shot in range(int(shots)):
        start = pi * 0.75 + shot * turn
        full = min(max(has - shot, 0), 1)
        ring = dict(inner_radius=0.72, radius=50)
        pen.no_fill()
        pen.stroke(with_alpha(BLUE, 0.7))
        pen.stroke_width(1)
        pen.path(shapes.sector(start=start + 0.04, end=start + turn - 0.04, **ring).transformed((1, 0, 0, 1, x, y)))
        if full > 0.01:
            pen.no_stroke()
            pen.fill(BLUE if full == 1 else with_alpha(BLUE, 0.55))
            pen.path(shapes.sector(start=start + 0.04, end=start + 0.04 + (turn - 0.08) * full,
                                   **ring).transformed((1, 0, 0, 1, x, y)))
    say(pen, int(has), x, y + 9, 26, WHITE, "center", NAMES, 0)
    say(pen, "SHOTS READY", 280, 526, 9.5, light(0.62), "right", spacing=1.4)
    say(pen, f"{int(has)} OF {shots:.0f}", 280, 541, 12, WHITE, "right", spacing=1)
    say(pen, "FULL IN", 280, 572, 9.5, light(0.62), "right", spacing=1.4)
    say(pen, f"{(1 - has / shots) * seconds:.1f} SEC", 280, 587, 12, WHITE, "right", spacing=1)


# The sheet before the page: the name, and what the hand is at.

CARD = (28, 254, 182, 122)


def draw_card(pen, spend, held, opened, blink):
    """What the socket under the hand is, what a node in it raises, what it lets current to, and how far the weld is."""
    socket = tuple(spend["socket"])
    kind, before = TOOL.kinds[socket], TOOL.order.index(socket)
    x, y, across, down = CARD
    color = KINDS.get(kind, LIGHT)
    with pen.layer(opacity=min(opened * 2, 1)), pen.state():
        pen.translate(x, y + down)
        pen.scale(1, max(opened, 0.02))                      # it opens upward out of its own foot
        pen.translate(0, -down)
        pen.fill(light(0.12))
        pen.stroke(white(0.9))
        pen.stroke_width(1.5)
        pen.path(shapes.xywh(0, 0, across, down, corner_radius=9, corner_shape="bevel"))
        say(pen, f"[ SOCKET {TOOL.called(socket)} ]", 12, 22, 12, WHITE, family=NAMES, spacing=0.8)
        hair(pen, 12, 30, across - 12, 30, alpha=0.5)
        statistic = next((one for one in TOOL.statistics if one["kind"] == kind), None)
        if statistic:
            has = TOOL.fitted(before)[kind]
            say(pen, statistic["name"], 12, 49, 11, color, spacing=1.2)
            say(pen, figure(statistic, has), 12, 72, 19, WHITE, family=NAMES, spacing=0)
            pen.no_stroke()
            pen.fill(color)
            pen.polygon([(62, 58), (70, 65), (62, 72)])
            say(pen, figure(statistic, has + 1), 80, 72, 19, with_alpha(color, blink), family=NAMES, spacing=0)
            say(pen, statistic["unit"], 126, 72, 10, light(0.75))
        else:
            say(pen, "EMPTY LINK", 12, 49, 11, color, spacing=1.2)
            say(pen, "RAISES NOTHING", 12, 69, 13, WHITE, family=NAMES, spacing=0.4)
        opens = len(TOOL.open_to(before + 1) - TOOL.open_to(before))
        say(pen, f"LETS CURRENT TO {opens}", 12, 90, 9.5, light(0.8), spacing=1.2)
        say(pen, "1 NODE", across - 12, 90, 9.5, light(0.8), "right", spacing=1.2)
        pen.no_stroke()
        pen.fill(light(0.25))
        pen.rect(12, 100, across - 24, 10)
        pen.fill(WHITE)
        pen.rect(12, 100, (across - 24) * held, 10)
    # From the card to the socket: a line that goes square, as a trace does.
    left, top = TOOL_BOARD.at(socket)
    pen.no_fill()
    pen.stroke(white(0.7 * min(opened * 2, 1)))
    pen.stroke_width(1.1)
    aside = left - 32                                         # up between two columns, and clear of every socket
    pen.polygon([(x + across - 20, y), (x + across - 12, y - 11), (aside - 8, y - 11), (aside, y - 19), (aside, top + 32),
                 (left - 27, top + 27)], closed=False)


POINTER = Path.from_svg("M0 0 L18 7 L10 10 L7 18 Z")


def draw_hand(pen, time, at, held):
    """The pointer, the brackets that shut on a socket, and the ring that a weld goes round by."""
    x, y = at
    for spend in SPENDS:
        left, top = TOOL_BOARD.at(tuple(spend["socket"]))
        shut = motion.clamp((time - spend["lands"]) / 0.35)
        if 0 < shut and time < spend["lets_go"]:
            reach = 27 + 26 * (1 - motion.ease("cubic-out")(shut))
            corners(pen, left - reach, top - reach, 2 * reach, 2 * reach, 10, white(shut), 2.2)
        if spend["holds"] < time < spend["welds"]:
            pen.stroke(WHITE)
            pen.stroke_width(3)
            pen.arc(left, top, 21.5, 21.5, -pi / 2, -pi / 2 + tau * held)
        since = time - spend["welds"]
        if 0 <= since < 0.7:                                 # the node takes: a ring goes out, and slag with it
            chance = np.random.default_rng(int(spend["welds"] * 10))
            ways, fast = chance.uniform(0, tau, 26), chance.uniform(30, 120, 26)
            near, far = fast * since, fast * (since + 0.05)
            pen.stroke(white((1 - since / 0.7) ** 2))
            pen.stroke_width(1.6)
            pen.lines(np.column_stack([left + near * np.cos(ways), top + near * np.sin(ways),
                                       left + far * np.cos(ways), top + far * np.sin(ways)]))
            pen.stroke_width(2.4)
            pen.circle(left, top, 14 + 60 * since)
    pen.no_stroke()
    pen.fill(WHITE)
    with pen.state():
        pen.translate(x, y)
        pen.path(POINTER)


# The throw.


def corner_of(name):
    """A sheet's top left corner, which way it runs, and its size, as the programs below are told of it."""
    (x, y, z), (across, down), turn = SHEETS[name]
    along = cos(turn), -sin(turn)
    corner = x - along[0] * across / 2, y + down / 2, z - along[1] * across / 2
    return (f"Sheet(vec3<f32>({corner[0]:.5f}, {corner[1]:.5f}, {corner[2]:.5f}), "
            f"vec3<f32>({along[0]:.5f}, 0.0, {along[1]:.5f}), vec2<f32>({across:.5f}, {down:.5f}))")


SPACE = f"""
struct Sheet {{ corner: vec3<f32>, along: vec3<f32>, size: vec2<f32> }}
const SHEETS = array<Sheet, {len(SHEETS)}>({", ".join(map(corner_of, SHEETS))});
const PAGE = vec2<f32>{PAGE};
const WING = vec2<f32>{WING};
const LENS = vec3<f32>{LENS};
""" + """
fn chance(at: vec2<f32>) -> f32 { return fract(sin(dot(at, vec2<f32>(12.9898, 78.233))) * 43758.5453); }

// Where a way from a point goes through a sheet: across it and down it from 0 to 1, and how far along the way.
// A sheet that is opening is a line at its foot first, and a wing opens from where it hangs.
fn met(index: i32, origin: vec3<f32>, way: vec3<f32>, open: vec4<f32>) -> vec3<f32> {
    let sheet = SHEETS[index];
    let facing = cross(sheet.along, vec3<f32>(0.0, 1.0, 0.0));
    let far = dot(sheet.corner - origin, facing) / dot(way, facing);
    let there = origin + way * far - sheet.corner;
    var on = vec2<f32>(dot(there, sheet.along) / sheet.size.x, -there.y / sheet.size.y);
    let shown = select(open.xy, open.zw, index > 2);
    let hangs = select(select(0.5, 1.0, index == 3), 0.0, index == 4);
    on.x = (on.x - hangs) / max(shown.x, 0.001) + hangs;
    on.y = 1.0 - (1.0 - on.y) / max(shown.y, 0.001);
    return vec3<f32>(on, far);
}

fn within(on: vec3<f32>) -> bool {
    return on.z > 0.0 && all(on.xy > vec2<f32>(0.0)) && all(on.xy < vec2<f32>(1.0));
}

// The eye's way through a point of the frame, by the camera the room is seen with.
fn way_through(at: vec2<f32>, size: vec2<f32>, eye: vec3<f32>, toward: vec3<f32>, focal: f32) -> vec3<f32> {
    let ahead = normalize(toward - eye);
    let right = normalize(cross(ahead, vec3<f32>(0.0, 1.0, 0.0)));
    let up = cross(right, ahead);
    return normalize(ahead * focal + right * (at.x - size.x / 2.0) - up * (at.y - size.y / 2.0));
}
"""

# The sheets as the eye has them, and the haze that the light goes through on its way up from the lens. `input0` to
# `input2` are the sheets behind, of and before the page, `input3` the wings beside each other, and the last two the page
# and the wings out of focus. A plane of a scene could wear each, but there a drawing is mixed over what is behind it and
# goes through the room's tone curve; here it is added, and stays the colour it was drawn.
HOLOGRAM = SPACE + """
fn drawn(index: i32, on: vec2<f32>, size: vec2<f32>) -> vec3<f32> {
    if index > 2 {
        let at = (on * WING + vec2<f32>(select(0.0, WING.x, index == 4), 0.0)) / size;
        return sample(input3, at).rgb + 0.42 * sample(input5, at).rgb;
    }
    let at = on * PAGE / size;
    if index == 0 { return sample(input0, at).rgb; }
    if index == 1 { return sample(input1, at).rgb + 0.42 * sample(input4, at).rgb; }
    return sample(input2, at).rgb;
}

fn spilled(index: i32, on: vec2<f32>, size: vec2<f32>) -> vec3<f32> {
    if index > 2 { return sample(input5, (on * WING + vec2<f32>(select(0.0, WING.x, index == 4), 0.0)) / size).rgb; }
    return sample(input4, on * PAGE / size).rgb;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.pixel_ratio;
    let at = uv * size;
    let way = way_through(at, size, params.eye, params.toward, params.focal);
    let tick = floor(frame.time * 14.0);
    var color = vec3<f32>(0.0);
    for (var index = 0; index < 5; index++) {
        var on = met(index, params.eye, way, params.open);
        // Now and then a few rows of a sheet are thrown a little aside.
        let band = floor(on.y * 80.0);
        let slips = step(0.9, chance(vec2<f32>(floor(frame.time * 1.6), 5.0))) * step(0.99, chance(vec2<f32>(band, tick)));
        on.x += slips * (chance(vec2<f32>(tick, band)) - 0.5) * 0.02;
        if !within(on) { continue; }
        let apart = vec2<f32>(params.fringe / select(PAGE.x, WING.x, index > 2), 0.0);
        let thrown = vec3<f32>(drawn(index, on.xy - apart, size).r, drawn(index, on.xy, size).g,
                               drawn(index, on.xy + apart, size).b);
        let row = 0.5 + 0.5 * cos(6.2831853 * on.y * select(PAGE.y, WING.y, index > 2) / 4.0);
        color += thrown * (0.84 + 0.16 * row);
    }

    // The haze between the lens and the sheets, in steps from the plane the lens is in to the page's.
    var haze = vec3<f32>(0.0);
    let first = (LENS.z - params.eye.z) / way.z;
    let deep = (SHEETS[1].corner.z - LENS.z) / way.z / 8.0;
    for (var step = 0; step < 8; step++) {
        let out = params.eye + way * (first + deep * (f32(step) + chance(at))) - LENS;
        for (var index = 1; index < 5; index++) {
            if index == 2 { continue; }
            let on = met(index, LENS, out, params.open);
            // Before the sheet, and thinner the further from the lens, as the light is spread.
            if within(on) && on.z > 1.0 { haze += spilled(index, on.xy, size) * min(on.z * on.z, 90.0) * 0.021; }
        }
    }
    color = color + haze * params.haze;
    return vec4<f32>(min(color, vec3<f32>(1.0)), min(1.0, max(color.r, max(color.g, color.b))));
}
"""

# The room.


def bay(half, top, cut):
    """A section across the room."""
    return Path.polygon([(-half, cut - top), (cut - half, -top), (half - cut, -top), (half, cut - top), (half, 0),
                         (-half, 0)])


def room():
    """A bay of a corridor: ribs, a shell behind them and pipes along it, to a wall with one lit door."""
    steel, dull = material("#66767f", metallic=0.8, roughness=0.45), material("#39464d", metallic=0.4, roughness=0.6)
    rib = solids.extrude(Path.from_svg(bay(2.62, 3.6, 0.9).to_svg() + bay(2.28, 3.2, 0.75).reversed().to_svg()), 0.24,
                         bevel_size=0.05, bevel_segments=2)
    shell = solids.extrude(Path.from_svg(bay(2.9, 3.9, 1.0).to_svg() + bay(2.6, 3.55, 0.9).reversed().to_svg()), 9)
    return [
        [model(rib, position=(0, 0, z), material=steel) for z in np.arange(-1.3, -7, -1.05)],
        model(shell, position=(0, 0, -3), material=dull),
        [cylinder(radius, 10, position=(side * x, y, -4), rotation=(pi / 2, 0, 0), material=steel)
         for side in (-1, 1) for x, y, radius in ((2.42, 0.6, 0.07), (2.44, 0.82, 0.035), (2.4, 2.35, 0.09))],
        model(solids.extrude(bay(2.6, 3.6, 0.9), 0.1), position=(0, 0, -7.4), material=dull),
        [group(cuboid(0.05, 0.16, 0.16, radius=0.02, material=material("black", emissive=color, emissive_strength=1.5)),
               point_light((-side * 0.25, 0, 0), color=color, intensity=lumens(90, 1), range=2.5),
               position=(side * 2.22, y, z)) for side, y, z, color in ((-1, 0.80, -1.75, AMBER), (1, 0.80, -1.75, "#ff6a4c"))],
        plane(6, 9, position=(0, 0, -2.5), rotation=(-pi / 2, 0, 0), material=material("#1d272c", metallic=0.3, roughness=0.35)),
    ]


# The machine under the picture.

PLAN = Path.polygon([(-1.12, -0.42), (1.12, -0.42), (1.26, -0.28), (1.26, 0.32), (1.06, 0.52), (-1.06, 0.52), (-1.26, 0.32),
                     (-1.26, -0.28)])                              # its top from above, the front below
FACE = (-1.26, -0.42, 2.52, 0.94)
CRADLE, TRAY = (-1.13, 0.30), (0.52, 0.28)     # where the tool begins and how far forward it lies; the tray's middle
SLAG = 40                                      # drops of it in the air at once
LIFT = 0.20                                    # the tool's axis above the top
WELLS = [(across, deep) for deep in (-0.075, 0.075) for across in (-0.15, 0, 0.15)]


def draw_top(pen: Graphics):
    """The plate of the top at 500 units to a metre: its seams and screws, and what is stencilled round what moves."""
    pen.clear("#5b6870")
    pen.scale(500)
    pen.translate(-FACE[0], -FACE[1])

    def seam(path):
        pen.no_fill()
        pen.stroke([("#1a2126", 0.005), ("#7f919b", 0.009)])
        pen.path(path)

    for left, near, across, down in ((-1.2, 0.02, 1.0, 0.44), (-0.17, 0.06, 0.34, 0.42), (0.24, 0.04, 0.58, 0.44)):
        seam(shapes.xywh(left, near, across, down, corner_radius=0.05, corner_shape="bevel"))
        pen.no_stroke()
        pen.fill("#20282d")
        for aside, onward in ((0.03, 0.05), (across - 0.03, 0.05), (0.03, down - 0.05), (across - 0.03, down - 0.05)):
            pen.circle(left + aside, near + onward, 0.008)
    # Stripes only where the carriage runs up to its stops, which is where a hand is caught.
    for left in (-1.18, -0.29):
        with pen.layer(clip=Path.rect(left, 0.04, 0.07, 0.40)):
            pen.no_stroke()
            pen.fill("#c79a2c")
            pen.rect(left, 0.04, 0.07, 0.40)
            pen.fill("#15181a")
            for step in np.arange(-0.1, 0.5, 0.08):
                pen.polygon([(left, step + 0.07), (left + 0.07, step), (left + 0.07, step + 0.04), (left, step + 0.11)])


def draw_edge(pen: Graphics):
    """The front edge of the top at 500 units to a metre: under each station, its name, stencilled."""
    pen.clear("#5b6870")
    pen.scale(500)
    pen.fill("#dfe8eb")
    pen.no_stroke()
    pen.text_align("center", "alphabetic")
    for words, x in (("CARRIAGE", -0.70), ("KEEP CLEAR OF THE THROW", LENS[0]), ("POWER NODES", TRAY[0] + 0.03)):
        pen.text(words, x + 1.04, 0.0385, font_size=0.027, font_family=NAMES, letter_spacing=0.003)


def draw_lamps(pen: Graphics):
    pen.clear("#20292e")
    for x, words in ((40, "THROW"), (120, "WELD")):
        say(pen, words, x, 66, 13, "#aeb9bd", "center", spacing=1)


def draw_plate(pen: Graphics):
    """The maker's plate on the front: what the machine is, all of it counted or measured from what stands here."""
    circuits = TOOL, RIG, STASIS
    throw = np.linalg.norm(np.subtract(SHEETS["page"][0], LENS))
    pen.clear("#aeb9bd")
    pen.no_fill()
    pen.stroke("#12181b")
    pen.stroke_width(2)
    pen.path(shapes.xywh(5, 5, 350, 130, corner_radius=8, corner_shape="bevel"))
    say(pen, "BENCH", 18, 44, 34, "#12181b", family=NAMES, spacing=3)
    lines = (("CIRCUITS", len(circuits)), ("SOCKETS", sum(len(one.kinds) for one in circuits)),
             ("THROW", f"{throw:.2f} M"), ("SHEET", "{:.2f} × {:.2f} M".format(*SHEETS["page"][1])))
    for row, (words, said) in enumerate(lines):
        x, y = (18, 78 + 22 * row)
        if row > 1:
            x, y = 178, 78 + 22 * (row - 2)
        say(pen, words, x, y, 13, "#12181b", spacing=1)
        say(pen, said, x + (140 if row < 2 else 164), y, 13, "#12181b", "right", spacing=0.6)
    say(pen, "ONE POWER NODE TO A SOCKET", 18, 124, 12, "#12181b", spacing=1.4)


def flat(outline, thick, high, **worn):
    """A plate cut to a plan and laid level, its top at a height."""
    return model(solids.extrude(outline, thick, bevel_size=min(thick / 4, 0.012), bevel_segments=2),
                 position=(0, high - thick / 2, 0), rotation=(-pi / 2, 0, 0), **worn)


def tool_on_bench(welded):
    """The tool in steel, from the parts its drawing is made of, each copy shown once the node that fits it is in."""
    turned, painted = (material("#98a4a9", metallic=0.9, roughness=0.32), material("#8d7a4e", metallic=0.35, roughness=0.5))
    fitted = computed(lambda: TOOL.fitted(welded()))
    most = {kind: TOOL.all_of(kind) for kind in KINDS}

    def body(part, mesh, copy):
        def stands():
            along, up, toward = list(part.places(most))[copy]
            return (along - (PUSH * (most["ALT"] - fitted()["ALT"]) if part.pushed else 0)) / 1000, up / 1000, toward / 1000
        return model(mesh, scale=0.001, position=computed(stands), visible=computed(lambda: copy < part.quantity(fitted())),
                     rotation=(0, 0, -pi / 2) if part.turned else None, material=turned if part.turned else painted)

    return group(*(body(part, mesh, copy) for part in PARTS for mesh in [part.mesh()] for copy in range(part.most)),
                 position=(CRADLE[0], TOP + LIFT, CRADLE[1]), rotation=(0, -0.10, 0))


def welder(time):
    """The arm over the tool's head: it strikes while the key is held, and its arc is what lights the steel then."""
    steel = material("#98a4a9", metallic=0.9, roughness=0.3)
    x, high, deep = CRADLE[0] + 0.75, TOP + LIFT + 0.122, CRADLE[1] + 0.075      # the top of a strike ring
    way = curve([(x + 0.12, TOP, deep - 0.36), (x + 0.13, high, deep - 0.36), (x + 0.09, high + 0.12, deep - 0.20),
                 (x + 0.03, high + 0.085, deep - 0.05), (x + 0.008, high + 0.028, deep - 0.01)])
    chance = np.random.default_rng(7)
    throws = np.column_stack([chance.uniform(-0.5, 0.5, SLAG), chance.uniform(0.2, 1.1, SLAG), chance.uniform(-0.1, 0.45, SLAG)])
    births = chance.uniform(0, 1, SLAG)

    def struck():
        burning = max(ramp(time(), spend["holds"], spend["holds"] + 0.1) * (time() < spend["welds"] + 0.12) for spend in SPENDS)
        return burning * motion.noise(time(), 0.35, 1, frequency=30, seed=4)

    def fallen():
        """Each drop of slag on its own fall from the arc, over and over while it burns."""
        age = ((time() / 0.4 + births) % 1 * 0.4)[:, None]
        drops = np.array([x, high, deep]) + throws * age + np.array([0, -4.9, 0]) * age ** 2
        return np.maximum(drops, (-9, TOP + 0.004, -9))      # and lies on the top once it has come down

    white_hot = material("black", emissive="#ffb25a", emissive_strength=2.2)
    return [model(tube(way, 0.012), material=steel), model(tube(way, 0.021, start="8%", end="62%"), material=steel),
            cylinder(0.045, 0.03, position=(x + 0.12, TOP + 0.015, deep - 0.36), material=steel),
            group(sphere(0.011, position=(x, high + 0.008, deep), material=material("black", emissive=WHITE, emissive_strength=9)),
                  instances(sphere(0.0032, material=white_hot), computed(fallen)), visible=computed(lambda: struck() > 0)),
            point_light((x + 0.02, high + 0.05, deep + 0.07), color="#cfe6ff", range=3, radius=0.02,
                        intensity=computed(lambda: struck() * lumens(26000, 0.5)))]


def machine(time, welded, spent, supply):
    steel, dark = material("#66767f", metallic=0.8, roughness=0.4), material("#2f3a40", metallic=0.6, roughness=0.5)
    brass = material("#d9a93c", metallic=1, roughness=0.28)
    top, edge, lamps, plate = Graphics(1260, 470), Graphics(1040, 25), Graphics(160, 80), Graphics(360, 140)
    for draw, drawn in ((draw_top, top), (draw_edge, edge), (draw_lamps, lamps), (draw_plate, plate)):
        draw(drawn)

    def label(drawn, width, x, y, z):
        return plane(width, width * drawn.height / drawn.width, position=(x, y, z),
                     material=material(color_texture=texture(drawn, density=1.5), metallic=0.3, roughness=0.55))

    burning = computed(lambda: any(spend["holds"] < time() < spend["welds"] for spend in SPENDS))
    face = solids.extrude(PLAN, 0.002, parts="front")
    worn = material(color_texture=texture(top, density=1.2), metallic=0.55, roughness=0.36)
    front = 0.60
    lens = [lathe([(0.055, 0.0), (0.15, 0.0), (0.15, 0.018), (0.128, 0.034), (0.112, 0.034), (0.10, 0.012), (0.055, 0.012)],
                  position=(LENS[0], TOP, LENS[2]), material=steel),
            lathe([(0.0, 0.030), (0.03, 0.028), (0.055, 0.016), (0.055, 0.0)], position=(LENS[0], TOP, LENS[2]),
                  material=material("#0a1418", roughness=0.1, emissive=WHITE, emissive_strength=computed(lambda: 1.1 * supply()))),
            instances(cuboid(0.012, 0.008, 0.026, material=dark),
                      [(LENS[0] + 0.139 * sin(turn), TOP + 0.03, LENS[2] + 0.139 * cos(turn)) for turn in np.arange(24) * tau / 24],
                      rotation=[(0, turn, 0) for turn in np.arange(24) * tau / 24]),
            point_light((LENS[0], TOP + 0.09, LENS[2]), color=LIGHT, intensity=computed(lambda: supply() * lumens(2200, 0.3)),
                        range=1.6)]
    x, deep = CRADLE
    cradle = [cuboid(1.0, 0.02, 0.03, radius=0.004, position=(x + 0.45, TOP + 0.01, deep + side * 0.11), material=steel)
              for side in (-1, 1)]
    for along in (0.16, 0.665):       # a yoke under the receiver, and one under the head
        yoke = Path.polygon([(-0.13, 0), (-0.13, -0.10), (-0.075, -0.165), (0.075, -0.165), (0.13, -0.10), (0.13, 0)])
        cradle.append(model(solids.extrude(yoke, 0.05, bevel_size=0.006), position=(x + along, TOP + 0.02, deep),
                            rotation=(0, pi / 2, 0), material=dark))
    tray = Path.from_svg(shapes.xywh(-0.26, -0.16, 0.52, 0.32, corner_radius=0.04, corner_shape="bevel").to_svg()
                         + "".join(Path.circle(across, down, 0.052).reversed().to_svg() for across, down in WELLS))
    node = [(0.0, 0.0), (0.046, 0.0), (0.046, 0.05), (0.04, 0.058), (0.022, 0.058), (0.02, 0.046), (0.0, 0.046)]
    left, near = TRAY
    nodes = [lathe(node, position=(left + across, TOP + 0.02, near + down), material=brass,
                   visible=computed(lambda place=place: place < BENCH["held"] - spent()))
             for place, (across, down) in enumerate(WELLS[3:3 + BENCH["held"]])]
    holder = group(model(solids.extrude(tray, 0.05, bevel_size=0.004), rotation=(-pi / 2, 0, 0), material=dark),
                   cuboid(0.52, 0.004, 0.32, position=(0, -0.022, 0), material=dark), position=(left, TOP + 0.026, near))
    slats = instances(cuboid(0.62, 0.012, 0.05, material=material("#161d21", metallic=0.4, roughness=0.6)),
                      [(0, 0.50 + 0.034 * slat, front - 0.08) for slat in range(9)], rotation=(0.5, 0, 0))
    signs = [label(edge, 2.08, 0, TOP - 0.035, 0.534), label(lamps, 0.24, -0.86, 0.735, front - 0.09),
             label(plate, 0.46, 0.66, 0.71, front - 0.09),
             [sphere(0.012, position=(x, 0.752, front - 0.085), visible=lit, material=material("black", emissive=color,
                                                                                               emissive_strength=2.5))
              for x, color, lit in ((-0.92, LIGHT, computed(lambda: supply() > 0.05)), (-0.80, AMBER, burning))]]
    return [
        flat(PLAN.transformed((0.96, 0, 0, 0.94, 0, 0)), 0.72, TOP - 0.07, material=dark), flat(PLAN, 0.07, TOP, material=steel),
        model(face, position=(0, TOP + 0.002, 0), rotation=(-pi / 2, 0, 0), material=worn),
        lens, cradle, tool_on_bench(welded), welder(time), nodes, holder, slats, signs,
    ]


# The two rounds of the hand, as numbers.


def ramp(time, start, end, easing="linear"):
    return motion.ease(easing)(motion.clamp((time - start) / (end - start)))


def in_order(time, number):
    """How many of the first nodes are in, as the bench takes them again in the order they were welded."""
    return int(ramp(time, *BENCH["powers"]) * number + 1e-6) if time < BENCH["folds"][1] else 0


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=8.2, duration=LOOP,
        tags=("Interfaces/Game", "Geometry/Diagrams"))
def ds2_bench():
    clock = use_time()
    time = computed(lambda: LOOP * motion.loop(clock(), LOOP))
    spent = computed(lambda: sum(time() >= spend["welds"] for spend in SPENDS))
    welded = computed(lambda: in_order(time(), FOUND) + spent())
    on_rig, on_stasis = (computed(lambda circuit=circuit: in_order(time(), len(circuit.order))) for circuit in (RIG, STASIS))
    under = computed(lambda: next((place for place, spend in enumerate(SPENDS)
                                   if spend["lands"] <= time() < spend["lets_go"]), None))
    held = computed(lambda: max((ramp(time(), spend["holds"], spend["welds"]) for spend in SPENDS
                                 if time() < spend["welds"]), default=0))
    blink = computed(lambda: motion.square(time(), 0.35, 1, period=0.8))
    coming = computed(lambda: None if under() is None or spent() > under()
                      else TOOL.kinds[tuple(SPENDS[under()]["socket"])])

    def opened(late):
        start, end = BENCH["opens"]
        fold, gone = BENCH["folds"]
        half = (end - start) / 2
        wide = ramp(time(), start + late, start + late + half, "cubic-out") * (1 - ramp(time(), fold + half, gone, "cubic-in"))
        tall = (0.004 + 0.996 * ramp(time(), start + late + half, end + late, "cubic-out")
                * (1 - ramp(time(), fold, fold + half, "cubic-in")))
        return wide, tall

    opens = computed(lambda: (*opened(0), *opened(0.5)))
    supply = computed(lambda: motion.noise(clock(), 0.9, 1, frequency=9, seed=11, num_octaves=3)
                      * ramp(time(), 0.05, 0.35) * (1 - ramp(time(), BENCH["folds"][1] - 0.05, BENCH["folds"][1] + 0.15)))
    eye = computed(lambda: (EYE[0] + SWAY[0] * sin(tau * time() / LOOP), EYE[1] + SWAY[1] * sin(2 * tau * time() / LOOP),
                            EYE[2]))

    def hand():
        """Where the pointer is: from where it rests to one socket and the next, and never quite still."""
        x, y = BENCH["resting"]
        for spend in SPENDS:
            share = ramp(time(), spend["leaves"], spend["lands"], "cubic-in-out")
            left, top = TOOL_BOARD.at(tuple(spend["socket"]))
            x, y = x + (left + 6 - x) * share, y + (top + 6 - y) * share
        share = ramp(time(), SPENDS[-1]["lets_go"], SPENDS[-1]["lets_go"] + 0.9, "cubic-in-out")
        x, y = x + (BENCH["resting"][0] - x) * share, y + (BENCH["resting"][1] - y) * share
        return (x + motion.noise(clock(), -1.2, 1.2, frequency=5, seed="x"),
                y + motion.noise(clock(), -1.2, 1.2, frequency=5, seed="y"))

    def draw_before(pen: Graphics):
        say(pen, TOOL.name, 450, 68, 36, WHITE, "center", NAMES, 5)
        if under() is not None:
            spend = SPENDS[under()]
            draw_card(pen, spend, held() if spent() <= under() else 1,
                      ramp(time(), spend["lands"] + 0.1, spend["lands"] + 0.4) * (1 - ramp(time(), spend["lets_go"] - 0.25,
                                                                                          spend["lets_go"])), blink())
        draw_hand(pen, time(), hand(), held())

    whole = dict(position="absolute", left=0, top=0, width=PAGE[0], height=PAGE[1])
    behind = Graphics(*PAGE)
    draw_behind(behind)
    page = Tree(*PAGE)
    page.render(box(
        canvas(kept(draw_words), **whole),
        canvas(kept(lambda pen: (TOOL_BOARD.draw(pen, welded()), table(pen, TOOL, welded(), *SPECIFICATION, COLUMNS, 30, 13),
                                 draw_ledger(pen, welded()), draw_nodes(pen, BENCH["held"] - spent()))), **whole),
        canvas(kept(lambda pen: draw_tool(pen, welded(), coming(), blink())), **whole),
        canvas(lambda pen: TOOL_BOARD.draw_current(pen, welded(), clock()), **whole), **whole))
    before = Tree(*PAGE)
    before.render(canvas(draw_before, **whole))
    wings = Tree(2 * WING[0], WING[1])
    one, other = (dict(position="absolute", left=left, top=0, width=WING[0], height=WING[1]) for left in (0, WING[0]))
    wings.render(box(
        canvas(kept(lambda pen: draw_wing(pen, RIG, RIG_BOARD, on_rig(), 0), WING), **one),
        canvas(kept(lambda pen: draw_wing(pen, STASIS, STASIS_BOARD, on_stasis(), 1), WING), **other),
        canvas(lambda pen: (RIG_BOARD.draw_current(pen, on_rig(), clock()), draw_spine(pen, on_rig(), clock())), **one),
        canvas(lambda pen: (STASIS_BOARD.draw_current(pen, on_stasis(), clock()),
                            draw_charges(pen, on_stasis(), time() - BENCH["powers"][1])), **other),
        position="absolute", inset=0))
    soft_page, soft_wings = stack(page, before).blurred(11), stack(wings).blurred(11)
    hologram = computed(lambda: shader(HOLOGRAM, behind, page, before, wings, soft_page, soft_wings, eye=eye(),
                                       toward=TOWARD, focal=FOCAL, open=opens(), fringe=0.9, haze=supply()))

    # The room is lit by the picture, and by as much of it as is open.
    given = computed(lambda: supply() * lumens(5200, 1.2, width=2, height=1.5) * (0.04 + 0.96 * opened(0)[0] * opened(0)[1]))
    space = scene(
        room(), machine(time, welded, spent, supply),
        rect_light((0, 1.98, -0.1), (0, 1.3, 1), width=2, height=1.5, color=LIGHT, shadows=True,
                   intensity=given),
        rect_light((0, 1.98, -0.42), (0, 1.9, -2), width=2, height=1.5, color=LIGHT,
                   intensity=computed(lambda: given() * 0.45)),
        [rect_light(SHEETS[name][0], (side * 2.6, 1.6, -1.4), width=0.66, height=1.4, color=LIGHT,
                    intensity=computed(lambda: given() * 0.5)) for name, side in (("rig", -1), ("stasis", 1))],
        # The one lamp of the room, over the shoulder of whoever stands here, on the front of the bench and the tool.
        spot_light((-1.3, 2.7, 3.4), (-0.25, 0.86, 0.4), color="#ffe9cf", intensity=lumens(4200, 3.6), outer_cone_angle="27deg",
                   inner_cone_angle="8deg"),
        camera(eye, TOWARD, fov=2 * atan(HEIGHT / 2 / FOCAL)), ambient_intensity=110, ambient_color="#406070",
        tonemap="aces", background="#010304", samples=4, position="absolute", inset=0)
    return box(space, image(hologram, position="absolute", inset=0, width=WIDTH, height=HEIGHT, opacity=supply,
                            mix_blend_mode="plus-lighter"), background=VOID)
