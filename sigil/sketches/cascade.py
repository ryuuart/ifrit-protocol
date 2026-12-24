"""What flows down a tree: one card whose number, outline and square all take their colour from the card.

The card states a type and a colour, and what is in it states only what it
changes. A third of a second in, the card's colour turns from warm to cool
and all that inherits it eases over together. Under it words take the
colour of the box they are put in, a swatch takes the accent nearest it,
and two drawings stand side by side, one drawn afresh in every frame and
one that keeps its pixels.

EDIT THESE FIRST
  WARM, COOL — the card's colour before the change and after it.
  SWITCH_AT, FADE — when the colour changes, and how it gets there.
  STYLESHEET — the type each class of text is set in.
"""

from math import cos, sin

from sigil import Graphics, kit, sketch
from sigil.color import with_alpha
from sigil.compositor import previous, solid, stack
from sigil.elements import Tree, box, canvas, image, row, rule, span, text, var

PALE = (0.90, 0.93, 0.97)
TEAL = (0.38, 0.85, 0.80)
WARM = (1.00, 0.67, 0.28)
COOL = (0.44, 0.64, 1.00)
UNBOUND = (0.42, 0.45, 0.52)
PANEL = (0.05, 0.07, 0.10)
SWITCH_AT = 0.30
FADE = "900ms quad-out"
WIDTH, HEIGHT = 501, 178
SANS = "SF Pro Text, system-ui"

STYLESHEET = [
    kit.stylesheet(plain=True),
    rule(":root", font_family=SANS, font_size=11, line_height=1.18),
    rule(".header", gap=8),
    rule(".title", line_height="normal", letter_spacing=-0.4),
    rule(".comparison", gap=18),
    rule(".label", color=kit.PALETTE.foreground),
    rule(".eyebrow", color=kit.PALETTE.foreground),
    rule(".output", font_family=SANS, letter_spacing=0.5),
]
CARD = [
    rule(".label", letter_spacing=1.3),
    rule(".number", font_size=48, letter_spacing=-0.6),
    rule(".panel", background=PANEL, padding=var("gutter"), border_width=0, border_radius=0),
]


def property_row(words, **stated):
    return row(box(width=24, height=24, background="currentcolor"), text(words), classes="panel",
               color=var("accent"), gap=12, align_items="center", variables=stated)


def relative(size):
    return box(text("1 em"), font_size=size, padding="1em", background=PANEL)


def card(color):
    return kit.well(
        text("FLOW THROUGH A TREE", classes="label"),
        row(text("18.4", classes="number"),
            box(text("units / second", font_size=16), text("same inherited color"), gap=5),
            box(flex_grow=1),
            box(width=42, height=42, stroke="currentcolor", stroke_width=1.5),
            box(width=42, height=42, background="currentcolor"),
            gap=18, align_items="center"),
        text("The base inherits. ", span("This run changes only color. ", color=TEAL),
             span("A whole style stands alone.", font_family="Helvetica", font_size=12, color=PALE)),
        row(property_row("Parent accent"), property_row("Nearer override", accent=WARM), gap=22),
        row(relative(9), relative(17), text("1.5 em of 14 px", font_size="1.5em"), gap=20, align_items="center"),
        width=660, height=328, padding=24, gap=18, font_size=14, color=color, transition=FADE, stylesheet=CARD,
        variables={"accent": TEAL, "gutter": 12})


def reading():
    values = {"Base type": "14 px", "Number class": "48 px", "Parent color": "warm → cool", "Transition": "900 ms",
              "Gutter property": "12 px", "Relative type": "21 px"}
    lines = [part for name, value in values.items()
             for part in (box(height=1, background=kit.PALETTE.rule), kit.output({name: value}))]
    return kit.well(
        text("WHAT THE CARD INHERITS", classes="eyebrow"),
        box(lines[1:], gap=5),
        text("Watch the number, outline and filled square ease together. Their color comes from one ancestor.",
             classes="caption"),
        width=332, height=328, padding=22, gap=24)


def adoption():
    built_first = box(text("Built before its parent"), text("Adopted into this tree"), gap=12)
    swatch = box(width=38, height=38, background=var("figure"))
    return kit.well(
        built_first,
        row(swatch, text("The figure color is read where it lands.", font_size=13), gap=14, align_items="center"),
        height=152, padding=24, gap=22, font_size=15, color=TEAL, variables={"figure": WARM})


def nesting():
    def line(words, **stated):
        return row(box(width=36, height=22, margin=3, background=var("accent", UNBOUND)), text(words), gap=16,
                   align_items="center", variables=stated)

    return kit.well(
        line("No property set: var() gives its fallback"),
        line("A property set on the row reaches the swatch", accent=TEAL),
        line("The next row sets the same property for itself", accent=WARM),
        height=152, padding=20, gap=10, font_size=14, color=PALE)


def scopes(pen):
    """Draws in the colour and the type of the element it stands in, but for one state of its own."""
    pen.no_stroke()
    pen.circle(48, 48, 38)
    pen.text("The node supplies color and type", 84, 53)
    with pen.state():
        pen.fill(WARM)
        pen.circle(48, 120, 38)
        pen.text("A push / pop gives one local scope", 84, 125)
    pen.circle(455, 120, 24)


@sketch(size=(1100, 1150), capture_at=0.70)
class Cascade:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.dot = Graphics(WIDTH, HEIGHT)

    def trail(self):
        angle = self.context.clock.time * 3
        self.dot.clear()
        self.dot.no_stroke()
        self.dot.fill(TEAL)
        self.dot.circle(WIDTH / 2 + cos(angle) * 58, HEIGHT / 2 + sin(angle) * 58, 16)
        return stack(previous(), solid(with_alpha(PANEL, 14 / 255)), self.dot)

    def draw(self):
        self.tree.render(kit.stage(
            row(card(WARM if self.context.clock.time < SWITCH_AT else COOL), reading(), gap=28),
            kit.comparison(
                kit.figure(adoption(), label="THE TREE CARRIES THE COLOR", code="Build first, adopt later",
                           caption="The words take their new parent's color, and the swatch the figure color its new "
                                   "parent sets."),
                kit.figure(nesting(), label="THE NEAREST PROPERTY WINS", code='var("accent", UNBOUND)',
                           caption="A property set above reaches every box under it; one set nearer shadows it."),
            ),
            kit.comparison(
                kit.figure(canvas(scopes, height=HEIGHT, background=PANEL, font_size=14, color=TEAL),
                           label="DRAW AGAIN", code="canvas(scopes)",
                           caption="Fresh shapes inherit the node's type and color; the final dot shows the restored "
                                   "scope."),
                kit.figure(image(self.trail(), height=HEIGHT), label="KEEP THE PIXELS",
                           code="image(stack(previous(), ...))",
                           caption="A translucent ground leaves a trail. This same retained surface survives the "
                                   "card's color update."),
            ),
            title="What flows through a composition",
            subtitle="One card, one parent voice · local declarations change only the fields they name",
            footer="Type, color, classes and properties resolve through the mounted tree, wherever the code that built "
                   "a node ran.",
            ruled=True,
        ))
        return self.tree
