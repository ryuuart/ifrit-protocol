"""The Rust primitives as the package's modules call them: what the built extension holds, with its types."""

from collections.abc import Callable, Iterable, Sequence
from os import PathLike
from typing import Any, ClassVar, Literal, Protocol, TypeAlias, final

from numpy import float64
from numpy.typing import ArrayLike, NDArray
from typing_extensions import Buffer

from .geometry import Transform

# A name that starts with an underscore here is the stub's own word for a
# type and is not in the module, except where a class holds it.

# A colour: CSS text, or red, green, blue and perhaps alpha from 0 to 1.
_Color: TypeAlias = str | tuple[float, float, float] | tuple[float, float, float, float]
# A surface of the frame by its name, with the width and height it is laid over.
_NamedSurface: TypeAlias = tuple[str, float, float]
_Paint: TypeAlias = _Color | Gradient | Image | Pattern | _NamedSurface
# The six coefficients of an affine transform, in the order of CSS's matrix().
_Transform: TypeAlias = Sequence[float]
# Where the places of a path go: a function of all their x and all their y that answers both.
_Rule: TypeAlias = Callable[[NDArray[float64], NDArray[float64]], tuple[ArrayLike, ArrayLike]]
# A gradient's stop: its colour, and where it stands from 0 to 1.
_Stop: TypeAlias = tuple[_Color, float]
# Top, right, bottom and left, or x, y, width and height.
_Four: TypeAlias = tuple[float, float, float, float]
# A corner's radius, or its radii across and down.
_Corner: TypeAlias = float | tuple[float, float]
_Source: TypeAlias = (
    Picture | tuple[Picture, float, float] | Image | Texture | World
    | tuple[Node, float, float] | tuple[Node, float, float, float]
)
# A pass at a crossing: the path it is on, how far along, the same as a share of the path, its patch and its area.
_Pass: TypeAlias = tuple[int, float, float, Path, Path]
# A crossing: its index, its point, its two passes, whether the first goes over, and its turn to be drawn again.
_Crossing: TypeAlias = tuple[int, tuple[float, float], _Pass, _Pass, bool, int]

# What a paragraph can be set into: a Flow, or an object of an author's with
# these two. One that has a page_top(top) as well is asked it too.
class _Flowing(Protocol):
    @property
    def width(self) -> float: ...
    def band(self, top: float, height: float, /) -> Sequence[tuple[float, float]] | None: ...

def parse_color(text: str) -> tuple[float, float, float, float]:
    """Reads CSS colour text into straight red, green, blue and alpha."""

def parse_duration(text: str) -> float:
    """Reads a CSS time such as `300ms` or `1.5s` into seconds."""

def set_reporter(reporter: Callable[[str, str], object] | None = None) -> None:
    """Routes what the primitives report to `reporter(source, message)`, or back
    to standard error when given `None`.
    """

def check_declaration(property: str, value: str) -> None:
    """Checks one CSS declaration with the parser that cascades a page's styles.
    Raises too when the page engine cannot be loaded.
    """

def has_page_engine() -> bool:
    """Whether the page engine library can be found and loaded."""

def set_page_engine_directory(directory: str | PathLike[str]) -> None:
    """Names a directory the page engine library may be found in, after the
    file `SIGIL_PAGE_ENGINE` names.
    """

def check_paint(value: _Paint) -> None:
    """Refuses what a picture cannot be painted with, as recording a fill with
    it would.
    """

def compare_images(reference: Image, candidate: Image) -> dict[str, Any]:
    """Compares a candidate image with a reference, pixel by pixel, sorted by
    the kind of pixel a difference lands on: `clear` where the reference is
    empty, `graze` on edges both images agree are edges, `content`
    everywhere else. Each bucket reports `pixels`, `differing`, `max` and
    `mean`.
    """

def render_cpu(picture: Picture, width: float, height: float, pixel_ratio: float = 1.0,
               background: _Color | None = None, reference: bool = True,
               region: tuple[float, float, float, float] | None = None) -> Image:
    """Rasterises a picture on the CPU, at `pixel_ratio` pixels a unit. With
    `reference` the result is the same bytes on every machine, which is what
    a plate is compared against; without it the machine's vector
    instructions and cores are used. `region`, a left, a top, a width and a
    height in units, is the part of it to draw, or `None` for all of it.
    """

def part_of(region: tuple[float, float, float, float], width: float, height: float, scale: float) -> tuple[int, int, int, int]:
    """The pixels a region of a frame `width` by `height` units is, at `scale`
    pixels a unit: how many of the frame's are left of it and above it, and how
    many it has across and down.
    """

def scale_for_width(left: float, across: float, pixels: int) -> float:
    """How many pixels a unit makes a region from `left` on and `across` units
    wide `pixels` pixels wide.
    """

def check_brush(brush: object) -> None:
    """Refuses a brush no dab can be laid by, naming the setting."""

def lay_dabs(path: Path, brush: object, hand: Sequence[Buffer], seed: int,
             part: tuple[float, float]) -> tuple[bytes, bytes, bytes, bytes]:
    """The dabs `brush` lays along `path`, each list as the bytes of 64-bit
    floats: `(x, y)` a dab, a turn in radians, `(across, down)` and an
    opacity. `brush` is a `sigil.brush.Brush`, read by its attributes, and
    `hand` is what was observed along the path, as buffers of 64-bit floats:
    the pressure, speed, tilt, azimuth, twist and time, and the distances
    they stand at. An empty one was not observed.
    """

def hatch_path(region: Path, spacing: Sequence[float], angle: float, jitter: float, seed: int, even_odd: bool) -> Path:
    """Lines side by side cut to what `region` fills, each a subpath: `spacing`
    apart, or standing across the region by several of them, running at
    `angle` radians, with each end moved aside by as much as `jitter` of the
    spacing.
    """

def ribbon_path(path: Path, width: Sequence[float], width_by: Sequence[object], hand: Sequence[Buffer],
                part: tuple[float, float]) -> Path:
    """The outline of a band along `path`, `width` wide, or as wide along it as
    several of them say, times what each of `width_by` answers. `hand` is
    what was observed along the path, as `lay_dabs` takes it.
    """

def combine_paths(operation: str, paths: Sequence[tuple[Path, bool]]) -> Path:
    """The path round what `operation` keeps of the areas `paths` fill, each
    read by the even-odd rule where the flag beside it says so.
    """

def offset_path(path: Path, distance: float, even_odd: bool, linejoin: str, miterlimit: float) -> Path:
    """The path round the area `path` fills, its edge moved outward by `distance`."""

def displace_path(path: Path, across: Sequence[float]) -> Path:
    """`path` moved to its left by `across`, spread evenly along all of it."""

def path_crossings(
    paths: Sequence[Path], width: Sequence[float], rule: Callable[[_Crossing], bool] | None = None,
) -> list[_Crossing]:
    """Every place `paths` cross, by the first of the two and then along it.
    `rule` is called with each, decided as paths go that pass over and under
    in turn, and answers whether the first of its passes goes over; `None`
    leaves them so.
    """

def hyphenate(text: str, lang: str = "en-us") -> str:
    """`text` with a soft hyphen wherever the rules of `lang` let a word
    break.
    """

