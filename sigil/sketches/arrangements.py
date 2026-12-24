"""Where a run of things goes: round a ring, round an ellipse, along a curve and in cells.

Each panel draws one arrow at every place one call answers, over the line
or the cells the call was given, with the call written under it.

EDIT THESE FIRST
  arrow() — the mark, drawn round the origin and pointing along its x axis.
  CURVE — the path the marks of two panels follow.
  PANELS — each panel's note, guide and call.
"""

from sigil import Path, kit, sketch
from sigil.arrange import along, cells, ring

LOOK = kit.PALETTE
WIDTH, HEIGHT = 340, 260
CURVE = Path.from_svg("M 30 200 C 110 -60, 210 330, 310 60")
GRID = cells(30, 30, 280, 200, columns=4, rows=3, gap=10)
BLOCK = GRID[5].union(GRID[10])
CELLS = [cell for index, cell in enumerate(GRID) if index not in (5, 6, 9, 10)] + [BLOCK]


def arrow(canvas, place) -> None:
    """The mark at a place, pointing the way it faces."""
    with canvas.state():
        canvas.apply(place.transform)
        canvas.triangle(-7, -6, 9, 0, -7, 6)


def boxes(rectangles) -> Path:
    path = Path()
    for cell in rectangles:
        path.extend(Path.rect(*cell))
    return path


PANELS = [
    ("Round a ring, clockwise from twelve", Path.circle(170, 130, 90),
     lambda: ring(170, 130, 90, 12)),
    ("Over half a turn, facing outwards", Path.circle(170, 140, 100),
     lambda: ring(170, 140, 100, 9, start="-180deg", stop="0deg", offset_rotate="auto -90deg")),
    ("Round an ellipse, by two radii", Path.ellipse(170, 130, 140, 70),
     lambda: ring(170, 130, (140, 70), 16)),
    ("Along a curve, facing along it", CURVE,
     lambda: along(CURVE, 14)),
    ("One every 24 over the middle half, unturned", CURVE,
     lambda: along(CURVE, spacing=24, start="25%", end="75%", offset_rotate=0)),
    ("In cells, four of them taken as one", boxes(CELLS),
     lambda: [cell.center for cell in CELLS]),
]


@sketch(size=(1140, 790))
class Arrangements:
    def draw(self):
        canvas = self.context.canvas
        canvas.clear(LOOK.background)
        canvas.text_style(kit.SANS, 24)
        canvas.stroke(LOOK.rule)
        canvas.fill(LOOK.foreground)
        canvas.text("Where a run of things goes", 40, 52)
        panels = cells(40, 84, 1060, 680, columns=3, rows=2, gap=20)
        for panel, (note, guide, call) in zip(panels, PANELS):
            with canvas.state():
                canvas.translate(panel.x, panel.y)
                canvas.fill(LOOK.cell)
                canvas.rect(0, 0, WIDTH, HEIGHT)
                canvas.no_fill()
                canvas.path(guide)
                canvas.no_stroke()
                canvas.fill(LOOK.warm)
                for place in call():
                    arrow(canvas, place)
                canvas.fill(LOOK.foreground)
                canvas.text(note, 0, HEIGHT + 24, font_size=14)
                canvas.fill(LOOK.figure)
                canvas.text(kit.source(call), 0, HEIGHT + 44, width=WIDTH, font_size=11, font_family=kit.MONO)
