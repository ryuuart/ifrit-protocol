"""The upgrade bench of Dead Space 2: a machine in a dark room that throws three circuits into the air above it.

THE GAME'S LANGUAGE. A bench takes power nodes and nothing else. Each thing it can better, the tool, the suit (the
R.I.G.) and the stasis module, is a circuit of sockets. Current comes in at one end. A node is welded into a socket
beside one that has current, never further off, and holding the key does it. A socket that is named raises the one figure
it names by a step; most are empty links that raise nothing, cost a node all the same, and are paid only to get past. A
weld stays, unless all are bought back at once for credits. Nothing of the interface lies over the view: it is light
thrown into the room, pale blue on the dark, in few weights of line and a wide square capital, a colour standing only
for what a socket raises. It opens out of a line, goes on while the room does, and says one thing at a time.

HOW IT IS MADE. The circuits are laid on a grid and walked: what has current, what may be welded next and the
fewest nodes to each figure's next step are found from the sockets, and every figure is its base with a step for each
node. The tool is a table of parts, in millimetres: plates cut to an outline, pieces turned about the axis, a bent cable.
Its two elevations, dimensions, balloons and parts list are worked out from the table, and so is the steel one on the
bench. A node that raises a figure fits the part that does it, and one in an empty link leaves a pin on the node plate. The
picture hangs in sheets at different depths over one lens. Every pixel is followed from the eye to each sheet, as far as
the first body that stands in the way, so they slide over one another as the eye moves; the haze is lit where the way
from the lens to a sheet goes through what is drawn there, and the bench top mirrors them, drawn out as brushed steel
does. Light only adds: where a sheet is dark the room shows, and the room has little other light than this.

In one round of 20 seconds the sheets open, every weld is made again on the sheet in the order it was made, and the two
nodes in the tray are spent, one on a link and one on the socket past it. Each time the node sinks into its feed, the part
it pays for comes to its place, and the arm strikes an arc along the seam. Then it all folds away, and the lamp goes out.

`bench.json` beside this file holds the circuits, the parts, the words and the times. That the Contact Beam takes 26
nodes, that none of them is for damage, that its special gives it stasis and what it costs to buy the nodes back are the
game's. How the 26 are shared out, what each node adds, the other two circuits and how all three are laid out are this
sketch's own, and so is the tool's shape.

EDIT THESE FIRST
  bench.json: `grid` is a circuit, a kind or an `o` to each cell; `welded` is the order its nodes went in; `spends` is
    what the hand does and `left` the nodes it has after; `parts` is the tool, the parts with `raised` growing with that kind.
  KINDS: the colour of each kind of socket.
  SHEETS: where each sheet of light hangs in the room, how large, and how far it is turned.
  LENS, SWAY: where the light comes from, and how far the eye moves.
  LIGHT, WHITE: the colour of the throw, and what it is where it is brightest.
  FINISHES: what the parts of the tool, the machine and the arm are made of.
"""

import json
from collections import deque
from functools import partial
from math import acos, atan, atan2, cos, hypot, pi, sin, tau
from pathlib import Path as File

import numpy as np

from sigil import Gradient, Graphics, Path, motion, shapes, sketch, solids, use_time
from sigil.color import mix, with_alpha
from sigil.compositor import shader
from sigil.curves import along, curve, tube
from sigil.elements import Tree, box, canvas, image
from sigil.signals import computed
from sigil.world import (camera, cuboid, cylinder, group, instances, lathe, lumens, material, model, plane, point_light,
                         rect_light, scene, sphere, spot_light, texture, torus)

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
ASIDE = 500                                    # where the wings begin in the picture of the sheets out of focus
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

    def along(self, count, traces):
        """How far each socket that has current is from where it comes in, measured along the traces it came by."""
        far = self.far(count)
        way = {}
        for here in far:                                     # nearest first, as they were reached
            way[here] = min((way[other] + traces[run] for run in self.runs for other in run
                             if here in run and other != here and far.get(other) == far[here] - 1), default=0)
        return way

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
    """A figure with so many nodes in, to as many places as its step has; or what is granted, which is not a figure."""
    if "grants" in statistic:
        return statistic["grants"][nodes]
    places = 0 if statistic["step"] == int(statistic["step"]) else 2 if statistic["step"] * 10 % 1 else 1
    return f"{statistic['base'] + nodes * statistic['step']:.{places}f}"


SPENDS = BENCH["spends"]
TOOL = Circuit(BENCH["circuits"]["tool"], [spend["socket"] for spend in SPENDS])
RIG, STASIS = Circuit(BENCH["circuits"]["rig"]), Circuit(BENCH["circuits"]["stasis"])
FOUND = len(TOOL.order) - len(SPENDS)          # how many of the tool's nodes were in before the hand came
HELD = len(SPENDS) + BENCH["left"]             # how many it came with


# The tool.


class Part:
    """One line of the parts list: a plate cut to an outline, a piece turned about the axis or a bent rod, and its copies."""

    def __init__(self, item, said):
        self.item, self.name, self.finish = item, said["name"], said["finish"]
        self.raised, self.pushed, self.mark = said.get("raised"), said.get("pushed", False), said["mark"]
        self.count, self.across = said.get("count", len(said.get("places", [0]))), said.get("across", [0])
        self.at, self.apart = np.array(said.get("at", (0, 0))), np.array(said.get("apart", (0, 0)))
        self.standing, self.wraps = said.get("places"), said.get("wraps")
        self.round, self.phase = said.get("round"), np.radians(said.get("phase", 0))
        self.comes, self.stencil = np.array(said.get("comes", (0, 0, 0))), said.get("stencil")
        self.turned, self.bent, self.wide = "turned" in said, said.get("bent"), said.get("wide", 0)
        if self.bent:
            self.wide = 2 * said["thick"]
            self.corners = bar(self.bent, said["thick"])
        elif "disc" in said:
            turns = np.arange(16) * tau / 16
            self.corners = said["disc"] * np.column_stack([np.cos(turns), np.sin(turns)])
        else:
            self.corners = np.array(said["turned" if self.turned else "outline"], float)
        self.reach = self.corners[:, 1].max()
        self.most = self.count + (TOOL.all_of(self.raised) if self.raised else 0)

    def sets(self, fitted):
        return self.count + fitted.get(self.raised, 0)

    def quantity(self, fitted):
        return self.sets(fitted) * len(self.across)

    def place(self, copy, side=0, push=0.0):
        """Where a copy stands: along, up, across toward the viewer, and how far it is turned about the axis."""
        on = push if self.pushed else 0
        if self.round:
            turn = self.phase + copy * tau / self.count
            return on, self.round * cos(turn), self.round * sin(turn), turn
        if self.standing:
            along, up = self.standing[copy]
        elif self.wraps:
            row, column = divmod(copy, self.wraps[0])
            along, up = self.at + column * self.apart + (0, row * self.wraps[1])
        else:
            along, up = self.at + copy * self.apart
        return along + on, up, self.across[side], 0.0

    def places(self, fitted):
        push = PUSH * fitted["ALT"]
        return [self.place(copy, side, push) for copy in range(self.sets(fitted)) for side in range(len(self.across))]

    def near(self, place):
        """How far a copy reaches toward the viewer of the side elevation."""
        return place[2] + (self.reach if self.turned else self.wide / 2)

    def silhouette(self, turn=0.0):
        """Its corners as they are seen from the side, up being up."""
        if self.turned:                                     # as far as its furthest end, so that no bore is seen
            out = self.corners[:len(self.corners) - np.argmax(self.corners[::-1, 0])]
            return np.concatenate([out, out[::-1] * (1, -1)])
        if not turn:
            return self.corners
        # Turned about the axis: every corner of both faces, and the hull of where they come to, for each half of it.
        x, y = np.repeat(self.corners, 2, axis=0).T
        z = np.tile([-self.wide / 2, self.wide / 2], len(self.corners))
        up = y * cos(turn) - z * sin(turn)
        along = np.unique(x)
        return np.concatenate([[(at, up[x == at].max()) for at in along], [(at, up[x == at].min()) for at in along[::-1]]])

    def shoulders(self):
        """Where a turned piece has an edge all round, which a drawing shows as a line from side to side."""
        out = self.corners[:len(self.corners) - np.argmax(self.corners[::-1, 0])]
        return [(along, radius) for along, radius in out[1:-1] if radius > 0]

    def end(self, turn=0.0):
        """Its outline from the muzzle, y running down."""
        if self.turned:
            return Path.circle(0, 0, self.reach)
        low, high = self.corners[:, 1].min(), self.corners[:, 1].max()
        return Path.rect(-self.wide / 2, -high, self.wide, high - low).transformed(
            (cos(turn), sin(turn), -sin(turn), cos(turn), 0, 0))

    def mesh(self, **parts):
        if self.turned:
            return solids.lathe([(radius, along) for along, radius in self.corners], segments=72)
        if self.bent:
            return tube(curve([(along, up, 0) for along, up in self.bent]), self.wide / 2)
        return solids.extrude(Path.polygon(self.corners * (1, -1)), self.wide, bevel_size=min(2.5, self.wide / 6),
                              bevel_segments=2, **parts)


