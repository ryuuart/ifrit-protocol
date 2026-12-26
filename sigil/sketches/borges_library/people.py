"""The people of the library, seen by the eye that sees the building.

A coat, a sleeve, a skull are surfaces, and are drawn as the building is: an outline where the surface turns from the eye, and a
wash where the two lamps leave less than so many lux.
"""

from collections import namedtuple
from math import cos, sin

import numpy as np

from sigil import Path

from .board import BARE, stroked
from .bodies import DOES, Dress, body

SHADES = ((5.3, 1), (2.2, 3), (0.5, 5))                      # under so many lux, so many coats; a body has fewer than a wall
#: What each thing is painted with, and how many coats it has before the light is laid on it. The first five are cloths of coats.
STUFFS = {"dust": ((0.12, 0.10, 0), 1), "brown": ((0.50, 0.06, 0), 2), "slate": (BARE, 4), "pale": (BARE, 0), "umber": ((0.75, 0, 0), 4),
          "cloth": ((0.42, 0, 0), 3), "skin": ((0.10, 0.20, 0), 1), "throat": ((0.10, 0.20, 0), 3), "hair": ((0.60, 0, 0), 4), "grey": (BARE, 2),
          "felt": ((0.30, 0, 0), 5), "shoe": ((0.9, 0, 0), 4), "calf": ((0.35, 0.6, 0), 2), "leaf": (BARE, 0)}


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

    def __init__(self, does, place, heading, dress=Dress(), up=0.0, blue=0.0):
        self.does, self.place, self.heading, self.dress, self.up, self.blue = does, place, heading, dress, up, blue
        self.shown = True

    def draw(self, board, at, of, hall=False):
        if self.shown:
            draw(board, DOES[self.does], at, self.place, self.heading, of, dress=self.dress, up=self.up, hall=hall, blue=self.blue)


#: A part of a body as the eye has it: the part, how it faces at each place, its places on the sheet, how much of it can be seen,
#: the pieces of the sheet that it covers, and its outline there.
Laid = namedtuple("Laid", "part normal flat front rings edges")


def draw(board, pose, at, place, heading, of, dress=Dress(), up=0.0, hall=False, blue=0.0, fine=None, shadow=True, line=1.0):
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
    groups = {}
    for part in body(pose, fine, dress, (eye - foot) @ turn.T):
        net = part.net @ turn + foot
        along, round_ = np.gradient(net, axis=0), np.gradient(net, axis=1)
        if np.allclose(net[:, 0], net[:, -1]):
            round_[:, 0] = round_[:, -1] = net[:, 1] - net[:, -2]
        normal = np.cross(along, round_)
        normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-9)
        if part.stuff != "leaf" and ((net - net.mean((0, 1))) * normal).sum() < 0:
            normal = -normal
        away = eye - net
        distance = np.linalg.norm(away, axis=-1)
        facing = (away * normal).sum(-1) / distance
        if part.stuff == "leaf":
            facing = np.abs(facing) + 0.01
            normal = np.where(normal[..., 1:2] < 0, -normal, normal)
        front = facing if part.kept is None else np.minimum(facing, part.kept)
        flat, deep = view.seen(net + at)
        if deep.min() < 0.3:
            return
        down = np.repeat(np.linspace(0, 1, len(flat))[:, None], flat.shape[1], 1)
        rings, edges = clipped(corners(np.concatenate([flat, down[..., None]], -1)), corners(front))
        sleeve = part.group.startswith("arm") and part.stuff == "coat"
        edges = edges[edges[..., 2].min(1) > (0.16 if sleeve else -1)][..., :2]
        groups.setdefault(part.group, []).append((float(distance.mean()), Laid(part._replace(net=net), normal, flat, front, rings[..., :2], edges)))
    # A limb, a head, a coat are drawn whole, the farther first; what one of them is made of keeps its order.
    order = sorted(groups.values(), key=lambda group: -np.mean([far for far, _ in group]))
    drawn = [laid for group in order for _, laid in group if len(laid.rings)]
    if not drawn:
        return
    if shadow:
        cast(board, drawn, at, foot, of)
    whole = Path.polygons(np.concatenate([oriented(laid.rings) for laid in drawn]))
    # The brush stops short of a figure, so that round it there is a rim of bare paper.
    for pen, paint in ((board.pigment, "black"), (board.coat, (0, min(board.floors, 64) / 64, 0)), (board.line, "white")):
        stroked(pen, whole, paint, float(np.clip(scale * 0.016, 0.7, 1.9)))
    index = 0
    while index < len(drawn):
        # What has one outline with what is beside it, as the fingers of a hand have, is first ruled round, all of it, and then laid,
        # so that of the lines only those stay that nothing of it covers.
        last = index + 1
        while drawn[index].part.one and last < len(drawn) and drawn[last].part.one and drawn[last].part.group == drawn[index].part.group:
            last += 1
        together, index = drawn[index:last], last
        if together[0].part.one:
            stroked(board.line, Path.polygons(np.concatenate([oriented(laid.rings) for laid in together])), board.shade(ink), weight * 1.7)
        for laid in together:
            lay(board, laid, of, dress, hall, blue, scale)
        if not together[0].part.one:
            outline(board, together[0], ink, weight, scale)
        for laid in together:
            marked(board, laid, turn, foot, at, of, hall, blue, ink, weight, scale)


