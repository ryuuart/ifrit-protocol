"""The people of the library, seen by the eye that sees the building.

A coat, a sleeve, a skull are surfaces, and are drawn as the building is: an outline where the surface turns from the eye, and a
wash where the two lamps leave less than so many lux.
"""

from math import cos, sin

import numpy as np

from sigil import Path

from .board import BARE
from .bodies import DOES, body

SHADES = ((5.3, 1), (2.2, 3), (0.5, 5))                      # under so many lux, so many coats; a body has fewer than a wall
COAT, CLOTH, SKIN, HAIR, SHOE = (0.12, 0.10, 0), (0.42, 0, 0), (0.10, 0.16, 0), (0.60, 0, 0), (0.9, 0, 0)
CALF, LEAF = (0.35, 0.6, 0), BARE


def around_what_is_left():
    """For each of the eight ways in which the corners of a triangle can be over nothing or not, the six places that go round
    what is left of it: of its corners, 0 to 2, and of the crossings of its sides, 3 to 5. A place that is not there is given as
    the one before it."""
    ways = []
    for way in range(8):
        over = [bool(way >> corner & 1) for corner in range(3)]
        there = [kind for corner in range(3) for kind in (over[corner], over[corner] != over[(corner + 1) % 3])]
        ways.append([next(((slot - back) % 6) // 2 + 3 * ((slot - back) % 6 % 2) for back in range(6) if there[(slot - back) % 6] or back == 5) for slot in range(6)])
    return np.array(ways)


LEFT = around_what_is_left()
NEXT = np.array([1, 2, 0])


def clipped(places, values):
    """Of triangles that carry a value at each corner, the part where that is over nothing, as rings of six places of which some
    are given twice, and the lines on which it is nothing. The library cuts paths by paths, not surfaces by what they carry."""
    over = values > 0
    way = over @ np.array([1, 2, 4])
    some = way > 0
    places, values, over, way = places[some], values[some], over[some], way[some]
    after = values[:, NEXT]
    change = over != over[:, NEXT]
    share = np.where(change, values / np.where(change, values - after, 1), 0)
    crossings = places + (places[:, NEXT] - places) * share[..., None]
    rings = np.concatenate([places, crossings], 1)[np.arange(len(places))[:, None], LEFT[way]]
    cut = way < 7
    return rings, crossings[cut][change[cut]].reshape(-1, 2, places.shape[-1])


def corners(net):
    """A net as triangles, all turned one way."""
    a, b, c, d = net[:-1, :-1], net[:-1, 1:], net[1:, 1:], net[1:, :-1]
    return np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, *net.shape[2:]), np.stack([a, c, d], 2).reshape(-1, 3, *net.shape[2:])])


class Person:
    """Somebody in a room of the library, who does one thing there. The ``place`` is across the row and along it."""

    def __init__(self, does, place, heading, up=0.0, blue=0.0):
        self.does, self.place, self.heading, self.up, self.blue = does, place, heading, up, blue
        self.shown = True

    def draw(self, board, at, of, hall=False):
        if self.shown:
            draw(board, DOES[self.does], at, self.place, self.heading, of, up=self.up, hall=hall, blue=self.blue)