def bar(points, radius):
    """The outline of a round bar bent through points, as a drawing shows it."""
    way = np.array([place.position[:2] for place in along(curve([(*point, 0) for point in points]), 40)])
    ahead = np.gradient(way, axis=0)
    aside = np.column_stack([-ahead[:, 1], ahead[:, 0]]) / np.hypot(*ahead.T)[:, None] * radius
    return np.concatenate([way + aside, (way - aside)[::-1]])


PUSH = next(said["apart"][0] for said in BENCH["parts"] if said.get("raised") == "ALT")    # what a ring puts on the length
PARTS = [Part(item, said) for item, said in enumerate(BENCH["parts"], 1)]


# The pen on the sheets.


def say(pen, words, x, y, size=8, color=None, align="left", family=NAMES, spacing=0.7):
    pen.no_stroke()
    pen.fill(color or light(0.88))
    pen.text_align(align, "alphabetic")
    pen.text(str(words), x + (spacing if align == "right" else spacing / 2 if align == "center" else 0), y,
             font_size=size, font_family=family, letter_spacing=spacing)


note = partial(say, family=SMALL, spacing=0.9)               # the draughtsman's letter, on the drawing and nowhere else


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
        self.long = {run: float(np.abs(np.diff(line, axis=0)).sum()) for run, line in self.traces.items()}

    def at(self, cell):
        x, y = self.origin + np.array(cell) * self.pitch
        return float(x), float(y)

    def reach(self, socket):
        return self.size * (0.74 if self.circuit.kinds[socket] == "o" else 1)

    def draw(self, pen, count, under=None):
        """The traces as conduits, hollow until both ends have current, and every socket with what is in it.

        A socket a node may go into now has brackets round it, but for the one under the hand, which has the hand's own.
        """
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
        for socket in may - {under}:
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
            say(pen, order.index(socket) + 1, x - reach * 1.2, y - reach * 1.2, self.size * 0.52, white(0.85), "right",
                spacing=0)
        else:
            pen.stroke_width(1)
            pen.stroke(with_alpha(color, 0.4))
            pen.circle(x, y, bore)
        if kind != "o":
            say(pen, kind, x + self.size * 1.7, y - self.size * 0.66, self.size * 0.62, color if live else with_alpha(color, 0.9),
                spacing=0.6)

    def draw_current(self, pen, count, time):
        """Charge that runs down every live trace from where it comes in, as fast on one as on another."""
        live = self.circuit.along(count, self.long)
        marks = []
        for run, line in self.traces.items():
            if run[0] in live and run[1] in live:
                start, end = np.array(line[0]), np.array(line[-1])
                if live[run[1]] < live[run[0]]:
                    start, end = end, start
                long = self.long[run]
                way = (end - start) / long
                # Counted along the traces from where the current comes in: a charge goes on from one run into the next.
                first, clear = min(live[run[0]], live[run[1]]), self.size + 8
                marks += [(*(start + way * along), way[1] != 0)
                          for along in np.arange((time * 120 - first) % 47, long, 47) if clear < along < long - clear]
        if marks:
            marks = np.array(marks)
            pen.no_stroke()
            pen.fill(WHITE)
            pen.instances(Path.rect(-6, -self.size * 0.15, 12, self.size * 0.3), marks[:, :2], rotate=marks[:, 2] * pi / 2)


TOOL_BOARD = Board(TOOL, (150, 142), (92, 66), 17)
RIG_BOARD = Board(RIG, (54, 104), (61, 47), 12)
STASIS_BOARD = Board(STASIS, (54, 104), (61, 62), 12)


def table(pen, circuit, count, x, y, columns, pitch, size):
    """A circuit's figures: the nodes in and to come, what it is now, what one more makes it and how many that costs."""
    fitted = circuit.fitted(count)
    load, now, after, cost = (x + column for column in columns)
    for row, statistic in enumerate(circuit.statistics):
        kind, base = statistic["kind"], y + row * pitch
        color, all_of, has = KINDS[kind], circuit.all_of(kind), fitted[kind]
        pen.no_stroke()
        pen.fill(color)
        pen.path(octagon(x + 5, base - size * 0.36, 4))
        say(pen, statistic["name"], x + 15, base, size, WHITE)
        say(pen, statistic["unit"], x + 15, base + 10, 6.6, light(0.8))
        for step in range(all_of):
            pen.no_stroke()
            pen.fill(color if step < has else VOID)
            if step >= has:
                pen.stroke(with_alpha(color, 0.65))
                pen.stroke_width(1)
            pen.path(chevron(load + step * size * 1.5, base - size * 0.9, size * 1.42, size * 1.06))
        large = 0.7 if "grants" in statistic else 1.4        # words where the others have figures
        say(pen, figure(statistic, has), now, base, size * large, WHITE, "right", spacing=0.2)
        if has < all_of:
            say(pen, figure(statistic, has + 1), after, base, size * min(large, 1.12), color, "right", spacing=0.2)
            say(pen, len(circuit.route_to(kind, count)), cost, base, size * 1.12, WHITE, "right", spacing=0.2)
        else:
            say(pen, "FULL", cost, base, size * 0.7, light(0.88), "right")
        hair(pen, x, base + pitch * 0.45, cost, base + pitch * 0.45, alpha=0.2)


def headings(pen, x, y, columns, name, size=7.6):
    for words, at, align in zip((name, "LOAD", "NOW", "NEXT", "NODES"), (0, *columns), ("left", "left", "right", "right", "right")):
        say(pen, words, x + at, y, size, light(0.85), align)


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

SPECIFICATION = (30, 446)
COLUMNS = (134, 278, 340, 392)
FOOT = 660


def draw_words(pen: Graphics):
    """What is said on the page and never changes."""
    say(pen, WORDS["bench"], 34, 66, 14, light(0.95), spacing=1.4)
    say(pen, WORDS["nodes"], 742, 66, 8.6, light(0.9), "right", spacing=1.2)
    hair(pen, 30, 96, 870, 96, alpha=0.5)
    for column in range(8):
        say(pen, column + 1, TOOL_BOARD.at((column, 0))[0], 110, 7.6, light(0.75), "center", spacing=0)
    for row in range(4):
        say(pen, "ABCD"[row], 874, TOOL_BOARD.at((0, row))[1] + 3, 7.6, light(0.75), "right", spacing=0)
    # Where the current comes in.
    x, y = TOOL_BOARD.at((0, 1))
    corners(pen, x - 86, y - 30, 62, 60, 12, light(0.8), 1.4)
    pen.no_stroke()
    pen.fill(light(0.9))
    pen.polygon([(x - 114, y - 9), (x - 99, y), (x - 114, y + 9)])
    for dash in range(5):
        pen.rect(x - 79 + 10 * dash, y - 2, 6, 4)
    say(pen, "CURRENT", x - 55, y - 12, 7.4, light(0.9), "center", spacing=0.2)
    # The key: each kind of socket in the circuit, and how many there are.
    left = 238
    for kind, words in (("ALT", "ALTERNATE FIRE"), ("CAP", "CAPACITY"), ("REL", "RELOAD"), ("CHR", "CHARGE"),
                        ("SPC", "SPECIAL"), ("o", "EMPTY LINK")):
        pen.no_fill()
        pen.stroke(KINDS.get(kind, LIGHT))
        pen.stroke_width(1.3)
        pen.path(octagon(left + 5, 381, 5 if kind != "o" else 3.6))
        say(pen, f"{TOOL.all_of(kind)}  {words}", left + 15, 384, 7.4, light(0.88), spacing=0.4)
        left += 30 + 6.7 * len(f"{TOOL.all_of(kind)}  {words}")
    hair(pen, 30, 396, 870, 396, 434, 408, 434, FOOT, alpha=0.4)
    headings(pen, SPECIFICATION[0], 418, COLUMNS, "SPECIFICATION")
    hair(pen, 30, 669, 870, 669, alpha=0.4)
    for x, hint, align in ((34, WORDS["hints"][0], "left"), (866, WORDS["hints"][1], "right")):
        say(pen, hint, x, 682, 8.2, light(0.95), align, spacing=1)


def draw_ledger(pen, count):
    """The count of the whole circuit, under the name of the bench and along the foot of the specification."""
    fitted, kinds = TOOL.fitted(count), len(TOOL.kinds)
    links = fitted["o"]
    say(pen, f"{WORDS['circuit']}  ·  {count} OF {kinds}", 34, 84, 8.4, light(0.9), spacing=1.1)
    counts = (("SOCKETS", kinds), ("WELDED", count), ("RAISE", count - links), ("LINKS", links),
              ("OPEN", len(TOOL.open_to(count))), ("TO FULL", kinds - count))
    route = TOOL.route_to("SPC", count)
    way = (f"TO STASIS, {len(route)} NODES", "  ".join(map(TOOL.called, route))) if route else ("STASIS", "FITTED")
    back = f"BUY BACK ALL {count}" if count else "NONE TO BUY BACK"
    for y, (words, said) in ((601, way), (618, (back, f"{BENCH['respec']:,} CREDITS"))):
        say(pen, words, 30, y, 7.8, light(0.88), spacing=0.6)
        say(pen, said, 422, y, 7.8, WHITE, "right", spacing=0.6)
    for place, (words, number) in enumerate(counts):
        x = 30 + place * 67
        say(pen, number, x, FOOT - 12, 19, WHITE, spacing=0)
        say(pen, words, x, FOOT, 7.2, light(0.88), spacing=0.5)


