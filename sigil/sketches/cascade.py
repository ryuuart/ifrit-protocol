"""What flows down a tree: one card whose number, outline and square all take their colour from the card.

The card states a colour, a type and two variables, and what is in it states
only what it changes. A third of a second in, the card's colour turns from
ink to red and all that inherits it eases over together; the number is how
far it has come. A chart beside the card has every colour of that way, those
still to come as a tint. Under it stand the parts of the card, each with what it states itself and what it
takes from above, asked of the tree in every frame.

Below, words take the colour of the box they are put in, a swatch takes the
accent nearest it, and two drawings stand side by side, one drawn afresh in
every frame and one that keeps its pixels.

EDIT THESE FIRST
  BEFORE, AFTER — the card's colour before the change and after it.
  SWITCH_AT, FADE, EASING — when the colour changes, how long that takes in seconds, and how it gets there.
  card() — what stands in the card; the key of each part names its row in the tree under it.
"""

from math import cos, sin

from sigil import Graphics, kit, sketch
from sigil.color import css, mix, with_alpha
from sigil.compositor import previous, solid, stack
from sigil.elements import Tree, box, canvas, grid, image, row, rule, span, text, var
from sigil.motion import ease
from sigil.text import layout

INK, RED, GREY, SOFT, HAIR = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "ash", "sky", "rule"))
FIELD, PAPER = kit.PALETTE.cell, kit.PALETTE.background
BEFORE, AFTER = INK, RED
GIVEN = {"BEFORE": BEFORE, "AFTER": AFTER}
SWITCH_AT, FADE, EASING = 0.30, 0.9, "quad-out"
FIGURE = dict(font_family=kit.SANS, font_size=160, font_weight=700, font_variant_numeric="tabular-nums")
SHOWN = 1.5  # how many seconds the chart of the change runs over
WIDTH, HEIGHT = 265, 196  # the fields at the foot

STYLESHEET = [
    kit.STYLESHEET,
    rule(".panel", background=PAPER, padding=var("gutter")),
    rule(".small", padding=18, gap=14, align_items="flex-start", height=HEIGHT, font_size=13),
]


def share_after(seconds):
    """How far the card's colour has come from the one to the other, so long after it was given the other."""
    return ease(EASING)(min(1.0, max(0.0, seconds / FADE)))


def color_after(seconds):
    return mix(BEFORE, AFTER, share_after(seconds), "srgb")


def written(color):
    """A colour as six digits: none here is seen through."""
    return css(color)[:7]


def property_row(words, **stated):
    return row(box(width=24, height=24, background="currentcolor", key=f"Square of {words.lower()}"), text(words), key=words,
               classes="panel", color=var("accent"), gap=12, align_items="center", variables=stated)


def relative(size):
    return box(text("1 em"), key=f"1 em of {size}", font_size=size, padding="1em", background=PAPER)


def white_before(figure):
    """How far the first stroke of a figure stands from where the figure starts: a 1 fills less of its width than a 6."""
    return layout(figure[0], **FIGURE).outline().bounds()[0]


def card(color, share, tags):
    figure = f"{share:.0%}"
    return kit.well(
        box(text(figure, **FIGURE, letter_spacing="-0.03em", line_height=0.75, translate_x=-white_before(figure), key="Number"),
            text("of the way over, in the same inherited color", font_size=16, key="Words"),
            text("The base inherits. ", span("This run changes only color. ", color=GREY),
                 span("A whole style stands alone.", font_family=kit.MONO, font_size=12, color=INK), key="Sentence"),
            row(property_row("Parent accent"), property_row("Nearer override", accent=INK), gap=16),
            justify_content="space-between", height="100%"),
        grid(box(width=116, height=116, stroke="currentcolor", stroke_width=3, stroke_align="inside", key="Outline"),
             box(width=116, height=116, background="currentcolor", key="Square"),
             relative(9), relative(17),
             text("1.5 em of 14", font_size="1.5em", key="1.5 em", grid_column=2, align_self="end", white_space="nowrap"),
             position="absolute", right=20, top=30, bottom=20, width=248, grid_template_columns="116px 116px",
             grid_template_rows="auto auto 1fr", align_items="start", justify_items="start", column_gap=16, row_gap=41),
        canvas(tags, position="absolute", inset=0),
        key="Card", height=372, padding=(30, 20, 20), place="stretch", position="relative",
        font_size=14, color=color, transition=f"{FADE}s {EASING}", variables={"accent": GREY, "gutter": 12})


