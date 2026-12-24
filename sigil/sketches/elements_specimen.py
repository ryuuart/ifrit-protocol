"""What an element can be painted with: every paint declaration of sigil.elements on one sheet.

Each cell is one small tile, or a few, stating the declaration its label
names: the box's own paint in the first two rows, fills laid against
the box in the third, the transforms in the fourth, the group and the
order of painting in the fifth, an image fitted to its room in the sixth,
text in the seventh, and in the last text whose spans are set apart and
text that stands in columns. Nothing moves.

EDIT THESE FIRST
  SPECIMENS — the cells, each a label and what is shown above it.
  tile() — the tile most cells restate.
  DIAL — the picture the image cells fit to their room.
"""

from math import pi

from sigil import Graphics, kit, sketch
from sigil.elements import (Element, Shadow, Tree, box, canvas, conic_gradient, grid, image, linear_gradient,
                            radial_gradient, row, span, text)

PALETTE = kit.PALETTE
SOFT = Shadow(0, 6, 16, color="#000000cc")
CJK = f"'Hiragino Sans', 'Noto Sans CJK JP', 'Yu Gothic', {kit.SANS}"
COLUMNS = 6


def tile(**declared) -> Element:
    """The tile a cell restates: a declaration given here replaces the tile's own."""
    return box(**{"width": 64, "height": 44, "background": PALETTE.sky, **declared})


def dial() -> Graphics:
    """A picture twice as wide as it is tall, so that every way of fitting it shows."""
    surface = Graphics(120, 60)
    surface.clear("#3d5a80")
    surface.no_stroke()
    surface.fill(PALETTE.warm)
    surface.circle(30, 30, 22)
    surface.fill(PALETTE.foreground)
    surface.rect(70, 10, 40, 40)
    return surface


def disc(graphics: Graphics) -> None:
    graphics.no_stroke()
    graphics.fill(PALETTE.cool)
    graphics.circle(graphics.width / 2, graphics.height / 2, graphics.height / 2 - 2)


DIAL = dial()