DRAWN = 0.335                                    # units of the sheet to a millimetre of the tool
SIDE, END, AXIS = 454, 830, 512                  # where the side elevation begins, the end one's middle, and their axis


def draw_tool(pen, count, coming, blink):
    """The tool in two elevations with its dimensions, its parts numbered and listed, the part to come drawn in dashes.

    What is nearer is drawn over what is further, and its face is filled with no light, which is how an edge that is
    hidden is left out.
    """
    fitted = TOOL.fitted(count)
    pen.stroke_linejoin("round")

    def piece(path, x, y, part, new, lines=()):
        color = KINDS.get(part.raised, LIGHT)
        if new:
            pen.no_fill()
            pen.stroke(with_alpha(color, 0.35 + 0.65 * blink()))
            pen.stroke_dasharray((4, 3))
        else:
            pen.fill(mix(VOID, color, 0.13))
            pen.stroke(white(0.92) if part.raised not in KINDS else mix(color, WHITE, 0.3))
        pen.stroke_width(1.1)
        pen.path(path.transformed((DRAWN, 0, 0, DRAWN, x, y)))
        pen.stroke_dasharray(None)
        if len(lines) and not new:
            along, half = x + DRAWN * np.array(lines).T[0], DRAWN * np.array(lines).T[1]
            pen.stroke(with_alpha(color, 0.55))
            pen.stroke_width(0.6)
            pen.lines(np.column_stack([along, y - half, along, y + half]))

    def side(part, place, new=False):
        along, up, _, turn = place
        piece(Path.polygon(part.silhouette(turn) * (1, -1)), SIDE + DRAWN * along, AXIS - DRAWN * up, part, new,
              part.shoulders() if part.turned else ())

    def end(part, place, new=False):
        _, up, toward, turn = place
        piece(part.end(turn), END + DRAWN * toward, AXIS - DRAWN * up, part, new)

    standing = [(part, place) for part in PARTS for place in part.places(fitted)]
    for part, place in sorted(standing, key=lambda one: one[0].near(one[1])):
        side(part, place)
    for part, place in sorted(standing, key=lambda one: one[1][0] + one[0].corners[:, 0].max()):
        end(part, place)
    if coming:
        push = PUSH * (fitted["ALT"] + (coming == "ALT"))
        for part in PARTS:
            if part.raised == coming:
                for across in range(len(part.across)):
                    side(part, part.place(part.sets(fitted), across, push), True)
                    end(part, part.place(part.sets(fitted), across, push), True)

    # The axis runs through both, a long dash and a short.
    pen.no_fill()
    pen.stroke(light(0.6))
    pen.stroke_width(0.8)
    pen.stroke_dasharray((12, 3, 2, 3))
    pen.line(SIDE - 8, AXIS, END + 47, AXIS)
    pen.line(END, AXIS - 47, END, AXIS + 47)
    pen.stroke_dasharray(None)

    outlines = [part.silhouette(place[3]) + place[:2] for part, place in standing]
    low, high = np.min([one.min(0) for one in outlines], 0), np.max([one.max(0) for one in outlines], 0)
    across = 2 * max(part.reach for part, _ in standing if part.turned and not part.round)
    dimension(pen, (SIDE, 599), (SIDE + high[0] * DRAWN, 599), f"{high[0]:.0f}", (AXIS + 28, AXIS + 6))
    dimension(pen, (END - across / 2 * DRAWN, 599), (END + across / 2 * DRAWN, 599), f"Ø {across:.0f}", (AXIS + 4, AXIS + 4))
    dimension(pen, (443, AXIS - high[1] * DRAWN), (443, AXIS - low[1] * DRAWN), f"{high[1] - low[1]:.0f}", (SIDE + 32, SIDE + 14))
    balloons(pen, fitted)
    parts_list(pen, fitted)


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
    wide = 6.4 * len(words) + 6
    with pen.state():
        pen.translate(*middle)
        if not level:
            pen.rotate(-pi / 2)
        pen.fill(VOID)
        pen.rect(-wide / 2, -5.5, wide, 11)
        note(pen, words, 0, 3.5, 10, WHITE, "center", spacing=0.6)


ROWS = {"above": 437, "below": 580}
APART = 16.4                                     # from one balloon to the next, the least


def balloons(pen, fitted):
    """A number at the end of a line for each part that is on the tool, those of a row kept clear of one another."""
    marks = {"above": [], "below": [], "left": []}
    for part in PARTS:
        if part.quantity(fitted):
            along, up, row = part.mark
            marks[row].append((SIDE + DRAWN * (along + PUSH * fitted["ALT"] * part.pushed), AXIS - DRAWN * up, part))
    placed = [(SIDE + 2, y, x, y, part) for x, y, part in marks["left"]]
    for row, level in ROWS.items():
        ordered = sorted(marks[row], key=lambda mark: mark[0])
        at = np.array([x for x, _, _ in ordered])
        steps = APART * np.arange(len(at))
        at = np.maximum.accumulate(np.maximum(at, SIDE + (52 if row == "below" else 0)) - steps) + steps
        placed += [(left, level, x, y, part) for left, (x, y, part) in zip(at, ordered)]
    for left, level, x, y, part in placed:
        color = KINDS.get(part.raised, light(0.9))
        pen.stroke(light(0.6))
        pen.stroke_width(0.7)
        pen.line(left, level, x, y)
        pen.no_stroke()
        pen.fill(light(0.95))
        pen.circle(x, y, 1.3)
        pen.fill(VOID)
        pen.stroke(color)
        pen.stroke_width(1)
        pen.circle(left, level, 6.9)
        note(pen, part.item, left, level + 3.1, 8.8, WHITE, "center", spacing=0)


def parts_list(pen, fitted):
    note(pen, "ELEVATIONS, MILLIMETRES", 446, 418, 9.5, light(0.85), spacing=1.2)
    # On the sheet a unit is so much of a metre, and a millimetre of the tool so many units.
    note(pen, f"SCALE 1 : {1 / (METRE * 1000 * DRAWN):.1f}", 690, 418, 9.5, light(0.85), "right", spacing=1.2)
    note(pen, f"{sum(part.quantity(fitted) for part in PARTS)} PIECES, {len(PARTS)} PARTS", 870, 418, 9.5, light(0.85), "right",
         spacing=1.2)
    for part in PARTS:
        column, row = divmod(part.item - 1, 6)
        x, y, has = 442 + column * 109, 615 + row * 9.6, part.quantity(fitted)
        color = KINDS[part.raised] if part.raised in KINDS and has else light(0.9 if has else 0.5)
        note(pen, part.item, x + 12, y, 8.8, color, "right", spacing=0)
        note(pen, part.name, x + 19, y, 8.8, color, spacing=0.6)
        note(pen, has, x + 98, y, 8.8, WHITE if has else light(0.5), "right", spacing=0)


def draw_nodes(pen, left):
    """The nodes still in hand, each as the turned brass piece that it is, and their number."""
    for place in range(HELD):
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
    say(pen, f"{left:02d}", 868, 82, 34, WHITE, "right", spacing=0)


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
    say(pen, circuit.name, 20 if place else 52, 34, 15, WHITE, spacing=1)
    say(pen, f"{count} OF {len(circuit.kinds)}", 280, 56, 9, WHITE, "right")
    say(pen, WORDS["circuit"], 20, 56, 8, light(0.88), spacing=1.1)
    hair(pen, 20, 66, 280, 66, alpha=0.45)
    x, y = board.at(board.circuit.order[0])
    pen.no_stroke()
    pen.fill(light(0.9))
    pen.polygon([(x - 34, y - 6), (x - 24, y), (x - 34, y + 6)])
    board.draw(pen, count)
    top, pitch = ((380, 34), (334, 42))[place]               # the table fills what its circuit leaves of the sheet
    headings(pen, 20, top, WING_COLUMNS, "FIGURE", 7)
    table(pen, circuit, count, 20, top + 24, WING_COLUMNS, pitch, 9)


WING_COLUMNS = (93, 184, 221, 260)