@final
class Device:
    """The graphics device, with what draws on it: the rasteriser that turns
    pictures into textures and the compositor that makes a frame of them.
    """
    def __new__(cls) -> Device: ...
    @property
    def adapter(self) -> str:
        """The adapter's name and the graphics API it is driven through."""

    def check(self, node: Node) -> None:
        """Compiles a shader pass without drawing; raises with the device's own
        words when it refuses the pass.
        """

    def forget(self, stream: int) -> None:
        """Forgets a stream of frames: what its compositions kept for the
        frame after, and the pictures its names were last drawn from.
        """

    def _kept(self) -> dict[str, int]:
        """How many textures the device keeps between frames, by what they
        hold: `images`, the images uploaded as a frame's sources;
        `images in pictures`, those the pictures it rasterised show;
        `frames`, the textures finished frames are drawn into; and
        `surfaces`, the surfaces kept for the frames after while what they
        were made from stands, several of them in one texture where they
        are small. What is kept is read here to be counted, not used.
        """

    def render(self, node: Node, sources: dict[str, _Source], width: float, height: float, scale: float = 1.0,
               time: float = 0.0, stream: int = 0,
               region: tuple[float, float, float, float] | None = None) -> Texture:
        """Renders one frame on the device and returns it as the texture it
        was drawn into. Nothing is read back until the frame's pixels are
        asked for. It returns once the device is done with the frame before,
        or at once where it is, so whoever renders frame after frame goes at
        the pace the device can keep; other threads run while it waits. A
        frame that is refused is waited for so too, before the refusal is
        raised.

        `sources` maps each name the frame reads to what it stands for: a
        `Picture`, rasterised into a texture the size of the composition
        that reads it, at that composition's pixels a unit; `(picture,
        width, height)`, a picture with a size of its own in units,
        rasterised at the pixels a unit of whatever reads it into a texture
        that size, its pixels rounded up; an `Image`,
        uploaded once; a `Texture` on this device, read where it is; a
        `World` readied with a scene, rendered at its own size into a
        texture of the frame's; or `(node, width, height)`, a
        composition made at that size in units, as fine as whatever reads
        it, which compositions, pictures and worlds alike read as a
        texture, with a fourth number where it is that many times finer
        than its reader. Everything is made on the device in the order it
        is read. The frame is `width` by `height` units, so
        `width * scale` pixels across, and a length in a composition is in
        units too.

        `stream` says which run of frames this one belongs to: a composition
        that reads the previous frame reads the last one rendered on the
        same stream.

        `region` is the left, the top, the width and the height in units of
        the part of the frame to render, or `None` for all of it. The texture
        is then as large as the part, and has the pixels the whole frame has
        there.
        """

@final
class Node:
    """How textures combine into a frame: a comparable description."""
    @staticmethod
    def source(name: str) -> Node:
        """A texture the frame supplies under this name."""

    @staticmethod
    def solid(value: _Color) -> Node:
        """The whole frame in one colour."""

    @staticmethod
    def stack(layers: Sequence[tuple[Node, float, str, _Transform | None]]) -> Node:
        """Layers drawn bottom to top; each is `(node, opacity, blend,
        transform)` with the blend one of normal, plus-lighter, multiply or
        screen
        and the transform six coefficients or `None`.
        """

    @staticmethod
    def shader(wgsl: str, inputs: Sequence[Node],
               uniforms: Sequence[tuple[str, float | Sequence[float] | Sequence[Sequence[float]]]]) -> Node:
        """A WGSL fragment pass over `inputs`. Each uniform is `(name, value)`
        with the value a number, two, three or four numbers, or a sequence
        of rows of one to four numbers.
        """

    @staticmethod
    def previous() -> Node:
        """The finished frame before this one."""

    def blurred(self, std_deviation: float) -> Node:
        """This node under a Gaussian blur of `std_deviation` units."""

    def sources(self) -> list[str]:
        """The names of the sources this node reads."""

    def __eq__(self, other: object, /) -> bool: ...
    __hash__: ClassVar[None]  # type: ignore[assignment]

@final
class Texture:
    """A picture that is a texture on the graphics device: a finished frame,
    or one brought onto the device from outside.

    A finished frame is what a host is handed: one that shows textures
    takes it as it is, and one that wants pixels asks for them, which
    reads the texture back once however many ask. The texture is that
    frame's for as long as the frame is held; the device draws the next
    frame into another.

    A frame takes one as a source too, and reads it where it is.
    """
    @property
    def width(self) -> int:
        """How many pixels across."""

    @property
    def height(self) -> int:
        """How many pixels down."""

    def image(self) -> Image:
        """The texture's pixels, read back from the device the first time they
        are asked for.
        """

@final
class Tree:
    """What is painted for each element of a tree, kept from one paint to the
    next. Elements are the numbers the tree hands out.
    """
    # The parts of an element, in the order they are drawn. Several are given added together.
    CUT: ClassVar[int]
    BOX: ClassVar[int]
    CONTENT: ClassVar[int]
    STEPS: ClassVar[int]
    OVER: ClassVar[int]
    EFFECT: ClassVar[int]
    def __new__(cls) -> Tree: ...
    def __len__(self) -> int: ...
    def mount(self, parent: int | None = None) -> int:
        """Adds an element that draws nothing, the last of those `parent` holds,
        or the root of a tree that has none.
        """

    def order(self, node: int, children: Sequence[int]) -> None:
        """States the whole of what an element holds, in order. One that another
        element held goes over to this one. None that this one held may be
        left out: let go of it first.
        """

    def release(self, nodes: Sequence[int]) -> None:
        """Lets go of elements, each with all it holds."""

    def draws(self, draws: Sequence[tuple[int, int, int, bool]]) -> None:
        """Says what is drawn for elements, each as `(node, parts, always,
        paints_children)`: the parts it draws, those of them asked for at
        every paint, and whether its steps paint what it holds.
        """

    def place(self, placings: Sequence[tuple[int, _Transform, float, float, str, float, bool]]) -> None:
        """Says where and how elements are laid down in what holds them, each as
        `(node, transform, depth, opacity, blend, blur, hidden)`. One given
        the placing it has changes nothing.
        """

    def mark(self, marks: Sequence[tuple[int, int]]) -> None:
        """Marks parts that would now be drawn otherwise, each element as
        `(node, parts)`. One made while the tree is painted is of the next
        paint.
        """

    def asks(self, within: int | None = None, itself: bool = False) -> list[tuple[int, int]]:
        """The parts to draw, as `(node, part)` in the order they are painted,
        in the whole tree or in what the element `within` holds, and with
        `itself` in that element too.
        """

    def every(self, within: int, itself: bool = False) -> list[tuple[int, int]]:
        """Every part of what the element `within` holds, and with `itself` of
        that element too, good or not, for a reading of the tree with any of
        them drawn otherwise.
        """

    def drawn(self, drawings: Sequence[tuple[int, int, Picture, bool]]) -> None:
        """Takes parts that were drawn, each as `(node, part, picture,
        volatile)` with the picture drawn from the element's own corner, and
        whether something was read in drawing it that the tree is not told
        the changes of, so that it is asked for at every paint. The whole
        batch is taken or none of it.
        """

    def cut(self, node: int, edge: Path) -> None:
        """Takes the edge what an element holds is cut to, from its own corner."""

    def picture(self) -> Picture:
        """The whole tree as it stands on the surface, which ends the paint."""

    def picture_with(self, pictures: Sequence[tuple[int, Picture]]) -> Picture:
        """The whole as `picture` last answered it, with other pictures in place
        of what some elements and all they hold draw, each as `(node,
        picture)` from the element's own corner. Nothing of it is kept.
        """

    def inside(self, node: int, drawn: Sequence[tuple[int, int, Picture]] | None = None) -> Picture:
        """All an element and what it holds draw, from its own corner: what an
        effect of it is made of. `drawn` gives parts, each as `(node, part,
        picture)`, that stand in place of the kept ones for this reading.
        """

    def whole_of(self, node: int, drawn: Sequence[tuple[int, int, Picture]] | None = None) -> Picture:
        """What is laid down for an element, from its own corner: all that it and
        what it holds draw, or what its effect makes of that. `drawn` is as
        for `inside`.
        """

    def part(self, node: int, number: int) -> Picture | None:
        """What was last handed over for a part of an element, or `None`."""

    def children(self, node: int, drawn: Sequence[tuple[int, int, Picture]] | None = None) -> Picture:
        """What an element holds, cut as the element cuts it, from its own
        corner: what steps that paint it lay down. `drawn` is as for
        `inside`.
        """

    def beneath(
        self,
        node: int,
        within: int | None = None,
        drawn: Sequence[tuple[int, int, Picture]] | None = None,
        over: Picture | None = None,
    ) -> Picture:
        """All that is painted before an element, every layer it stands in
        closed: of the whole surface, or of the element `within`, from that
        one's corner. `drawn` is as for `inside`, and `over` is what the
        element itself drew so far, painted over the rest.
        """

    def placement(self, node: int, within: int | None = None) -> tuple[float, float, float, float, float, float]:
        """The transform an element is drawn under on the surface, or from the
        corner of the element `within`.
        """

    def changes(self, nodes: Sequence[int]) -> list[tuple[int, int]]:
        """The numbers of the paints in which what each of some elements draws,
        and its placing, were last another, as `(drawing, placing)`.
        """

    @property
    def paint(self) -> int:
        """The number of the paint to come, or under way."""

    def counts(self) -> dict[str, int]:
        """What the tree did since it was made: how many parts it asked for, how
        many came out unchanged, how many lists it wrote, how many elements
        it kept in them and how many it visited.
        """

