"""The people on the plate, and what they throw.

A body is the tailored one of the library's section, and one at a rail wears the folded cloth and holds on with the hands that
those in the well of the same library have. Here it is set in a room, seen by the eye of the section or by the one over the well,
and cut as an engraver cuts a figure. The lines go aslant round a coat and as hoops round a leg, as wide as the lamps of that room
leave each place dark; a second set crosses them in the shade; and the outline is heavier on the side turned from the light. Hair
is cut as it is combed. A face is left bare, with the edge of the brow and of the nose and the shade under the jaw. Round the
whole the ruling of the wall is stopped short, so that a figure stands clear.
"""

from collections import namedtuple
from concurrent.futures import ThreadPoolExecutor
from math import cos, pi, sin, tau

import numpy as np
from borges_library.bodies import DOES, STANDS, Dress, body, walking
from borges_library.heads import toward
from borges_well.people import AT_RAIL, Arm, arms_of, cut, hair_on

from sigil import Graphics
from sigil.io import image

FINE = 4                                                     # places looked at to a unit of the plate, which are two to a pixel
#: How dark a stuff is of itself.
STUFFS = {"dust": 0.10, "brown": 0.24, "slate": 0.30, "pale": 0.0, "umber": 0.36, "cloth": 0.28, "skin": 0.0, "throat": 0.34, "hair": 0.50, "grey": 0.12, "felt": 0.42, "shoe": 0.55, "calf": 0.30, "leaf": -0.2}

#: What is done at a rail here, a hand closed round a bar at either side: on his knees at one side of a well, or on his feet and bent
#: double at a corner of it, where the two bars go away from him.
AT_THE_WELL = {
    "kneels": dict(hip=(0, 0.49, -0.10), lean=0.60, nod=0.10, look=0.28, left_foot=(-0.10, 0.03, -0.50), right_foot=(0.11, 0.03, -0.47), skirt=0.30, heels=(0.06, 0.06),
                   arms=(Arm((-0.33, 0.64, 0.10), (-0.26, 0.474, 0.300), (0, -1, 0.3), 0.80), Arm((0.34, 0.64, 0.09), (0.24, 0.474, 0.300), (0, -1, 0.3), 0.80))),
    "stoops": AT_RAIL["stoops"] | dict(arms=(Arm((-0.43, 0.69, 0.12), (-0.38, 0.474, 0.285), (0, -1, 0.3), 0.80), Arm((0.44, 0.70, 0.12), (0.39, 0.474, 0.290), (0, -1, 0.3), 0.80))),
}

#: Somebody: the room along the row and the floor, where in the room or beyond it, the way he faces from the eye's right, what he
#: does and wears, how high over the floor he stands, and how far his head is bent where not as the others' who do so.
Someone = namedtuple("Someone", "room floor x z turn does dress up nod", defaults=(Dress(), 0.0, None))
#: A surface: its places, what has one outline with it, what it is of, how much of it there is, and for hair the measure that its strands
#: are lines of.
Net = namedtuple("Net", "places group stuff kept comb", defaults=(None, None))


def posed(who):
    pose = walking(0.12) if who.does == "walks" else AT_THE_WELL.get(who.does) or DOES[who.does]
    return STANDS | pose | ({} if who.nod is None else {"nod": who.nod})


def tall(who):
    """How high he is as he stands, sits or leans, for the shadow of him."""
    pose = posed(who)
    return pose["hip"][1] + 0.72 * cos(pose["lean"])


def foot(of, who):
    """Where he stands in the building."""
    return np.array([who.room * of.pitch + who.x, who.floor * of.storey + who.up, who.z])


def parting(shape):
    """How far to the side of a parting each place of a head is, where there is one: from the brow to the crown."""
    down, around = np.meshgrid(np.linspace(0.004, pi - 0.12, shape[0]), np.linspace(0, tau, shape[1]), indexing="ij")
    x, y, z = np.moveaxis(toward(around, np.cos(down)), -1, 0)
    return np.where((z > -0.35) & (y > 0), x - 0.36, 1.0)


