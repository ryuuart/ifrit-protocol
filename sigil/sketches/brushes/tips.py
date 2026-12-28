"""A brush made of two pictures: a tip and a grain. The tips as they are drawn, a page of elements among them, and what a tooth is."""

from dataclasses import replace

import numpy as np

from sigil import Graphics, Image, Path, brush, kit, render_cpu, shapes
from sigil.brush import Brush, Drive
from sigil.elements import Element, box, canvas, image, text
from sigil.page import Element as Tree
from sigil.page import Page, column, row
from sigil.page import text as line
from sigil.text import layout

from brushes import paper, stamps
from brushes.paper import CREAM, Sheet, baked, covered
from brushes.tools import SOOT, VERMILION

FINE = 128                                      # pixels along the longer side of a tip


def shaped(path: Path) -> Image:
    """A path as the picture of a tip: white where it covers."""
    left, top, width, height = path.bounds()
    scale = FINE / max(width, height)
    return baked(lambda pen: (pen.no_stroke(), pen.fill("white"), pen.fill_rule("evenodd"), pen.path(path.transformed(
        (scale, 0, 0, scale, FINE / 2 - scale * (left + width / 2), FINE / 2 - scale * (top + height / 2)))))[-1], FINE, FINE, 1)


def read_as_tip(drawing: np.ndarray) -> Image:
    """A tip from a drawing in greys: the darker a pixel is, the more the tip covers there."""
    pixels = np.full((*drawing.shape, 4), 255, np.uint8)
    pixels[..., 3] = np.clip(255 * (1 - drawing) + 0.5, 0, 255)
    return paper.picture(pixels)


def chisel() -> Image:
    """A soft-edged chisel, dark on white, as the shape of a tip is drawn or scanned."""
    down, across = np.mgrid[-1:1:FINE * 1j, -1:1:FINE * 1j]
    off = np.hypot(across / 0.98, down / 0.62)
    return read_as_tip(np.clip((off - 0.5) / 0.5, 0, 1) ** 1.4)


def bristles() -> Image:
    """The end of a hog brush as it is seen from the paper: some forty hairs, no two alike."""
    chance = np.random.default_rng(4)
    turn, out = chance.uniform(0, 2 * np.pi, 54), np.sqrt(chance.random(54))
    at = np.stack([0.45 * out * np.cos(turn), 0.24 * out * np.sin(turn)], 1)
    return baked(lambda pen: (pen.no_stroke(), pen.translate(FINE / 2, FINE / 2), pen.scale(FINE), pen.instances(
        Path.circle(0, 0, 0.5), at, scale=chance.uniform(0.03, 0.09, 54), fill=np.column_stack([np.ones((54, 3)), chance.uniform(0.5, 1, 54)])))[-1], FINE, FINE, 1)


LEAF = Path.polygon(np.concatenate([np.stack([side * 0.27 * np.sin(np.pi * at) ** 0.8 * (1 - 0.3 * at), at - 0.5], 1)
                                    for side, at in ((1, np.linspace(0, 1, 40)), (-1, np.linspace(1, 0, 40)))]))
CHIP = Path.polygons([[(-0.47, -0.47), (0.31, -0.47), (0.31, 0.31), (-0.47, 0.31)], [(0.19, 0.19), (0.5, 0.19), (0.5, 0.5), (0.19, 0.5)]])
QUILL = Path.polygon([(-0.5, 0.07), (-0.36, -0.10), (0.42, -0.10), (0.5, 0.02), (0.40, 0.10), (-0.42, 0.13)])

# A page of elements as a tip: laid out and set in type like any other, and then put down like a stamp.

TICKET = 132, 74


