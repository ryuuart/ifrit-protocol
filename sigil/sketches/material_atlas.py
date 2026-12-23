"""One sheet of eight wedges, cut by position and by the JSON two sprite tools write beside a sheet.

A cut answers sequences: runs of frames by name, each frame an image. By
position there is one, "all", row by row. TexturePacker writes no
animations, so frames whose names share a stem make a run in the order of
their numbers. Aseprite writes tags, each a run from one frame to another.
A place past the end of a run goes round again. The wedges widen by an
eighth of a turn a cell, so a run read out of order shows. Nothing moves.

EDIT THESE FIRST
  COLUMNS, ROWS — the grid the sheet is drawn and cut on.
  CELL — the pixels along one cell's side.
  PLAYHEAD — the place in the run the wrapping strip begins at.
"""

import json
import re
from math import pi

import sigil
from sigil import Graphics, kit, sketch
from sigil.elements import Tree, rule
from sigil.fills import frame, region

COLUMNS, ROWS = 4, 2
CELL = 64
PLAYHEAD = 6

TEXTURE_PACKER = """{
  "frames": {
    "walk_01": {"frame": {"x":0,"y":0,"w":64,"h":64}},
    "walk_02": {"frame": {"x":64,"y":0,"w":64,"h":64}},
    "walk_03": {"frame": {"x":128,"y":0,"w":64,"h":64}},
    "walk_04": {"frame": {"x":192,"y":0,"w":64,"h":64}},
    "idle_01": {"frame": {"x":0,"y":64,"w":64,"h":64}},
    "idle_02": {"frame": {"x":64,"y":64,"w":64,"h":64}}
  },
  "meta": {"size": {"w":256,"h":128}}
}"""

ASEPRITE = """{
  "frames": [
    {"filename":"0","frame":{"x":0,"y":0,"w":64,"h":64}},
    {"filename":"1","frame":{"x":64,"y":0,"w":64,"h":64}},
    {"filename":"2","frame":{"x":128,"y":0,"w":64,"h":64}},
    {"filename":"3","frame":{"x":192,"y":0,"w":64,"h":64}},
    {"filename":"4","frame":{"x":0,"y":64,"w":64,"h":64}},
    {"filename":"5","frame":{"x":64,"y":64,"w":64,"h":64}},
    {"filename":"6","frame":{"x":128,"y":64,"w":64,"h":64}},
    {"filename":"7","frame":{"x":192,"y":64,"w":64,"h":64}}
  ],
  "meta": {
    "size": {"w":256,"h":128},
    "frameTags": [
      {"name":"open","from":0,"to":3},
      {"name":"shut","from":4,"to":7}
    ]
  }
}"""

SHEET = [
    kit.PLAIN_SHEET,
    rule(":root", family="system-ui"),
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4),
    rule(".comparison", gap=18),
    rule(".well", height=208),
]


def draw_sheet() -> sigil.Image:
    """Eight cells, each a wedge an eighth of a turn wider than the last."""
    drawing = Graphics(COLUMNS * CELL, ROWS * CELL)
    drawing.clear((0.10, 0.12, 0.16))
    drawing.no_stroke()
    for index in range(COLUMNS * ROWS):
        row, column = divmod(index, COLUMNS)
        x, y = column * CELL, row * CELL
        drawing.fill((0.14 + 0.02 * index, 0.16, 0.22))
        drawing.rect(x + 2, y + 2, CELL - 4, CELL - 4)
        drawing.fill((0.98, 0.72 - 0.05 * index, 0.30 + 0.07 * index))
        drawing.arc(x + CELL / 2, y + CELL / 2, CELL - 20, CELL - 20, -pi / 2, -pi / 2 + pi / 4 * (index + 1), "pie")
    return sigil.render_cpu(drawing.finish(), COLUMNS * CELL, ROWS * CELL)


def by_position(sheet, columns, rows):
    return {"all": [frame(sheet, index, columns=columns, rows=rows) for index in range(columns * rows)]}


def by_name_stem(sheet, written):
    """The frames whose names are alike up to a number at the end, in the order of the numbers."""
    runs = {}
    for name, entry in json.loads(written)["frames"].items():
        stem, number = re.fullmatch(r"(.*?)[_\- ]*(\d*)", name).groups()
        runs.setdefault(stem, []).append((int(number or -1), region(sheet, *entry["frame"].values())))
    return {stem: [picture for _, picture in sorted(run, key=lambda each: each[0])] for stem, run in runs.items()}


def by_frame_tag(sheet, written):
    """The frames from one end of each tag to the other."""
    read = json.loads(written)
    pictures = [region(sheet, *entry["frame"].values()) for entry in read["frames"]]
    return {tag["name"]: pictures[tag["from"]:tag["to"] + 1] for tag in read["meta"]["frameTags"]}


def strip(run, start=0, count=4):
    """``count`` frames of a run side by side from ``start``, going round past its end."""
    def draw(graphics):
        side = (graphics.width - 20) / count
        for place in range(count):
            graphics.image(run[(start + place) % len(run)], 10 + place * side, (graphics.height - side) / 2,
                           side - 4, side - 4)
    return draw


def cell(label, code, caption, draw):
    return kit.figure(kit.well(draw), label=label, code=code, caption=caption)


@sketch(size=(1100, 880), capture_at=0.05)
class MaterialAtlas:
    def setup(self):
        sheet = draw_sheet()
        grid = by_position(sheet, COLUMNS, ROWS)
        packed = by_name_stem(sheet, TEXTURE_PACKER)
        tagged = by_frame_tag(sheet, ASEPRITE)

        self.tree = Tree(*self.context.size, sheet=SHEET)
        self.tree.render(kit.stage(
            kit.section("01  CUT BY POSITION", kit.comparison(
                cell("THE SOURCE SHEET", "the sheet, whole", "Eight wedges progress by 45° in a four-by-two sheet.",
                     lambda graphics: graphics.image(sheet, 10, (graphics.height - 154) / 2, 308, 154)),
                cell("FIRST FOUR FRAMES", f"by_position(sheet, {COLUMNS}, {ROWS})", "Row-major indices 0–3.",
                     strip(grid["all"])),
                cell("NEXT FOUR FRAMES", "… the second row of it", "Continue the same sequence at index 4.",
                     strip(grid["all"], start=4)),
            ), note="One sheet feeds a continuous, row-major sequence."),
            kit.section("02  READ THE AUTHORING METADATA", kit.comparison(
                cell("NAME STEM → WALK", "by_name_stem(sheet, json)",
                     "TexturePacker derives walk from the numbered name stem.", strip(packed["walk"])),
                cell("FRAME TAG → SHUT", "by_frame_tag(sheet, json)", "Aseprite derives shut from its frame tag.",
                     strip(tagged["shut"])),
                cell("WRAPPING PLAYHEAD", f'strip(packed["walk"], start={PLAYHEAD}) · wrapping',
                     f"Playhead {PLAYHEAD} wraps a four-frame run to 2, 3, 0, 1.",
                     strip(packed["walk"], start=PLAYHEAD)),
            ), note="Names and tags group the same pixels; playback wraps."),
            title="A sheet becomes a sequence",
            subtitle="Regions select pixels; metadata supplies a reading order",
            footer="Each frame is an ordinary texture region. Sequence lookup wraps the index for the caller.",
            ruled=True,
        ))

    def draw(self):
        return self.tree
