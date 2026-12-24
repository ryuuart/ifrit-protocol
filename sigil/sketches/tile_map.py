"""A map in four chunks cut from one atlas, one tile of it changed every 0.7 seconds, and what each change cost.

A chunk is a function that remembers its arguments, so a change makes one
chunk anew and the tree is handed the other three as they were. The chunk
made anew is washed in orange, which fades. The wash lies over the chunk and
follows a signal of its own, so it fades with nothing described. The map is
a tree by itself, shown in the sheet as an image, and the counts at the foot
are the work of that tree alone at the change before the latest.

EDIT THESE FIRST
  TILESET: the four tiles, each a ground and the marks on it, in a square of 16.
  tile_at: which tile stands where before anything is changed.
  PERIOD, FADE: the seconds from one change to the next, and how fast the wash goes.
"""

from functools import cache, lru_cache

import sigil
from sigil import Graphics, fills, kit, motion, sketch
from sigil.elements import Tree, box, grid, image, row, rule, text
from sigil.signals import signal

CHUNKS, COLUMNS, ROWS = 4, 8, 5
CELLS = COLUMNS * ROWS
TILE = 27  # the side a tile of 16 pixels is shown at
PERIOD, FADE = 0.7, 0.45
FLASH = (1, 0.58, 0.2, 0.55)

# Each tile's ground, and its marks: where, how large and in what colour.
TILESET = {
    "FLOOR": ("#181624", [(2, 2, 2, 2, "#242034"), (10, 9, 2, 2, "#242034")]),
    "BRICK": ("#5a332c", [*((0, y, 16, 1, "#3a1f1c") for y in (3, 7, 11, 15)), (7, 0, 1, 16, "#3a1f1c")]),
    "MOSS": ("#1c2a1e", [(3, 4, 3, 2, "#2f492c"), (10, 10, 4, 3, "#2f492c")]),
    "EMBER": ("#2a1218", [(6, 6, 4, 4, "#ff7a33"), (7, 7, 2, 2, "#ffc46b")]),
}
FLOOR, BRICK, MOSS, EMBER = range(4)

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root, .output", font_family="SF Pro Text, system-ui"),
    rule(".stage", padding=(24, 40, 20)),
    rule(".title", letter_spacing=-0.4, line_height="37px"),
    rule(".header", gap=7),
    rule(".header.ruled", padding_bottom=10, margin_bottom=9),
    rule(".footer.ruled", padding_top=9),
    rule(".label, .note, .prose, .output, .reading, .footer", line_height="13px"),
    rule(".content, .section", gap=24),
    rule(".heading", translate_y=-0.5),
    rule(".well", height=220, gap=14, align_items="center", justify_content="center"),
    rule(".prose", width=440, gap=14, font_size=11),
    rule(".output", font_size=11, letter_spacing=0.5),
    rule(".divider", height=1, background=kit.PALETTE.rule),
]


@cache
def atlas():
    """The tiles side by side in one image."""
    graphics = Graphics(16 * len(TILESET), 16)
    graphics.no_stroke()
    for ground, marks in TILESET.values():
        for x, y, width, height, color in [(0, 0, 16, 16, ground), *marks]:
            graphics.fill(color)
            graphics.rect(x, y, width, height)
        graphics.translate(16, 0)
    return sigil.render_cpu(graphics.finish(), graphics.width, graphics.height, 1)


def tile(kind, side, **declared):
    return image(fills.frame(atlas(), kind, columns=len(TILESET)), width=side, height=side, **declared)


def tile_at(chunk, x, y):
    """The kind of tile the map has at a cell: broken columns of brick, moss and embers strewn over a floor."""
    chance = x * 73856093 ^ y * 19349663 ^ chunk * 83492791
    if x % 3 == 1 and chance & 5:
        return BRICK
    if chance % 11 == 3:
        return MOSS
    return EMBER if chance % 23 == 7 else FLOOR


