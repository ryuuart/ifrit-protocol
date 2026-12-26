"""A sheet: what a material is once a paper has been printed, stamped, gilded, varnished and pressed.

Each property of a material takes a drawing, and each of those is the same
dies in the same order, filled with the amount that property has there.
:mod:`sigil.surface` makes the way a surface faces from one drawing of
heights; here a round shoulder, a struck edge, the grain and the face of a
film are added, each with a depth and an edge of its own, and what is
pressed weakens the grain alone, which one drawing cannot say.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import replace
from typing import Any, TypeAlias

from sigil import paths
from sigil._checked import number
from sigil._drawn import Drawing
from sigil._native import Path
from sigil.color import Color
from sigil.compositor import Node, layer, shader, stack
from sigil.draw import Graphics
from sigil.elements.element import Element
from sigil.elements.tree import Tree
from sigil.painter import Painter
from sigil.world.materials import MaterialThing, Texture, material, texture
from . import stock as stocks
from .amounts import along, covering, faced, grey, leaning, wedge
from .dies import Die, Drawn, Outlined, Page, Paint, leaves
from .finish import CLAY, OWN, PRINTED, Finish
from .page import Swatch, swatch
from .stock import COTTON, Stock

__all__ = ["Stamp", "sheet"]

#: A die and its finish: a path or a drawing in one finish, or a tree with a finish for each of the colours named. The keys
#: of those are colours, and are typed as anything because a dictionary by ``str`` is none by ``str | Sequence[float]``.
Stamp: TypeAlias = "tuple[Path | Drawing, Finish | Mapping[Any, Finish]]"

#: How much of a height a finish has, or ``None`` for one that leaves what is there.
Height: TypeAlias = Callable[[Finish], "float | None"]

# A layer of a composition is masked by ``destination-in``, which weakens it by degrees as the mask greys. A film holds
# or it does not, by whether the grain is higher than a floor that each finish has of its own, so that is asked here.
_LAID = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let grain = sample(input2, uv).r - 0.5;
    let film = sample(input3, uv);
    // The film holds where the grain stands higher than it reaches down, and one that sinks in holds everywhere.
    let holds = select(smoothstep(-0.03, 0.03, grain * params.grain + film.r), 1.0, film.r > 0.996);
    let whole = sample(input0, uv).rgb;
    let under = sample(input1, uv).rgb;
    // At an edge, and under a clear varnish, the whole is part film and part what sank in.
    let sunk = under * (1.0 + params.tone * grain) * (1.0 - film.g * holds);
    return vec4<f32>(sunk + (whole - (1.0 - film.g) * under) * holds, 1.0);
}
"""

_FACING = """
// A blur mixes what is drawn at the edge of the sheet with the nothing past it.
fn drawn(seen: vec4<f32>) -> f32 { return seen.r / max(seen.a, 0.001) - 0.5; }
fn sharp(uv: vec2<f32>) -> f32 {
    return (sample(input0, uv).r - 0.5) * params.grain * (1.0 - sample(input3, uv).r)
        + drawn(sample(input2, uv)) * params.range + (sample(input4, uv).r - 0.5) * params.skin;
}
fn round(uv: vec2<f32>) -> f32 { return drawn(sample(input1, uv)) * params.range; }
fn chance(at: vec2<f32>) -> f32 { return fract(sin(dot(at, vec2<f32>(12.9898, 78.233))) * 43758.5453); }
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let pixel = 1.0 / frame.resolution;
    let right = vec2<f32>(pixel.x, 0.0);
    let down = vec2<f32>(0.0, pixel.y);
    var climb = vec2<f32>(sharp(uv + right) - sharp(uv - right), sharp(uv + down) - sharp(uv - down)) * 0.5 * frame.pixel_ratio;
    // A round shoulder is asked at several distances, or its 256 levels would be seen as steps in a mirror.
    for (var step = 1.0; step < 5.0; step += 1.0) {
        let far = 0.4 * step * frame.pixel_ratio;
        climb += vec2<f32>(round(uv + far * right) - round(uv - far * right), round(uv + far * down) - round(uv - far * down)) / (3.2 * step);
    }
    // The face of what is bowed leans away from its middle, and no sheet lies quite flat.
    climb -= vec2<f32>(sample(input5, uv).r - 0.5, sample(input6, uv).r - 0.5) * 2.0 * params.steepest;
    let at = uv * frame.resolution / frame.pixel_ratio;
    climb += params.lie * vec2<f32>(sin(at.x / 47.0 + at.y / 120.0 + 0.6) + sin(at.y / 71.0 - at.x / 190.0), sin(at.y / 53.0 - at.x / 88.0 + 2.0));
    let facing = normalize(vec3<f32>(-climb.x, climb.y, 1.0));
    // A level more or less by chance, so that a long gentle slope is not a flight of steps in a mirror.
    let shaken = (vec3<f32>(chance(at), chance(at + 7.3), 0.5) - 0.5) / 255.0;
    return vec4<f32>(facing * 0.5 + vec3<f32>(0.5) + shaken, 1.0);
}
"""

