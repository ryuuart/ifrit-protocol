"""Where CSS puts a box: what it is measured against, where it stands unasked, and the line texts share."""

from sigil import kit, sketch
from sigil.elements import Tree, box, grid, row, rule, text

PALETTE = kit.PALETTE

RULES = (
    rule(".ground", width="100%", height=170, border_width=1, border_color=PALETTE.rule, padding=12, font_size=11,
         color=PALETTE.ash),
    rule(".inner", width=170, height=100, padding=12, background=PALETTE.rule),
    rule(".loose", position="absolute", padding=(5, 9), background=PALETTE.warm, color=PALETTE.background,
         font_size=11),
    rule(".cell", height=30, overflow="hidden", background=PALETTE.rule, color=PALETTE.figure, padding=(7, 8),
         font_size=11),
    rule(".line", width="100%", gap=16, border_width="0 0 1px", border_color=PALETTE.rule, padding="0 0 10px"),
)


def held(outer: str, inner: str, **loose):
    """A box out of the flow, in a box in a ground, each of which is positioned or not."""
    return box(f"position: {outer}",
               box(f"position: {inner}", box("absolute", classes="loose", **loose), classes="inner", position=inner),
               classes="ground", position=outer, gap=8)


def words(alignment: str):
    return row(text("Forty", font_size=40), text("Twenty", font_size=20), text("Eleven over\ntwo lines", font_size=11),
               classes="line", align_items=alignment)


@sketch(size=(1200, 590))
class LayoutRules:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=[kit.STYLESHEET, *RULES], background=PALETTE.background)

    def draw(self):
        self.tree.render(kit.stage(
            kit.comparison(
                kit.figure(held("relative", "relative", right=8, bottom=8), label="Against the box it is in",
                           code="right=8, bottom=8", caption="Its parent is positioned, so that is its containing block."),
                kit.figure(held("relative", "static", right=8, bottom=8), label="Against the ground",
                           code="right=8, bottom=8", caption="Its parent is static, and is passed over for the next."),
                kit.figure(held("relative", "static"), label="With no inset",
                           code='position="absolute"', caption="It stands where its parent would put it alone."),
            ),
            kit.comparison(
                kit.figure(words("baseline"), label="On one line", code='align_items="baseline"',
                           caption="By the first line each text stands on."),
                kit.figure(words("end"), label="On one edge", code='align_items="end"',
                           caption="By the bottom of each text's box."),
                kit.figure(grid(box("minmax(0, 1fr)", classes="cell"), box("minmax(0, 2fr)", classes="cell"),
                                grid_template_columns="minmax(0, 1fr) minmax(0, 2fr)", gap="0 8px", width="100%"),
                           label="Tracks from nothing", code='"minmax(0, 1fr) minmax(0, 2fr)"',
                           caption="A zero is a length with no unit, as CSS has it."),
            ),
            title="Layout rules", subtitle="Where CSS puts a box, and what it is measured against",
        ))
        return self.tree