@final
class Boxes:
    """A tree of boxes laid out by Taffy, and the texts in them. Boxes are the
    numbers the tree hands out.
    """
    def __new__(cls) -> Boxes: ...
    def __len__(self) -> int: ...
    def create(self) -> int: ...
    def remove(self, node: int) -> None: ...
    def set_children(self, parent: int, children: Sequence[int]) -> None: ...
    def give(self, styles: Sequence[tuple[Sequence[int], Sequence[tuple[str, str]]]]) -> None:
        """Gives boxes their styles, all in one call: each is the boxes that take
        it and what it states, as names and CSS text, which is all that those
        boxes then have. One that is refused leaves every box as it was.
        """

    def set(self, node: int, name: str, value: str) -> None:
        """Sets one property of a box's style from CSS text, and leaves the rest."""

    def set_content(self, node: int, content: int | None = None) -> None:
        """Names the content `measure` is asked about for a box, or takes it back."""

    def set_texts(self, texts: Sequence[tuple[int, Paragraph | None]], fonts: Fonts) -> None:
        """Has each content that is given a paragraph measured as that text,
        set in `fonts`, with no call of `measure`; one given `None` is
        `measure`'s to answer again. The boxes keep the sizes they were
        told until they are marked.
        """

    def mark(self, node: int) -> None:
        """Says that what a box's content measures has changed."""

    def compute(
        self,
        root: int,
        width: float | None = None,
        height: float | None = None,
        measure: Callable[[int, float | None, float | None, float, float], tuple[float, float]] | None = None,
    ) -> tuple[list[tuple[int, tuple[_Four, _Four, _Four]]], list[tuple[int, float]]]:
        """Lays out `root` and everything under it, and answers every box in it
        whose place is not the one the last answer gave it, or that no
        answer gave one, as `(box, place)`, a box before what it holds; and
        beside them every content whose text was laid out in lines of
        another length than the last answer said, as `(content, length)`,
        the length being the width of the room it was laid out in, or for
        vertical text the height, before the leaf's edges are rounded.

        `measure(content, known_width, known_height, width, height)` returns
        the `(width, height)` of the content of a leaf that was given no
        text. A known length is one already decided for the content, inside
        the leaf's padding and border, or `None`; the room along an axis is
        a length, zero for the least the content can take, or infinity for
        all it wants. The last call for a leaf a layout lays out knows both lengths: the room the
        content is laid out in, before the leaf's edges are rounded.
        When `measure` raises, nothing is answered, and the next answer holds
        what this layout changed too. Every content Taffy asks about after
        that is given no size, and Taffy keeps that until its box is marked,
        so a caller marks the boxes whose content is measured, and gives
        their texts again, before it lays them out again.
        """

    def placed(self, node: int) -> tuple[_Four, _Four, _Four]:
        """Where the last layout put a box."""

    @staticmethod
    def properties() -> list[str]:
        """The properties `give` and `set` take."""

@final
class Page:
    """A document styled by CSS. Nodes are the numbers the page hands out."""
    def __new__(cls, width: int, height: int) -> Page: ...
    @staticmethod
    def from_html(html: str, width: int, height: int) -> Page:
        """A page parsed from HTML. Raises when the page engine cannot be loaded."""

    @property
    def size(self) -> tuple[int, int]: ...
    def resize(self, width: int, height: int) -> None: ...
    def root(self) -> int: ...
    def create_element(self, tag: str) -> int: ...
    def create_text(self, text: str) -> int: ...
    def append(self, parent: int, child: int) -> None: ...
    def insert_before(self, sibling: int, node: int) -> None: ...
    def remove(self, node: int) -> None: ...
    def set_text(self, node: int, text: str) -> None: ...
    def set_attribute(self, node: int, name: str, value: str) -> None: ...
    def remove_attribute(self, node: int, name: str) -> None: ...
    def set_style(self, node: int, property: str, value: str) -> None: ...
    def remove_style(self, node: int, property: str) -> None: ...
    def set_inner_html(self, node: int, html: str) -> None: ...
    def add_stylesheet(self, css: str) -> int: ...
    def set_canvas(self, node: int, picture: Picture) -> None: ...
    def query(self, selector: str) -> int | None: ...
    def query_all(self, selector: str) -> list[int]: ...
    def update(self, time: float) -> None:
        """Resolves styles and layout as of `time`, in seconds on the caller's clock."""

    def is_animating(self) -> bool: ...
    def bounds(self, node: int) -> tuple[float, float, float, float] | None:
        """An element's border box as `(x, y, width, height)`."""

    def style(self, node: int, property: str) -> str:
        """The value a property resolved to on an element, as CSS text."""

    def paint(self) -> Picture:
        """The page as a picture, as of the last `update`."""

@final
class Gradient:
    """A colour that changes across a shape.

    `spread_method` says what lies before the first stop and past the last,
    in the words SVG gives a gradient's `spreadMethod`: `pad` carries the end
    colours on, `repeat` begins the colours again and `reflect` runs them
    back and forth.
    """
    @staticmethod
    def linear(x0: float, y0: float, x1: float, y1: float, stops: Sequence[_Stop], *,
               spread_method: str = "pad") -> Gradient:
        """Colours along the line from `(x0, y0)` to `(x1, y1)`. Each stop is
        `(colour, offset)` with the offset from 0 to 1.
        """

    @staticmethod
    def radial(x: float, y: float, radius: float, stops: Sequence[_Stop], *,
               focus: tuple[float, float] | None = None, spread_method: str = "pad") -> Gradient:
        """Colours outward from a centre to a radius. `focus` is the point the
        first colour stands at, the centre when it is not said: the circle
        the last colour is reached at stays where it is, as with the `fx` and
        `fy` of SVG. From a focus outside the circle the colours fill the
        cone from it to the circle and nothing beside that.
        """

    @staticmethod
    def conic(x: float, y: float, start: float, end: float, stops: Sequence[_Stop], *,
              spread_method: str = "pad") -> Gradient:
        """Colours around a centre from the angle `start` to `end`, in radians
        clockwise from the x axis, as a canvas's conic gradient counts them.
        The two may be said in any turn, so a whole one from any angle is
        `start` and `start + tau`, and an `end` before `start` runs the
        colours the other way. The rest of the turn is the last colour, but
        where the sweep lies between 0 and a whole turn each end's colour is
        carried on to the x axis.
        """

    def __eq__(self, other: object, /) -> bool: ...
    __hash__: ClassVar[None]  # type: ignore[assignment]

