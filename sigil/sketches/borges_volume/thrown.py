"""The light that paper throws on paper.

White paper sends back seven parts in ten of what falls on it, so where one leaf stands before another neither is dark on the side that
is turned from the lamps: a fold is lit by the page across from it, and what lies under a leaf by the leaf, which lets some light through
besides. It is worked out in the plane across the back, as the curves of the leaves are, for a book is long against how far its leaves
stand apart: what the lamps give each piece of each leaf, and then what all the pieces that see one another hand to and fro. At the head
and the tail, where a gap is open, light comes in from the ends as well.

It is laid on a page as light that the page gives off: the drawing of the page, as bright at each place as what is thrown there.
"""

from math import pi

import numpy as np

from sigil.compositor import shader
from sigil.world import texture

SENDS, LETS_THROUGH = 0.70, 0.16                             # of the light that falls on a leaf of paper
PIECES = 16                                                  # that a leaf is taken in, short ones at the back, where it bends most
AROUND = 7.0                                                 # how many lux come in at a gap from the lit paper and the desk before it

THROWN = """
fn at_piece(piece: f32, row: f32) -> vec2<f32> {
    let low = clamp(floor(piece), 0.0, params.pieces - 1.0);
    let one = params.light[u32(low + row * params.pieces)]; let two = params.light[u32(min(low + 1.0, params.pieces - 1.0) + row * params.pieces)];
    return mix(one.xy, two.xy, clamp(piece - low, 0.0, 1.0));
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let along = mix(1.0 - uv.x, uv.x, params.recto);         // from the back outward
    let piece = sqrt(along) * params.pieces - 0.5;
    let row = clamp(uv.y, 0.0, 1.0) * 2.0;
    let met = mix(at_piece(max(piece, 0.0), min(floor(row), 1.0)), at_piece(max(piece, 0.0), min(floor(row), 1.0) + 1.0), row - min(floor(row), 1.0));
    // What of the open end a place in the gap sees, by how high the gap is there.
    let ends = vec2(uv.y, 1.0 - uv.y) * params.long;
    let open = 0.5 - 0.5 * ends / sqrt(ends * ends + met.y * met.y + 0.0001);
    let lux = met.x + params.around * (open.x + open.y);
    let page = sample(input0, uv).rgb;
    let light = select(pow((page + 0.055) / 1.055, vec3(2.4)), page / 12.92, page <= vec3(0.04045)) * vec3(1.0, 0.72, 0.42) * lux / params.most;
    return vec4(select(1.055 * pow(light, vec3(1.0 / 2.4)) - 0.055, light * 12.92, light <= vec3(0.0031308)), 1.0);
}
"""
MOST = 30.0                                                  # lux: the most that a page is made to give off


def pieces(curve):
    """A curve in pieces: where the ends of each are, longer ones farther from the back."""
    at = np.linspace(0, 1, PIECES + 1)**2 * (len(curve) - 1)
    return np.column_stack([np.interp(at, np.arange(len(curve)), column) for column in curve.T])


def crossed(start, end, one, two):
    """Which of the ways from ``start`` to ``end`` are crossed by a piece from ``one`` to ``two``: ways down, pieces across."""
    turned = lambda a, b: a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]
    way, piece, off = (end - start)[:, None], (two - one)[None], one[None] - start[:, None]
    under = turned(way, piece)
    under = np.where(np.abs(under) < 1e-12, 1e-12, under)
    along, over = turned(off, piece) / under, turned(off, way) / under
    return (along > 1e-3) & (along < 1 - 1e-3) & (over > -1e-6) & (over < 1 + 1e-6)