def said(pen, words, x, y, color=GREY, align="left", weight=400, size=11):
    pen.no_stroke()
    pen.fill(color)
    pen.text_style(kit.SANS, size, font_weight=weight, font_variant_numeric="tabular-nums")
    pen.text_align(align)
    pen.text(words, x, y)


def way(time, given_at):
    """Every colour the card has on its way, under the share of the way it has then come, what is to come as a tint."""
    def draw(pen):
        left, top, foot = 34, 6.5, pen.height - 20.5
        scale = (pen.width - left) / SHOWN

        def height(share):
            return foot - share * (foot - top)

        for share in (0, 0.5, 1):
            pen.stroke(HAIR)
            pen.line(left, height(share), pen.width, height(share))
            said(pen, f"{share:.0%}", 0, height(share) + 4)
        pen.no_stroke()
        for unit in range(int(pen.width - left)):
            color, top_of = color_after(unit / scale - given_at), height(share_after(unit / scale - given_at))
            pen.fill(color if unit / scale <= time else mix(color, PAPER, 0.78, "srgb"))
            pen.rect(left + unit, top_of, 1, foot - top_of)
        for second in (0, given_at, given_at + FADE):
            pen.stroke(INK)
            pen.line(left + second * scale, foot, left + second * scale, foot + 5)
            said(pen, f"{second:.2f} s" if second else "0", left + second * scale, foot + 17, align="center")
        pen.stroke(INK)
        pen.line(left, foot, pen.width, foot)
        if time > SHOWN:
            return
        now = left + time * scale
        pen.line(now, top, now, foot)
        pen.fill(PAPER)
        pen.stroke_width(2)
        pen.circle(now, height(share_after(time - given_at)), 5)

    return canvas(draw, height=262)


def source_of(placed, name):
    """The nearest element, from one outward, that states a declaration or a variable by this name, or has a rule that does."""
    stated = (placed.element.declared, *(each.declared for each in placed.rules))
    if any(name in declared or name in (declared.get("variables") or {}) for declared in stated):
        return placed
    return source_of(placed.parent, name)


def value_of(placed, name):
    """What a declaration or a variable comes to at an element: a colour, or a size as words."""
    value = placed.inherited[name] if name in placed.inherited else placed.inherited["variables"][name]
    return f"{value:g} px" if isinstance(value, (int, float)) else written(value)


def parts_of(placed, depth=0):
    """The parts of the card that have a name, in the order they stand, each with how deep it is among them."""
    named = placed.key is not None
    if named:
        yield placed, depth
    for child in placed.children:
        yield from parts_of(child, depth + named)


def adoption():
    """One element made here, before either of the two boxes it is then put in."""
    built_first = row(box(width=34, height=34, background=var("figure")),
                      box(text("Built before its parent"), text("Adopted into this tree"), gap=2), gap=14, align_items="center")
    return kit.well(
        box(built_first, color=RED, variables={"figure": INK}),
        box(built_first, color=INK, variables={"figure": SOFT}),
        classes="small", justify_content="space-evenly")


def nesting():
    def line(words, **stated):
        return row(box(width=34, height=34, flex_shrink=0, background=var("accent", SOFT)),
                   text(words, flex_grow=1, flex_basis=0), gap=14, align_items="center", width="100%", variables=stated)

    return kit.well(
        line("No property set: var() gives its fallback"),
        line("A property set on the row reaches the swatch", accent=RED),
        line("The next row sets the same property for itself", accent=INK),
        classes="small", justify_content="space-evenly")