@final
class Image:
    """Pixels: straight-alpha RGBA, eight bits a channel, rows from the top."""
    @staticmethod
    def from_rgba8(width: int, height: int, data: Buffer | Sequence[int]) -> Image:
        """An image from its pixels, `width * height * 4` bytes. Anything that
        holds bytes as a buffer (`bytes`, a `bytearray`, a `memoryview`, an
        `array.array` of bytes, an array of NumPy's) is copied whole; any
        other sequence of numbers is read one at a time.
        """

    @staticmethod
    def from_png(data: bytes) -> Image: ...
    @property
    def width(self) -> int: ...
    @property
    def height(self) -> int: ...
    def rgba8(self) -> bytes: ...
    def to_png(self) -> bytes:
        """The image as PNG bytes. Other threads run while it is encoded."""

    def pattern(self, spread_method: str = "repeat", *, image_rendering: str = "auto") -> Pattern:
        """The image as a paint that goes on past its own edge: `repeat` lays it
        again and again, `reflect` turns every other one over, and `pad`
        carries its edge on, as an image given as a paint itself does.
        `image_rendering` is `auto` to mix neighbouring pixels where the
        image is drawn at another size, or `pixelated` to show the nearest.
        """

    def pixel(self, x: int, y: int) -> tuple[int, int, int, int]: ...
    def __eq__(self, other: object, /) -> bool: ...
    __hash__: ClassVar[None]  # type: ignore[assignment]

@final
class Path:
    """An outline: straight and curved segments, open or closed."""
    def __new__(cls) -> Path: ...
    @staticmethod
    def rect(x: float, y: float, width: float, height: float) -> Path: ...
    @staticmethod
    def rounded_rect(x: float, y: float, width: float, height: float,
                     corner_radius: float | tuple[_Corner, _Corner, _Corner, _Corner]) -> Path:
        """A rectangle with rounded corners. `corner_radius` is one radius
        for every corner, or four in the order top left, top right, bottom
        right, bottom left, each a number or `(across, down)` for a corner
        that is a quarter of an ellipse. Radii too large for the rectangle
        are all scaled down together until the two on every side fit it, as
        CSS scales a box's corners; radii that fit are drawn as given. However
        large a radius is, an infinite one too, it is scaled down so; one
        that is not a number is refused.
        """

    @staticmethod
    def circle(x: float, y: float, radius: float) -> Path: ...
    @staticmethod
    def ellipse(x: float, y: float, radius_x: float, radius_y: float) -> Path: ...
    @staticmethod
    def line(x0: float, y0: float, x1: float, y1: float) -> Path: ...
    @staticmethod
    def lines(ends: Buffer | Iterable[Iterable[float]] | Iterable[Iterable[Iterable[float]]]) -> Path:
        """Separate lines, each a subpath of its own, from an array of their
        ends: a row `(x0, y0, x1, y1)` for each line, or two points for each.
        An array of numbers is read whole.
        """

    @staticmethod
    def polygon(points: Buffer | Iterable[Iterable[float]], closed: bool = True) -> Path:
        """The straight sides between `points`, one after another, and with
        `closed` the one back to the first. The points are any run of pairs
        `(x, y)`, or an array of shape `(n, 2)`, which is read whole.
        """

    @staticmethod
    def polygons(polygons: Buffer | Iterable[Buffer | Iterable[Iterable[float]]], closed: bool = True) -> Path:
        """Many polygons, each a subpath of its own as `polygon` makes one, from
        an array of shape `(n, corners, 2)`, which is read whole, or from a
        run of polygons that need not have as many corners as one another.
        """

    @staticmethod
    def from_svg(data: str) -> Path:
        """A path from the `d` attribute of an SVG `<path>`."""

    def to_svg(self) -> str: ...
    def move_to(self, x: float, y: float) -> None: ...
    def line_to(self, x: float, y: float) -> None: ...
    def quadratic_curve_to(self, cx: float, cy: float, x: float, y: float) -> None: ...
    def bezier_curve_to(self, c1x: float, c1y: float, c2x: float, c2y: float, x: float, y: float) -> None: ...
    def close(self) -> None: ...
    def bounds(self) -> tuple[float, float, float, float]:
        """The path's bounding box as `(x, y, width, height)`."""

    def transformed(self, transform: Transform | _Transform | _Rule, *, step: float | None = None) -> Path:
        """The path moved by `transform`: a `sigil.Transform`, or the six
        numbers of one, or a function that says where each place of the page
        goes::

            outline.transformed(lambda x, y: (x + 8 * numpy.sin(y / 20), y))

        The function is called once, with two arrays of NumPy's, all the x
        and all the y of the places the path is written with, and answers two
        as long, or one number for all of either. The sides and curves of the
        path are cut first into pieces no longer than `step`, a 64th of the
        larger side of its bounds until given, so a straight side bends, in
        short lines. A curve stays one, its control points moved as its ends
        are, and a closed path stays closed.
        """

    def reversed(self) -> Path:
        """The path with every subpath run the other way round. Under the
        non-zero rule a subpath run against the one that holds it is a hole
        in it.
        """

    def extend(self, other: Path) -> None:
        """Adds the subpaths of `other` after this path's own."""

    def segments(self) -> list[tuple[str, tuple[float, ...]]]:
        """The path's segments as SVG writes them, each the letter of its
        command and the numbers after it: `("M", (x, y))`, `("L", (x, y))`,
        `("Q", (cx, cy, x, y))`, `("C", (c1x, c1y, c2x, c2y, x, y))` and
        `("Z", ())`, in absolute coordinates.
        """

    def subpaths(self) -> list[Path]:
        """The path's subpaths, each as a path of its own."""

    def is_closed(self) -> bool:
        """Whether every subpath is closed. A path with none is not."""

    def points(self, tolerance: float = 0.1) -> list[tuple[float, float]]:
        """The points of the straight lines that stand for the path, no further
        from its curves than about `tolerance` units, or than rounding tells
        them from the curve where that is further, every subpath's after
        the one before. A closed subpath does not say the point it began at
        again, so `polygon(path.points(), path.is_closed())` is one subpath
        drawn in straight lines.
        """

    def length(self) -> float:
        """The length of the path, every subpath end to end."""

    def area(self) -> float:
        """The area the path encloses, every subpath taken as closed. It is
        positive for a path that runs the way `rect` does and negative for
        one that runs against it, so its sign says which way round a path
        was drawn; a hole counts against the subpath that holds it.
        """

    def point_at_length(self, distance: float) -> tuple[float, float, float]:
        """The point `distance` along the path and the direction the path is
        heading there, as `(x, y, angle)` with the angle in radians, where
        SVG's `getPointAtLength` answers the point alone. A distance before
        the start or past the end is held at that end. Where a segment goes
        nowhere the heading is that of the nearest that does, and 0 on a path
        that goes nowhere at all.
        """

    def contains(self, x: float, y: float, fill_rule: str = "nonzero") -> bool:
        """Whether `(x, y)` is in the area the path fills, as a canvas's
        `isPointInPath` says: by the `nonzero` rule or the `evenodd`, with
        each subpath left open closed by a line, and on the edge too.
        """

    def nearest(self, x: float, y: float) -> tuple[float, float, float, float]:
        """The place on the path nearest to `(x, y)`, as `(x, y, distance,
        gap)`: how far along the path it is, as `point_at_length` counts it,
        and how far from the point given.
        """

    def __eq__(self, other: object, /) -> bool: ...
    __hash__: ClassVar[None]  # type: ignore[assignment]