_SKIN = 1.0          # units from the lowest to the highest that the face of a film could be
_LIE = 0.012         # how much a sheet leans of itself, for none lies flat
_TONE = 0.14         # how much lighter the peaks of a grain are than its middle
_GLOSS = 0.05        # how rough varnish is
_VARNISH = 0.15      # how many units thick it lies: thin, so that a thin stroke is flat between its edges and lights whole
_FILM_INDEX = 2.3    # how much a clear film bends light: that of the zinc sulphide such a foil is coated with
_LAP = 0.35, 0.8     # how much higher and how many times as rough the leaf is where two of them lie, until it is burnished


def sheet(*stamps: Stamp | Iterable[Stamp], stock: Stock = COTTON, width: float | None = None,
          height: float | None = None, density: float = 1.0) -> MaterialThing:
    """What a sheet of ``stock`` is made of once each of ``stamps`` was laid on it, in order, for a plane to wear::

        plane(4.4, 1.1, material=sheet((title, FOIL)))

    A stamp is a die and its finish. The die is a path or a drawing, which
    touches the sheet as far as it is opaque. A :class:`~sigil.elements.Tree`
    may be given a dictionary of finishes instead, each by a colour: every
    mark in that colour, a text, a span, a border or a background, is
    finished so, and the rest is printed as it is, in ink::

        sheet((page, {"#ffd679": FOIL, "#8a8a8a": BLIND_EMBOSS}), stock=LAID)

    The sheet is as large as the largest drawing on it, or as ``width`` and
    ``height`` say. ``density`` is how many pixels a unit is drawn in, on
    top of the frame's: 2 for a sheet seen close to.

    It is a material like any other, so what each property takes is there to
    be read, and :func:`dataclasses.replace` makes a variant of it.
    """
    if not isinstance(stock, Stock):
        raise TypeError(f"'stock' takes a paper, COTTON, SMOOTH or LAID, or a Stock of your own, not {stock!r}")
    if not number("density", density, "how many pixels a unit is drawn in, such as 2") > 0:
        raise ValueError(f"'density' is more than 0 pixels a unit, not {density!r}")
    listed = list(_listed(stamps))
    if width is None or height is None:
        sizes = [_size(die) for die, _ in listed if not isinstance(die, Path)]
        if not sizes:
            raise ValueError(f"{'a path' if listed else 'what nothing is stamped on'} has no sheet round it: say how large that "
                             f"is, sheet(..., width=900, height=590)")
        width = max(size[0] for size in sizes) if width is None else width
        height = max(size[1] for size in sizes) if height is None else height
    wide, high = (number(name, value, "how many units the sheet is, more than 0") for name, value in (("width", width), ("height", height)))
    if not (wide > 0 and high > 0):
        raise ValueError(f"a sheet is more than 0 units each way, not {wide:g} by {high:g}")
    dies = [each for die, finish in listed for each in _dies(die, finish)]
    return _Press(dies, stock, wide, high, density).material()


def _listed(stamps: Iterable) -> Iterable[Stamp]:
    """The stamps given, those in lists among them, each a die and what it is finished in."""
    for each in stamps:
        if isinstance(each, tuple) and len(each) == 2 and isinstance(each[1], (Finish, Mapping)):
            yield each
        elif isinstance(each, Iterable) and not isinstance(each, (str, bytes, Path, tuple, Mapping)):
            yield from _listed(each)
        else:
            raise TypeError(f"a sheet is given stamps, each a die and its finish, such as sheet((title, FOIL)), not {each!r}")


def _size(drawing) -> tuple[float, float]:
    sized = texture(drawing)._size() if isinstance(drawing, Node) else (getattr(drawing, "width", None), getattr(drawing, "height", None))
    if isinstance(drawing, (Element, list)):
        raise TypeError(f"an element is laid out before it is stamped, so a die is the tree it is in: "
                        f"page = Tree(480, 300), page.render([...]), sheet((page, ...)), not {drawing!r}")
    if None in sized:
        raise TypeError(f"a die is a path, a drawing or a tree, not {drawing!r}")
    return float(sized[0]), float(sized[1])


