"""Elements put down like stamps: one tree of them placed by a pen and laid by a brush, and one function of them called for every stamp.

A tree paints what it is given to a picture. That is done where the sheet is set up; a frame only says where each picture stands.
"""

from dataclasses import replace
from math import pi, sin

from sigil import Graphics, Image, Path, brush, kit, paths, shapes
from sigil.brush import Brush, Drive
from sigil.elements import Element, Tree, box, canvas, image, row, text

from brushes import paper
from brushes.covers import RULE, fitted
from brushes.forms import silhouette
from brushes.head import LEAD, STILL
from brushes.paper import CREAM, Sheet
from brushes.pears import OUTLINE, washed
from brushes.tools import PETROL, SOOT, STICK, VERMILION, named

HIGH = 184                                      # both wells
LEFT, RIGHT = 557, 785                          # and how wide each of them is

# A postage stamp: a tree of elements, and one picture of it.

POSTAGE, TEETH = (120, 144), 12                 # larger than it is ever put down, and how far one hole of its edge is from the next


def perforated(pen: Graphics) -> None:
    """Paper torn along a row of holes on every side."""
    wide, high = POSTAGE
    holes = [Path.circle(x, y, 0.3 * TEETH) for x in range(0, wide + 1, TEETH) for y in (0, high)]
    holes += [Path.circle(x, y, 0.3 * TEETH) for y in range(TEETH, high, TEETH) for x in (0, wide)]
    pen.no_stroke()
    pen.fill(CREAM)
    pen.path(paths.subtract(Path.rect(0, 0, wide, high), paths.union(*holes)))


def washed_pear(width: int, height: int) -> Image:
    sheet = Sheet(width, height)
    left, top, wide, high = OUTLINE.bounds()
    scale = 0.8 * height / high
    washed(sheet, named("Watercolour"), 0.42 * width - scale * (left + wide / 2), 0.52 * height - scale * (top + high / 2), scale)
    return sheet.image()


def postage() -> Element:
    return box(
        canvas(perforated, width=POSTAGE[0], height=POSTAGE[1], position="absolute", left=0, top=0),
        image(washed_pear(98, 94), width=98, height=94),
        row(text("One pear", font_size=14, font_weight=700, letter_spacing=-0.2), text("1", font_size=24, font_weight=700, color=VERMILION, line_height=1),
            justify_content="space-between", align_items="flex-end"),
        width=POSTAGE[0], height=POSTAGE[1], padding=(11, 11, 10, 11), justify_content="space-between", color=PETROL)


def franked(time) -> Element:
    """The one picture under a pen that moves it, and as the tip of a brush."""
    stamp = Tree(*POSTAGE).picture(postage())
    held = Graphics(*POSTAGE)
    held.draw(stamp)

    above = shapes.curve([(-40, 58), (150, 38), (330, 54), (597, 36)])
    below, laid = shapes.curve([(26, 128), (190, 143), (370, 131), (531, 146)]), Graphics(LEFT, HIGH)
    brush.paint(laid, below, Brush(size=70, tip=held, spacing=1.04, size_by=Drive("pressure")), color="white", pressure=(0.55, 1, 0.85, 0.55))

    def draw(pen: Graphics):
        pen.draw(laid)
        for number in range(8):
            along = (number / 8 + 0.02 * time()) % 1
            x, y, way = above.point_at_length(along * above.length())
            with pen.state():
                pen.translate(x, y)
                pen.rotate(way)
                pen.scale(0.32 + 0.12 * sin(pi * along))
                pen.draw(stamp, -POSTAGE[0] / 2, -POSTAGE[1] / 2)
    return kit.figure(kit.well(draw, height=HIGH, padding=0), label="A tree of elements, placed by a pen and then stamped by a brush",
                      code="stamp = Tree(120, 144).picture(postage())    pen.draw(stamp)    Brush(tip=held)",
                      caption="Laid out and painted once, when the sheet is set up. Above, a pen moves, turns and sizes that one picture in every frame. "
                              "Below, it is the tip of a brush. A tip has to say how large it is and a picture does not, so held is a graphics with the picture drawn on it.")


# Proofs of one stick on one paper: a function of what differs, and a picture for each call of it.

PROOF, COUNT = (86, 122), 8
JUG, _ = fitted(silhouette(STILL), 74, 72, 3)


def rubbed(pressed: float) -> tuple[Image, float]:
    """The jug rubbed with a stick held so hard, and how much of the hollows under it that fills."""
    sheet = Sheet(74, 72, x=500)
    sheet.passage("lead", SOOT, 0.8).lay(lambda pen: brush.paint(pen, JUG, LEAD, color="white", size=1.4))
    sheet.passage("dry", SOOT).lay(lambda pen: brush.fill(pen, JUG, replace(STICK, size=9, opacity=pressed), color="white", fill_rule=RULE))
    hollows = (paper.inside(JUG, 74, 72, RULE) > 0.5) & (sheet.land < 0.3)
    return sheet.image(), float(sheet.share()[hollows].mean())


def proof(number: int, pressed: float) -> Element:
    """A proof, from its number and how hard the stick was held."""
    jug, filled = rubbed(pressed)
    deep = filled > 0.1
    return box(
        row(text(f"No. {number}", font_size=9, font_weight=700), text("hollows" if deep else "hills", font_size=9, color=VERMILION if deep else SOOT), justify_content="space-between"),
        image(jug, width=74, height=72),
        box(box(width=f"{pressed:.0%}", height=4, background=VERMILION if deep else SOOT), background="#ddd3bd"),
        width=PROOF[0], height=PROOF[1], padding=(12, 6, 8, 6), justify_content="space-between", background=CREAM, color=SOOT)


def hung(time) -> Element:
    """The proofs on a line to dry, swinging."""
    tree = Tree(*PROOF)
    proofs = [tree.picture(proof(number, number / COUNT)) for number in range(1, COUNT + 1)]
    line, first, last = shapes.curve([(0, 22), (RIGHT / 2, 40), (RIGHT, 22)]), 58, RIGHT - 58

    def draw(pen: Graphics):
        pen.no_fill()
        pen.stroke(SOOT)
        pen.stroke_width(1)
        pen.path(line)
        pen.no_stroke()
        for number, each in enumerate(proofs):
            x, y, _ = line.point_at_length(first + (last - first) * number / (COUNT - 1))
            with pen.state():
                pen.translate(x, y)
                pen.rotate(0.035 * sin(1.7 * time() - 0.9 * number) + 0.02 * sin(2.9 * time() + 2.1 * number))
                pen.draw(each, -PROOF[0] / 2, -5)
                pen.fill(kit.PALETTE.warm)
                pen.rect(-2.5, -8, 5, 14)
    return kit.figure(kit.well(draw, height=HIGH, padding=0), label="One function of elements, called for every stamp",
                      code="proofs = [tree.picture(proof(number, number / 8)) for number in range(1, 9)]    pen.draw(each)",
                      caption="Eight calls and eight pictures, when the sheet is set up. The farther along the line, the harder the stick was held: the bar says how hard. "
                              "The word changes once a tenth of the hollows is filled. In every frame a pen hangs the same pictures again, swinging. "
                              "They are paint by then: an element hears the pointer, and a stamp does not.")


def part(time) -> Element:
    return kit.columns(franked(time), hung(time), spans=(5, 7))