def draw_spine(pen, count, time):
    """The suit's health as the suit shows it, a row of cells as long as its hit points, the last of them failing."""
    statistic = RIG.statistics[0]
    whole = float(figure(statistic, RIG.fitted(count)["HP"]))
    cells, has = round(whole / 12.5), whole * BENCH["healthy"]
    wide = 256 / 16
    say(pen, "HEALTH", 20, 510, 8, light(0.88))
    say(pen, f"{has:.0f} OF {whole:.0f}", 280, 510, 9.4, WHITE, "right")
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
    say(pen, "AIR", 20, 586, 8, light(0.88))
    say(pen, f"{air} SEC", 280, 586, 9.4, WHITE, "right")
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
    say(pen, int(has), x, y + 9, 26, WHITE, "center", spacing=0)
    say(pen, "SHOTS READY", 280, 526, 8, light(0.88), "right")
    say(pen, f"{int(has)} OF {shots:.0f}", 280, 541, 10.5, WHITE, "right")
    say(pen, "FULL IN", 280, 572, 8, light(0.88), "right")
    say(pen, f"{(1 - has / shots) * seconds:.1f} SEC", 280, 587, 10.5, WHITE, "right")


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
        say(pen, f"[ SOCKET {TOOL.called(socket)} ]", 12, 22, 12, WHITE, spacing=0.8)
        hair(pen, 12, 30, across - 12, 30, alpha=0.5)
        statistic = next((one for one in TOOL.statistics if one["kind"] == kind), None)
        if statistic:
            has = TOOL.fitted(before)[kind]
            large = 8.6 if "grants" in statistic else 19
            say(pen, statistic["name"], 12, 48, 9, color)
            now = pen.text_layout(figure(statistic, has), font_size=large, font_family=NAMES).width
            say(pen, figure(statistic, has), 12, 72, large, WHITE, spacing=0)
            pen.no_stroke()
            pen.fill(color)
            pen.polygon([(now + 18, 58), (now + 26, 65), (now + 18, 72)])
            say(pen, figure(statistic, has + 1), now + 34, 72, large, with_alpha(color, blink), spacing=0)
            say(pen, statistic["unit"], across - 12, 72, 7.6, light(0.9), "right")
        else:
            say(pen, "EMPTY LINK", 12, 48, 9, color)
            say(pen, "RAISES NOTHING", 12, 69, 11.5, WHITE, spacing=0.4)
        opens = len(TOOL.open_to(before + 1) - TOOL.open_to(before))
        say(pen, f"LETS CURRENT TO {opens}", 12, 90, 7, light(0.9), spacing=0.2)
        say(pen, "1 NODE", across - 12, 90, 7, light(0.9), "right", spacing=0.2)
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
const TOP = f32({TOP});
const ASIDE = f32({ASIDE});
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

// The page or a wing out of focus: `input0` has them all, as SOFT lays them.
fn soft(index: i32, on: vec2<f32>, size: vec2<f32>) -> vec3<f32> {
    let beside = vec2<f32>(ASIDE + select(0.0, WING.x / 2.0, index == 4), 0.0);
    return sample(input0, select(on * PAGE / 2.0, on * WING / 2.0 + beside, index > 2) / size).rgb;
}

// The eye's way through a point of the frame, by the camera the room is seen with.
fn way_through(at: vec2<f32>, size: vec2<f32>, eye: vec3<f32>, toward: vec3<f32>, focal: f32) -> vec3<f32> {
    let ahead = normalize(toward - eye);
    let right = normalize(cross(ahead, vec3<f32>(0.0, 1.0, 0.0)));
    let up = cross(right, ahead);
    return normalize(ahead * focal + right * (at.x - size.x / 2.0) - up * (at.y - size.y / 2.0));
}
"""

# The page with what is before it, `input0` and `input1`, and the wings, `input2`, at half their size in one picture, which
# is then blurred. A blur costs by the frame it goes over and by how wide it is, so one of a small picture stands for a
# wide one of each sheet.
SOFT = SPACE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.pixel_ratio;
    let at = uv * size * 2.0;
    if at.x < PAGE.x && at.y < PAGE.y {
        let over = sample(input1, at / size);
        return over + sample(input0, at / size) * (1.0 - over.a);
    }
    let on_wings = at - vec2<f32>(ASIDE * 2.0, 0.0);
    if on_wings.x < 0.0 || on_wings.x > 2.0 * WING.x || on_wings.y > WING.y { return vec4<f32>(0.0); }
    return sample(input2, on_wings / size);
}
"""

# What the light does beside making the sheets, all of it soft: the haze it goes through on its way up from the lens, and
# the bench top that gives the sheets back. `input1` is the sheet behind.
HAZE = SPACE + """
fn thrown(index: i32, on: vec2<f32>, size: vec2<f32>) -> vec3<f32> {
    let page = soft(index, on, size);
    return page + select(sample(input1, on * PAGE / size).rgb, vec3<f32>(0.0), index > 2);
}

// What the brushed steel of the bench top gives back: a mirror that is nearly smooth across and rough up and down, so that
// each socket is drawn out into a streak of its colour.
fn mirrored(there: vec3<f32>, way: vec3<f32>, size: vec2<f32>, grain: f32) -> vec3<f32> {
    var color = vec3<f32>(0.0);
    for (var step = 0; step < 16; step++) {
        let share = (f32(step) + grain) / 16.0;
        let aside = 0.10 * (fract(grain * 7.0 + f32(step) * 0.618) - 0.5);
        let back = vec3<f32>(way.x + aside, -way.y + share * 3.4, way.z);
        for (var index = 1; index < 5; index++) {
            if index == 2 { continue; }
            let on = met(index, there, back, params.open);
            if within(on) { color += thrown(index, on.xy, size) * exp(-0.7 * share); }
        }
    }
    let grey = dot(color, vec3<f32>(0.3, 0.5, 0.2));
    return max(mix(vec3<f32>(grey), color, 3.2) - 0.55 * grey, vec3<f32>(0.0)) / 16.0;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.pixel_ratio;
    let at = uv * size;
    let way = way_through(at, size, params.eye, params.toward, params.focal);
    // Each pixel begins its steps elsewhere, by a pattern whose neighbours are as unlike as they can be.
    let grain = fract(52.9829189 * fract(dot(uv * frame.resolution, vec2<f32>(0.06711056, 0.00583715))));
    var color = vec3<f32>(0.0);
    for (var index = 1; index < 5; index++) {
        if index == 2 { continue; }
        // How much of the way from the lens to the sheet a point of the eye's way is at grows evenly along it.
        let sheet = SHEETS[index];
        let facing = cross(sheet.along, vec3<f32>(0.0, 1.0, 0.0));
        let whole = dot(sheet.corner - LENS, facing);
        let first = dot(params.eye - LENS, facing) / whole;
        let by = dot(way, facing) / whole;
        for (var step = 0; step < 18; step++) {
            // Close steps by the lens and long ones by the sheet, since a ray there is as much wider.
            let share = pow(0.025, 1.0 - (f32(step) + grain) / 18.0);
            let out = params.eye + way * ((share - first) / by) - LENS;
            let on = met(index, LENS, out, params.open);
            if within(on) { color += thrown(index, on.xy, size) * share / (share * share * 5.0 + 0.05); }
        }
    }
    color = pow(color * 0.40, vec3<f32>(1.2));
    let there = params.eye + way * ((TOP - params.eye.y) / way.y);
    // The top's own outline: a rectangle with its corners cut, those at the front deeper.
    let half = abs(there.x);
    let on_top = half < 1.26 && there.z > -0.42 && there.z < 0.52 && half + there.z < 1.58 && half - there.z < 1.54;
    if way.y < 0.0 && on_top { color += mirrored(there, way, size, grain) * 2.6; }
    return vec4<f32>(color, 1.0);
}
"""

# The sheets as the eye has them. `input1` to `input3` are the sheets behind, of and before the page, `input4` the wings
# beside each other, `input5` the haze, and `input6` what of the frame stands in the way: red where nothing does, green
# the steel of the bench top, black any other body.
# A plane of a scene could wear each sheet, and a body before it would then hide it with nothing more said. But a surface
# there is laid over what is behind it, by its alpha, and none is added to it, as light is.
HOLOGRAM = SPACE + """
fn drawn(index: i32, on: vec2<f32>, size: vec2<f32>) -> vec3<f32> {
    if index > 2 {
        let at = (on * WING + vec2<f32>(select(0.0, WING.x, index == 4), 0.0)) / size;
        return sample(input4, at).rgb + 0.42 * soft(index, on, size);
    }
    let at = on * PAGE / size;
    if index == 0 { return sample(input1, at).rgb; }
    if index == 1 { return sample(input2, at).rgb + 0.42 * soft(index, on, size); }
    return sample(input3, at).rgb;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.pixel_ratio;
    let at = uv * size;
    let way = way_through(at, size, params.eye, params.toward, params.focal);
    let clear = sample(input6, uv).rgb;
    let tick = floor(frame.time * 14.0);
    var color = vec3<f32>(0.0);
    for (var index = 0; index < 5; index++) {
        var on = met(index, params.eye, way, params.open);
        // Now and then a few rows of a sheet are thrown a little aside.
        let band = floor(on.y * 80.0);
        let slips = step(0.9, chance(vec2<f32>(floor(frame.time * 1.6), 5.0))) * step(0.99, chance(vec2<f32>(band, tick)));
        on.x += slips * (chance(vec2<f32>(tick, band)) - 0.5) * 0.02;
        if !within(on) { continue; }
        // Its red and its blue fall a little aside; less on the sheets that carry small type.
        let fringe = params.fringe * select(1.0, 0.45, index == 1 || index > 2);
        let apart = vec2<f32>(fringe / select(PAGE.x, WING.x, index > 2), 0.0);
        let thrown = vec3<f32>(drawn(index, on.xy - apart, size).r, drawn(index, on.xy, size).g,
                               drawn(index, on.xy + apart, size).b);
        let row = 0.5 + 0.5 * cos(6.2831853 * on.y * select(PAGE.y, WING.y, index > 2) / 4.0);
        color += thrown * (0.88 + 0.12 * row);
    }
    color *= clear.r;
    color += sample(input5, uv).rgb * max(clear.r, clear.g) * params.haze;
    // The same haze is lit round the arc, by how near the eye's way passes it.
    let aside = length(cross(way, params.arc.xyz - params.eye));
    color += vec3<f32>(0.55, 0.78, 1.0) * params.arc.w * (0.00016 / (aside * aside + 0.0002) * exp(-aside * 9.0));
    return vec4<f32>(min(color, vec3<f32>(1.0)), min(1.0, max(color.r, max(color.g, color.b))));
}
"""

