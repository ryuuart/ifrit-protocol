"""Two substances: one is fed in, one eats it to make more of itself and is taken out, and the first spreads faster."""

from collections.abc import Callable
from functools import cache

import numpy as np

from sigil import Frame, Graphics, Path, Transform, io, kit, render_cpu, shapes, use_frame
from sigil.compositor import shader
from sigil.elements import Element, box, canvas, image, text
from sigil.signals import computed, signal

from growth.drawing import ASH, CELL, INK, PAPER, RED, SEASON, broken, filled, grown, line, pictured, stroked, words


def about(field: np.ndarray, mode: str) -> np.ndarray:
    """What stands round each cell: the four at its sides counting a fifth each and the four at its corners a twentieth."""
    wide = np.pad(field, ((0, 0),) * (field.ndim - 2) + ((1, 1), (1, 1)), mode=mode)
    over_under = wide[..., :-2, :] + wide[..., 2:, :]
    beside = wide[..., 1:-1, :-2] + wide[..., 1:-1, 2:]
    return 0.2 * (over_under[..., 1:-1] + beside) + 0.05 * (over_under[..., :-2] + over_under[..., 2:])


class Substances:
    """The two on a grid of cells, or on several at once, and what a step makes of them.

    ``feed`` and ``kill`` are a number, or an array that has one for every cell. ``skin`` says which cells there are at all:
    nothing crosses the edge of it. ``ring`` has the grid close on itself.
    """

    def __init__(self, first: np.ndarray, second: np.ndarray, feed, kill, spreads=(1.0, 0.5), skin: np.ndarray | None = None, ring: bool = False):
        self.first, self.second = (np.array(each, dtype=np.float32) for each in (first, second))
        self.feed, self.kill = (np.asarray(each, dtype=np.float32) for each in (feed, kill))
        self.spreads, self.mode = spreads, "wrap" if ring else "edge"
        self.skin = None if skin is None else skin.astype(np.float32)
        if self.skin is not None:
            self.mode, self.beside = "constant", about(self.skin, "constant")
            self.first *= self.skin
            self.second *= self.skin

    def outflow(self, field: np.ndarray) -> np.ndarray:
        """How far those round a cell stand above it. Those that are no skin are no neighbours."""
        round_it = about(field, self.mode)
        return round_it - field if self.skin is None else self.skin * (round_it - field * self.beside)

    def step(self) -> None:
        first, second = self.first, self.second
        eaten = first * second * second
        fed = self.feed * (1 - first)
        self.first = first + self.spreads[0] * self.outflow(first) - eaten + (fed if self.skin is None else fed * self.skin)
        self.second = second + self.spreads[1] * self.outflow(second) + eaten - (self.feed + self.kill) * second