def combed(kind, shape):
    """A measure of the head that is the same all along a strand: to either side of a parting, back from the brow, or out from where the
    hair of a crown turns."""
    down, around = np.meshgrid(np.linspace(0.004, pi - 0.12, shape[0]), np.linspace(0, tau, shape[1]), indexing="ij")
    x, y, z = np.moveaxis(toward(around, np.cos(down)), -1, 0)
    if kind == "parted":
        return 0.085 * (z + 0.30 * np.abs(x - 0.36) + 0.025 * np.sin(7 * x))
    if kind == "grey":
        return 0.080 * (x + 0.05 * np.sin(4 * z))
    if kind == "thin":
        return 0.070 * np.where(around > pi, around - tau, around)
    return 0.055 * (np.arctan2(x, z + 0.42) + 0.5 * np.hypot(x, z + 0.42))


def set_down(of, who, eye):
    """The nets of a body, and the lines on it, in the building."""
    turn = np.array([[sin(who.turn), 0, cos(who.turn)], [0, 1, 0], [-cos(who.turn), 0, sin(who.turn)]])
    at = foot(of, who)
    pose, near = posed(who), who.does in AT_THE_WELL
    made, lines = [], []
    place = lambda net: np.asarray(net, float) @ turn.T + at
    for part in body({key: value for key, value in pose.items() if key in STANDS}, 1.15, who.dress, (np.asarray(eye) - at) @ turn):
        if near and part.group.startswith("arm"):
            continue
        net, kept, comb = np.asarray(part.net, float), None if part.kept is None else np.asarray(part.kept), None
        if near and part.stuff == "coat" and len(net) > 12:  # a coat has its seam and its folds
            seam = cut(net)
            made.append(Net(place(seam), part.group, who.dress.coat))
            middle = seam.shape[1] // 2
            lines.append((place(seam[int(len(seam) * 0.3):int(len(seam) * 0.95), middle]), 0.6))
            continue
        if part.stuff in ("hair", "grey"):
            if near:
                net, kept = hair_on(part, who.dress)
            comb = combed(who.dress.hair, net.shape)
            if near and who.dress.hair == "parted":          # the skin shows in a parting
                kept = np.minimum(kept, np.abs(parting(net.shape)) - 0.05)
        made.append(Net(place(net), part.group, who.dress.coat if part.stuff == "coat" else part.stuff, kept, comb))
        for run in part.lines:
            lines.append((np.array([made[-1].places[row, column] for row, column in run]), 0.55))
        brow = next((mark for mark in part.marks if mark.kind == "line"), None)
        for mark in part.marks:                              # three marks make a face: brow, nose and what the jaw throws on the neck
            if mark.kind == "ridge" or mark is brow:
                lines.append((place(mark.places), 0.75))
    if near:
        for index, (stuff, net) in enumerate(arms_of(pose, who.dress)):
            group = f"arm {index}"
            made.append(Net(place(net), group, who.dress.coat if stuff == "coat" else stuff))
            if stuff == "coat":                              # the cuff, and what an elbow presses together
                rows, columns = net.shape[:2]
                within = np.linalg.norm(net[rows // 2] - (net[rows // 4].mean(0) + net[3 * rows // 4].mean(0)) / 2, axis=-1)
                lines.append((place(net[int(rows * 0.90)]), 0.8))
                closest = int(np.argmin(within[:-1]))
                for row, reach in ((0.45, 0.20), (0.52, 0.30), (0.59, 0.17)):
                    side = (closest + np.arange(-int(columns * reach), int(columns * reach) + 1)) % (columns - 1)
                    lines.append((place(net[int(rows * row) + (abs(side - side[len(side) // 2]) > columns // 9), side]), 0.75))
    return made, lines


def thrown(at, turn, tumble, size=(0.235, 0.315)):
    """A volume in the air: two boards and between them its leaves, which the wind has opened."""
    wide, long = size
    made = []
    across, down = np.linspace(0, 1, 7), np.linspace(-0.5, 0.5, 9)
    turned = np.array([[cos(turn), 0, sin(turn)], [0, 1, 0], [-sin(turn), 0, cos(turn)]]) @ np.array([[1, 0, 0], [0, cos(tumble), -sin(tumble)], [0, sin(tumble), cos(tumble)]])
    for index, angle in enumerate(np.linspace(-0.42, pi + 0.42, 12)):
        board = index in (0, 11)
        bow = 0 if board else 0.42 * sin(pi * index / 11) * (-1) ** (index > 5)
        x, y = across * wide * np.cos(angle + bow * across), across * wide * np.sin(angle + bow * across)
        net = np.stack([np.repeat(x[:, None], 9, 1), np.repeat(y[:, None], 9, 1), np.tile(down * long * (1.04 if board else 1), (7, 1))], -1)
        made.append(Net(net @ turned.T + at, f"leaf {index}", "calf" if board else "leaf"))
    return made, []


def spread(net, counts_down, counts_across):
    """A net with more places in it, each between the four about it: so many from each row to the next, and from each column."""
    rows, columns = net.shape[:2]
    down, across = (np.r_[np.repeat(np.arange(len(counts)), counts) + np.concatenate([np.arange(count) / count for count in counts]), len(counts)] for counts in (counts_down, counts_across))
    i, j = np.minimum(down.astype(int), rows - 2), np.minimum(across.astype(int), columns - 2)
    a, b = (down - i)[:, None, None], (across - j)[None, :, None]
    upper = net[i][:, j] * (1 - b) + net[i][:, j + 1] * b
    lower = net[i + 1][:, j] * (1 - b) + net[i + 1][:, j + 1] * b
    return upper * (1 - a) + lower * a


def engraved(parts, runs, project, light, scale, dark, dims, pitch):
    """A figure as it is cut: where on the plate it begins and how large it is, its three sets of lines, and what it covers with how far
    off each place of that is. ``project`` puts places on the plate, ``light`` says how many lux fall on them, ``dark`` how dark that is
    cut, and ``dims`` how much of the light comes as far as the eye."""
    flat = np.concatenate([project(net.places)[0].reshape(-1, 2) for net in parts])
    low = np.floor(flat.min(0) * 2 - 6) / 2                  # a whole pixel of the plate, so that what is made here is not blurred there
    wide, high = (np.ceil((flat.max(0) - low + 4) / 2) * 2 * FINE).astype(int)
    far = np.full(wide * high, np.inf)
    layers = {name: np.zeros(wide * high) for name in ("part", "tone", "hoop", "down")}
    layers["part"] -= 1
    stuffs, groups = [], {}
    for index, net in enumerate(parts):
        places = net.places
        seen, away = project(places)
        gaps = [np.nan_to_num(np.abs(np.diff(seen, axis=axis)).max(-1).max(1 - axis)) for axis in (0, 1)]
        counts = [np.clip(gap * FINE * 2.8, 2, 90).astype(int) for gap in gaps]
        lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(places, axis=0), axis=-1).mean(1))], np.r_[0, np.cumsum(np.linalg.norm(np.diff(places, axis=1), axis=-1).mean(0))]
        one, other = np.gradient(places, axis=0), np.gradient(places, axis=1)
        faces = np.cross(one, other)
        if faces.shape[1] > 4 and np.allclose(places[:, 0], places[:, -1], atol=1e-3):
            faces[:, 0] = faces[:, -1] = np.cross((places[1:, 0] - places[:-1, 0]).mean(0)[None], places[:, 1] - places[:, -2])
        faces /= np.maximum(np.linalg.norm(faces, axis=-1, keepdims=True), 1e-9)
        table = np.concatenate([seen, away[..., None], places, faces, np.broadcast_to(lengths[0][:, None, None], (*places.shape[:2], 1)), np.broadcast_to(lengths[1][None, :, None], (*places.shape[:2], 1)),
                                (np.ones(places.shape[:2]) if net.kept is None else net.kept)[..., None]], -1)
        if net.comb is not None:
            table[..., 9] = net.comb
        table = spread(table, *counts).reshape(-1, 12)
        table = table[table[:, 11] > 0]
        spots = ((table[:, :2] - low) * FINE).astype(int)
        inside = (spots >= 0).all(1) & (spots < (wide, high)).all(1)
        table, spots = table[inside], spots[inside]
        cell = spots[:, 1] * wide + spots[:, 0]
        nearest = np.full(wide * high, np.inf)
        np.minimum.at(nearest, cell, table[:, 2])
        front = np.flatnonzero(table[:, 2] <= nearest[cell] + 1e-9)
        front = front[table[front, 2] < far[cell[front]]]
        table, cell = table[front], cell[front]
        toward = project(table[:, 3:6] + table[:, 6:9] * 0.001)[1] - table[:, 2]
        faces = table[:, 6:9] * -np.sign(toward)[:, None]    # a net is seen from whichever side is before the eye
        far[cell] = table[:, 2]
        layers["part"][cell] = index
        shade = dark(light(table[:, 3:6], faces))
        if net.stuff == "skin":                              # skin is left bare in the light, and that of a face altogether
            shade = np.zeros_like(shade) if net.group == "head" else np.clip((shade - 0.35) * 1.3, 0, 0.5)
        elif net.comb is not None:                           # hair shines where it turns to a lamp, and one lock is darker than the next
            shade = shade * 0.8 + STUFFS[net.stuff] * (0.75 + 0.5 * np.sin(table[:, 9] * 950) * np.sin(table[:, 9] * 410 + table[:, 10] * 40))
        else:
            shade = shade * 0.95 + STUFFS[net.stuff]
        layers["tone"][cell] = np.clip(1 - (1 - shade) * dims(table[:, 2]), 0, 0.93)
        slant = 0.55 if net.stuff in ("dust", "brown", "slate", "pale", "umber") else 0.0
        layers["hoop"][cell] = table[:, 9] + slant * table[:, 10]
        layers["down"][cell] = table[:, 10] - slant * table[:, 9]
        stuffs.append(net.stuff)
        groups.setdefault(net.group, len(groups))
    part, tone, hoop, down = (layers[name].reshape(high, wide) for name in ("part", "tone", "hoop", "down"))
    far = far.reshape(high, wide)
    mask = part >= 0
    group = np.where(mask, np.array([groups[net.group] for net in parts])[part.astype(int)], -1)

    hair = mask & np.array([net.comb is not None for net in parts])[part.astype(int)]

    def ruled(value, tone):
        """Lines wherever a measure of the surface comes round, as wide as makes it so dark; those of hair run together, and every other one
        ends there."""
        down_, over = np.gradient(value)
        steady = (np.abs(down_) + np.abs(over)) * FINE
        slope = np.clip(np.hypot(down_, over) * FINE, 1e-5, None)
        apart = np.where(hair, 0.0035 * np.exp2(np.round(np.log2(pitch * 0.8 * slope / 0.0035))), pitch / scale)
        off = np.abs(value - np.round(value / apart) * apart) / slope
        own = np.minimum(tone * apart / slope, 1.5)
        own = np.where(own < 0.26, 0, np.maximum(own, 0.34))
        return np.where(mask & (steady < apart * 1.2), np.clip((own / 2 - off) * FINE + 0.5, 0, 1), 0)

    most = np.where(np.isin(np.array(stuffs)[part.astype(int)], ("felt", "shoe")) | hair, 0.95, 0.44)  # hair is not crossed
    one = np.where(tone > most, most + (tone - most) * 0.35, tone)
    first = ruled(hoop, one)
    second = np.where(tone > most, ruled(down, 1 - (1 - tone) / (1 - one)), 0)
    bounds = np.zeros((high, wide))
    depth = np.where(mask, far, 1e3)
    for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
        beside, beyond = np.roll(group, step, axis), np.roll(depth, step, axis)
        edge = mask & ((beside != group) & (beyond > depth) | (beyond - depth > 0.045))
        bounds = np.maximum(bounds, edge)
    skin = np.array([stuff == "skin" for stuff in stuffs])[part.astype(int)]
    bounds = grown(bounds, np.where(tone > 0.4, 1.6, np.where(skin, 1.3, 0.9))) * mask
    for run, wide_ in runs:                                  # seams, a fold, an eye
        many = np.linspace(0, len(run) - 1, 40 * len(run))
        run = np.stack([np.interp(many, np.arange(len(run)), run[:, k]) for k in range(3)], -1)
        seen, away = project(run)
        spots = ((seen - low) * FINE).astype(int)
        inside = (spots >= 0).all(1) & (spots < (wide, high)).all(1)
        spots, away = spots[inside], away[inside]
        shown = away < far[spots[:, 1], spots[:, 0]] + 0.02
        line = np.zeros((high, wide))
        line[spots[shown, 1], spots[shown, 0]] = 1
        bounds = np.maximum(bounds, grown(line, np.full((high, wide), wide_ * FINE / 4)))
    small = lambda field: field.reshape(high // 2, 2, wide // 2, 2).mean((1, 3))
    lines = np.stack([small(bounds), small(first), small(second), np.ones((high // 2, wide // 2))], -1)
    near = np.where(mask, far, np.inf).reshape(high // 2, 2, wide // 2, 2).min((1, 3))
    covers = np.stack([small(mask.astype(float)), np.clip(np.where(np.isfinite(near), near, 0) / 12.8, 0, 1), np.zeros_like(near), np.ones((high // 2, wide // 2))], -1)
    return low, (wide / FINE, high / FINE), lines, covers


def grown(field, wide):
    """A line made so many places wide on either hand, with a soft edge."""
    most = int(np.ceil(wide.max())) + 1
    made = field.copy()
    for y in range(-most, most + 1):
        for x in range(-most, most + 1):
            off = np.hypot(x, y)
            if off > most:
                continue
            made = np.maximum(made, np.roll(field, (y, x), (0, 1)) * np.clip(wide + 0.5 - off, 0, 1))
    return made


class Figures:
    """All of them, in two drawings as large as the plate: the lines that they are cut in; and what they cover, with how far off that is."""

    def __init__(self, sheet, said):
        self.lines, self.covers, self.over = Graphics(*sheet), Graphics(*sheet), np.zeros((sheet[1] * 2, sheet[0] * 2), bool)
        for pen in (self.lines, self.covers):
            pen.clear("black")
        with ThreadPoolExecutor() as hands:                  # each is worked on by itself; the later lies over the earlier
            for low, size, lines, covers in hands.map(lambda one: engraved(*one), said):
                over, down = (low * 2).astype(int)           # of one who is half off the plate the half that is on it
                rows, columns = np.nonzero(covers[..., 0] > 0.5)
                rows, columns = rows + down, columns + over
                within = (rows >= 0) & (rows < self.over.shape[0]) & (columns >= 0) & (columns < self.over.shape[1])
                self.over[rows[within], columns[within]] = True
                for pen, field in ((self.lines, lines), (self.covers, covers)):
                    pen.image(image((np.clip(field, 0, 1) * 255 + 0.5).astype(np.uint8)), float(low[0]), float(low[1]), *map(float, size))

    def hide(self, flat):
        """Whether somebody is drawn at places of the plate."""
        columns, rows = np.moveaxis((np.asarray(flat) * 2).astype(int), -1, 0)
        within = (rows >= 0) & (rows < self.over.shape[0]) & (columns >= 0) & (columns < self.over.shape[1])
        return within & self.over[np.clip(rows, 0, self.over.shape[0] - 1), np.clip(columns, 0, self.over.shape[1] - 1)]
