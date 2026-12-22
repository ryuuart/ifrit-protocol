"""Where a run of things goes: round a ring, round an ellipse, along a curve and in cells.

Each panel draws one arrow at every place one call answers, over the line
or the cells the call was given, with the call written under it.

EDIT THESE FIRST
  arrow() — the mark, drawn round the origin and pointing along its x axis.
  CURVE — the path the marks of two panels follow.
  PANELS — each panel's note, call, guide and places.
"""

from sigil import Path, arrange, kit, sketch

LOOK = kit.PALETTE
WIDTH, HEIGHT = 340, 260
CURVE = Path.from_svg("M 30 200 C 110 -60, 210 330, 310 60")
GRID = arrange.cells(30, 30, 280, 200, columns=4, rows=3, gap=10)
BLOCK = GRID[5].union(GRID[10])
CELLS = [cell for index, cell in enumerate(GRID) if index not in (5, 6, 9, 10)] + [BLOCK]


def arrow(canvas, place) -> None:
    """The mark at a place, pointing the way it faces."""
    with canvas.state():
        canvas.apply(place.transform)
        canvas.triangle(-7, -6, 9, 0, -7, 6)


def boxes(cells) -> Path:
    path = Path()
    for cell in cells:
        path.extend(Path.rect(*cell))
    return path


PANELS = [
    ("Round a ring, clockwise from twelve", "ring(170, 130, 90, 12)",
     Path.circle(170, 130, 90), arrange.ring(170, 130, 90, 12)),
    ("Over half a turn, facing outwards",
     'ring(170, 140, 100, 9, start="-180deg",\n     sweep="180deg", offset_rotate="auto -90deg")',
     Path.circle(170, 140, 100),
     arrange.ring(170, 140, 100, 9, start="-180deg", sweep="180deg", offset_rotate="auto -90deg")),
    ("Round an ellipse, by two radii", "ring(170, 130, (140, 70), 16)",
     Path.ellipse(170, 130, 140, 70), arrange.ring(170, 130, (140, 70), 16)),
    ("Along a curve, facing along it", "along(CURVE, 14)",
     CURVE, arrange.along(CURVE, 14)),
    ("One every 24 over the middle half, unturned",
     'along(CURVE, spacing=24, start="25%",\n      end="75%", offset_rotate=0)',
     CURVE, arrange.along(CURVE, spacing=24, start="25%", end="75%", offset_rotate=0)),
    ("In cells, four of them taken as one",
     "grid = cells(30, 30, 280, 200, columns=4, rows=3,\n             gap=10); grid[5].union(grid[10])",
     boxes(CELLS), [cell.center for cell in CELLS]),
]


@sketch(size=(1140, 790))
class Arrangements:
    def draw(self):
        canvas = self.context.canvas
        canvas.clear(LOOK.ground)
        canvas.text_font(kit.SANS, 24)
        canvas.stroke(LOOK.rule)
        canvas.fill(LOOK.ink)
        canvas.text("Where a run of things goes", 40, 52)
        panels = arrange.cells(40, 84, 1060, 680, columns=3, rows=2, gap=20)
        for panel, (note, call, guide, places) in zip(panels, PANELS):
            with canvas.state():
                canvas.translate(panel.x, panel.y)
                canvas.fill(LOOK.cell)
                canvas.rect(0, 0, WIDTH, HEIGHT)
                canvas.no_fill()
                canvas.path(guide)
                canvas.no_stroke()
                canvas.fill(LOOK.warm)
                for place in places:
                    arrow(canvas, place)
                canvas.fill(LOOK.ink)
                canvas.text(note, 0, HEIGHT + 24, size=14)
                canvas.fill(LOOK.figure)
                canvas.text(call, 0, HEIGHT + 44, size=11, family=kit.MONO)