def ticket(number: str = "0417", day: str = "27 DEC") -> Tree:
    return column(
        row(line("ADMIT ONE", font_size=11, font_weight=700, letter_spacing=0.6), line(number, font_size=11, color=VERMILION), justify_content="space-between"),
        line(day, font_size=25, font_weight=700, letter_spacing=-0.6, line_height=1),
        line("one pear, one jug", font_size=9),
        gap=3, padding=8, width=TICKET[0], height=TICKET[1], justify_content="space-between", background=CREAM, color=SOOT, border=f"1.5px solid {SOOT}", border_radius=5)


def printed(tree: Tree) -> Image:
    """A page as a picture, which is what a tip or a drawing may be given whatever the page has in it."""
    return render_cpu(Page(*TICKET, stylesheet=kit.page_stylesheet(spacious=False)).picture(tree), *TICKET, pixel_ratio=3, reference=False)


def as_plate(picture: Image) -> Image:
    """The page cut in rubber: what is dark on it covers, and its paper does not."""
    pixels = np.frombuffer(picture.rgba8(), np.uint8).reshape(picture.height, picture.width, 4) / 255
    light = pixels[..., :3].mean(-1) * pixels[..., 3] + (1 - pixels[..., 3])
    return read_as_tip(np.clip(light * 1.15, 0, 1))


PRINTED = printed(ticket())
TIPS: dict[str, tuple[Image, dict, str]] = {
    "A chisel": (chisel(), {}, "drawn soft"),
    "A block": (shaped(Path.rect(-0.5, -0.5, 1, 1)), dict(roundness=0.45), "a felt pen"),
    "A chip": (shaped(CHIP), {}, "two squares"),
    "A quill": (shaped(QUILL), dict(follow=False, rotate="-35deg"), "cut, and held at one angle"),
    "Hairs": (bristles(), dict(spacing=0.03), "54 of them"),
    "A leaf": (shaped(LEAF), dict(spacing=0.52, rotate="70deg", rotate_by=Drive("random", (-0.5, 0.5))), "dabs far apart"),
    "A letter": (shaped(layout("a", font_family="Helvetica", font_size=100, font_weight=700).outline()), dict(spacing=0.8), "with its hole"),
    "A page": (as_plate(PRINTED), dict(spacing=1.12, size=46), "laid out, set in type"),
}
WIDE, HIGH = 1360 / 9, 90
ARC = shapes.curve([(12, 66), (44, 30), (100, 34), (138, 62)])
PRESSURE = (0.35, 1, 0.9, 0.3)


def tipped(name: str, tip: Image | None = None) -> Brush:
    given, (own, says, _) = {}, TIPS[name]
    return Brush(**{"size": 30, "tip": tip or own, "spacing": 0.09, "flow": 0.7, "size_by": Drive("pressure", (0.35, 1)), **says, **given})