@final
class Pattern:
    """An image as a paint that says what it does past its own edge and how it
    is sampled, made by `Image.pattern`.
    """
    def __eq__(self, other: object, /) -> bool: ...
    __hash__: ClassVar[None]  # type: ignore[assignment]

@final
class Picture:
    """A drawing recorded as a list of operations."""
    def __new__(cls) -> Picture: ...
    def __len__(self) -> int: ...
    def fill(self, path: Path, paint: _Paint, transform: _Transform | None = None, even_odd: bool = False,
             paint_transform: _Transform | None = None) -> None: ...
    def stroke(self, path: Path, paint: _Paint, width: float = 1.0, transform: _Transform | None = None,
               linecap: str = "butt", linejoin: str = "miter", miterlimit: float = 4.0,
               dasharray: Sequence[float] | None = None, dashoffset: float = 0.0,
               paint_transform: _Transform | None = None) -> None: ...
    def image(self, image: Image, transform: _Transform | None = None, opacity: float = 1.0,
              source_rect: Sequence[float] | None = None, image_rendering: str = "auto") -> None:
        """An image with its top-left corner on the origin, one pixel a unit,
        or the part of it inside `source_rect`, `(x, y, width, height)` in
        its pixels, with that rectangle's top-left corner there.
        """

    def instances(self, mark: Picture, places: Buffer, transform: _Transform | None = None,
                  fills: Buffer | None = None, strokes: Buffer | None = None, opacities: Buffer | None = None,
                  tints: Buffer | None = None, even_strokes: bool = False, blend_mode: str = "normal") -> None:
        """`mark` drawn at many places as one operation. `places` is a buffer
        of 64-bit numbers, six a place, the coefficients of the transform
        from the mark's units to those `transform` places. `fills` and
        `strokes` are buffers of 32-bit numbers, four a place: the colour
        what the mark fills, or strokes, has there in place of its own.
        `opacities`, one 32-bit number a place, multiply those of its images,
        and `tints`, laid out as `fills` is, all the colours it paints.
        With `even_strokes` a place moves the outline of a stroke and leaves
        its width and its paint as they are where the mark is placed.
        `blend_mode` is how each mark meets what is beneath it, the marks
        before it among that, by a name `push` takes.
        """

    def surface(self, name: str, width: float, height: float, transform: _Transform | None = None,
                opacity: float = 1.0) -> None:
        """The texture a device is handed under `name`, laid over the rectangle
        from the origin to `(width, height)`.
        """

    def lay_paints(self, first: int, transform: _Transform | None = None) -> None:
        """Lays the paint of every operation from the one numbered `first` on in
        the coordinates `transform` places, whatever transform each is drawn
        under, so that one gradient runs through them all as it runs through
        a shape drawn there. A mark of many places keeps its own.
        """

    def surfaces(self) -> list[str]:
        """The names of the surfaces this picture shows, each once, in the
        order they are first shown.
        """

    def rename_surfaces(self, names: dict[str, str]) -> None:
        """Gives each surface named by a key of `names` the name it maps to."""

    def blurred_rect(self, x: float, y: float, width: float, height: float, corner_radius: float,
                     std_deviation: float, color: _Color, transform: _Transform | None = None,
                     within: Path | None = None, inverted: bool = False) -> None:
        """A rounded rectangle blurred in closed form: a soft shadow with no
        offscreen pass. `within` is an outline the shadow is confined to,
        filled by the non-zero rule. With `inverted` the shadow is everything
        but the rectangle, falling off inwards, as a shadow cast into a box
        is; it needs `within` to bound it.
        """

    def push(self, clip: Path | None = None, transform: _Transform | None = None, opacity: float = 1.0,
             blend_mode: str = "normal", blur: float | None = None,
             shadow: tuple[float, float, float, _Color] | None = None, even_odd: bool = False) -> None:
        """Opens a layer: what is drawn until the matching `pop` is drawn apart
        and composited as one. `blur` is the standard deviation of a Gaussian,
        and `shadow` is `(x, y, blur, colour)` as CSS writes a shadow, whose
        blur is twice that deviation. The clip is filled by the non-zero
        rule, or with `even_odd` by that one.
        """

    def pop(self) -> None: ...
    def append(self, other: Picture, transform: _Transform | None = None) -> None:
        """Records another picture inside this one, under `transform`."""

    def ink_bounds(self) -> tuple[float, float, float, float] | None:
        """A rectangle `(x, y, width, height)` in the picture's units
        outside which drawing it changes no pixel, at any scale, or `None`
        when it changes none. It may be larger than the ink, never smaller.
        Where the picture can change pixels without bound the width and the
        height are infinite, and all of that way is within it whatever `x`
        and `y` are. Worked out once, and kept until the picture changes.
        """

    def alone(self, scale: float) -> tuple[int, int, int, int, int, float] | None:
        """What the picture drawn alone into a texture is, at `scale` pixels a
        unit: the pixels it covers from its origin, `(left, top, right,
        bottom)`, what the texture's corner is a multiple of on the frame,
        and what drawing the picture costs in glyphs, as one row of six.
        `None` when a texture of it cannot stand for it.
        """

    def with_surfaces(self, pictures: dict[str, Picture]) -> Picture:
        """This picture with each surface named in `pictures` drawn from the
        picture it maps to instead, under the surface's transform and
        opacity, whole. A surface used as a paint is left as it is.
        """

    def transcript(self) -> str:
        """The picture as text, one line an operation."""

    def copy(self) -> Picture: ...
    def __eq__(self, other: object, /) -> bool: ...
    __hash__: ClassVar[None]  # type: ignore[assignment]

@final
class Syphon:
    """A publication through Syphon: frames offered, as textures, to every
    program on this Mac that reads Syphon.
    """
    def __new__(cls, device: Device, name: str) -> Syphon: ...
    @property
    def name(self) -> str:
        """The name the publication is offered under."""

    @property
    def identity(self) -> str:
        """What tells this publication from every other, for a reader in
        another program to find it by.
        """

    @property
    def has_clients(self) -> bool:
        """Whether any program is reading the publication now."""

    def publish(self, frame: Texture) -> None:
        """Publishes a finished frame as it stands on the device."""

    @staticmethod
    def available() -> bool:
        """Whether Syphon is on this machine: whether frames can be shared
        with other programs as textures at all.
        """

    @staticmethod
    def turn() -> None:
        """Lets what other programs have said reach this one. A program
        started after a publication finds it only if the publisher's main
        thread calls this from time to time, and a program hears of
        another's publication the same way.
        """

@final
class SyphonReader:
    """A reader of a publication through Syphon: another program's newest
    frame, kept as a texture on the graphics device.
    """
    def __new__(cls, device: Device, name: str, application: str) -> SyphonReader: ...
    def read(self) -> Texture | None:
        """Brings the reader up to the publication's newest frame and gives
        it: a texture whose top row is the picture's top, the same one for
        as long as no newer frame has come, or `None` while the
        publication is not there or has published nothing.

        Called on the main thread, which is also how a program with no
        window hears of a publication that started after it.
        """

    @property
    def publication(self) -> tuple[str, str] | None:
        """The publication frames arrive from, as its name and the name of
        the program that offers it, or `None` while none stands.
        """

    @staticmethod
    def publications() -> list[tuple[str, str]]:
        """Every publication this program has heard of, each as its name and
        the name of the program that offers it. A program hears of them on
        its main thread's run loop, which `Syphon.turn()` turns; where
        there is no Syphon there are none.
        """