def scopes(pen):
    """Draws in the colour and the type of the element it stands in, but for one state of its own."""
    pen.no_stroke()
    pen.circle(35, 44, 17)
    pen.text("The node supplies\ncolor and type", 68, 40)
    with pen.state():
        pen.fill(INK)
        pen.circle(35, 98, 17)
        pen.text("A push / pop gives\none local scope", 68, 94)
    pen.circle(35, 152, 17)
    pen.text("The state before it\nis back", 68, 148)


# The card as it is written, and what stands at the end of each of its lines: the number of the part that the line is.
WRITTEN = [
    ("kit.well(", None), ("    text(…, font_size=160),", 1), ('    text("The base inherits. ", …),', 3),
    ('    box(stroke="currentcolor"),', 6), ('    box(background="currentcolor"),', 7), ('    text(…, font_size="1.5em"),', 10),
    ("    …,", None), ("    color=color,", "now"), ("    font_size=14,", None), (f'    transition="{FADE}s {EASING}",', None),
    ('    variables={"accent": GREY,', None), ('               "gutter": 12},', None), (")", None)]


def as_written(given):
    """The card's own lines, each part's with its number, and the changing one with what it is given."""
    ends = {None: None, "now": text(given, color=GIVEN[given], font_family=kit.MONO, font_size=14, font_weight=700)}
    return row(kit.listing(*(line for line, _ in WRITTEN), marked="color=color", line_height="22px", flex_grow=1),
               box(box(ends[end] if end in ends else kit.tag(end), height=22, justify_content="center", align_items="flex-end")
                   for _, end in WRITTEN))