def grained(tip: Image) -> Image:
    """A tip with the grain worked into it, so that the grain rides on the dab. A brush has no word for a second picture."""
    pixels = np.frombuffer(tip.rgba8(), np.uint8).reshape(tip.height, tip.width, 4).copy()
    ground = np.repeat(np.repeat(paper.land(tip.height // 2 + 1, tip.width // 2 + 1), 2, 0), 2, 1)[:tip.height, :tip.width]
    pixels[..., 3] = pixels[..., 3] * np.clip((ground - 0.45) / 0.2, 0.0, 1)
    return paper.picture(pixels)


def crossing() -> Element:
    """Every tip along one arc: with no grain, with a grain that rides on the dab, and over the hills of the paper."""
    def strip(how: str, change=lambda tip: tip) -> Image:
        sheet = Sheet(round(WIDE * len(TIPS)), HIGH, x=300)
        sheet.passage(how, SOOT)
        for number, (name, (tip, *_)) in enumerate(TIPS.items()):
            tool = tipped(name, change(tip))
            if how == "dry" and tool.spacing < 0.2:             # many dabs lie on one another here, so each is a light one
                tool = replace(tool, flow=0.15, flow_by=Drive("pressure", (0.3, 1)))
            arc = ARC.transformed((1, 0, 0, 1, number * WIDE, 0))
            sheet.lay(lambda pen: brush.paint(pen, arc, tool, color="white", pressure=PRESSURE, seed=3), (number * WIDE - 8, 0, WIDE + 16, HIGH))
        return sheet.image()

    def shown(tip: Image):
        def draw(pen: Graphics):
            pen.no_stroke()
            pen.fill(SOOT)
            with pen.layer():
                pen.rect(0, 0, pen.width, pen.height)
                with pen.layer(blend_mode="destination-in"):
                    wide = pen.height * tip.width / max(tip.height, tip.width * pen.height / pen.width)
                    pen.image(tip, 0, (pen.height - wide * tip.height / tip.width) / 2, wide, wide * tip.height / tip.width)
        return canvas(draw, width=74, height=74)

    share = lambda tip: f"{covered(tip).mean():.0%} of its square"
    heads = [box(shown(tip), text(name, classes="label"), text(f"{said}, {share(tip)}", classes="caption"), gap=4, padding=(0, 10, 8, 0)) for name, (tip, _, said) in TIPS.items()]
    rows = [("No grain", "tip=TIP", strip("ink")), ("Grain on the dab", "tip=grained(TIP)", strip("ink", grained)), ("Grain in the paper", 'sheet.passage("dry")', strip("dry"))]
    said = ["It covers what it touches.", "The dabs draw it out into threads.", "It stands still, and pressing goes down into it. The paper is made here."]
    return box(
        box(box(text("The tip", classes="label"), text("A picture. Where it is dark here it covers.", classes="caption"), gap=3, padding=(0, 14, 0, 0)), *heads, display="grid", grid_template_columns=f"{WIDE}px repeat({len(TIPS)}, {WIDE}px)"),
        *(box(box(text(name, classes="label"), text(code, classes="code"), text(why, classes="caption"), gap=3, width=WIDE, padding=(6, 12, 0, 0)),
              image(picture, width=WIDE * len(TIPS), height=HIGH), flex_direction="row") for (name, code, picture), why in zip(rows, said)), gap=0)


# What a tooth is, asked of the pixels: one stroke pressed from nothing to all, and how much of it lies on the hills and in the hollows.

LONG, BROAD = 420, 46


def proof() -> list[tuple[str, str, str, Image, dict]]:
    """Three ways to have a grain, each with how much it hides on the hills and in the hollows as the hand comes down."""
    ground = paper.land(BROAD * paper.FINE, LONG * paper.FINE)
    pixels = np.full((*ground.shape, 4), 255, np.uint8)
    pixels[..., 3] = np.clip((ground - 0.45) / 0.2, 0, 1) * 255
    band = Path.line(0, BROAD / 2, LONG, BROAD / 2)
    even = Brush(size=34, spacing=0.06, tip=Path.rect(-0.5, -0.5, 1, 1), flow=0.2, flow_by=Drive("pressure", (0, 0.5, 2)))
    # A pattern has a pixel to a unit, so the paper is drawn at the size of its pixels and shown at half of that.
    stencil = replace(even, size=68, paper=paper.picture(pixels).pattern())
    larger = render_cpu(_painted(band.transformed((2, 0, 0, 2, 0, 0)), stencil, 2), 2 * LONG, 2 * BROAD, reference=False)
    stock = Sheet(LONG, BROAD).passage("ink", SOOT, 1).lay(lambda pen: brush.paint(pen, band, brush.charcoal, color="white", size=34, pressure=(0, 1)))
    hills = Sheet(LONG, BROAD).passage("dry", SOOT, 1).lay(lambda pen: brush.paint(pen, band, even, color="white", pressure=(0, 1)))
    through = Sheet(LONG, BROAD).passage("ink", SOOT, 1)
    through.cover = covered(larger)
    through.show(np.s_[:, :])
    made = []
    for name, code, said, sheet in (
            ("Through a stencil", "Brush(paper=image.pattern())", "All that a brush has of a paper: the hollows are shut, and pressing never fills them.", through),
            ("Over the hills", 'sheet.passage("dry")', "The paper of this sheet. Light, a stick takes the tops. Pressed, it goes down to the pinholes.", hills),
            ("By chance", "brush.charcoal", "The stock tool alone. Each dab may miss. No hill is asked, so no other stroke misses there.", stock)):
        middle = np.s_[12 * paper.FINE:(BROAD - 12) * paper.FINE]
        share, land = sheet.share()[middle], ground[middle]
        slots = np.array_split(np.arange(share.shape[1]), 24)
        lines = {side: [(float(slot.mean() / share.shape[1]), float(share[:, slot][where[:, slot]].mean())) for slot in slots]
                 for side, where in (("hills", land > 0.7), ("hollows", land < 0.3))}
        made.append((name, code, said, sheet.image(), lines))
    return made


def _painted(path: Path, tool: Brush, scale: float):
    pen = Graphics(LONG * scale, BROAD * scale)
    brush.paint(pen, path, tool, color="white", pressure=(0, 1))
    return pen.finish()


def how_wide() -> Element:
    """How wide a dab is as a share of its brush, over the pressure from none to all."""
    lines = {}
    for name, tool in (("ink", brush.ink), ("charcoal", brush.charcoal), ("nib", brush.nib)):
        steady = replace(tool, size=10, size_by=[drive for drive in tool.size_by if drive.input == "pressure"], scatter=0, bristles=1)
        dabs = brush.dabs(Path.line(0, 0, 400, 0), steady, pressure=(0, 1))
        lines[name] = list(zip(np.linspace(0, 1, 11), np.interp(np.linspace(0, 1, 11), dabs.position[:, 0] / 400, dabs.scale[:, 0] / (10 * tool.dab))))
    return kit.figure(kit.chart(lines, marked="ink", height=140, x_ticks={0: "none", 1: "pressed"}, y=(0, 1), y_ticks=(0, 0.5, 1), y_tick_format=".0%",
                                names_at={"ink": 0.5, "charcoal": 0.3, "nib": 0.5}),
                      label="How wide, for a pressure", caption="As a share of the brush. A nib does not mind.")


def stamped() -> Element:
    """The page itself: placed by a drawing like any picture, and put down along a line as the tip of a brush."""
    cards = [printed(ticket(number, day)) for number, day in (("0415", "25 DEC"), ("0416", "26 DEC"), ("0417", "27 DEC"))]

    def draw(pen: Graphics):
        for number, card in enumerate(cards):
            with pen.state():
                pen.translate(78 + number * 146, 72 + 7 * (number - 1) ** 2)
                pen.rotate((number - 1) * 0.12)
                pen.image(card, -TICKET[0] / 2, -TICKET[1] / 2, *TICKET)
        path = shapes.curve([(520, 90), (750, 50), (1020, 98), (1310, 62)])
        tool = Brush(size=100, tip=PRINTED, spacing=1.2, size_by=Drive("pressure"))
        brush.paint(pen, path, tool, color="white", pressure=(0.62, 1.05, 0.9, 0.5))
    return kit.figure(kit.well(draw, height=150, padding=0), label="A page, placed three times and then stamped along a line",
                      code='pen.image(card, ...)    brush.paint(pen, line, Brush(size=100, tip=card, spacing=1.2, size_by=Drive("pressure")), color="white")',
                      caption="A tip keeps its colours where the stroke is white. It turns with the line and is as large as the hand is heavy.")


def part(time) -> Element:
    figures = [kit.figure(image(picture, width="100%", height=BROAD * 0.76), kit.chart(lines, marked="hollows", height=92, x_ticks={0: "none", 1: "pressed"}, y=(0, 1), y_ticks=(0, 0.5, 1), y_tick_format=".0%"),
                          label=name, code=code, caption=said) for name, code, said, picture, lines in proof()]
    return box(crossing(), kit.comparison(*figures, how_wide()), stamped(), stamps.part(time), gap=26)