# The room.


def bay(half, top, cut):
    """A section across the room."""
    return Path.polygon([(-half, cut - top), (cut - half, -top), (half - cut, -top), (half, cut - top), (half, 0),
                         (-half, 0)])


def room():
    """A bay of a corridor: ribs, a shell behind them and pipes along it, to a wall, and a caged lamp on either side."""
    steel, dull = material("#3c474d", metallic=0.35, roughness=0.75), material("#2b353a", metallic=0.3, roughness=0.7)
    rib = solids.extrude(Path.from_svg(bay(2.62, 3.6, 0.9).to_svg() + bay(2.2, 3.1, 0.72).reversed().to_svg()), 0.4,
                         bevel_size=0.05, bevel_segments=2)
    shell = solids.extrude(Path.from_svg(bay(2.9, 3.9, 1.0).to_svg() + bay(2.6, 3.55, 0.9).reversed().to_svg()), 9)
    return [
        [model(rib, position=(0, 0, z), material=steel) for z in np.arange(-1.3, -7, -1.4)],
        model(shell, position=(0, 0, -3), material=dull),
        [cylinder(radius, 10, position=(side * x, y, -4), rotation=(pi / 2, 0, 0), material=steel)
         for side in (-1, 1) for x, y, radius in ((2.42, 0.6, 0.07), (2.44, 0.82, 0.035), (2.4, 2.35, 0.09))],
        model(solids.extrude(bay(2.6, 3.6, 0.9), 0.1), position=(0, 0, -7.4), material=dull),
        [bulkhead_lamp(side) for side in (-1, 1)],
        plane(6, 9, position=(0, 0, -2.5), rotation=(-pi / 2, 0, 0), material=material("#1d272c", metallic=0.3, roughness=0.35)),
    ]


def bulkhead_lamp(side):
    """A lamp on the wall as a ship has them: a glass over a filament, brightest in its middle, in a cage."""
    glow = Graphics(8, 64)
    glow.no_stroke()                                         # from the middle of the glass, at the top, out to its rim
    glow.fill(Gradient.linear(0, 0, 0, 64, [("#fff2d8", 0), ("#d9984a", 0.16), ("#5a3413", 0.5), ("#1a0e06", 1)]))
    glow.rect(0, 0, 8, 64)
    iron = material("#20272b", metallic=0.7, roughness=0.5)
    dome = [(0.062 * sin(turn), 0.05 + 0.055 * cos(turn)) for turn in np.linspace(0, pi / 2, 12)]
    return group(cylinder(0.085, 0.05, position=(0, 0.025, 0), material=iron),
                 lathe(dome, material=material("#2a1c10", roughness=0.2, emissive="white", emissive_texture=glow,
                                               emissive_strength=0.8)),
                 torus(0.074, 0.005, position=(0, 0.075, 0), material=iron),
                 [model(solids.lathe([(0.069, -0.005), (0.075, -0.005), (0.075, 0.005), (0.069, 0.005)], segments=40, start="-90deg",
                                     end="90deg"), position=(0, 0.05, 0), rotation=(-pi / 2, turn, 0), material=iron)
                  for turn in (0, pi / 2)],
                 point_light((0, 0.2, 0), color="#e0a868", intensity=lumens(55, 1), range=2),
                 position=(side * 2.2, 0.92, -1.75), rotation=(0, 0, side * pi / 2), scale=0.9)


# The machine under the picture.

PLAN = Path.polygon([(-1.12, -0.42), (1.12, -0.42), (1.26, -0.28), (1.26, 0.32), (1.06, 0.52), (-1.06, 0.52), (-1.26, 0.32),
                     (-1.26, -0.28)])                              # its top from above, the front below
FACE = (-1.26, -0.42, 2.52, 0.94)
CRADLE, TRAY = (-1.13, 0.30), (0.52, 0.28)     # where the tool begins and how far forward it lies; the tray's middle
LIFT, ASKEW = 0.172, -0.10                     # the tool's axis above the top, and how far its muzzle is turned to the eye
WELLS = [(across, deep) for deep in (0.075, -0.075) for across in (-0.15, 0, 0.15)]
SINKS = (0.026, 0.078)                         # how far down a node is in its feed while it is welded, and once it is gone
if HELD > len(WELLS):
    raise ValueError(f"the tray has {len(WELLS)} wells, and bench.json has {HELD} nodes for them")

# The arm: where its post stands, how long its two links are and how high each runs, all level, over the tool.
POST, REACH, LEVELS, RESTS = (-0.60, 0.09), 0.29, (1.262, 1.286), (-0.36, 1.18, 0.07)
CLEAR = 1.243                                  # how high the tip is carried over the tool
SLAG = 90                                      # drops of it in the air at once

# What things are made of, by the name the table of parts has for it.
FINISHES = {
    "paint": dict(color="#7e6a3e", metallic=0.1, roughness=0.62),
    "steel": dict(color="#9aa6ab", metallic=0.9, roughness=0.34),
    "gun": dict(color="#59666d", metallic=0.9, roughness=0.36),
    "dark": dict(color="#2c363b", metallic=0.6, roughness=0.48),
    "brass": dict(color="#d9a93c", metallic=1, roughness=0.3),
    "copper": dict(color="#c97a48", metallic=1, roughness=0.36),
    "rubber": dict(color="#14181a", metallic=0, roughness=0.62),
    "cell": dict(color="#3f5964", metallic=0.4, roughness=0.42),
    "glass": dict(color="#0b1030", metallic=0, roughness=0.06, clearcoat=1),
    "lamp": dict(color="black", emissive=LIGHT, emissive_strength=1.1),
    "plate": dict(color="#66767f", metallic=0.8, roughness=0.4),
}


def draw_top(pen: Graphics):
    """The plate of the top at 500 units to a metre: its seams and screws, and what is stencilled round what moves."""
    pen.clear("#5b6870")
    pen.scale(500)
    pen.translate(-FACE[0], -FACE[1])

    def seam(path):
        pen.no_fill()
        pen.stroke([("#1a2126", 0.005), ("#7f919b", 0.009)])
        pen.path(path)

    for left, near, across, down in ((-1.2, 0.02, 1.0, 0.44), (-0.18, 0.06, 0.36, 0.42), (0.24, 0.04, 0.58, 0.44)):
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


def flat(outline, thick, high, parts=("front", "sides", "back"), **worn):
    """A plate cut to a plan and laid level, its top, which is its front, at a height."""
    return model(solids.extrude(outline, thick, bevel_size=min(thick / 4, 0.012), bevel_segments=2, parts=parts),
                 position=(0, high - thick / 2, 0), rotation=(-pi / 2, 0, 0), **worn)


def draw_paint(pen, part, paint, bare):
    """The painted face of a plate at two units to a millimetre: worn to `bare` at its edges and where a hand goes, and lettered."""
    outline = part.corners * (2, -2)
    low = outline.min(0)
    chance = np.random.default_rng(part.item)
    pen.clear(paint)
    pen.translate(*-low)
    # Dabs of bare steel along the edge, crowded and large where noise says the paint has gone.
    ends = np.roll(outline, -1, axis=0)
    at = np.concatenate([np.linspace(start, end, max(int(np.hypot(*(end - start)) / 1.5), 2)) for start, end in zip(outline, ends)])
    worn = np.array([motion.noise(place, 0, 1, frequency=0.045, seed=part.item, num_octaves=3) for place in range(len(at))])
    pen.no_stroke()
    pen.fill(bare)
    pen.instances(Path.circle(0, 0, 1), at + chance.normal(0, 1.2, at.shape), scale=2.6 + 60 * np.clip(worn - 0.45, 0, 1))
    pen.no_fill()                                            # and scratches, most of them the way it is slid into its cradle
    pen.stroke(bare)
    pen.stroke_width(1.1)
    start = low + chance.uniform(0, 1, (26, 2)) * np.ptp(outline, axis=0)
    way = np.column_stack([chance.uniform(8, 60, 26), chance.normal(0, 5, 26)])
    pen.lines(np.hstack([start, start + way]))
    if part.stencil:
        x, y = np.array(part.stencil) * (2, -2)
        ink = mix(paint, "black", 0.82)
        pen.no_stroke()
        pen.fill(ink)
        pen.text_align("left", "alphabetic")
        pen.text(str(part.item), x, y, font_size=74, font_family=NAMES)
        for row, words in enumerate((part.name, f"PART {part.item} OF {len(PARTS)}", f"FITS {len(TOOL.kinds)} NODES")):
            pen.text(words, x + 62, y - 40 + 20 * row, font_size=18, font_family=NAMES, letter_spacing=1)