@sketch(size=(1200, 1328), capture_at=0.70)
class Cascade:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.dot = Graphics(WIDTH, HEIGHT)
        self.given_at = None  # when the card was given its other color, which is at the first frame past SWITCH_AT

    def trail(self):
        angle = self.context.clock.time * 3
        self.dot.clear()
        self.dot.no_stroke()
        self.dot.fill(RED)
        self.dot.circle(WIDTH / 2 + cos(angle) * 58, HEIGHT / 2 + sin(angle) * 58, 8)
        return stack(solid(FIELD), previous(), solid(with_alpha(FIELD, 14 / 255)), self.dot)

    def tags(self, pen):
        """The number of each part of the card, over its top left corner."""
        left, top = self.tree.bounds("Card")[:2]
        numbered = (placed for placed, depth in parts_of(self.tree.find("Card")) if depth == 1)
        for number, placed in enumerate(numbered, 1):
            x, y = placed.bounds[:2]
            pen.no_stroke()
            pen.fill(INK)
            pen.rect(x - left, y - top - 19, 16, 15)
            said(pen, f"{number}", x - left + 8, y - top - 7.5, PAPER, "center", 700, 10.5)

    def lanes(self, pen):
        """The card and its parts, a row for each, and down it a lane for each thing they hand on.

        A dot is where one is stated and a line how far that reaches. What
        states one again has a line of its own, a step to the right.
        """
        rows = [*parts_of(self.tree.find("Card"))]
        pitch, first, wide = 22, 210, (pen.width - 210) / 4

        def middle(at):
            return 34 + pitch * at

        said(pen, "part", 0, 11)
        for at, (placed, depth) in enumerate(rows):
            pen.stroke(HAIR)
            pen.line(0, middle(at) - 11.5, pen.width, middle(at) - 11.5)
            if depth == 1:
                said(pen, f"{sum(deep == 1 for _, deep in rows[:at + 1])}", 0, middle(at) + 4, INK, weight=700, size=12)
            said(pen, placed.key, 8 + 14 * depth if depth else 0, middle(at) + 4, INK, weight=400 if depth else 700, size=12)
        for lane, name in enumerate(("color", "font_size", "accent", "gutter")):
            x = first + lane * wide
            said(pen, name if lane < 2 else f'var("{name}")', x + 26, 11)
            sources = [source_of(placed, name) for placed, _ in rows]
            for at, (placed, depth) in enumerate(rows):
                value, reached = value_of(placed, name), [below for below, source in enumerate(sources) if source is placed]
                said(pen, value, x + 26, middle(at) + 4, *((INK, "left", 700) if reached else (GREY,)), size=12)
                if not reached:
                    continue
                color, own = value if value.startswith("#") else GREY, x + 4 + 10 * depth
                with pen.state():
                    pen.stroke(color)
                    pen.stroke_width(2)
                    pen.line(own, middle(at), own, middle(reached[-1]))
                    for below in reached[1:]:
                        pen.line(own, middle(below), x + 20, middle(below))
                    pen.no_stroke()
                    pen.fill(color)
                    pen.circle(own, middle(at), 4.5)
            stated = sum(source is placed for source, (placed, _) in zip(sources, rows))
            said(pen, f"stated {stated}, taken {len(rows) - stated}", x + 26, middle(len(rows)) + 5, INK, size=12)
        pen.stroke(INK)
        pen.line(0, middle(len(rows)) - 11.5, pen.width, middle(len(rows)) - 11.5)
        said(pen, f"{len(rows)} in all", 0, middle(len(rows)) + 5, INK, size=12)

    def draw(self):
        time = self.context.clock.time
        if time < SWITCH_AT:
            self.given_at = None
        elif self.given_at is None:
            self.given_at = time
        given, given_at = ("BEFORE", SWITCH_AT) if self.given_at is None else ("AFTER", self.given_at)
        now = color_after(time - given_at)
        self.tree.render(kit.stage(
            kit.columns(
                kit.section("One card", card(GIVEN[given], share_after(time - given_at), self.tags),
                            note="It states a color. What is in it states only what it changes.", code="kit.well(…, color=color)"),
                kit.section("The color on its way", way(time, given_at), kit.table(
                    [[box(words, color=color if name == "Now" else INK, font_weight=700 if name == "Now" else 400)
                      for words in (row(box(width=16, height=16, background=color), name, gap=8), at, color)]
                     for name, at, color in (
                         ("Before", f"until {given_at:.2f} s", written(BEFORE)), ("Now", f"{time:.2f} s", written(now)),
                         ("After", f"from {given_at + FADE:.2f} s", written(AFTER)))],
                    heads=("The card's color", "at", "comes to")),
                            code=f'transition="{FADE}s {EASING}"'),
                spans=(8, 4)),
            kit.columns(
                kit.section("Who states, and who takes", canvas(self.lanes, height=34 + 22 * 13 + 11),
                            note="A dot is where a value is stated, a line how far it reaches."),
                kit.section("What the card says", as_written(given),
                            text("In red, the one line that is given another value. No part of the card is told.",
                                 classes="caption")),
                spans=(8, 4)),
            kit.columns(
                kit.section("Read where it lands", kit.comparison(
                    kit.figure(adoption(), label="The tree carries the color", code="box(built_first, color=…)",
                               caption="The words take their new parent's color, and the swatch the figure color its new "
                                       "parent sets."),
                    kit.figure(nesting(), label="The nearest property wins", code='var("accent", SOFT)',
                               caption="A property set above reaches every box under it; one set nearer shadows it.")),
                            note="Not where the code that built it ran."),
                kit.section("Drawn in the tree", kit.comparison(
                    kit.figure(canvas(scopes, height=HEIGHT, background=FIELD, font_size=13, color=RED),
                               label="Draw again", code="canvas(scopes, color=RED, …)",
                               caption="Fresh shapes inherit the node's type and color; the last shows the restored scope."),
                    kit.figure(image(self.trail(), height=HEIGHT, background=FIELD), label="Keep the pixels",
                               code="stack(solid(FIELD), previous(), …)",
                               caption="A translucent ground leaves a trail. This same surface survives the card's color "
                                       "update.")),
                            note="One is drawn anew in every frame, one is drawn over."),
                spans=(6, 6)),
            title="What flows down a tree",
            subtitle="One card, one parent voice: what is in it changes only the fields it names.",
            footer="Type, color, classes and properties resolve through the mounted tree, wherever the code that built "
                   "a node ran.",
        ))
        return self.tree
