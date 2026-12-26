"""A drawing or an image over and over, as CSS repeats the image of a background."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal, TypeAlias

from sigil._checked import numbers
from sigil._drawn import Drawing, tiled
from sigil._native import Image
from sigil._position import distance as _length
from sigil._position import origin as _point
from sigil.compositor import Node, Shader, Shown, is_maker, shader

from .patterns import TURNED, _above_zero, _turn

__all__ = ["tile"]

#: How a tile repeats along one axis: CSS's words for a background, and ``reflect``, which turns every other one over.
Way: TypeAlias = Literal["repeat", "no-repeat", "space", "round", "reflect"]
#: A length in units, text such as ``"50%"`` of the room there is, or ``None`` for what the other side makes it.
Side: TypeAlias = float | str | None

#: A drawing repeated over the room there is. ``input0`` holds the tile alone, ``extent`` units of it.
TILE = TURNED + """
const ONCE = 0.0; const REPEAT = 1.0; const MIRROR = 2.0; const SPACE = 3.0; const ROUND = 4.0;
// How large a tile is in the room, before any is rounded.
fn sized(room: vec2<f32>) -> vec2<f32> {
    let share = room / params.natural;
    if (params.fit == 1.0) { return params.natural * min(share.x, share.y); }
    if (params.fit == 2.0) { return params.natural * max(share.x, share.y); }
    let said = params.size + params.size_share * room;
    if (said.x > 0.0 && said.y > 0.0) { return said; }
    if (said.x > 0.0) { return vec2<f32>(said.x, said.x * params.natural.y / params.natural.x); }
    if (said.y > 0.0) { return vec2<f32>(said.y * params.natural.x / params.natural.y, said.y); }
    return params.natural;
}
fn rounded(room: f32, size: f32, way: f32) -> f32 {
    return select(size, room / max(floor(room / size + 0.5), 1.0), way == ROUND);
}
// Along one axis, where in a tile a point is, and how much of the pixel there a tile covers.
fn laid(point: f32, room: f32, size: f32, start: f32, way: f32) -> vec2<f32> {
    let across = point - start;
    if (way == REPEAT || way == ROUND) { return vec2<f32>(across - floor(across / size) * size, 1.0); }
    if (way == MIRROR) {
        let turned = across - floor(across / (2.0 * size)) * 2.0 * size;
        return vec2<f32>(min(turned, 2.0 * size - turned), 1.0);
    }
    var inside = across;
    let count = floor(room / size + 0.0001);
    if (way == SPACE && count > 1.5) {
        // The first and the last touch the edges, wherever one alone would be placed.
        let period = (room - size) / (count - 1.0);
        inside = point - clamp(floor(point / period + (1.0 - size / period) * 0.5), 0.0, count - 1.0) * period;
    }
    let reach = 0.5 / frame.pixel_ratio;
    return vec2<f32>(inside, clamp((min(inside + reach, size) - max(inside - reach, 0.0)) / (2.0 * reach), 0.0, 1.0));
}
fn texel(at: vec2<f32>, texels: vec2<f32>) -> vec4<f32> {
    let ways = params.ways;
    let within = select(clamp(at, vec2<f32>(0.0), texels - 1.0), at - floor(at / texels) * texels,
                        (ways == vec2<f32>(REPEAT)) | (ways == vec2<f32>(ROUND)));
    return textureLoad(input0, vec2<i32>(within), 0);
}
fn smoothed(at: vec2<f32>, texels: vec2<f32>) -> vec4<f32> {
    let corner = floor(at - 0.5);
    let share = at - 0.5 - corner;
    return mix(mix(texel(corner, texels), texel(corner + vec2<f32>(1.0, 0.0), texels), share.x),
               mix(texel(corner + vec2<f32>(0.0, 1.0), texels), texel(corner + 1.0, texels), share.x), share.y);
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let whole = frame.resolution / frame.pixel_ratio;
    let room = select(whole, params.area, params.area.x > 0.0);
    let first = sized(room);
    var size = vec2<f32>(rounded(room.x, first.x, params.ways.x), rounded(room.y, first.y, params.ways.y));
    // A side that follows the other goes on following it when that one is rounded.
    if (params.follows.x == 1.0 && params.ways.x != ROUND) { size.x = first.x * size.y / first.y; }
    if (params.follows.y == 1.0 && params.ways.y != ROUND) { size.y = first.y * size.x / first.x; }
    let start = params.position + params.position_share * (room - size);
    // The tiles are turned about their position, where the first one's own point is that share of it.
    let pivot = params.position + params.position_share * room;
    let point = turned(uv * whole - pivot) + pivot;
    let across = laid(point.x, room.x, size.x, start.x, params.ways.x);
    let down = laid(point.y, room.y, size.y, start.y, params.ways.y);
    let covered = across.y * down.y;
    if (covered <= 0.0) { return vec4<f32>(0.0); }
    // A tile that ends inside a pixel of its own ends at the last whole one.
    let texels = clamp(floor(params.extent * frame.pixel_ratio + 0.01), vec2(1.0), vec2f(textureDimensions(input0)));
    let at = vec2<f32>(across.x, down.x) / size * texels;
    // Where many of the tile's pixels fall in one of these, it is read often enough to be their mean.
    let step = texels / size / frame.pixel_ratio;
    let reads = clamp(ceil(step * 0.5), vec2<f32>(1.0), vec2<f32>(8.0));
    var total = vec4<f32>(0.0);
    for (var row = 0.5; row < reads.y; row += 1.0) {
        for (var column = 0.5; column < reads.x; column += 1.0) {
            let read = at + (vec2<f32>(column, row) / reads - 0.5) * step;
            if (params.pixelated > 0.5) { total += texel(floor(read), texels); } else { total += smoothed(read, texels); }
        }
    }
    return total / (reads.x * reads.y) * covered;
}
"""

# The same over more than the room the tiles are laid in, whose corner is ``origin`` from its own.
TILE_PAST = TILE.replace("uv * whole", "(uv * whole - params.origin)")


@dataclass(frozen=True)
class _Tiles(Shader):
    """Tiles laid in the room there is, which go on past it as far as they repeat."""

    def _past(self, left: float, top: float, room: tuple[float, float]) -> Shader:
        given = dict(self.uniforms)
        area = given["area"] if given["area"][0] else room
        return replace(self, wgsl=TILE_PAST, uniforms=tuple({**given, "area": area, "origin": (-left, -top)}.items()))


def tile(drawing: Drawing, *,
         repeat: Literal["repeat", "repeat-x", "repeat-y", "no-repeat", "space", "round", "reflect"]
         | tuple[Way, Way] = "repeat",
         size: Side | Literal["contain", "cover"] | tuple[Side, Side] = None,
         position: str | tuple[float | str, float | str] = (0.0, 0.0), angle: float | str = 0.0,
         area: tuple[float, float] | None = None, image_rendering: Literal["auto", "pixelated"] = "auto") -> Shader:
    """A drawing or an image over and over, as CSS repeats the image of a background.

    ``repeat`` is a word of ``background-repeat``, or two, across then
    down: ``space`` fits whole tiles with even gaps, ``round`` stretches
    them until they fit, and ``reflect``, which CSS has not, turns every
    other one over so that edges meet themselves. ``size`` is the width,
    with the height in proportion, or both, where ``None`` is in
    proportion; unsaid, it is the drawing's own. ``position`` is where the
    first tile lies, such as ``(8, 0)``, ``("50%", 0)`` or ``"center"``;
    one that moves scrolls the tiles. ``angle`` turns them all, laid as
    they are, about that place: the first tile's corner, or its middle
    where it is placed at the center. ``image_rendering`` is for an image:
    ``"auto"`` mixes neighbouring pixels where it is laid at another size
    and ``"pixelated"`` shows the nearest as a square of its colour.

    Percentages, ``contain``, ``cover``, ``space`` and ``round`` are of the
    ``area`` tiles are laid in, its width and its height. Unsaid, it is the
    rectangle an image is shown in, the box of an element whose
    ``background`` it is, and for a pen's fill the whole of the graphics.
    """
    if image_rendering not in ("auto", "pixelated"):
        raise ValueError(f"{image_rendering!r} is not an image_rendering: use auto or pixelated")
    if image_rendering != "auto" and not isinstance(drawing, Image):
        raise TypeError("a tile takes an image_rendering for an image: a drawing is made as fine as it is shown")
    ways = _WAYS.get(repeat) if isinstance(repeat, str) else tuple(_AXIS_WAYS.get(way) for way in repeat)
    if ways is None or len(ways) != 2 or None in ways:
        raise ValueError(f"{repeat!r} is not how a tile repeats: use one of {', '.join(_WAYS)}, or two of "
                         f"{', '.join(_AXIS_WAYS)}, across then down")
    if area is not None:
        numbers(area=area[0])
        numbers(area=area[1])
    if area is not None and not (area[0] > 0.0 and area[1] > 0.0):
        raise ValueError(f"the area tiles are laid in has a width and a height, and {area} is none")
    fit = _FITS.get(size, 0.0) if isinstance(size, str) else 0.0
    sides = (None, None) if fit else size if isinstance(size, (tuple, list)) else (size, None)
    across, down = ((0.0, False) if side is None else _length("size", side, relative=False) for side in sides)
    for side, (amount, _) in zip(sides, (across, down)):
        if side is not None:
            _above_zero("size", amount)
    units, share = zip(*((0.0, amount) if shared else (amount, 0.0) for amount, shared in (across, down)))
    shown, natural, extent = _tile(drawing, units)
    placed = _point("position", position, relative=False)
    offset, place = zip(*((0.0, amount) if shared else (amount, 0.0) for amount, shared in placed))
    made = shader(TILE, shown, natural=natural, extent=extent, fit=fit, size=units, size_share=share, ways=ways,
                  follows=tuple(float(side is None and not fit) for side in sides), position=offset,
                  position_share=place, turn=_turn(angle), area=(0.0, 0.0) if area is None else area,
                  pixelated=float(image_rendering == "pixelated"))
    return _Tiles(made.wgsl, made.inputs, made.uniforms)


_AXIS_WAYS = {"no-repeat": 0.0, "repeat": 1.0, "reflect": 2.0, "space": 3.0, "round": 4.0}
_WAYS = {"repeat-x": (1.0, 0.0), "repeat-y": (0.0, 1.0), **{word: (way, way) for word, way in _AXIS_WAYS.items()}}
_FITS = {"contain": 1.0, "cover": 2.0}


def _tile(drawing: Drawing, size: tuple[float, float]) -> tuple[Shown, tuple, tuple]:
    """A drawing as a program's input, with its own size and how many units of it are drawn; ``size`` is 0 unsaid."""
    density = 1.0
    if isinstance(drawing, Node):
        # A composition is made at the size it is shown at.
        natural = size
        if not (size[0] and size[1]):
            raise ValueError("a composition has no size of its own: give the tile both sides of its size in units")
    elif isinstance(drawing, Image) or is_maker(drawing):
        natural = (float(drawing.width), float(drawing.height))
        if not isinstance(drawing, Image):
            # A drawing is made as fine as it is shown, so that one shown larger is not blurred.
            density = max(shown / own for shown, own in zip(size, natural)) or 1.0
    else:
        raise TypeError(f"a tile is a drawing, an image or a composition, not {drawing!r}")
    shown = tiled(drawing, *natural, density)
    if isinstance(drawing, Image):
        # Every pixel an image has is a whole one, so all of them are read.
        return shown, natural, (1e9, 1e9)
    return shown, natural, (natural[0] * density, natural[1] * density)
