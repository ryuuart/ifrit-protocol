"""One plate under CSS's filters, masks, corner shapes, repeating gradients and motion path, each a declaration.

Every figure is the same small plate, and under it are the declarations it
was given over its own. The first row filters it, the last of those
filtering the striped ground beneath it and not the plate. The second row
masks it and says how a gradient repeats. The third cuts its corners, and
its border and its shadow follow the cut. The last stands it along a curve
and draws one small image two ways. Nothing moves here.

EDIT THESE FIRST
  plate() — what is filtered, masked, cut and moved.
  FIGURES — the declarations, shown as they are written.
"""

import functools

import sigil
from sigil import Graphics, Path, filters, kit, sketch
from sigil.elements import Shadow, Tree, box, canvas, grid, image, linear_gradient, text

PALETTE = kit.PALETTE
WIDTH, HEIGHT = 262, 116
STRIPES = f"repeating-linear-gradient(45deg, {PALETTE.rule} 0 6px, {PALETTE.cell} 6px 12px)"


def plate(*held, **declared):
    """The plate every figure starts from: a word on a warm ground, over whatever is declared."""
    return box(*(held or (text("Signal", font_size=26, font_weight=700),)),
               **{"width": 150, "height": 72, "background": PALETTE.warm, "color": PALETTE.background,
                  "padding": (16, 24), **declared})


def draw_curve() -> Path:
    curve = Path()
    curve.move_to(24, 84)
    curve.bezier_curve_to(80, -20, 150, 160, 238, 34)
    return curve


def draw_marks() -> sigil.Image:
    """An image six pixels across and four down."""
    drawing = Graphics(6, 4)
    drawing.no_stroke()
    for index, row_of in enumerate(("w.cc.w", ".wccw.", "r.ww.r", "rr..rr")):
        for column, mark in enumerate(row_of):
            drawing.fill({"w": PALETTE.warm, "c": PALETTE.cool, "r": PALETTE.rose, ".": PALETTE.rule}[mark])
            drawing.rect(column, index, 1, 1)
    return sigil.render_cpu(drawing.finish(), 6, 4)


# What the declarations are written with.
curve, marks, glow = draw_curve(), draw_marks(), functools.partial(filters.glow, radius=14, color=PALETTE.warm)
fade, light = linear_gradient("to right", "black", "transparent"), linear_gradient("to right", "black", "white")
edge = dict(border_radius=22, border_width=5, border_color=PALETTE.foreground,
            box_shadow=Shadow(6, 6, 0, color=PALETTE.cool))


def along(**declared):
    """Five small plates, a fifth of the curve apart, and the curve itself."""
    small = [box(width=26, height=14, background=PALETTE.warm, position="absolute", offset_path=curve,
                 offset_distance=f"{25 * index}%", **declared) for index in range(5)]
    return box(canvas(draw_guide, position="absolute", inset=0), small, position="absolute", inset=0)


def draw_guide(graphics):
    graphics.no_fill()
    graphics.stroke(PALETTE.ash)
    graphics.path(curve)


FIGURES = [
    lambda: plate(filter="blur(3px)"),
    lambda: plate(filter="hue-rotate(150deg) saturate(1.4)"),
    lambda: plate(filter=glow),
    lambda: plate(background="#ffffff22", color=PALETTE.foreground, backdrop_filter="blur(5px) brightness(1.6)"),

    lambda: plate(mask_image=fade),
    lambda: plate(mask_image=light, mask_mode="luminance"),
    lambda: plate(background=linear_gradient("45deg", PALETTE.warm, (PALETTE.rose, "18px"), spread_method="reflect")),
    lambda: plate(background=f"repeating-radial-gradient(circle, {PALETTE.warm} 0 5px, {PALETTE.rose} 5px 10px)"),

    lambda: plate(corner_shape="squircle", **edge),
    lambda: plate(corner_shape="bevel", **edge),
    lambda: plate(corner_shape="scoop", **edge),
    lambda: plate(corner_shape="notch round", **edge),

    lambda: along(),
    lambda: along(offset_rotate="0deg"),
    lambda: image(marks, width=150, height=72, object_fit="contain", object_position="left"),
    lambda: image(marks, width=150, height=72, object_fit="cover", image_rendering="pixelated"),
]


def figure(call):
    """What a call answers on a striped ground, over the call."""
    return box(box(call(), height=HEIGHT, background=STRIPES, position="relative", overflow="hidden",
                   align_items="center", justify_content="center"),
               text(kit.source(call), font_size=9.5, color=PALETTE.ash, font_family=kit.MONO), gap=8, min_width=0)


@sketch(size=(1160, 748))
class ElementDoors:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=24, gap=16, background=PALETTE.background,
                         color=PALETTE.foreground, font_family=kit.SANS)

    def draw(self):
        self.tree.render([
            text("Filters, masks, corners and paths as declarations", font_size=18, font_weight=600),
            grid([figure(call) for call in FIGURES], grid_template_columns="repeat(4, 1fr)", gap=(16, 20)),
        ])
        return self.tree