@final
class Video:
    """An open video file, whose frames are textures on the graphics device.

    Any thread may ask it anything: what the file is stands from the start,
    and one that asks for a frame while another waits for one comes after it.
    """
    def __new__(cls, device: Device, path: str | PathLike[str]) -> Video: ...
    @property
    def width(self) -> int:
        """How many pixels across it is shown at."""

    @property
    def height(self) -> int:
        """How many pixels down it is shown at."""

    @property
    def duration(self) -> float:
        """How long it is, in seconds."""

    @property
    def frame_rate(self) -> float:
        """How many frames it has a second, and the mean of that where they
        are not evenly spaced.
        """

    def set_looping(self, looping: bool) -> None:
        """Whether the start of the file is read ahead when its end is near."""

    def frame(self, turn: int, time: float, wait: bool) -> tuple[Texture | None, bool]:
        """The frame at `time`, in seconds on the file's timeline. Told to
        `wait` it is that frame exactly. Otherwise nothing is waited for:
        it is the newest decoded toward that time, or `None` before any has
        been, and beside it whether it stands in so for one still on its
        way. Times asked for under one `turn` are shown together, and each
        goes forward undisturbed by the others.
        """

@final
class Playback:
    """Where on a video's timeline a moment of a clock falls, in the words of
    an HTML video element. What is said to it takes hold at the clock it is
    said at.
    """
    def __new__(cls, duration: float) -> Playback: ...
    def current_time(self, clock: float) -> float:
        """The time on the video's timeline at `clock`."""

    def within(self, time: float) -> float:
        """A time that may lie past either end of the video, held there or,
        where it loops, come round.
        """

    def ended(self, clock: float) -> bool:
        """Whether it has run to its end and stands there."""

    def play(self, clock: float) -> None:
        """Runs on from where it stands, or over again when it has ended."""

    def pause(self, clock: float) -> None:
        """Stands where it is."""

    def set_current_time(self, clock: float, time: float) -> None:
        """Goes to `time` on the video's timeline, held between its ends."""

    def set_playback_rate(self, clock: float, rate: float) -> None:
        """Runs on from where it stands at another rate."""

    def set_looping(self, clock: float, looping: bool) -> None:
        """Whether it comes round at its ends from `clock` on."""

class MissingProgramError(RuntimeError):
    """A video is of a kind that one of FFmpeg's programs reads or writes, and it could not be started."""

@final
class Written:
    """What a video file that was written is."""
    @property
    def width(self) -> int:
        """How many pixels across its frames are."""

    @property
    def height(self) -> int:
        """How many pixels down its frames are."""

    @property
    def fps(self) -> float:
        """How many frames it has a second."""

    @property
    def frames(self) -> int:
        """How many frames it was written with."""

    @property
    def duration(self) -> float:
        """How long it is, in seconds."""

    @property
    def bytes(self) -> int:
        """How many bytes it has."""

    @property
    def quality(self) -> float | None:
        """How good a clip is, from 0 to 1, and `None` for a video."""

@final
class VideoWriter:
    """A video file being written, frame after frame. Let go before it is
    finished it leaves no file.
    """
    def __new__(cls, path: str | PathLike[str], width: float, height: float, frames: int, seconds: int, *,
                written_width: int | None = None, quality: float | None = None,
                most_bytes: int | None = None, expected_frames: int | None = None) -> VideoWriter: ...
    @staticmethod
    def knows(path: str | PathLike[str]) -> bool:
        """Whether the name of `path` says a kind of video that is written."""

    @staticmethod
    def usual(path: str | PathLike[str], frames: int, seconds: int) -> tuple[int, int | None, float | None, bool]:
        """What is to be given of a run of `frames` every `seconds` seconds for a
        file at `path` where nobody has said: one of how many frames, how many
        pixels wide it is at most, how many seconds it has of a run that does
        not say how long it is, and whether it takes an even number of pixels
        each way and no other. The second and the third are `None` for a video.
        """

    def write_image(self, image: Image) -> None:
        """Writes an image as the next frame."""

    def write_texture(self, texture: Texture) -> None:
        """Writes a texture as the next frame, without its pixels leaving the
        device where the coding takes them there.
        """

    def finish(self, attempt_callback: Callable[[int], object] | None = None) -> Written:
        """Closes the file, which is then at its path, and says what it is. A
        clip that is to be small may take several attempts, and each is told
        to `attempt_callback` as it begins, the first as 1. What that raises
        gives the clip up.
        """

@final
class Flow:
    """Where text is set: a part of the page with shapes cut out of it, or several
    such parts the text fills one after another, for lines that run as
    `writing_mode` says. A text in another writing mode is refused.
    """
    def __new__(cls, width: float | None = None, height: float | None = None, writing_mode: str = "horizontal-tb") -> Flow:
        """A part of the page `width` wide and `height` tall. Lines that run
        across go on down the page with no end where no `height` is given, and
        lines that run down it, by a `writing_mode` of vertical-rl or
        vertical-lr, go on across it where no `width` is.
        """

    @staticmethod
    def columns(count: int, width: float, height: float, gap: float = 0.0, writing_mode: str = "horizontal-tb") -> Flow:
        """`count` columns side by side, each `height` tall, sharing `width`
        with `gap` between one and the next. For lines that run down the page
        they are rows one below another, each `width` wide, sharing `height`.
        """

    @staticmethod
    def frames(frames: Sequence[tuple[Flow, float, float]]) -> Flow:
        """Flows the text fills one after another, each `(flow, x, y)` with
        its top left corner at `(x, y)` on the page. All are for lines that run
        one way.
        """

    @property
    def width(self) -> float:
        """The longest a line can be: how wide the flow is, or how tall where its
        lines run down the page.
        """

    def exclude(self, shape: Path, margin: float = 0.0) -> Flow:
        """Cuts a shape out, with `margin` kept clear all round, and returns
        this flow. The shape is where it is on the page, from the flow's top
        left corner, and for linked columns it is cut out of every column it
        reaches. Where columns stack from the right with no `width` it is from
        the corner at the right the first of them starts at, so its x is below 0.
        """

    def band(self, top: float, height: float) -> list[tuple[float, float]] | None:
        """The stretches open to text in one band, each `(start, length)`, or
        `None` where the flow ends. Where lines run down the page a band is a
        strip of it from its head to its foot, `top` from the edge the first
        column stands at, and a stretch is from its head.
        """

    def page_top(self, top: float) -> float:
        """Where the top of the band last asked for stands on the page, from the
        edge the first line stands at.
        """

@final
class Fonts:
    """The fonts installed on this machine and those registered here. They set
    one text at a time.
    """
    def __new__(cls) -> Fonts: ...
    def families(self) -> list[str]:
        """Every family name text can be set in, sorted."""

    def has(self, family: str) -> bool:
        """Whether a family of exactly this name is installed or registered."""

    def register(self, data: bytes, family: str | None = None, path: str | PathLike[str] | None = None) -> list[str]:
        """Registers every face of a font's bytes, under `family` or the family
        each states, and answers the names they are found by. `path` is the
        file the bytes are of, for a refusal to name.
        """

    @property
    def revision(self) -> int:
        """A number that is another once a font has been registered here."""

