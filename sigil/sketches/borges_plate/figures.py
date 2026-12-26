"""The people on the plate, and what they throw.

A body is the tailored one of the library's section: nets of places round its joints. Here it is set in a room, seen by the eye of
the section or by the one over the well, and cut as an engraver cuts a figure. The lines go round a limb as hoops do and aslant
round a coat, as wide as the lamps of that room leave each place dark; a second set crosses them in the shade; and the outline is
heavier on the side turned from the light. Round the whole he stops the ruling of the wall short, so that a figure stands clear.
"""

from collections import namedtuple
from concurrent.futures import ThreadPoolExecutor
from math import cos, pi, sin

import numpy as np
from borges_library.bodies import DOES, STANDS, Dress, body, walking

from sigil import Graphics
from sigil.io import image

FINE = 4                                                     # places looked at to a unit of the plate, which are two to a pixel
#: How dark a stuff is of itself.
STUFFS = {"dust": 0.10, "brown": 0.24, "slate": 0.30, "pale": 0.0, "umber": 0.36, "cloth": 0.28, "skin": 0.0, "throat": 0.16, "hair": 0.50, "grey": 0.10, "felt": 0.42, "shoe": 0.55, "calf": 0.30, "leaf": -0.2}

#: Somebody: the room along the row and the floor, where in the room or beyond it, the way he faces from the eye's right, what he
#: does and wears, and how high over the floor he stands.
Someone = namedtuple("Someone", "room floor x z turn does dress up", defaults=(Dress(), 0.0))
Net = namedtuple("Net", "places group stuff")


def tall(who):
    """How high he is as he stands, sits or leans, for the shadow of him."""
    pose = STANDS | DOES.get(who.does, {})
    return pose["hip"][1] + 0.72 * cos(pose["lean"])


def foot(of, who):
    """Where he stands in the building."""
    return np.array([who.room * of.pitch + who.x, who.floor * of.storey + who.up, who.z])


def set_down(of, who, eye):
    """The nets of a body, and the lines on it, in the building."""
    turn = np.array([[sin(who.turn), 0, cos(who.turn)], [0, 1, 0], [-cos(who.turn), 0, sin(who.turn)]])
    at = foot(of, who)
    pose = walking(0.12) if who.does == "walks" else DOES[who.does]
    made, lines = [], []
    for part in body(pose, 1.15, who.dress, (np.asarray(eye) - at) @ turn):
        net = np.asarray(part.net, float)
        places = net @ turn.T + at
        kept = None if part.kept is None else np.asarray(part.kept)
        stuff = who.dress.coat if part.stuff == "coat" else part.stuff
        made.append((Net(places, part.group, stuff), kept))
        for run in part.lines:
            lines.append((np.array([places[row, column] for row, column in run]), 0.55))
        for mark in part.marks:
            if mark.kind != "shade":
                lines.append((np.asarray(mark.places) @ turn.T + at, 0.7))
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
        made.append((Net(net @ turned.T + at, f"leaf {index}", "calf" if board else "leaf"), None))
    return made, []


def spread(net, count_down, count_across):
    """A net with more places in it, each between the four about it."""
    rows, columns = net.shape[:2]
    down, across = np.linspace(0, rows - 1, count_down), np.linspace(0, columns - 1, count_across)
    i, j = np.minimum(down.astype(int), rows - 2), np.minimum(across.astype(int), columns - 2)
    a, b = (down - i)[:, None, None], (across - j)[None, :, None]
    upper = net[i][:, j] * (1 - b) + net[i][:, j + 1] * b
    lower = net[i + 1][:, j] * (1 - b) + net[i + 1][:, j + 1] * b
    return upper * (1 - a) + lower * a