@lru_cache(maxsize=CHUNKS)
def chunk(index, edit):
    """The tiles of one chunk, the cell that ``edit`` names, if any, showing the kind it gives instead."""
    kinds = [tile_at(index, cell % COLUMNS, cell // COLUMNS) for cell in range(CELLS)]
    if edit:
        cell, kind = edit
        kinds[cell] = kind
    return grid((tile(kind, TILE) for kind in kinds), grid_template_columns=f"repeat({COLUMNS}, {TILE}px)")


def edit_at(step):
    """What a step changes: a chunk, a cell of it, and a kind of tile the map does not have there."""
    index, chance = step % CHUNKS, step * 2654435761 % 2**32
    cell = chance % CELLS
    return index, cell, (tile_at(index, cell % COLUMNS, cell // COLUMNS) + 1 + chance % 3) % len(TILESET)


def elements(root):
    """An element and all that is in it."""
    yield root
    for child in root.children:
        yield from elements(child)


def readout(readings):
    """Each name and its value, a hairline between one and the next."""
    lines = [kit.output({name: value}) for name, value in readings.items()]
    return box(lines[0], ((box(classes="divider"), line) for line in lines[1:]), width=250, gap=5)


# The still is taken 0.3 seconds after the eighth change, with its wash half gone.
@sketch(size=(1120, 710), pixel_ratio=2, capture_at=5.9, tags=("Geometry/Layout", "Runtime/Caching"))
class TileMap:
    def setup(self):
        self.step = 0
        self.edits, self.revisions = [None] * CHUNKS, [0] * CHUNKS
        self.edited = {}  # when each chunk last changed
        self.flash = [signal(0.0) for _ in range(CHUNKS)]
        self.map = Tree(CHUNKS * COLUMNS * TILE, ROWS * TILE)
        self.described = []  # every element of the map as it was last described
        self.latest = self.measured()
        self.work = dict.fromkeys(self.latest, 0)  # what the change before the latest took: none was made yet
        return self.sheet()

    def update(self):
        time = self.context.clock.time
        step = motion.step_index(time, period=PERIOD)
        if step > self.step:
            self.step = step
            index, *edit = edit_at(step)
            self.edits[index] = tuple(edit)
            self.revisions[index] += 1
            self.edited[index] = time
            self.work, self.latest = self.latest, self.measured()
            self.context.tree.render(self.sheet())
        for index, since in self.edited.items():
            self.flash[index].set(motion.decay(time - since, FADE))

    def measured(self):
        """Describes and paints the map, and answers what that took."""
        self.map.paint()  # so that what the washes did since the last painting is not counted
        counts, memo = self.map.counts, chunk.cache_info()
        before, chunks = set(map(id, self.described)), self.chunks()
        self.described = list(elements(chunks))
        self.map.render(chunks)
        self.map.paint()
        done = self.map.counts - counts
        return {
            # A chunk that is remembered holds the very elements it held before, which are not described again.
            "Described nodes": sum(id(element) not in before for element in self.described),
            "Memo hits": chunk.cache_info().hits - memo.hits,
            "Patched instances": done.stated,
            "Recordings kept": done.kept,
            "Painted anew": done.recorded,
        }

    def chunks(self):
        """The map: every chunk, and over each the wash that fades by its own signal."""
        return row(box(chunk(index, edit), box(position="absolute", inset=0, background=FLASH, opacity=flash),
                       position="relative")
                   for index, (edit, flash) in enumerate(zip(self.edits, self.flash)))

    def sheet(self):
        readings = list(self.work.items())
        return kit.stage(
            row(
                row(box(tile(kind, 80, image_rendering="pixelated"), text(name, classes="label"), width=96, gap=10)
                    for kind, name in enumerate(TILESET)),
                box(text("THE SOURCE ATLAS", classes="label"),
                    text(f"Four 16 × 16 regions share one image asset. Every {PERIOD} seconds, one cell selects a "
                         "different region."),
                    text("The flash fades on a sibling of the memo. Its animation does not invalidate the chunk it "
                         "highlights."), classes="prose"),
                gap=32,
            ),
            kit.section("THE LIVE MAP", kit.well(
                row(box(text(f"CHUNK {index + 1:02}", classes="label"), text(f"revision {revision}", classes="output"),
                        width=COLUMNS * TILE, gap=8) for index, revision in enumerate(self.revisions)),
                image(self.map),
            ), note=f"{COLUMNS} × {ROWS} tiles per chunk"),
            kit.section("WORK AT THE PREVIOUS EDIT",
                        row((readout(dict(readings[first:first + 2])) for first in range(0, len(readings), 2)), gap=40),
                        note="Measured on the map alone"),
            title="Edit one tile. Keep three chunks.",
            subtitle="One atlas, four memoized regions. The warm wash marks the chunk whose description changed.",
            footer="reconcile and paint: counted here, not timed",
            ruled=True, stylesheet=STYLESHEET,
        )