def _dies(die, finish: Finish | Mapping[Color, Finish]) -> list[tuple[Die, dict[Swatch | None, Finish]]]:
    """A die with its finishes by colour. One that is a path and is gilded is three, cut where the leaves lie."""
    if isinstance(die, Path):
        if not isinstance(finish, Finish):
            raise TypeError(_colorless(die))
        if finish.color == OWN:
            raise ValueError("a path has no colours to be printed in: give its finish a color, replace(INK, color='#1c1b18')")
        if finish.leaf is None:
            return [(Outlined(die), {None: finish})]
        ground, leaf, lap = _gilt(finish)
        laid, laps = leaves(die.bounds(), finish.leaf, finish.seed)
        return [(Outlined(die), {None: ground}), (Outlined(paths.intersect(die, laid)), {None: leaf}),
                (Outlined(paths.intersect(die, laps)), {None: lap})]
    if isinstance(finish, Finish):
        return [(Drawn(die, *_size(die)), {None: finish})]
    if not isinstance(die, Tree):
        raise TypeError(_colorless(die))
    finishes: dict[Swatch | None, Finish] = {None: PRINTED}
    for color, each in finish.items():
        found = swatch(color)
        if found is None or not isinstance(each, Finish):
            raise TypeError(f"the finishes of a page are each by a colour, such as {{'#ffd679': FOIL}}, not {{{color!r}: {each!r}}}")
        if found in finishes:
            raise ValueError(f"{color!r} is a colour that a finish is named for already, written otherwise: two finishes "
                             f"of one gold are two golds of the page, a shade apart")
        finishes[found] = each
    return [(Page(die), finishes)]


def _colorless(die) -> str:
    return (f"finishes by colour are of a Tree, whose elements say what colour they are, and {die!r} says none: give it one "
            f"finish, sheet((die, FOIL)), or show it in a tree, canvas(draw), in the colours that are finished")


def _gilt(finish: Finish) -> tuple[Finish, Finish, Finish]:
    """What is laid where a die is gilded by hand: the clay, the leaf, and the leaf where two of them lie."""
    higher, rougher = (0.0 if finish.anisotropy else _LAP[0]), _LAP[1] * finish.roughness
    whole = replace(finish, leaf=None)
    return (replace(CLAY, color=finish.clay, raised=finish.raised, bowed=finish.bowed), whole,
            replace(whole, struck=finish.struck + higher, roughness=rougher))


def _reaching(finish: Finish) -> Paint:
    if finish.color is None:
        return None
    if finish.reach is None:
        return f"rgb(255 0 0 / {covering(finish.color):.4f})"
    return f"rgb({255 * min(finish.reach, 0.99):.2f} 255 0 / {covering(finish.color):.4f})"


class _Plate:
    """One drawing of a sheet: every die filled with what ``read`` says of its finish, over a ground.

    What it drew is kept until a tree among its dies shows another picture,
    and is then drawn anew. A drawing that a tree shows in an ``image`` may
    itself be made of others, by names it has in one frame alone, and what
    holds such a one is not kept.
    """

    def __init__(self, dies: list[tuple[Die, dict]], wide: float, high: float, read: Callable[[Finish], Paint], ground: Color):
        self.width, self.height, self.ground = wide, high, ground
        self.dies = [(die, {key: self._paint_for(finish, read) for key, finish in finishes.items()}) for die, finishes in dies]
        self.trees = [die.tree for die, _ in dies if isinstance(die, Page)]
        self._drawn: Graphics | None = None
        self._pictures: list = []
        self._passing = False

    def _paint_for(self, finish: Finish, read: Callable[[Finish], Paint]) -> Paint:
        """What fills a die, which is a drawing of its own where leaf is laid over clay and the two are filled apart."""
        if finish.leaf is None:
            return read(finish)
        parts = [read(each) for each in _gilt(finish)]
        if parts[0] == parts[1] == parts[2]:
            return parts[0]
        pen, whole = Graphics(self.width, self.height), (0.0, 0.0, self.width, self.height)
        pen.no_stroke()
        for path, paint in zip((Path.rect(*whole), *leaves(whole, finish.leaf, finish.seed)), parts):
            Outlined(path).fill(pen, {None: paint})
        pen._lasting = True
        return pen

    def _paint(self, painter: Painter):
        pictures = [painter.paint(tree) for tree in self.trees]
        if self._drawn is None or self._passing or any(now is not then for now, then in zip(pictures, self._pictures)):
            self._drawn, self._pictures = self._draw(), pictures
            self._passing = not {name for name, *_ in self._drawn._shows}.issuperset(self._drawn.picture.surfaces())
        return self._drawn._paint(painter)

    def _draw(self) -> Graphics:
        pen = Graphics(self.width, self.height)
        pen.no_stroke()
        pen.clear(self.ground)
        for die, paints in self.dies:
            die.fill(pen, paints)
        return pen

    def _wants(self, time: float) -> bool:
        return self._drawn is None or self._passing or any(die.wants(time) for die, _ in self.dies)


