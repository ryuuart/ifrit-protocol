"""One card worn five ways: its ground is a setting, and what it shows is a child.

The same card takes a flat colour, a gradient and a colour that moves
with the clock. The last two hold a pill of blue gel, every length of
which is a fraction of its height: one is always small, and one is small
for two seconds and large for the next two. Five cards stand in three
equal columns, and the short row keeps their width.

EDIT THESE FIRST
  card() — the component: a title, a ground and what stands under them.
  TINT — the gel's colour, from which all of its own are mixed.
  gel() — the pill, painted step by step from its halo to its highlight.
"""

from functools import partial
from math import sin

from sigil import Path, kit, sketch
from sigil.color import mix, with_alpha
from sigil.elements import Shadow, Tree, box, grid, linear_gradient, paint, radial_gradient, rule, text

SLATE = (0.10, 0.13, 0.18)
RAMP = linear_gradient("to bottom right", (0.28, 0.10, 0.38), (0.07, 0.28, 0.35))
TINT = (0.10, 0.64, 0.96)

STYLESHEET = [
    kit.stylesheet(spacious=False, plain=True),
    rule(":root", font_family="system-ui"),
    rule(".card", height=204, padding=18, border_radius=12),
]


def card(title, ground, content):
    return kit.well(text(title, classes="label"), content, classes="card", background=ground)


def remark(words):
    return text(words, classes="caption")


def gel(height):
    """A pill of gel: light from under it, a recess and a lit edge, and a highlight across its upper half."""
    tint = partial(mix, TINT, space="srgb")
    body = linear_gradient((tint("black", 0.82), 0), (tint("black", 0.52), 0.18), (tint("black", 0.22), 0.49),
                           (TINT, 0.68), (tint((0.78, 0.96, 1), 0.52), 0.88), (tint("black", 0.60), 1))
    glow = linear_gradient(("#ffffff00", 0.55), (with_alpha(tint("white", 0.86), 0.64), 0.865),
                           (with_alpha(tint("white", 0.25), 0.154), 1))
    vignette = radial_gradient("transparent", ("transparent", 0.37), ((0.015, 0.035, 0.08, 0.34), 0.67))
    highlight = linear_gradient(((1, 1, 1, 0.9), 0.045), ("#ffffff00", 0.445))

    def lens(across, down):
        return Path.rounded_rect(0.028 * across, 0.045 * down, 0.944 * across, 0.435 * down, 0.2175 * down)

    return box(width=112, height=height, border_radius=height / 2, paint=[
        paint.shadow(Shadow(0, 0.14 * height, 0.22 * height, color=with_alpha(tint("white", 0.15), 0.24))),
        paint.fill(body),
        paint.layer(paint.fill(glow), blend_mode="screen", clip=True),
        paint.fill(vignette),
        paint.stroke(with_alpha(tint("black", 0.55), 0.6), alignment="inside"),
        paint.shadow(
            Shadow(-0.36, -0.77, 0.6, 0.885, (0.015, 0.035, 0.09, 0.72), inset=True),
            Shadow(0.36, 0.77, 0.6, 0.885, (0.82, 0.94, 1, 0.85), inset=True),
            Shadow(0, 0.06 * height, 0.12 * height, 0.09 * height, with_alpha(tint("black", 0.64), 0.315), inset=True)),
        paint.layer(paint.fill(highlight, lens), clip=True),
    ])


def centred(content):
    return box(content, flex_grow=1, align_items="center", justify_content="center")


@sketch(size=(1020, 620), capture_at=2.5)
class SurfaceComponents:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)

    def draw(self):
        time = self.context.clock.time
        wave = 0.5 + 0.5 * sin(time)
        self.tree.render(kit.stage(
            grid(
                card("Solid", SLATE, remark("The ground is one flat colour.")),
                card("Gradient", RAMP, remark("The same setting takes a gradient.")),
                card("Live fill", (0.08, 0.18 + 0.18 * wave, 0.28 + 0.20 * wave),
                     remark("The colour is worked out every frame.")),
                card("Gel · fixed size", SLATE, centred(gel(36))),
                card("Gel · resizing", SLATE, centred(gel(36 if time % 4 < 2 else 80))),
                grid_template_columns="repeat(3, 1fr)", gap=18,
            ),
            title="Components for VFX",
            subtitle="Settings + children",
            footer="One card · three grounds · one gel at two heights · a shared grid",
            ruled=True,
        ))
        return self.tree