@final
class Paragraph:
    """Text and how it is to be set, at any width asked: `sigil_text`'s
    paragraph.

    `style` holds the properties of the whole text and each span is
    `(start, end, style)` over a range of characters. A range that goes outside
    the text or ends before it starts is refused. Positions in a
    layout count characters too. `text_wrap` chooses the breaks of text set to
    a width: wrap, balance or pretty.
    At most `max_lines` lines are set, and `ellipsis` ends text that is
    not all set. `writing_mode` is horizontal-tb, vertical-rl or
    vertical-lr. `paragraph_spacing` is the room between one paragraph and
    the next. `inline_boxes` are the room for what the author draws at each
    U+FFFC of the text, `(width, height, vertical_align)`, the last a CSS
    name, how far above the baseline the box stands or that as a percentage
    of the height of its line. `ruby` are texts set small beside parts of the
    text, each `(start, end, text, style)` over a range of characters.
    `text_align_last` is
    where the last line of each paragraph sits, auto or an alignment,
    `text_justify` where justified lines open, and `text_box_trim` and
    `text_box_edge` which ends are cut back to the letters and to which of
    their lines, by CSS's names.
    """
    STYLE: ClassVar[list[str]]
    WHOLE_STYLE: ClassVar[list[str]]
    UNANNOTATED_STYLE: ClassVar[list[str]]
    UNSTATED: ClassVar[dict[str, float]]
    RUBY_SIZE: ClassVar[float]
    SPAN_STYLE: ClassVar[list[str]]
    TEXT_DECORATION_STYLES: ClassVar[list[str]]
    WHITE_SPACE_COLLAPSES: ClassVar[list[str]]
    TEXT_WRAP_MODES: ClassVar[list[str]]
    TEXT_ALIGNS: ClassVar[list[str]]
    TEXT_WRAPS: ClassVar[list[str]]
    WRITING_MODES: ClassVar[list[str]]
    def __new__(cls, text: str, style: dict[str, Any], spans: Sequence[tuple[int, int, dict[str, Any]]] | None = None,
                text_align: str = "start", text_wrap: str = "wrap", max_lines: int | None = None, ellipsis: str | None = None,
                writing_mode: str = "horizontal-tb", paragraph_spacing: float = 0.0,
                inline_boxes: Sequence[tuple[float, float, str | float]] = ..., text_align_last: str = "auto",
                text_justify: str = "auto", text_box_trim: str = "none",
                text_box_edge: str = "auto",
                ruby: Sequence[tuple[int, int, str, dict[str, Any]]] = ...) -> Paragraph: ...
    def layout(self, fonts: Fonts, width: float | None = None, flow: _Flowing | None = None) -> TextLayout:
        """The text set into lines `width` long, or with none broken only where
        the text breaks, or with a `flow` into the stretches the flow opens,
        where `width` is not used. For vertical text `width` is how long a
        column may be. The text is shaped once in `fonts`, however many
        widths it is set at, and is not set again at one of the last widths
        it was set at.
        """

    def measure(self, fonts: Fonts, width: float | None = None) -> tuple[float, float]:
        """The width and the height `layout` comes to at `width`, with no glyph
        placed where the lines alone say them.
        """

    def least_size(self, fonts: Fonts) -> tuple[float, float]:
        """The width and the height of the text made as narrow as it goes, no line
        of it broken within a word: as short as its columns go, for vertical text.
        """

@final
class TextLayout:
    """Text after setting."""
    @property
    def width(self) -> float: ...
    @property
    def height(self) -> float: ...
    @property
    def vertical(self) -> bool:
        """Whether the lines are columns that read downward."""

    @property
    def clusters(self) -> int:
        """How many clusters the glyphs belong to between them."""

    @property
    def words(self) -> int:
        """How many words the text holds."""

    @property
    def overflow_start(self) -> int | None:
        """The character at which the flow ran out of room, or `None` when all
        of the text is set.
        """

    def lines(self) -> list[tuple[int, int, float, float, float, float, float, float, float]]:
        """Each line as `(start, end, baseline, top, bottom, left, width,
        ascent, descent)`, with `start` and `end` in characters.
        """

    def inline_boxes(self) -> list[tuple[int, int, float, float, float, float]]:
        """Each inline box that is set, as `(index, line, x, y, width, height)`."""

    def annotations(self) -> list[tuple[int, int, int, float, float, float, float]]:
        """Each text set small beside a line, and the marks beside each stretch of
        a line in one style, as `(line, start, end, x, y, width, height)`, with
        `start` and `end` in characters.
        """

    def annotation_outline(self, index: int) -> Path:
        """The outline of what is set beside a line, by its place among
        `annotations`, in the layout's coordinates.
        """

    def glyphs(self) -> list[tuple[int, int, int, int, int, int, float, float, float]]:
        """Each glyph as
        `(run, index, line, character, cluster, word, x, y, advance)`.
        """

    def rooms(self) -> list[tuple[float, float]]:
        """Where the room of each glyph starts and ends along its line, across
        it or down a column, in the order of `glyphs`.
        """

    @property
    def has_backgrounds(self) -> bool:
        """Whether `draw_backgrounds` records anything."""

    def draw_backgrounds(self, picture: Picture, transform: _Transform | None = None) -> None:
        """Records what is behind the words of the spans that state a
        `background` into a picture, which `draw` leaves out: whoever paints
        the text lays it down first, and once however often the text is painted.
        """

    def draw(self, picture: Picture, transform: _Transform | None = None, paint: _Paint | None = None,
             over_spans: bool = False, stroke_width: float | None = None, linecap: str = "butt",
             linejoin: str = "miter", miterlimit: float = 4.0, dasharray: Sequence[float] | None = None,
             dashoffset: float = 0.0) -> None:
        """Records the whole layout into a picture: the lines under the letters,
        the letters, the lines through them, then what is set beside them. With `paint` all of it takes
        that paint, whose coordinates are the layout's own, but a run or a line
        whose colour a span stated: that keeps its colour, and with
        `over_spans` takes the paint like the rest. With `stroke_width` the
        letters' outlines are stroked instead of filled, with the cap, the join
        and the dashes `Picture.stroke` takes.
        """

    def with_span_colors(self, colors: Sequence[_Color | None]) -> TextLayout:
        """This layout with the runs of each span that stated a colour in the
        colour `colors` gives that span, by its place among the spans it was
        set with; a span given `None` keeps its own. Nothing is set again.
        """

    def outline(self, run: int | None = None, index: int | None = None,
                font_variation_settings: str | None = None) -> Path:
        """One glyph's outline about its own origin when `run` and `index`
        name it, drawn where `font_variation_settings` puts it on the axes of
        its face, and otherwise every glyph's as one path in the layout's
        coordinates.
        """

    def on_path(self, path: Path, start_offset: tuple[float, bool] = (0.0, False), text_anchor: str = "start",
                side: str = "left", baseline_shift: float = 0.0, text_length: tuple[float, bool] | None = None,
                length_adjust: str = "spacing",
                offset_rotate: tuple[bool, float] = (True, 0.0)) -> list[tuple[int, int, list[float]]]:
        """Where each glyph goes when the lines run along `path`, each
        `(run, index, transform)`. `start_offset` and `text_length` are
        `(amount, share)`, an amount of units or, when `share`, of the
        path's own length; `offset_rotate` is `(follows, radians)`.
        """

    def draw_placed(self, picture: Picture, placed: Sequence[tuple[int, int, _Transform, _Paint | None, str | None]],
                    transform: _Transform | None = None, paint: _Paint | None = None) -> None:
        """Records glyphs where the caller puts them: each
        `(run, index, transform, paint, font_variation_settings)`, all under
        `transform`. A glyph given no paint is in `paint`, and in the layout's
        own paint when there is none or when a span stated the colour of its run.
        """

@final
class Instances:
    """The places one body of a scene is drawn at, read once: a scene that
    shows them in every frame hands the renderer the same lists without
    reading them again.
    """
    def __new__(cls, places: Buffer, colors: Buffer | None = None) -> Instances: ...
    def __len__(self) -> int: ...

_Mesh = tuple[Any, ...]
_KeptBody = tuple[_Mesh, int, Instances | None]
_Met = tuple[float, list[float], list[float], int, int | None]
_KeptThing = _KeptBody | tuple[Literal["light", "camera"], dict[str, Any]] | list["_KeptThing"]