def finishes():
    """What a scene's bodies are made of: a finish by its name, each made once."""
    made = {}

    def finish(name):
        if name not in made:
            made[name] = material(**FINISHES[name])
        return made[name]

    def painted(part):
        given = FINISHES["paint"]
        size = 2 * np.ptp(part.corners, axis=0)
        color, metal = Graphics(*size), Graphics(*size)
        draw_paint(color, part, given["color"], FINISHES["steel"]["color"])
        draw_paint(metal, part, "black", "white")
        return material(color_texture=texture(color, density=1.5), metallic_texture=texture(metal, density=1.5),
                        roughness=given["roughness"])

    return finish, painted


def silhouettes():
    """In the scene that only says what stands before the picture, everything is black."""
    black = material("black", unlit=True)
    return (lambda name: black), (lambda part: black)


def on_bench(along, up, toward):
    """A place on the tool, in its own millimetres, as a place in the room."""
    x, y, z = along / 1000, up / 1000, toward / 1000
    return np.array([CRADLE[0] + x * cos(ASKEW) + z * sin(ASKEW), TOP + LIFT + y, CRADLE[1] - x * sin(ASKEW) + z * cos(ASKEW)])


def tool_on_bench(dressing, fitting):
    """The tool in steel, from the parts its drawing is made of, each copy there once the node that fits it is spent.

    `fitting` is what is fitted, the kind that is on its way and how much of its way it has come.
    """
    finish, painted = dressing

    def body(part, mesh, made, copy, side):
        def stands():
            fitted, coming, share = fitting()
            push = PUSH * (fitted["ALT"] + (share if coming == "ALT" else 0))
            along, up, toward, _ = part.place(copy, side, push)
            if copy >= part.sets(fitted):
                x, y, z = part.comes * (1 - share)
                along, up, toward = along + x, up + y, toward + z * (-1 if toward < 0 else 1)
            return along / 1000, up / 1000, toward / 1000

        def there():
            fitted, coming, share = fitting()
            return copy < part.sets(fitted) or (copy == part.sets(fitted) and part.raised == coming and share > 0)

        turned = (part.place(copy)[3], 0, 0) if part.round and not part.turned else (0, 0, -pi / 2) if part.turned else None
        moves = part.raised or part.pushed
        return model(mesh, scale=0.001, position=computed(stands) if moves else np.array(part.place(copy, side)[:3]) / 1000,
                     visible=computed(there) if part.raised else True, rotation=turned, material=made)

    def bodies(part):
        copies = [(copy, side) for copy in range(part.most) for side in range(len(part.across))]
        if part.finish != "paint":
            made = finish(part.finish)
            return [body(part, part.mesh(), made, *copy) for copy in copies]
        # A painted part is a steel one with paint on its face: every edge a hand or the cradle rubs is bare.
        steel, paint = finish("steel"), painted(part)
        return [[body(part, part.mesh(parts=("sides", "back")), steel, *copy), body(part, part.mesh(parts="front"), paint, *copy)]
                for copy in copies]

    return group([bodies(part) for part in PARTS], position=(CRADLE[0], TOP + LIFT, CRADLE[1]), rotation=(0, ASKEW, 0))


# The arm that welds.


def seam(spend, share):
    """Where the arc burns on the part that a spend fits, so far along its seam, and which way is out of the steel there."""
    socket = tuple(spend["socket"])
    kind, before = TOOL.kinds[socket], TOOL.fitted(TOOL.order.index(socket))
    part = next(part for part in PARTS if part.raised == kind)
    push = PUSH * (before["ALT"] + (kind == "ALT"))
    along, up, toward, _ = part.place(part.sets(before), len(part.across) - 1, push)
    low, high = part.corners.min(0), part.corners.max(0)
    if part.turned:                                          # round it, from near its crown to the side the eye is on
        turn = 0.12 + 0.9 * share
        out = np.array([0, cos(turn), sin(turn)])
        return on_bench(along + low[0], *(part.reach * out[1:])), out
    out = np.array([0, 0.35, 0.94])                          # along the upper edge of its face
    return on_bench(along + low[0] + (high[0] - low[0]) * share, up + high[1], toward + part.wide / 2), out


def pose(time):
    """Where the torch's tip is and which way it leans, from where the arm rests to a seam, along it, and back."""
    tip, lean = np.array(RESTS), np.array([0, 1.0, 0])
    for spend in SPENDS:
        there = ramp(time, spend["lands"] + 0.1, spend["holds"], "cubic-in-out")
        there *= 1 - ramp(time, spend["welds"] + 0.15, spend["welds"] + 1.0, "cubic-in-out")
        if there > 0:
            place, out = seam(spend, ramp(time, spend["holds"], spend["welds"]))
            over = motion.clamp(there * 2 - 0.5)             # it lifts, goes across over the tool, and comes down
            lifted = motion.clamp(min(there, 1 - there) * 4)
            level = (place + out * 0.008)[1] if there > 0.5 else RESTS[1]
            tip = tip + (place + out * 0.008 - tip) * over
            tip[1] = level + (CLEAR - level) * lifted
            lean = np.array([0, 1.0, 0]) + (out * (0.42, 0, 0.42)) * over
    return tip, lean / np.hypot(*lean[1:])


def elbows(tip, lean):
    """The turns of the two links, about their pins, that bring the wrist over the tip: the two sides of a triangle."""
    wrist = tip + lean * ((LEVELS[1] - tip[1]) / lean[1])
    x, z = wrist[0] - POST[0], wrist[2] - POST[1]
    far = min(hypot(x, z), 2 * REACH - 1e-6)
    bend = acos(far / (2 * REACH))
    first = atan2(-z, x) + bend
    return first, -2 * bend, wrist


def upward_to(ways):
    """The turns, as quaternions, that bring what stands along y to each way."""
    ways = np.atleast_2d(ways) / np.linalg.norm(np.atleast_2d(ways), axis=1)[:, None]
    turns = np.column_stack([ways[:, 2], np.zeros(len(ways)), -ways[:, 0], 1 + ways[:, 1]])
    return turns / np.linalg.norm(turns, axis=1)[:, None]


def link(finish, long, cable):
    """One link of the arm: a plate with a round end at each pin, a boss on each, and the cable clipped along it."""
    plan = shapes.xywh(-0.034, -0.034, long + 0.068, 0.068, corner_radius=0.034)
    return [model(solids.extrude(plan, 0.018, bevel_size=0.004, bevel_segments=2), rotation=(-pi / 2, 0, 0), material=finish("plate")),
            [cylinder(0.019, 0.026, position=(x, 0, 0), material=finish("steel")) for x in (0, long)],
            cylinder(0.0055, long - 0.05, position=(long / 2, 0.012, cable), rotation=(0, 0, pi / 2), material=finish("rubber")),
            [cuboid(0.012, 0.012, 0.02, position=(x, 0.013, cable), material=finish("steel")) for x in (0.06, long - 0.06)]]


def welder(time, dressing, arc):
    """The arm behind the tool: a post, two level links that turn on pins, and a torch that is lowered from the second."""
    finish, _ = dressing
    where = computed(lambda: pose(time()))
    turns = computed(lambda: elbows(*where()))
    x, z = POST
    outer = group(link(finish, REACH, -0.016), position=(REACH, LEVELS[1] - LEVELS[0], 0),
                  rotation=computed(lambda: (0, turns()[1], 0)))
    inner = group(link(finish, REACH, 0.016), outer, position=(x, LEVELS[0], z), rotation=computed(lambda: (0, turns()[0], 0)))
    high = LEVELS[0] - TOP
    post = [cylinder(0.026, high, position=(x, TOP + high / 2, z), material=finish("gun")),
            lathe([(0.0, 0.0), (0.062, 0.0), (0.062, 0.012), (0.05, 0.02), (0.036, 0.024), (0.036, 0.09), (0.0, 0.09)],
                  position=(x, TOP, z), material=finish("plate")),
            instances(cylinder(0.006, 0.006, material=finish("steel")),
                      [(x + 0.052 * cos(turn), TOP + 0.015, z + 0.052 * sin(turn)) for turn in np.arange(6) * tau / 6])]
    rod = cylinder(0.0085, 1, material=finish("steel"), position=computed(lambda: (0, np.linalg.norm(turns()[2] - where()[0]) / 2, 0)),
                   scale=computed(lambda: (1, max(np.linalg.norm(turns()[2] - where()[0]), 0.01), 1)))
    torch = group(rod, cylinder(0.0022, 0.03, position=(0, 0.015, 0), material=finish("copper")),
                  lathe([(0.0, 0.012), (0.009, 0.012), (0.012, 0.03), (0.012, 0.05), (0.0, 0.05)], material=finish("gun")),
                  lathe([(0.024, 0.030), (0.0255, 0.030), (0.016, 0.052), (0.0145, 0.052)], material=finish("dark")),
                  position=computed(lambda: where()[0]), rotation=computed(lambda: tuple(upward_to(where()[1])[0])))
    wrist = group(cylinder(0.021, 0.05, material=finish("dark")), cylinder(0.012, 0.075, material=finish("steel")),
                  position=computed(lambda: turns()[2]))
    return [post, inner, torch, wrist, arc(where) if arc else None]


def struck(time):
    """How strongly the arc burns: while the key is held, unsteadily."""
    burning = any(spend["holds"] <= time < spend["welds"] for spend in SPENDS)
    return burning * motion.noise(time, 0.45, 1, frequency=30, seed=4)