def sown(shape: tuple[int, ...], seed: int, apart: int = 14, side: int = 5) -> tuple[np.ndarray, np.ndarray]:
    """A grid full of the first substance, with small squares of the second here and there, about one to ``apart`` cells each way."""
    chance = np.random.default_rng(seed)
    first, second = np.ones(shape, np.float32), np.zeros(shape, np.float32)
    down, across = shape[-2:]
    for layer in np.ndindex(shape[:-2]):
        for y, x in chance.integers((-side // 2, -side // 2), (down - side // 2, across - side // 2), (down * across // apart ** 2, 2)):
            first[layer][max(0, y):y + side, max(0, x):x + side] = 0.5
            second[layer][max(0, y):y + side, max(0, x):x + side] = 0.25 + 0.1 * chance.random()
    return first, second


def strewn(shape: tuple[int, int], seed: int, side: int) -> tuple[np.ndarray, np.ndarray]:
    """A grid laid out in squares of ``side`` cells, half of them, by chance, with the second in them.

    So both have a start everywhere, spots of the one and gaps for the other. A row of squares lies along the middle, and what is
    narrower than a square there is begun alike from edge to edge.
    """
    down, across = shape
    rows = -(-down // side) | 1
    there = np.kron(np.random.default_rng(seed).random((rows, -(-across // side))) < 0.5, np.ones((side, side)))
    top = (rows * side - down) // 2
    there = there[top:top + down, :across].astype(np.float32)
    return 1 - 0.6 * there, 0.3 * there


def enlarged(field: np.ndarray, down: int, across: int) -> np.ndarray:
    """A field on a finer grid, straight between its cells."""
    rows, columns = (np.linspace(0, there - 1, here) for there, here in zip(field.shape, (down, across)))
    top, left = np.minimum(rows.astype(int), field.shape[0] - 2), np.minimum(columns.astype(int), field.shape[1] - 2)
    y, x = (rows - top)[:, None].astype(np.float32), (columns - left)[None].astype(np.float32)
    upper = field[top][:, left] * (1 - x) + field[top][:, left + 1] * x
    lower = field[top + 1][:, left] * (1 - x) + field[top + 1][:, left + 1] * x
    return upper * (1 - y) + lower * y


# A hide, seen from its outer side, its nose at the left. Only the upper half is said: the other is that one turned over.

UPPER = ((0, 0), (2, 7), (8, 12), (16, 16), (20, 24), (26, 23), (28, 16), (36, 16), (43, 21), (46, 37), (49, 49), (59, 51), (64, 43), (63, 29), (77, 23), (99, 21.5), (122, 23),
         (134, 29), (142, 44), (149, 54), (160, 52), (158, 39), (152, 25), (158, 11), (170, 5.6), (190, 4.6), (215, 4.2), (240, 4), (247, 3.8), (250, 0))


@cache
def hide() -> Path:
    """The outline of the skin, 250 long, about the line of its back."""
    return shapes.curve([(x, -y) for x, y in UPPER] + [(x, y) for x, y in UPPER[-2:0:-1]], closed=True, tension=0.15)


def skin_of(size: float) -> np.ndarray:
    """The cells that are skin, of a hide with ``size`` cells to a unit."""
    left, top, wide, high = hide().bounds()
    across, down = round(wide * size), round(high * size)
    pen = Graphics(across, down)
    pen.clear("black")
    pen.scale(across / wide, down / high)
    pen.translate(-left, -top)
    pen.no_stroke()
    pen.fill("white")
    pen.path(hide())
    return io.to_array(render_cpu(pen.finish(), across, down, 1))[:, :, 0] > 127


# The settings. A feed and a kill are all that tell one pattern from another.

SQUARES = ((56, 56, 32), (94, 30, 12))          # what the second begins in: left, top and side, in cells
FEED, KILL = 0.055, 0.062                       # of the two squares
CELLS = 144
FINE = (0.4, 0.2)                               # how fast the two spread on the map: slower, so that its pattern is finer
STEPS = 300                                     # a second
BEFORE = 4000                                   # how many steps the map has gone when the sheet is opened

SITES = {                                       # by name: feed, kill, and what is seen there
    "Spots": (0.030, 0.062, "Each divides until there is no room."),
    "Dashes": (0.052, 0.065, "Spots that grew at their ends."),
    "A maze": (FEED, KILL, "Its ends grow till they meet a wall."),
    "A finger's print": (0.026, 0.055, "Lines that lie along each other."),
    "Holes": (0.042, 0.0593, "The same as spots, the other way out."),
    "Restless": (0.020, 0.057, "Spots divide and die, and none stays."),
}
KILLS, FEEDS = (0.045, 0.070), (0.090, 0.008)   # of the map, from left to right and from top to bottom
OFF = (0.008, -0.006)                           # of the strip: how far to the right of the line where the two can still stand evenly mixed, from top to bottom

LIPS = {                                        # by name: feed, kill, and how fast the two spread along the lip
    "Tents": (0.030, 0.0546, 0.7, 0.5), "Fewer tents": (0.024, 0.0510, 0.7, 0.5), "Scales": (0.022, 0.0502, 1.0, 0.5),
    "Netting": (0.018, 0.0504, 1.0, 0.5), "Lines": (0.026, 0.0567, 1.0, 0.5), "Lines that fork": (0.034, 0.0591, 1.0, 0.5),
}
LENGTHENS = "Lines that fork"                   # the one lip that gains cells. The others keep as many as they began with
ROWS, EVERY = 3600, 12                          # how many lips of a marking are kept, and how many steps there are from one to the next


def evenly(feed):
    """The most kill at which the two can stand evenly mixed. Past it the second lives only in a spot or a line that is fed from round about."""
    return np.sqrt(feed) / 2 - feed


def step_along(first: np.ndarray, second: np.ndarray, feed, kill, one, other) -> tuple[np.ndarray, np.ndarray]:
    """The step above with one dimension fewer: what the two on a line of cells come to."""
    def outflow(field):
        wide = np.concatenate([field[..., :1], field, field[..., -1:]], axis=-1)
        return 0.3 * (wide[..., 2:] + wide[..., :-2] - 2 * field)
    eaten = first * second * second
    return first + one * outflow(first) - eaten + feed * (1 - first), second + other * outflow(second) + eaten - (feed + kill) * second


@cache
def histories(cells: int = 300, before: int = 400) -> dict[str, np.ndarray]:
    """How much there is of the second along each lip that keeps its cells, a row every so many steps.

    A row is a lip, and the rows under one another are all the lips there were.
    """
    names = [name for name in LIPS if name != LENGTHENS]
    feed, kill, one, other = (np.array(each, dtype=np.float32)[:, None] for each in zip(*(LIPS[name] for name in names)))
    first, second = np.ones((len(names), cells), np.float32), np.zeros((len(names), cells), np.float32)
    chance, starts = np.random.default_rng(4), np.arange(12, cells - 20, 46)
    for at in starts + chance.integers(-10, 10, len(starts)):
        first[:, at:at + 10], second[:, at:at + 10] = 0.4, 0.5
    kept = []
    for row in range(before + ROWS):
        if row >= before:
            kept.append(second)
        for _ in range(EVERY):
            first, second = step_along(first, second, feed, kill, one, other)
    return dict(zip(names, np.stack(kept, axis=1)))


@cache
def lengthened(least: int = 70, most: int = 450) -> tuple[np.ndarray, np.ndarray]:
    """The same of a lip that grows longer by a cell put in now here, now there: its rows, each drawn out to the last, and their lengths."""
    chance = np.random.default_rng(7)
    first, second = np.ones(least, np.float32), np.zeros(least, np.float32)
    first[least // 2 - 5:least // 2 + 5], second[least // 2 - 5:least // 2 + 5] = 0.4, 0.5
    for _ in range(4000):
        first, second = step_along(first, second, *LIPS[LENGTHENS])
    kept, lengths = [], np.maximum(least, most * np.arange(1, ROWS + 1) // ROWS)
    for length in lengths:
        while len(first) < length:
            at = chance.integers(len(first))
            first, second = np.insert(first, at, first[at]), np.insert(second, at, second[at])
        for _ in range(EVERY):
            first, second = step_along(first, second, *LIPS[LENGTHENS])
        kept.append(np.interp(np.linspace(0, len(second) - 1, most), np.arange(len(second)), second))
    return np.array(kept), lengths


@cache
def laid_down(name: str):
    """All the lips of a marking, as a picture: across it is along the lip, and down it is time."""
    return io.image(np.clip(lengthened()[0] if name == LENGTHENS else histories()[name], 0, 1))


# A hide that grows. The skin is made larger and the pattern keeps its size, so there is room for more of it.

HIDE = (0.034, 0.0605)                          # its feed and its kill
SPOTTED = (0.027, 0.0585)                       # and those of one that is spotted
YOUNG, OLD = 0.7, 1.3                           # how many cells to a unit of the outline, first and last
ACROSS, WAVE = 43, 15.8                         # how wide the body is, in units of the outline, and the pattern from one line to the next, in cells
SIZES = 16                                      # how often in a season the skin is made larger


def sown_skin(size: float, settings=HIDE, seed: int = 5) -> Substances:
    skin = skin_of(size)
    return Substances(*strewn(skin.shape, seed, 14), *settings, skin=skin)


def outgrown(small: Substances, size: float) -> Substances:
    """The same skin made larger, what is on it drawn out with it."""
    skin = skin_of(size)
    # Off the skin there is nothing, which is filled in first so that the edge does not thin out.
    first = enlarged(small.first + 1 - small.skin, *skin.shape)
    return Substances(first, enlarged(small.second, *skin.shape), small.feed, small.kill, skin=skin)


@cache
def spotted(size: float, steps: int = 8000) -> tuple[np.ndarray, np.ndarray]:
    """A spotted hide of one size with its marking done: where it is skin, and how much there is of the second."""
    grown_up = sown_skin(size, SPOTTED, 1)
    for _ in range(steps):
        grown_up.step()
    return grown_up.skin, grown_up.second


# How it is shown. A field is handed over whole, once a picture, and is as light as the first outweighs the second.

INKED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return vec4(mix(params.ink.rgb, params.ground.rgb, smoothstep(params.dark, params.light, sample(input0, uv).r)), 1.0);
}
"""


def inked(shown: Callable, dark: float = 0.25, light: float = 0.75):
    """A picture of a field in the ink of the sheet."""
    return shader(INKED, shown(), ink=INK, ground=CELL, dark=dark, light=light)


@cache
def begun() -> tuple[tuple[np.ndarray, ...], tuple[np.ndarray, ...]]:
    """The map and its strip as they are when the sheet is opened: what there is of each, then the feed and the kill of every cell."""
    down, across = 190, 330
    feeds = np.linspace(0.008, 0.090, 400)[None]
    made = []
    for shape, seed, side, feed, kill in (((down, across), 3, 7, np.linspace(*FEEDS, down)[:, None], np.linspace(*KILLS, across)[None]),
                                          ((60, 400), 2, 7, feeds, evenly(feeds) + np.linspace(*OFF, 60)[:, None])):
        field = Substances(*strewn(shape, seed, side), feed, kill, FINE)
        for _ in range(BEFORE):
            field.step()
        made.append((field.first, field.second, feed, kill))
    return made[0], made[1]


class Growing:
    """Every field that is live, stepped together, and begun anew with each season."""

    def __init__(self):
        self.season = -1
        self.squares_shown, self.map_shown, self.strip_shown, self.sites_shown, self.hide_shown = (signal(io.image(np.ones((2, 2)))) for _ in range(5))
        self.cut = signal(np.zeros((2, CELLS)))
        self.size = signal(YOUNG)
        self.begin()
        self.show(None)
        use_frame(time_step=1 / 60)(self.go)
        use_frame(self.show)

    def begin(self) -> None:
        squares = np.zeros((CELLS, CELLS), np.float32)
        for left, top, side in SQUARES:
            squares[top:top + side, left:left + side] = 1
        self.squares = Substances(np.ones_like(squares), squares, FEED, KILL)
        self.border = np.ones_like(squares, bool)
        self.border[1:-1, 1:-1] = False
        self.map, self.strip = (Substances(*field, FINE) for field in begun())
        feed, kill, _ = zip(*SITES.values())
        self.sites = Substances(*sown((len(SITES), 84, 84), 3), np.array(feed)[:, None, None], np.array(kill)[:, None, None], (0.7, 0.35), ring=True)
        self.hide, self.grown_to = sown_skin(YOUNG), 0

    def go(self, frame: Frame) -> None:
        if int(frame.time // SEASON) != self.season:
            if self.season >= 0:
                self.begin()
            self.season = int(frame.time // SEASON)
        for _ in range(STEPS // 60):
            for field in (self.squares, self.map, self.strip, self.sites, self.hide):
                field.step()
            # The outermost cells of the two squares hold what they began with.
            self.squares.first[self.border], self.squares.second[self.border] = 1, 0
        self.size.set(YOUNG + (OLD - YOUNG) * grown(frame.time))
        due = int(grown(frame.time) * SIZES)
        if due > self.grown_to:
            self.grown_to = due
            self.hide = outgrown(self.hide, YOUNG + (OLD - YOUNG) * due / SIZES)

    def show(self, _: Frame | None) -> None:
        for shown, field in ((self.squares_shown, self.squares), (self.map_shown, self.map), (self.strip_shown, self.strip)):
            shown.set(io.image(np.clip(field.first - field.second, 0, 1)))
        self.sites_shown.set(io.image(np.clip(np.hstack(self.sites.first - self.sites.second), 0, 1)))
        self.hide_shown.set(io.image(np.clip(1 - 2.6 * self.hide.second, 0, 1)))
        self.cut.set(np.stack([self.squares.first[CELLS // 2], self.squares.second[CELLS // 2]]))


def step_shown() -> Element:
    code = kit.source(Substances.step).replace("(fed if self.skin is None else fed * self.skin)", "fed")
    code = "\n".join(each for each in code.splitlines() if "def step" not in each)
    return kit.listing(*[each[4:] for each in code.splitlines()], marked=("spreads",), font_size=10.3, line_height=1.7)


def two_squares(growing: Growing) -> Element:
    """The old pair of squares, and what is on a line through them."""
    amounts = computed(lambda: {"the first": growing.cut()[0], "the second": growing.cut()[1]})
    return kit.columns(
        kit.figure(image(growing.squares_shown, width="100%", height=325), label="Two squares", code=f"feed {FEED}, kill {KILL}",
                   caption="They began as two squares of the second, 32 cells across and 12. Light is where the first outweighs it."),
        kit.figure(image(growing.squares_shown, width="100%", height=325, image_rendering="pixelated"), label="The same, cell by cell",
                   code='image_rendering="pixelated"', caption=f"{CELLS} cells each way, {STEPS} steps a second, on the sketch's clock and not by the picture."),
        box(kit.figure(kit.chart(amounts, marked="the second", height=168, y=(0, 1), y_ticks=(0, 0.5, 1), x_ticks=(0, 72, 143)), label="Along the middle row",
                       caption="Where the second stands high it has eaten the first, and round it nothing can begin: so there is a distance between two."),
            kit.figure(step_shown(), label="The step", caption="spreads is 1 and 0.5. The first must go faster than the second: without that, at the two settings that are marked Broken below, nothing is left. outflow is how far the eight cells round one stand above it."), gap=22),
        spans=(3, 3, 6))


def the_map(growing: Growing) -> Element:
    """Feed against kill, every cell with its own two numbers, and the places that have a name."""
    def place(pen: Graphics, feed: float, kill: float) -> tuple[float, float]:
        return ((kill - KILLS[0]) / (KILLS[1] - KILLS[0]) * pen.width, (FEEDS[0] - feed) / (FEEDS[0] - FEEDS[1]) * pen.height)

    def marks(pen: Graphics) -> None:
        feeds = np.linspace(0.010, FEEDS[0], 90)
        at = [place(pen, feed, evenly(feed)) for feed in feeds if evenly(feed) > KILLS[0]]
        stroked(pen, RED, 1.4, (5, 4))
        line(pen, at)
        for index, (feed, kill, _) in enumerate(SITES.values()):
            x, y = place(pen, feed, kill)
            stroked(pen, RED, 2)
            pen.circle(x, y, 13)
            # The number stands beside the ring, clear of the pattern that it names.
            filled(pen, RED)
            pen.circle(x + 15, y - 15, 8)
            words(pen, index + 1, x + 15, y - 11.4, 10, PAPER, 700, "center")
        for feed in (0.02, 0.04, 0.06, 0.08):
            _, y = place(pen, feed, 0)
            stroked(pen, PAPER, 1)
            pen.line(0, y, 7, y)
            words(pen, f"{feed:.2f}" + (" feed" if feed == 0.08 else ""), 12, y + 3.6, 10.5, PAPER)

    def strip_marks(pen: Graphics) -> None:
        y = OFF[0] / (OFF[0] - OFF[1]) * pen.height
        stroked(pen, RED, 1.4, (5, 4))
        pen.line(0, y, pen.width, y)
    ground = box(canvas(marks, position="absolute", inset=0), background=computed(lambda: inked(growing.map_shown)), position="relative", height=478)
    strip = box(canvas(strip_marks, position="absolute", inset=0), background=computed(lambda: inked(growing.strip_shown)), position="relative", height=112)
    axis = kit.timeline([(share, f"{KILLS[0] + share * (KILLS[1] - KILLS[0]):.3f}") for share in (0, 0.2, 0.4, 0.6, 0.8, 1)])

    def site(index: int, name: str) -> Element:
        feed, kill, said = SITES[name]

        def draw(pen: Graphics) -> None:
            pen.image(inked_site(), 0, 0, pen.width, pen.height)

        def inked_site():
            return shader(SITE, growing.sites_shown(), ink=INK, ground=CELL, at=index, places=len(SITES))
        return kit.figure(canvas(draw, height=168), index=index + 1, label=name, code=f"feed {feed:.3f}, kill {kill:.4g}", caption=said)
    return kit.columns(
        box(kit.figure(ground, axis, label="Every feed by every kill", code="feed and kill are arrays, a number a cell",
                       caption=f"Kill from left to right, feed upward, all in one field that had gone {BEFORE:,} steps when the sheet was opened. Left of the dashed line the two can stand evenly mixed, and the second takes "
                               "all but a thin band of pale holes along the line. Right of it, it lives only as lines and spots that are fed from round about, and farther out not at all: a crescent."),
            kit.figure(strip, label="The crescent, made straight", code="kill = sqrt(feed) / 2 - feed + off",
                       caption="The dashed line again. Feed from left to right."), gap=14),
        kit.comparison(*(site(index, name) for index, name in enumerate(SITES)), columns=2, gap=(14, 20)),
        spans=(8, 4))


SITE = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let level = sample(input0, vec2((params.at + clamp(uv.x, 0.006, 0.994)) / params.places, uv.y)).r;
    return vec4(mix(params.ink.rgb, params.ground.rgb, smoothstep(0.25, 0.75, level)), 1.0);
}
"""


DYING = (0, 40, 120, 360)                      # after how many steps the broken one is looked at


def dying(name: str) -> list[Element]:
    """A feed and a kill that are alive above, with both substances spreading alike: what there is of the second as it goes."""
    feed, kill, _ = SITES[name]
    alike, shown = Substances(*sown((84, 84), 3), feed, kill, spreads=(0.75, 0.75), ring=True), []
    for step in range(DYING[-1] + 1):
        if step in DYING:
            shown.append(box(box(background=shader(INKED, io.image(np.clip(alike.first - alike.second, 0, 1)), ink=INK, ground=CELL, dark=0.25, light=0.95), aspect_ratio=1),
                             text(f"{float(alike.second.max()):.2f}", classes="tiny"), gap=3))
        alike.step()
    return shown


def sizes_and_broken() -> Element:
    """One rule on a small skin and on a large, and the rule with one word of it changed."""
    sizes, unit = (0.14, 0.45, 0.8, 1.3), 1.30

    def hides(pen: Graphics) -> None:
        x = 14.0
        for size in sizes:
            skin, second = spotted(size)
            wide, high = skin.shape[1] * unit, skin.shape[0] * unit
            left, top, across, _ = hide().bounds()
            shape = hide().transformed(Transform.translate(x, pen.height / 2 - 8) @ Transform.scale(wide / across, wide / across))
            with pen.layer(clip=shape):
                pen.image(io.image(np.clip(1 - 2.6 * enlarged(second, skin.shape[0] * 4, skin.shape[1] * 4), 0, 1)), x, pen.height / 2 - 8 - high / 2, wide, high)
            stroked(pen, INK, 1)
            pen.path(shape)
            words(pen, f"{ACROSS * size / WAVE:.1f}", x + wide * 0.4, pen.height - 12, 11, INK, 700, "center")
            x += wide + 26
        words(pen, "waves across the body", pen.width - 12, pen.height - 12, 10, ASH, align="right")
    heads = (text(f"{step} steps" if step else "at first", classes="tiny") for step in DYING)
    return kit.columns(
        kit.figure(pictured(hides, 236), label="A skin is a size", code=f"feed {SPOTTED[0]}, kill {SPOTTED[1]}",
                   caption="The pattern has a width of its own, some sixteen cells, and does not know how large the animal is. The least has room for none and is plain, the next for one along its back. On a body "
                           "some waves wide there are spots, and on the tail, which is no wider than one, each goes all the way round and is a ring. So a spotted animal may have a ringed tail. "
                           "A striped one does not have a spotted tail, as Murray said: the tail is the last place that has room for spots. The striped hide at the head of the sheet has rings on its own."),
        broken(box(*heads, *dying("Spots"), *dying("A maze"), display="grid", grid_template_columns=f"repeat({len(DYING)}, 1fr)", gap=(5, 8)),
               label="Both spread alike", code="spreads=(0.75, 0.75)", caption="The feeds and kills of 1 and 3, as each goes out. Under each is the most that is left of the second."),
        spans=(9, 3))


def lips() -> Element:
    """The same step on a line of cells, and every line that was, one under another."""
    def strip(name: str) -> Element:
        feed, kill, one, other = LIPS[name]
        if name == LENGTHENS:
            # Each lip is laid as long as it was, about the middle.
            rows, lengths = (each[::18] for each in lengthened())
            along = np.linspace(-0.5, 0.5, rows.shape[1])
            kept = np.stack([np.interp(along * lengths[-1] / length, along, row, left=0, right=0) for row, length in zip(rows, lengths)])
        else:
            kept = histories()[name][-380::2]
        return kit.figure(box(background=shader(INKED, io.image(np.clip(1 - 3 * kept, 0, 1)), ink=INK, ground=PAPER, dark=0.1, light=0.9), height=136), label=name,
                          code=f"{feed:.3f}, {kill:.4f}, {one:g} : {other:g}")
    return kit.comparison(*(strip(name) for name in LIPS))


def section(growing: Growing) -> list[Element]:
    return [two_squares(growing), the_map(growing), sizes_and_broken(), lips()]