SPECIMENS = [
    ("background", tile()),
    ("border_width 3", tile(border_width=3, border_color=PALETTE.foreground)),
    ("border_radius 14", tile(border_radius=14)),
    ("border_radius (22, 0)", tile(border_radius=(22, 0), border_width=2, border_color=PALETTE.foreground)),
    ("border_width (0, 0, 4, 0)", tile(border_width=(0, 0, 4, 0), border_color=PALETTE.warm)),
    ("opacity 0.4", tile(opacity=0.4)),

    ("box_shadow", tile(border_radius=8, box_shadow=SOFT)),
    ("a shadow's spread", tile(border_radius=8, box_shadow=Shadow(spread=6, color=PALETTE.warm))),
    ("two shadows", tile(border_radius=8, box_shadow=[Shadow(4, 4, color=PALETTE.warm), Shadow(8, 8, color=PALETTE.cool)])),
    ("an inset shadow", tile(border_radius=8, box_shadow=Shadow(0, 4, 6, color="#00000099", inset=True))),
    ("under a see-through background",
     tile(background="#9fb6e855", border_radius=8, box_shadow=Shadow(6, 6, 6, color=PALETTE.warm))),
    ("round and into uneven corners", tile(border_radius=(20, 0), box_shadow=[SOFT, Shadow(blur=8, color="#ffffffaa", inset=True)])),

    ("linear_gradient", tile(background=linear_gradient(PALETTE.warm, PALETTE.sky))),
    ("linear_gradient 135deg, a stop at 0.6",
     tile(background=linear_gradient("135deg", (PALETTE.warm, 0.6), PALETTE.sky))),
    ("linear_gradient to top right, any shape",
     row(tile(width=30, background=linear_gradient("to top right", PALETTE.rose, PALETTE.cool)),
                                           tile(height=22,
                                                background=linear_gradient("to top right", PALETTE.rose, PALETTE.cool)),
                                           gap=6, align_items="center")),
    ("radial_gradient",
     tile(background=radial_gradient(PALETTE.foreground, PALETTE.sky, PALETTE.background), border_radius=10)),
    ("radial_gradient, a circle at left top",
     tile(background=radial_gradient(PALETTE.warm, PALETTE.rule, at="left top", shape="circle", size="farthest-side"))),
    ("conic_gradient from 90deg",
     tile(width=44, border_radius=22,
          background=conic_gradient(PALETTE.rose, PALETTE.warm, PALETTE.sky, PALETTE.rose, start="90deg"))),

    ("rotate 20deg", tile(rotate="20deg")),
    ("scale 0.6", tile(scale=0.6)),
    ("scale_x 0.4 from the left", tile(scale_x=0.4, transform_origin="left center")),
    ("skew_x -20deg", tile(skew_x="-20deg")),
    ("translate_x 50%", tile(translate_x="50%")),
    ("rotate about a corner", tile(rotate=pi / 8, transform_origin=(0, 0))),

    ("mix_blend_mode multiply",
     box(tile(), tile(background=PALETTE.warm, mix_blend_mode="multiply", margin_top=-22, margin_left=30))),
    ("mix_blend_mode screen",
     box(tile(), tile(background=PALETTE.warm, mix_blend_mode="screen", margin_top=-22, margin_left=30))),
    ("blur 3", tile(blur=3)),
    ("z_index 1 on the first", row(tile(z_index=1, background=PALETTE.warm), tile(margin_left=-30))),
    ("overflow hidden", box(tile(width=90, margin_left=-20, margin_top=-10, rotate="15deg"),
                            width=64, height=44, overflow="hidden", border_radius=12, background=PALETTE.rule)),
    ("display none on the middle",
     row(tile(width=20), tile(display="none"), tile(width=20, background=PALETTE.warm), gap=4)),

    ("an image fills", image(DIAL, width=64, height=64)),
    ("object_fit contain", image(DIAL, width=64, height=64, object_fit="contain", background=PALETTE.rule)),
    ("object_fit cover", image(DIAL, width=64, height=64, object_fit="cover")),
    ("object_fit none", image(DIAL, width=64, height=64, object_fit="none")),
    ("cut to round corners", image(DIAL, width=64, height=64, object_fit="cover", border_radius=32)),
    ("inside padding and a border", image(DIAL, width=80, height=64, object_fit="cover", border_radius=16, padding=6,
                                          border_width=2, border_color=PALETTE.foreground, background=PALETTE.rule)),

    ("text_shadow", text("Shadow", font_size=22, font_weight=700, text_shadow=Shadow(2, 2, color=PALETTE.rose))),
    ("a blurred text_shadow",
     text("Glow", font_size=22, font_weight=700, text_shadow=Shadow(blur=8, color=PALETTE.sky))),
    ("two text shadows", text("Echo", font_size=22, font_weight=700,
                              text_shadow=[Shadow(2, 2, color=PALETTE.rose), Shadow(4, 4, color=PALETTE.cool)])),
    ("text_shadow, inherited",
     box(text("One"), text("Two"), text_shadow=Shadow(1.5, 1.5, color=PALETTE.rose), font_size=18)),
    ("text in a turned box",
     box(text("Turned", font_size=16), padding=(4, 10), background=PALETTE.rule, border_radius=6,
                                 rotate="-12deg")),
    ("a canvas", canvas(disc, width=64, height=44)),

    ("a span's font_weight and color",
     text("Signal ", span("lost", font_weight=700, color=PALETTE.rose), font_size=16)),
    ("a span in a span",
     text("on ", span("channel ", span(3, color=PALETTE.warm), text_decoration="underline"), font_size=16)),
    ("a span's font_size and font_family",
     text("from ", span("A", font_size=30, font_family=kit.MONO, font_style="italic"), " to z", font_size=16)),
    ("spans break as one paragraph", text("One ", span("paragraph", color=PALETTE.sky), " breaks where ",
                                          span("the line", font_weight=700), " ends", font_size=13, width=110,
                                          text_align="center")),
    ("a shadow under every span", text("Cast ", span("by all", color=PALETTE.warm), font_size=18, font_weight=700,
                                       text_shadow=Shadow(2, 2, color=PALETTE.rose))),
    ("writing_mode vertical-rl", text("\u7e26\u66f8\u304d\u306e\u6587\u7ae0\u3001", span("sigil", color=PALETTE.warm),
                                      font_size=14, height=62, writing_mode="vertical-rl", font_family=CJK)),
]


def cell(label: str, shown: Element) -> Element:
    return box(box(shown, flex_grow=1, align_items="center", justify_content="center"),
               text(label, font_size=11, color=PALETTE.ash, text_align="center"),
               gap=8, padding=10, background=PALETTE.cell, border_radius=8)


@sketch(size=(1200, 1020))
class ElementsSpecimen:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=20, gap=12, background=PALETTE.background,
                         color=PALETTE.foreground, font_family=kit.SANS)

    def draw(self):
        self.tree.render([
            text("What an element is painted with", font_size=18, font_weight=600),
            grid((cell(label, shown) for label, shown in SPECIMENS),
                 grid_template_columns=f"repeat({COLUMNS}, 1fr)", grid_auto_rows="1fr", gap=10, flex_grow=1),
        ])
        return self.tree