def burning_at(time):
    """The arc, its slag and the light it throws, which is what lights the steel then."""
    chance = np.random.default_rng(7)
    # Off one side of the seam, toward the eye and away from the arm, a few of them far.
    fast = 0.4 + 1.7 * chance.uniform(0, 1, SLAG) ** 2.5
    turn, climb = chance.normal(1.3, 0.35, SLAG), chance.uniform(-0.2, 1.0, SLAG)
    throws = fast[:, None] * np.column_stack([np.cos(climb) * np.sin(turn), np.sin(climb), np.cos(climb) * np.cos(turn)])
    births, lives = chance.uniform(0, 1, SLAG), chance.uniform(0.22, 0.6, SLAG)
    seen = [mix(WHITE, "#ffc46a", share) for share in np.linspace(0, 1, 4)] + [
        mix("#ffc46a", "#c2380e", share) for share in np.linspace(0.2, 1, 6)] + [
        mix("#c2380e", "#1d0a06", share) for share in np.linspace(0.2, 1, 6)]
    white_hot = material("white", unlit=True)

    def arc(where):
        def slag():
            """Each drop as a streak along its fall: where it is, which way it goes, how long it is and how hot."""
            now = time()
            ages = (now / lives + births) % 1 * lives
            lit = np.array([struck(now - age) > 0 for age in ages])
            speed = throws + np.array([0, -9.8, 0]) * ages[:, None]
            at = seam_at(now) + throws * ages[:, None] + np.array([0, -4.9, 0]) * ages[:, None] ** 2
            lit &= at[:, 1] > TOP + 0.003
            long = np.clip(np.linalg.norm(speed, axis=1) * 0.016, 0.004, 0.05)
            thick = np.where(lit, 0.0021 * (1 - 0.5 * ages / lives), 0)
            heat = [seen[min(int(age / life * len(seen)), len(seen) - 1)] for age, life in zip(ages, lives)]
            return at, upward_to(speed), np.column_stack([thick, np.where(lit, long, 0), thick]) + 1e-6, heat

        def seam_at(now):
            spend = next((one for one in SPENDS if now < one["welds"] + 0.7), SPENDS[-1])
            return seam(spend, ramp(now, spend["holds"], spend["welds"]))[0]

        flying = computed(lambda: any(spend["holds"] < time() < spend["welds"] + 0.6 for spend in SPENDS))
        drops = computed(slag)
        lit = computed(lambda: struck(time()) > 0)
        return [instances(cuboid(1, 1, 1, material=white_hot), computed(lambda: drops()[0]), rotation=computed(lambda: drops()[1]),
                          scale=computed(lambda: drops()[2]), color=computed(lambda: drops()[3]), visible=flying),
                group(sphere(0.0085, material=material("black", emissive=WHITE, emissive_strength=9)),
                      point_light(computed(lambda: where()[1] * 0.015 + (0.055, 0, 0.055)), color="#cfe6ff", range=2.6, radius=0.004,
                                  shadows=True, intensity=computed(lambda: struck(time()) * lumens(3000, 0.5))),
                      position=computed(lambda: where()[0]), visible=lit)]

    return arc


def lens_on_bench(finish, supply):
    """The glass everything comes out of: a dome, dark at its rim, over an iris, in a barrel with a knurled ring."""
    seen = Graphics(512, 128)                                # it goes round the glass, the middle at the top
    seen.no_stroke()
    seen.fill(Gradient.linear(0, 0, 0, 128, [("#ffffff", 0), ("#f2fdff", 0.10), ("#63cdf0", 0.17), ("#12506e", 0.28), ("#071a30", 0.42),
                                             ("#101241", 0.56), ("#3a2a96", 0.68), ("#5b3aa8", 0.74), ("#0a1a3c", 0.83), ("#010205", 0.94)]))
    seen.rect(0, 0, 512, 128)
    seen.fill("#020a12")                                     # the blades of the iris, each a leaf that begins under the next
    for blade in range(9):
        x = blade * 512 / 9
        seen.polygon([(x, 23), (x + 57, 18), (x + 61, 50), (x + 44, 54), (x + 5, 27)])
    # The coating gives back the sheets as a bright crescent on the side toward them and a fainter one on the other.
    for middle, wide, alpha in ((256, 90, 0.55), (0, 60, 0.3), (512, 60, 0.3)):
        seen.fill(Gradient.radial(middle, 88, wide, [(with_alpha("#b79bff", alpha), 0), (with_alpha("#4f7dff", 0), 1)]))
        seen.rect(middle - wide, 70, 2 * wide, 40)
    dome = [(0.101 * sin(turn) / sin(0.9), 0.016 + 0.13 * (cos(turn) - cos(0.9))) for turn in np.linspace(0, 0.9, 20)]
    knurls = np.arange(60) * tau / 60
    return [lathe([(0.101, 0.012), (0.106, 0.026), (0.113, 0.032), (0.124, 0.034), (0.126, 0.026), (0.150, 0.024), (0.150, 0.0)],
                  position=(LENS[0], TOP, LENS[2]), segments=96, material=finish("dark")),
            lathe(dome, position=(LENS[0], TOP, LENS[2]), segments=96, material=material(
                "#05070d", roughness=0.05, specular=0.55, emissive="white", emissive_texture=texture(seen, density=2),
                emissive_strength=computed(lambda: 2.4 * supply()))),
            instances(cuboid(0.007, 0.013, 0.006, material=finish("gun")),
                      np.column_stack([LENS[0] + 0.151 * np.sin(knurls), np.full(60, TOP + 0.014), LENS[2] + 0.151 * np.cos(knurls)]),
                      rotation=np.column_stack([0 * knurls, knurls, 0 * knurls])),
            point_light((LENS[0], TOP + 0.09, LENS[2]), color=LIGHT, intensity=computed(lambda: supply() * lumens(1500, 0.3)),
                        range=1.6)]


def motes(clock, supply):
    """Dust that drifts over the lens, seen only where the light goes through it."""
    chance = np.random.default_rng(3)
    middles = chance.uniform((-0.75, TOP + 0.05, -0.10), (0.75, TOP + 0.31, 0.30), (150, 3))
    phases, slow = chance.uniform(0, tau, (150, 3)), chance.uniform(0.15, 0.5, (150, 3))
    sizes = chance.uniform(0.0007, 0.0017, 150)
    (_, foot, deep), (across, tall), _ = SHEETS["page"]

    def places():
        return middles + 0.05 * np.sin(phases + slow * clock())

    def lit():
        out = places() - LENS
        share = (deep - LENS[2]) / np.minimum(out[:, 2], -1e-3)
        x, y = out[:, 0] * share, LENS[1] + out[:, 1] * share
        return np.where((np.abs(x) < across / 2) & (np.abs(y - foot) < tall / 2), sizes * supply(), 0) + 1e-6

    return instances(sphere(1, material=material("#bdeefc", unlit=True)), computed(places), scale=computed(lit))