def handed(curves, lamps, lumens):
    """What is thrown on each of some leaves, in lux, a row for each: ``curves`` go from the back outward, in centimetres, and the
    first lies on the left, the second on the right, and a third, if there is one, stands between them and is given twice, as
    its front and its back are lit. ``lamps`` are where the lamps are."""
    ends = [pieces(curve) for curve in curves]
    one, two = np.concatenate([each[:-1] for each in ends]), np.concatenate([each[1:] for each in ends])
    middle, way = (one + two) / 2, two - one
    long = np.linalg.norm(way, axis=1)
    face = np.column_stack([-way[:, 1], way[:, 0]]) / long[:, None]
    # The front of a leaf at the right is up when it goes outward, and that of one at the left when it comes back.
    face[:PIECES] *= -1
    count = len(middle)
    owner = np.arange(count)
    if len(curves) == 3:                                     # the other side of the leaf that stands
        owner = np.concatenate([owner, np.arange(2 * PIECES, 3 * PIECES)])
        middle, long, face = middle[owner], long[owner], np.concatenate([face, -face[2 * PIECES:]])
    lifted = middle + face * 0.02
    count = len(middle)
    given = np.zeros(count)
    for lamp in lamps:
        away = np.column_stack([lamp[0] - middle[:, 0], lamp[1] - middle[:, 1]])
        far = np.sqrt((away**2).sum(1) + lamp[2]**2)
        slant = np.clip((away * face).sum(1) / far, 0, None)
        hidden = crossed(lifted, np.broadcast_to(lamp[:2], lifted.shape), one, two).any(1)
        given += lumens / (4 * pi) * 1e4 / far**2 * slant * ~hidden
    apart = lifted[None] - lifted[:, None]
    far = np.maximum(np.linalg.norm(apart, axis=2), 0.05)
    faces = np.clip((apart * face[:, None]).sum(2) / far, 0, None) * np.clip(-(apart * face[None]).sum(2) / far, 0, None)
    first, last = np.nonzero(faces > 0)
    clear = ~crossed(lifted[first], lifted[last], one, two).any(1)
    share = np.zeros((count, count))
    share[first, last] = faces[first, last] / (2 * far[first, last]) * long[last] * clear
    share /= np.maximum(share.sum(1, keepdims=True), 1)
    other = np.arange(count)
    other[2 * PIECES:3 * PIECES], other[3 * PIECES:] = np.arange(3 * PIECES, count), np.arange(2 * PIECES, 3 * PIECES)[:count - 3 * PIECES]
    thrown = np.zeros(count)
    for _ in range(4):
        all_ = given + thrown
        sent = SENDS * all_ + LETS_THROUGH * np.where(owner >= 2 * PIECES, all_[other], 0)
        thrown = share @ sent
    return thrown.reshape(-1, PIECES)


def gap(under, over):
    """How far a curve stands over another, piece by piece of the lower one, and nothing where it does not."""
    ends = pieces(under)
    middle = (ends[1:] + ends[:-1]) / 2
    side = np.sign(under[-1, 0])
    order = np.argsort(over[:, 0])
    high = np.interp(middle[:, 0], over[order, 0], over[order, 1], left=np.nan, right=np.nan) - middle[:, 1]
    return np.where((np.nan_to_num(high) > 0.03) & (middle[:, 0] * side > 0), np.nan_to_num(high), 0.0)


class Thrown:
    """The light that the leaves of an open book throw on one another, laid on the materials that wear their pages."""

    def __init__(self, lying, lamps, lumens):
        self.long, self.lamps, self.lumens = lying.long, lamps, lumens

    def between(self, left, right, leaf=None):
        """What is thrown on the leaf that lies at the left and on the one at the right, and on the front and the back of one that stands
        between them, each with how high a gap is over it. ``leaf`` is as it stands at its head, its middle and its tail."""
        if leaf is None:
            return [(np.tile(light, (3, 1)), np.zeros((3, PIECES))) for light in handed([left, right], self.lamps, self.lumens)]
        light = np.stack([handed([left, right, curve], self.lamps, self.lumens) for curve in leaf], axis=1)
        over_left, over_right = (np.stack([gap(under, curve) for curve in leaf]) for under in (left, right))
        return [(light[0], over_left), (light[1], over_right), (light[2], over_left), (light[3], over_right)]

    def under(self, left, right, high, recto):
        """What is thrown on the leaf at the right, or else on the one at the left, as others come down on it, that are so ``high`` by now."""
        low = right if recto else left
        return np.tile(handed([left, right, high], self.lamps, self.lumens)[int(recto)], (3, 1)), np.tile(gap(low, high), (3, 1))

    def lay(self, material, page, thrown, recto):
        """Has a material give off what is ``thrown`` on it, by the drawing of its ``page``."""
        rows = [(float(light), float(high)) for light, high in zip(*(np.ravel(each) for each in thrown), strict=True)]
        material.emissive_texture = texture(shader(THROWN, page, light=rows, pieces=float(PIECES), recto=float(recto), long=self.long, around=AROUND, most=MOST),
                                            page.width, page.height, density=3)