class _Press:
    """The drawings of one sheet."""

    def __init__(self, dies: list[tuple[Die, dict]], stock: Stock, wide: float, high: float, density: float):
        self.dies, self.stock, self.wide, self.high, self.density = dies, stock, wide, high, density
        finishes = [finish for _, by_color in dies for finish in by_color.values()]
        self.finishes = finishes
        # Heights and leans are drawn between the least and the most there are, in the 256 levels a drawing has.
        self.range = max([8.0, *(2 * abs(height) for finish in finishes for height in (finish.raised, finish.struck))])
        self.steepest = max([0.3, *(abs(finish.bowed) for finish in finishes)])
        self.grain, self.tooth = stocks.grain(stock, wide, high), stocks.height(stock)
        # Red is how far the film there reaches, and green whether there is one.
        self.films = self.plate(_reaching, "rgb(255 0 0)")

    def plate(self, read: Callable[[Finish], Paint], ground: Color) -> _Plate:
        return _Plate(self.dies, self.wide, self.high, read, ground)

    def worn(self, composed: Node | _Plate) -> Texture:
        return texture(composed, self.wide, self.high, density=self.density)

    def laid(self, read: Callable[[Finish], Paint], ground: Color, tone: float = 0.0) -> Texture:
        """What is seen of the sheet: what sank into it, and over that what was pressed on and only reaches so far."""
        return self.worn(shader(_LAID, self.plate(read, ground),
                                self.plate(lambda finish: read(finish) if finish.reach is None else None, ground),
                                self.grain, self.films, grain=self.tooth, tone=tone))

    def share(self, read: Callable[[Finish], float]) -> Callable[[Finish], Paint]:
        """An amount of what a finish lays on the sheet, as densely as that covers it."""
        return lambda finish: None if finish.color is None else grey(read(finish), covering(finish.color))

    def faces(self, raised: Height, struck: Height, bowed: Height, skin: Callable[[Finish], Paint], *, grain: float) -> Texture:
        """The way a surface faces, from heights and leans that each leave what is there where they say ``None``."""
        def level(read: Height) -> _Plate:
            return self.plate(lambda finish: None if read(finish) is None else grey(0.5 + read(finish) / self.range), grey(0.5))

        def lean(across: int, down: int) -> _Plate:
            def slope(finish: Finish) -> Paint:
                leans = bowed(finish)
                return grey(0.5) if leans == 0 else None if leans is None else leaning(leans, across, down, self.steepest)

            return self.plate(slope, grey(0.5))

        return self.worn(shader(
            _FACING, self.grain, stack(layer(level(raised), blur=0.95)),
            stack(layer(level(struck), blur=0.45)),
            self.plate(lambda finish: grey(finish.pressed) if finish.pressed else None, "black"), self.plate(skin, grey(0.5)),
            lean(1, 0), lean(0, 1),
            grain=grain, range=self.range, skin=_SKIN, steepest=self.steepest, lie=_LIE))

    def material(self) -> MaterialThing:
        rubbed, coated = (any(getattr(finish, name) for finish in self.finishes) for name in ("anisotropy", "clearcoat"))
        thickest = max((finish.film[1] for finish in self.finishes if finish.film), default=0)
        made = {}
        if rubbed:
            made.update(anisotropy=1, anisotropy_texture=self.worn(self.plate(
                lambda finish: None if finish.color is None else along(finish.anisotropy) if finish.anisotropy
                else grey(0, covering(finish.color)), "black")))
        if coated:
            made.update(clearcoat=1, clearcoat_roughness=_GLOSS,
                        clearcoat_texture=self.worn(self.plate(
                            lambda finish: None if finish.color is None else grey(finish.clearcoat), "black")),
                        clearcoat_normal_texture=self.faces(
                            lambda finish: None if finish.color is None else _VARNISH * finish.clearcoat, lambda finish: None,
                            lambda finish: None if finish.color is None else finish.bowed * finish.clearcoat,
                            lambda finish: None, grain=0.0))
        if thickest:
            made.update(iridescence=1, iridescence_ior=_FILM_INDEX, iridescence_thickness=thickest,
                        iridescence_thickness_texture=self.worn(self.plate(
                            lambda finish: None if finish.color is None else wedge(finish.film, thickest) if finish.film
                            else grey(0, covering(finish.color)), "black")))
        return material(
            color_texture=self.laid(lambda finish: finish.color, self.stock.color, tone=_TONE * self.tooth / stocks.height(COTTON)),
            metallic_texture=self.laid(self.share(lambda finish: finish.metallic), "black"),
            roughness_texture=self.laid(self.share(lambda finish: finish.roughness), grey(self.stock.roughness)),
            normal_texture=self.faces(
                lambda finish: finish.raised or None, lambda finish: finish.struck or None,
                lambda finish: finish.bowed if finish.bowed or finish.pressed else None,
                faced, grain=self.tooth),
            **made)