def engraved(parts, runs, project, light, scale, dark, pitch):
    """A figure as it is cut: where on the plate it begins and how large it is, its three sets of lines, and what it covers with how far
    off each place of that is. ``project`` puts places on the plate, ``light`` says how many lux fall on them."""
    flat = np.concatenate([project(net.places)[0].reshape(-1, 2) for net, _ in parts])
    low = np.floor(flat.min(0) * 2 - 6) / 2                  # a whole pixel of the plate, so that what is made here is not blurred there
    wide, high = (np.ceil((flat.max(0) - low + 4) / 2) * 2 * FINE).astype(int)
    far = np.full(wide * high, np.inf)
    layers = {name: np.zeros(wide * high) for name in ("part", "tone", "hoop", "down")}
    layers["part"] -= 1
    stuffs, groups = [], {}
    for index, (net, kept) in enumerate(parts):
        places = net.places
        seen, away = project(places)
        steps = [int(np.clip(np.nanmax(np.abs(np.diff(seen, axis=axis)).max(-1)) * FINE * 1.7, 1, 60)) for axis in (0, 1)]
        counts = [(places.shape[0] - 1) * steps[0] + 1, (places.shape[1] - 1) * steps[1] + 1]
        lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(places, axis=0), axis=-1).mean(1))], np.r_[0, np.cumsum(np.linalg.norm(np.diff(places, axis=1), axis=-1).mean(0))]
        one, other = np.gradient(places, axis=0), np.gradient(places, axis=1)
        faces = np.cross(one, other)
        if faces.shape[1] > 4 and np.allclose(places[:, 0], places[:, -1], atol=1e-3):
            faces[:, 0] = faces[:, -1] = np.cross((places[1:, 0] - places[:-1, 0]).mean(0)[None], places[:, 1] - places[:, -2])
        faces /= np.maximum(np.linalg.norm(faces, axis=-1, keepdims=True), 1e-9)
        table = np.concatenate([seen, away[..., None], places, faces, np.broadcast_to(lengths[0][:, None, None], (*places.shape[:2], 1)), np.broadcast_to(lengths[1][None, :, None], (*places.shape[:2], 1)),
                                (np.ones(places.shape[:2]) if kept is None else kept)[..., None]], -1)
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
        layers["tone"][cell] = np.clip(dark(light(table[:, 3:6], faces)) * 0.95 + STUFFS[net.stuff], 0, 0.93)
        slant = 0.55 if net.stuff in ("dust", "brown", "slate", "pale", "umber") else 0.0
        layers["hoop"][cell] = table[:, 9] + slant * table[:, 10]
        layers["down"][cell] = table[:, 10] - slant * table[:, 9]
        stuffs.append(net.stuff)
        groups.setdefault(net.group, len(groups))
    part, tone, hoop, down = (layers[name].reshape(high, wide) for name in ("part", "tone", "hoop", "down"))
    far = far.reshape(high, wide)
    mask = part >= 0
    group = np.where(mask, np.array([groups[net.group] for net, _ in parts])[part.astype(int)], -1)

    def ruled(value, tone):
        """Lines wherever a measure of the surface comes round, as wide as makes it so dark."""
        apart = pitch / scale
        down_, over = np.gradient(value)
        steady = (np.abs(down_) + np.abs(over)) * FINE
        slope = np.clip(np.hypot(down_, over) * FINE, 1e-5, None)
        off = np.abs(value - np.round(value / apart) * apart) / slope
        own = np.minimum(tone * apart / slope, 1.5)
        own = np.where(own < 0.26, 0, np.maximum(own, 0.34))
        return np.where(mask & (steady < apart * 1.2), np.clip((own / 2 - off) * FINE + 0.5, 0, 1), 0)

    most = np.where(np.isin(np.array(stuffs)[part.astype(int)], ("hair", "felt", "shoe")), 0.95, 0.44)  # hair is not crossed
    one = np.where(tone > most, most + (tone - most) * 0.35, tone)
    first = ruled(hoop, one)
    second = np.where(tone > most, ruled(down, 1 - (1 - tone) / (1 - one)), 0)
    bounds = np.zeros((high, wide))
    depth = np.where(mask, far, 1e3)
    for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
        beside, beyond = np.roll(group, step, axis), np.roll(depth, step, axis)
        edge = mask & ((beside != group) & (beyond > depth) | (beyond - depth > 0.045))
        bounds = np.maximum(bounds, edge)
    bounds = grown(bounds, np.where(tone > 0.4, 1.6, 0.9)) * mask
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
        self.lines, self.covers = Graphics(*sheet), Graphics(*sheet)
        for pen in (self.lines, self.covers):
            pen.clear("black")
        with ThreadPoolExecutor() as hands:                  # each is worked on by itself; the later lies over the earlier
            for low, size, lines, covers in hands.map(lambda one: engraved(*one), said):
                for pen, field in ((self.lines, lines), (self.covers, covers)):
                    pen.image(image((np.clip(field, 0, 1) * 255 + 0.5).astype(np.uint8)), float(low[0]), float(low[1]), *map(float, size))