def machine(time, supply, dressing, seen=True):
    """The bench and what is on it. Where it is not `seen` it is only what stands before the picture, in black."""
    finish, _ = dressing
    spent = computed(lambda: sum(time() >= spend["welds"] for spend in SPENDS))

    def fitting():
        """What is fitted now, and what is on its way to its place while the hand is on the socket it is for."""
        now, in_already = time(), spent()
        if in_already < len(SPENDS):
            spend = SPENDS[in_already]
            share = ramp(now, spend["lands"] + 0.05, spend["holds"] - 0.05, "cubic-in-out")
            return TOOL.fitted(FOUND + in_already), TOOL.kinds[tuple(spend["socket"])], share
        return TOOL.fitted(FOUND + in_already), None, 0

    x, deep = CRADLE
    cradle = [cuboid(1.0, 0.02, 0.03, radius=0.004, position=(x + 0.45, TOP + 0.01, deep + side * 0.13), material=finish("steel"))
              for side in (-1, 1)]
    # A yoke under the receiver, square, and one under the head, bored to it.
    bore = [(0.111 * cos(turn), -(LIFT - 0.02) - 0.111 * sin(turn)) for turn in np.linspace(-0.52, -pi + 0.52, 20)]
    yokes = ((0.265, [(-0.12, 0), (-0.12, -0.084), (-0.082, -0.084), (-0.078, -0.074), (0.078, -0.074), (0.082, -0.084), (0.12, -0.084),
                      (0.12, 0)]), (0.690, [(-0.13, 0), (-0.13, -0.094), *bore[::-1], (0.13, -0.094), (0.13, 0)]))
    for along_it, outline in yokes:
        place = on_bench(along_it * 1000, 0, 0)
        cradle.append(model(solids.extrude(Path.polygon(outline), 0.045, bevel_size=0.004), position=(place[0], TOP + 0.02, place[2]),
                            rotation=(0, pi / 2 + ASKEW, 0), material=finish("dark")))
    left, near = TRAY
    tray = Path.from_svg(shapes.xywh(-0.26, -0.16, 0.52, 0.32, corner_radius=0.04, corner_shape="bevel").to_svg()
                         + "".join(Path.circle(across, down, 0.052).reversed().to_svg() for across, down in WELLS))
    node = [(0.0, 0.046), (0.02, 0.046), (0.022, 0.058), (0.04, 0.058), (0.046, 0.05), (0.046, 0.0), (0.0, 0.0)]

    def sunk(place):
        """How far down a node is: at rest, or on its way into the feed before the weld it is spent on."""
        if place != HELD - 1 - spent() or spent() >= len(SPENDS):
            return 0
        spend = SPENDS[spent()]
        taken, gone = SINKS
        return (taken * ramp(time(), spend["lands"], spend["holds"], "cubic-in-out")
                + (gone - taken) * ramp(time(), spend["holds"], spend["welds"], "cubic-in"))

    nodes = [lathe(node, position=computed(lambda place=place, across=across, down=down:
                                           (left + across, TOP + 0.022 - sunk(place), near + down)),
                   material=finish("brass"), visible=computed(lambda place=place: place < HELD - spent()))
             for place, (across, down) in enumerate(WELLS[:HELD])]
    feeds = instances(model(solids.lathe([(0.036, -0.002), (0.036, 0.004), (0.050, 0.004)], segments=40), material=finish("steel")),
                      [(left + across, TOP + 0.004, near + down) for across, down in WELLS])
    holder = [group(model(solids.extrude(tray, 0.05, bevel_size=0.004), rotation=(-pi / 2, 0, 0), material=finish("dark")),
                    position=(left, TOP + 0.026, near)), feeds]
    standing = [cradle, tool_on_bench(dressing, fitting), nodes, holder]
    if not seen:
        return [standing, welder(time, dressing, None),
                flat(PLAN, 0.07, TOP, "front", material=material("#00ff00", unlit=True))]      # which mirrors the sheets

    top, edge, lamps, plate = Graphics(1260, 470), Graphics(1040, 25), Graphics(160, 80), Graphics(360, 140)
    for draw, drawn in ((draw_top, top), (draw_edge, edge), (draw_lamps, lamps), (draw_plate, plate)):
        draw(drawn)

    def label(drawn, width, x, y, z):
        return plane(width, width * drawn.height / drawn.width, position=(x, y, z),
                     material=material(color_texture=texture(drawn, density=1.5), metallic=0.3, roughness=0.55))

    front = 0.60
    slats = instances(cuboid(0.62, 0.012, 0.05, material=material("#161d21", metallic=0.4, roughness=0.6)),
                      [(0, 0.50 + 0.034 * slat, front - 0.08) for slat in range(9)], rotation=(0.5, 0, 0))
    signs = [label(edge, 2.08, 0, TOP - 0.035, 0.534), label(lamps, 0.24, -0.86, 0.735, front - 0.09),
             label(plate, 0.46, 0.66, 0.71, front - 0.09),
             [sphere(0.012, position=(x, 0.752, front - 0.085), visible=lit, material=material("black", emissive=color,
                                                                                               emissive_strength=2.5))
              for x, color, lit in ((-0.92, LIGHT, computed(lambda: supply() > 0.05)),
                                    (-0.80, AMBER, computed(lambda: struck(time()) > 0)))]]
    return [
        flat(PLAN.transformed((0.96, 0, 0, 0.94, 0, 0)), 0.72, TOP - 0.07, material=finish("dark")),
        flat(PLAN, 0.07, TOP, ("sides", "back"), material=finish("plate")),
        flat(PLAN, 0.07, TOP, "front", material=material(color_texture=texture(top, density=1.2), metallic=0.55, roughness=0.36)),
        lens_on_bench(finish, supply), standing, welder(time, dressing, burning_at(time)), slats, signs,
    ]


# The two rounds of the hand, as numbers.


def ramp(time, start, end, easing="linear"):
    return motion.ease(easing)(motion.clamp((time - start) / (end - start)))


def in_order(time, number):
    """How many of the first nodes are in, as the bench takes them again in the order they were welded."""
    return int(ramp(time, *BENCH["powers"]) * number + 1e-6)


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
    aimed = computed(lambda: None if under() is None else tuple(SPENDS[under()]["socket"]))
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
            x, y = x + (left + 29 - x) * share, y + (top + 28 - y) * share
        share = ramp(time(), SPENDS[-1]["lets_go"], SPENDS[-1]["lets_go"] + 0.9, "cubic-in-out")
        x, y = x + (BENCH["resting"][0] - x) * share, y + (BENCH["resting"][1] - y) * share
        return (x + motion.noise(clock(), -1.2, 1.2, frequency=5, seed="x"),
                y + motion.noise(clock(), -1.2, 1.2, frequency=5, seed="y"))

    def draw_before(pen: Graphics):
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
        canvas(kept(lambda pen: (TOOL_BOARD.draw(pen, welded(), aimed()), table(pen, TOOL, welded(), *SPECIFICATION, COLUMNS, 30, 12.4),
                                 draw_ledger(pen, welded()), draw_nodes(pen, HELD - spent()))), **whole),
        canvas(kept(lambda pen: draw_tool(pen, welded(), coming(), blink)), **whole),
        canvas(lambda pen: TOOL_BOARD.draw_current(pen, welded(), clock()), **whole), **whole))
    before = Tree(*PAGE)
    before.render(box(canvas(kept(lambda pen: say(pen, TOOL.name, 450, 68, 36, WHITE, "center", spacing=5)), **whole),
                      canvas(draw_before, **whole), **whole))
    wings = Tree(2 * WING[0], WING[1])
    one, other = (dict(position="absolute", left=left, top=0, width=WING[0], height=WING[1]) for left in (0, WING[0]))
    wings.render(box(
        canvas(kept(lambda pen: draw_wing(pen, RIG, RIG_BOARD, on_rig(), 0), WING), **one),
        canvas(kept(lambda pen: draw_wing(pen, STASIS, STASIS_BOARD, on_stasis(), 1), WING), **other),
        canvas(lambda pen: (RIG_BOARD.draw_current(pen, on_rig(), clock()), draw_spine(pen, on_rig(), clock())), **one),
        canvas(lambda pen: (STASIS_BOARD.draw_current(pen, on_stasis(), clock()),
                            draw_charges(pen, on_stasis(), time() - BENCH["powers"][1])), **other),
        position="absolute", inset=0))
    # In a tree of its own, so that it is blurred once, though two programs read it.
    soft = Tree(WIDTH, HEIGHT)
    soft.render(image(shader(SOFT, page, before, wings).blurred(5.5), position="absolute", inset=0, width=WIDTH,
                      height=HEIGHT))
    # What of the frame stands before the picture, in a scene of its own with no light: the same bodies in black.
    clear = Tree(WIDTH, HEIGHT)
    clear.render(scene(machine(time, supply, silhouettes(), seen=False), camera(eye, TOWARD, fov=2 * atan(HEIGHT / 2 / FOCAL)),
                       samples=4, position="absolute", inset=0, background="#ff0000"))
    seen = computed(lambda: dict(eye=eye(), toward=TOWARD, focal=FOCAL, open=opens()))
    haze = computed(lambda: shader(HAZE, soft, behind, **seen()).blurred(1.6))
    hologram = computed(lambda: shader(HOLOGRAM, soft, behind, page, before, wings, haze(), clear, **seen(),
                                       fringe=0.9, haze=supply(), arc=(*pose(time())[0], struck(time()))))

    # The room is lit by the picture, and by as much of it as is open.
    given = computed(lambda: supply() * lumens(5200, 1.2, width=2, height=1.5) * (0.04 + 0.96 * opened(0)[0] * opened(0)[1]))
    # Its one lamp, over the shoulder of whoever stands here, is out while the round begins again: the tool is then as it was.
    lamp = computed(lambda: lumens(4200, 3.6) * ramp(time(), 0.05, 0.7) * (1 - ramp(time(), LOOP - 0.5, LOOP - 0.08)))
    space = scene(
        room(), machine(time, supply, finishes()), motes(clock, computed(lambda: supply() * opened(0)[1])),
        rect_light((0, 1.98, -0.1), (0, 1.3, 1), width=2, height=1.5, color=LIGHT, shadows=True,
                   intensity=given),
        rect_light((0, 1.98, -0.42), (0, 1.9, -2), width=2, height=1.5, color=LIGHT,
                   intensity=computed(lambda: given() * 0.4)),
        # A strip along the foot of either wall, which finds the ribs below the wings.
        [rect_light((side * 0.9, 0.15, -2.4), (side * 2.3, 0.7, -2.6), width=3, height=0.12, color="#5f8fa6",
                    intensity=lumens(2400, 1.4, width=3, height=0.12)) for side in (-1, 1)],
        [rect_light(SHEETS[name][0], (side * 2.6, 1.6, -1.4), width=0.66, height=1.4, color=LIGHT,
                    intensity=computed(lambda: given() * 0.35)) for name, side in (("rig", -1), ("stasis", 1))],
        spot_light((-1.3, 2.7, 3.4), (-0.25, 0.86, 0.4), color="#ffe9cf", intensity=lamp, outer_cone_angle="27deg",
                   inner_cone_angle="8deg"),
        camera(eye, TOWARD, fov=2 * atan(HEIGHT / 2 / FOCAL)), ambient_intensity=110, ambient_color="#406070",
        tonemap="aces", background="#010304", samples=4, position="absolute", inset=0)
    return box(space, image(hologram, position="absolute", inset=0, width=WIDTH, height=HEIGHT, opacity=supply,
                            mix_blend_mode="plus-lighter"), background=VOID)