def draw(board, pose, at, place, heading, of, up=0.0, hall=False, blue=0.0, fine=None, shadow=True, line=1.0):
    """Draws a body on a board. ``at`` is where its room is and ``place`` and ``heading`` where in that it stands and which way it faces."""
    view = board.view
    foot = np.array([place[0], up, place[1]], float)
    scale = view.scale(at + foot + (0, 1, 0))
    if scale < 4:
        return
    fine = fine or float(np.clip(scale / 85, 0.45, 1.0))
    turn = np.array([[cos(heading), 0, -sin(heading)], [0, 1, 0], [sin(heading), 0, cos(heading)]])
    eye = view.stands() - at
    weight = float(np.clip(0.52 * (scale / 110)**0.5, 0.16, 0.62))
    ink = float(np.clip(0.35 + scale / 130, 0.35, 1)) * line
    parts = []
    for net, stuff, group, kept, lines in body(pose, fine):
        net = net @ turn + foot
        along, round_ = np.gradient(net, axis=0), np.gradient(net, axis=1)
        if np.allclose(net[:, 0], net[:, -1]):
            round_[:, 0] = round_[:, -1] = net[:, 1] - net[:, -2]
        normal = np.cross(along, round_)
        normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-9)
        if stuff not in ("leaf",) and ((net - net.mean((0, 1))) * normal).sum() < 0:
            normal = -normal
        away = eye - net
        distance = np.linalg.norm(away, axis=-1)
        facing = (away * normal).sum(-1) / distance
        if stuff == "leaf":
            facing = np.abs(facing) + 0.01
            normal = np.where(normal[..., 1:2] < 0, -normal, normal)
        flat, deep = view.seen(net + at)
        if deep.min() < 0.3:
            return
        parts.append((net, stuff, group, facing if kept is None else np.minimum(facing, kept), lines, normal, flat, float(distance.mean())))
    # A limb, a head, a coat are drawn whole, the farther first; what one of them is made of keeps its order.
    groups = {}
    for part in parts:
        groups.setdefault(part[2], []).append(part)
    order = sorted(groups.values(), key=lambda group: -np.mean([part[-1] for part in group]))
    drawn = []
    for group in order:
        for net, stuff, group_name, front, lines, normal, flat, _ in group:
            down = np.repeat(np.linspace(0, 1, len(flat))[:, None], flat.shape[1], 1)
            rings, edges = clipped(corners(np.concatenate([flat, down[..., None]], -1)), corners(front))
            rings, edges = rings[..., :2], edges[edges[..., 2].min(1) > (0.16 if group_name.startswith("arm") and stuff == "coat" else -1)][..., :2]
            if len(rings):
                drawn.append((net, stuff, front, lines, normal, flat, rings, edges, group_name != "body" or stuff == "skin"))
    if not drawn:
        return
    if shadow:
        cast(board, drawn, at, foot, of)
    whole = Path.polygons(np.concatenate([oriented(rings) for *_, rings, _, _ in drawn]))
    # The brush stops short of a figure, so that round it there is a rim of bare paper.
    for pen, paint in ((board.pigment, "black"), (board.coat, (0, min(board.floors, 64) / 64, 0)), (board.line, "white")):
        pen.no_fill()
        pen.stroke(paint)
        pen.stroke_width(float(np.clip(scale * 0.016, 0.7, 1.9)))
        pen.path(whole)
        pen.no_stroke()
    pigments = {"coat": COAT, "cloth": CLOTH, "skin": SKIN, "hair": HAIR, "shoe": SHOE, "calf": CALF, "leaf": LEAF}
    under = {"coat": 1, "cloth": 3, "skin": 1, "hair": 3, "shoe": 4, "calf": 2, "leaf": 0}
    for net, stuff, front, lines, normal, flat, rings, edges, joined in drawn:
        tint = blue * {"coat": 0.8, "cloth": 1.0}.get(stuff, 0)
        pigment = BARE if tint else pigments[stuff]
        board.lay(Path.polygons(oriented(rings)), pigment, under[stuff], tint)
        light = of.lux(net, normal, hall) + 0.02
        for bound, coats in SHADES[:3 if scale > 40 else 2]:
            dark, _ = clipped(corners(np.concatenate([flat, front[..., None]], -1)), np.minimum(corners(bound - light), corners(front) * 40))
            if len(dark):
                board.lay(Path.polygons(oriented(dark[..., :2])), pigment, min(under[stuff] + coats, 7), tint, covers=False)
        heavy = weight * (1.15 if stuff in ("coat", "hair") else 0.8)
        segments = [edges]
        # Where a surface stops at an edge of its own, at a hem or a cuff, there is a line as well.
        for row in (0, -1):
            open_ = (front[row, :-1] > 0) & (front[row, 1:] > 0)
            if stuff != "hair" and open_.any() and not (row == 0 and joined):
                segments.append(np.stack([flat[row, :-1][open_], flat[row, 1:][open_]], 1))
        if stuff == "leaf":
            for column in (0, -1):
                segments.append(np.stack([flat[:-1, column], flat[1:, column]], 1))
        board.line.stroke(board.shade(ink * (0.6 if stuff == "hair" else 1)))
        board.line.stroke_width(heavy)
        board.line.lines(np.concatenate(segments).reshape(-1, 4))
        if lines and scale > 45:
            within = []
            for places in lines:
                rows, columns = np.array(places).T
                seen = front[rows, columns] > 0.04
                both = seen[:-1] & seen[1:]
                within.append(np.stack([flat[rows[:-1], columns[:-1]][both], flat[rows[1:], columns[1:]][both]], 1))
            board.line.stroke(board.shade(ink * 0.8))
            board.line.stroke_width(weight * 0.55)
            board.line.lines(np.concatenate(within).reshape(-1, 4))
        board.line.no_stroke()


def oriented(rings):
    """Rings of the sheet all turned one way, so that where they lie on one another there is one area and no hole."""
    x, y = rings[..., 0], rings[..., 1]
    turned_ = (x[:, :-1] * y[:, 1:] - y[:, :-1] * x[:, 1:]).sum(1) + x[:, -1] * y[:, 0] - y[:, -1] * x[:, 0] < 0
    return np.where(turned_[:, None, None], rings[:, ::-1], rings)


def cast(board, drawn, at, foot, of):
    """The shadow that a body casts on the floor from each lamp of its room, as far as there is a floor: two, since there are two
    lamps, and dark where they meet, at the feet."""
    view = board.view
    inside = foot[2] > -of.reach
    floors = [view.seen(ring + at) for _, rings in of.coated("room" if inside else "hall")[:1] for ring in rings]
    if any(deep.min() < 0.3 for _, deep in floors):
        return
    clip = Path.polygons([flat for flat, _ in floors])
    lamps = of.lamps if inside else [lamp - (0, 0, of.pitch if lamp[2] > 0 else 0) for lamp in of.lamps]
    for lamp in lamps:
        flats = []
        for net, stuff, *_ in drawn:
            if stuff in ("leaf", "skin", "hair"):
                continue
            net = net[:: max(len(net) // 6, 1), :: max(net.shape[1] // 8, 1)]
            low = np.minimum(net[..., 1], lamp[1] - 0.25)
            share = (lamp[1] - foot[1]) / (lamp[1] - low)
            down = np.stack([lamp[0] + (net[..., 0] - lamp[0]) * share, 0 * low + foot[1], lamp[2] + (net[..., 2] - lamp[2]) * share], -1)
            far = np.linalg.norm((down - foot)[..., [0, 2]], axis=-1, keepdims=True)
            down = foot + (down - foot) * np.minimum(1, 1.1 / np.maximum(far, 1e-6))
            flat, deep = view.seen(down + at)
            if deep.min() > 0.3:
                flats.append(corners(flat))
        if flats:
            with board.coat.layer(clip=clip), board.pigment.layer(clip=clip):
                board.lay(Path.polygons(oriented(np.concatenate(flats))), (0.2, 0, 0), 4, covers=False)