def lay(board, laid, of, dress, hall, blue, scale):
    """The washes of one part: its own colour, and a coat or more wherever less light falls than so many lux."""
    part = laid.part
    pigment, under = STUFFS[dress.coat if part.stuff == "coat" else part.stuff]
    tint = blue * {"coat": 0.8, "cloth": 1.0}.get(part.stuff, 0)
    if tint:
        pigment, under = BARE, {"coat": 1}.get(part.stuff, 3)
    board.lay(Path.polygons(oriented(laid.rings)), pigment, under, tint)
    light = of.lux(part.net, laid.normal, hall) + 0.02
    for bound, coats in SHADES[:3 if scale > 40 else 2]:
        dark, _ = clipped(corners(np.concatenate([laid.flat, laid.front[..., None]], -1)), np.minimum(corners(bound - light), corners(laid.front) * 40))
        if len(dark):
            board.lay(Path.polygons(oriented(dark[..., :2])), pigment, min(under + coats, 4 if part.stuff == "skin" else 7), tint, covers=False)


def outline(board, laid, ink, weight, scale):
    """Where a part turns from the eye, where it stops at a hem or a cuff, and what is sewn in it."""
    (net, stuff, group, _, lines, _, _), _, flat, front, _, edges = laid
    joined = group != "body" or stuff == "throat"
    segments = [edges]
    for row in (0, -1):
        open_ = (front[row, :-1] > 0) & (front[row, 1:] > 0)
        if stuff not in ("hair", "grey") and open_.any() and not (row == 0 and joined):
            segments.append(np.stack([flat[row, :-1][open_], flat[row, 1:][open_]], 1))
    if stuff == "leaf" or not np.allclose(net[:, 0], net[:, -1]):
        for column in (0, -1):
            open_ = (front[:-1, column] > 0) & (front[1:, column] > 0)
            segments.append(np.stack([flat[:-1, column][open_], flat[1:, column][open_]], 1))
    board.line.stroke(board.shade(ink * (0.6 if stuff in ("hair", "grey") else 1)))
    board.line.stroke_width(weight * (1.15 if stuff in ("coat", "hair") else 0.8))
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


def marked(board, laid, turn, foot, at, of, hall, blue, ink, weight, scale):
    """What is drawn on a part once it is laid: the features of a face, the way hair goes, the lines between fingers. Of the strokes of
    the hair only those are made that lie where least light falls, and the nose is ruled and washed on the side that has less."""
    if scale < 45 or not laid.part.marks:
        return
    found = []
    for mark in laid.part.marks:
        places, normals = mark.places @ turn + foot, mark.normals @ turn
        away = board.view.stands() - at - places
        front = np.minimum((away * normals).sum(-1) / np.linalg.norm(away, axis=-1), mark.kept)
        found.append((mark, board.view.seen(places + at)[0], front, float(of.lux(places, normals, hall).mean())))
    strands = sorted(light for mark, _, front, light in found if mark.kind == "strand" and (front > 0.05).sum() > 2)
    dim = strands[max(int(len(strands) * 0.55), 3) - 1] if len(strands) > 3 else 1e9
    sides = [light for mark, *_, light in found if mark.kind == "nose"]
    pens = {"line": (0.85, 0.95), "ridge": (0.75, 0.9), "strand": (0.85, 0.6), "finger": (0.55, 0.8)}
    ends = {kind: [] for kind in pens}
    for mark, flat, front, light in found:
        if mark.kind in ("nose", "ridge") and len(sides) > 1 and light > np.mean(sides):
            continue
        if mark.kind in ("nose", "shade"):
            middle = np.concatenate([flat.mean(0), [front.mean()]])
            ring = np.column_stack([flat, front])
            fan = np.stack([np.repeat(middle[None], len(ring) - 1, 0), ring[:-1], ring[1:]], 1)
            dark, _ = clipped(fan[..., :2], fan[..., 2])
            if len(dark):
                pigment = BARE if blue and laid.part.stuff == "coat" else STUFFS["skin"][0]
                board.lay(Path.polygons(oriented(dark)), pigment, 3 + mark.coats, blue * 0.8 * (laid.part.stuff == "coat"), covers=False)
        elif (mark.kind != "strand" or light <= dim) and (mark.kind != "finger" or scale > 70):
            both = (front[:-1] > 0.05) & (front[1:] > 0.05)
            ends[mark.kind].append(np.stack([flat[:-1][both], flat[1:][both]], 1))
    for kind, (wide, dark) in pens.items():
        if ends[kind] and len(lines := np.concatenate(ends[kind])):
            board.line.stroke(board.shade(ink * dark))
            board.line.stroke_width(weight * wide)
            board.line.lines(lines.reshape(-1, 4))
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
        for laid in drawn:
            if laid.part.stuff not in ("coat", "cloth", "shoe", "calf"):
                continue
            net = laid.part.net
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