@final
class KeptScene:
    """The bodies, groups, lights and cameras of a scene, each mounted once and
    named by a number, and the materials its bodies wear, each added once and
    named by a number apart from those. A world shows it once it is readied with it.
    """
    def __new__(cls) -> KeptScene: ...
    def __len__(self) -> int: ...
    def set_setting(self, setting: dict[str, Any]) -> None:
        """States everything of the scene but its things: a dictionary as
        `World.stage` takes one, with no `objects`, `lights` or `camera`, which
        are mounted.
        """

    def mount(self, parent: int | None, things: list[_KeptThing]) -> list[int]:
        """Adds things, the last of those the group `parent` holds or of those
        the scene itself does. A body is `(mesh, material, instances)`, its
        mesh and instances as an object described to `World.stage` has them and
        its material the number of one that was added, and a group is a list of
        things; both are on the origin of what holds them. A light is
        `("light", light)` and a camera `("camera", camera)`, each a dictionary
        as `World.stage` takes it, whose points are in the space of what holds
        it. Answers a number for every one, a group's before those of what it
        holds.
        """

    def order(self, parent: int | None, children: Sequence[int]) -> None:
        """States the whole of what the group `parent` holds, or the scene
        itself, in order. One that another group held goes over to this one,
        with the placing it has. None that was held here may be left out: let
        go of it first.
        """

    def release(self, things: Sequence[int]) -> None:
        """Lets go of things, each with all it holds."""

    def add_materials(self, materials: Sequence[dict[str, Any]]) -> list[int]:
        """Adds materials for bodies to wear, each a dictionary as an object
        described to `World.stage` has it, and answers a number for each.
        """

    def set_materials(self, writes: Sequence[tuple[int, dict[str, Any]]]) -> list[int]:
        """Makes materials others, on every body that wears them, as
        `(material, dictionary)`. Answers the numbers of those that were let go,
        which stop no other.
        """

    def release_materials(self, materials: Sequence[int]) -> None:
        """Lets go of materials. One that bodies wear stays as it is for as long
        as any does, and takes no writes and no other wearers.
        """

    def look_through(self, camera: int | None) -> None:
        """Names the camera the scene is seen through, or none with `None`. The
        only camera of a scene needs no name, and a scene with none is seen
        from where one that says nothing is.
        """

    def place(self, nodes: Buffer, rows: Buffer) -> list[int]:
        """Says where bodies and groups are in what holds them. `nodes` is a
        buffer of 64-bit whole numbers, the things, and `rows` one of 64-bit
        numbers with a row for each: where it is (x, y, z), its rotation, and
        its scale along each axis. The rotation is three angles, in radians, about
        x, then y, then z, or four numbers, a quaternion (x, y, z, w), the same
        for every row. Answers the numbers of those that were let go, which
        stop no other.
        """

    def set(self, writes: Sequence[tuple[int, str, _Mesh | int | dict[str, Any] | Instances | bool | None]]) -> list[int]:
        """Gives things a property each, as `(node, property, value)` with the
        value as `mount` takes it. A body's property is `"mesh"`, `"material"`
        or `"instances"`, a light's is `"light"` and a camera's `"camera"`,
        which are all of it. `"visible"` is whether a body, a group or a light
        is there to see, with all that it holds. `"cast_shadow"` and
        `"receive_shadow"` are what a body or a group says of its part in the
        shadows, `None` for what holds it to say. Answers the numbers of those
        that were let go, which stop no other.
        """

    def to_global(self, node: int, point: Sequence[float]) -> list[float]:
        """A point of a body's or a group's own space, in the scene's, as it
        follows from all that was placed until now: nothing is rendered.
        """

    def to_local(self, node: int, point: Sequence[float]) -> list[float]:
        """The way back from `to_global`. It is refused of a thing that is
        flattened by a scale of 0.
        """

    def bounds(self, node: int) -> tuple[list[float], list[float]]:
        """The upright box round a body, or round all that a group holds, in the
        scene's space: its least corner and its greatest. Where nothing takes
        up room both are where the thing itself is.
        """

    def project(self, point: Sequence[float], width: float, height: float) -> tuple[list[float], bool]:
        """Where a frame of `width` by `height` shows a point of the scene through
        its camera, across and down from its upper left corner, and whether the
        point is in front of the camera: `((x, y), in_front)`.
        """

    def ray(self, x: float, y: float, width: float, height: float) -> tuple[list[float], list[float]]:
        """The ray through a point of a frame of `width` by `height`, as where it
        starts and which way it goes, one unit long: all that may be seen there.
        """

    def raycast(self, origin: Sequence[float], direction: Sequence[float]) -> list[_Met]:
        """The bodies a ray meets, the nearest first, each where it is met first:
        `(distance, point, normal, body, instance)`, the last `None` for a body
        with no instances, which is met once for each of its places otherwise.
        """

    def raycast_from(self, x: float, y: float, width: float, height: float) -> list[_Met]:
        """The bodies at a point of a frame of `width` by `height`, seen or behind
        another, as `raycast` answers those on the ray through it, without what
        the camera shows nothing of.
        """

@final
class Triangles:
    """Triangles given point by point, read once: a scene that shows them in
    every frame hands the renderer the same lists without reading them
    again. With no `normals` each point faces the way its triangles do.
    """
    def __new__(cls, positions: Sequence[Sequence[float]], normals: Sequence[Sequence[float]] | None,
                uvs: Sequence[Sequence[float]], indices: Sequence[int]) -> Triangles: ...

@final
class World:
    """A renderer of scenes whose surfaces wear, as their materials, images
    and the surfaces of the frame the world is drawn in.
    """
    #: The most pixels a frame may have either way.
    LARGEST_SIDE: ClassVar[int]
    def __new__(cls, device: Device, width: int, height: int) -> World: ...
    def stage(self, scene: dict[str, Any], textures: dict[str, Image | str], width: int, height: int,
              samples: int = 4) -> None:
        """Readies a scene to be rendered into a frame of `width` by `height`
        pixels, each looked at in 1, 4 or 16 places as `samples` says, without
        rendering it. A world readied is a source a
        device's frame can read: the device has it render into a texture
        of the frame's, where the frame stays.

        `scene` is a dictionary of `camera`, `background`, `ambient`,
        `lights`, `objects`, `exposure`, `bloom` and `tonemap`, and of an
        `environment` where it has one. What a material, a light or the
        ambient light has beyond the plain ones (a material's `specular`,
        `specular_color`, `ior`, `clearcoat`, `transmission`, `anisotropy`,
        `sheen` and `iridescence`, and the textures its layers wear: `layer_texture`, whose red
        is of the clear coat, green of its roughness and blue of the
        transmission, `clearcoat_normal_texture`, `anisotropy_texture`, which has
        each way at twice its angle,
        `sheen_texture` and `iridescence_texture`, whose red is of the film and
        green of its thickness; a light's `radius`, the ambient light's `ground`) is
        in its dictionary only where it has it. `textures` maps every texture name
        the scene's materials wear, and its environment's, to an `Image`, or
        to the name of a surface of the frame the world is drawn in, which the
        world then reads on the device; a name that is not in it is
        forgotten. A texture is read as colour where a material wears it
        as its colour, its light or its sheen's colour and where it is the
        environment, and as numbers where a material wears it as any other.
        """

    def stage_kept(self, scene: KeptScene, textures: dict[str, Image | str], width: int, height: int,
                   samples: int = 4) -> None:
        """Readies a kept scene to be rendered as `stage` does a described one.
        What is written to it afterwards is drawn once it is readied again. One
        with several cameras, none of them named to be looked through, is
        refused.
        """

    def counts(self) -> dict[str, int]:
        """What the world did for its renderer since it was made, by name:
        `placed`, the things that stood already and were placed elsewhere;
        `lights`, the lights that were made, or written for anything but where
        they are;
        `meshes` and `painted`, the meshes and the materials of bodies that
        were made or written; and `measured`, the times how deep the scene is
        was worked out.
        """
