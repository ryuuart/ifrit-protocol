"""A shadow or a phosphor: one word bloomed two ways, seen through the same tube.

Both panels hold the same word in the same two colours, its halo spread
as far. On the left the halo is a filter on the word and lies under the
letters, a shadow that falls nowhere. On the right it is a second copy of
the word, blurred, that hangs a little lower and adds its light to the
ground; the sharp letters stand over it in the colour they were drawn in.
Over each panel lies the glass of a tube: dark lines at a pitch, and
corners that fall away. Nothing moves.

EDIT THESE FIRST
  SPREAD — how far both halos reach, as the deviation of their blur.
  HANG — how far under its letters the added halo stands; at 0 the two halos lie alike.
  PITCH — how far one scanline is from the next.
  CORE, HALO — the two colours. On the right the halo is added to the ground, so a dim one is enough.
"""

from sigil import kit, sketch
from sigil.elements import box, rule, text

SIZE = 62
SPREAD = 14
HANG = 31
PITCH = 6
CORE, HALO = "#9df2ff", "#2a7f96"

SHADOW = f"drop-shadow(0 0 {SPREAD}px {HALO})"
BLUR = f"blur({SPREAD}px)"

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="SF Pro Text, system-ui"),
    rule(".stage", padding=(41, 40, 22)),
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4),
    rule(".content", gap=24),
    rule(".section", gap=11),
    rule(".comparison", gap=40),
    rule(".figure", gap=7),
    rule(".well", position="relative", height=320, background="#05080d", align_items="center",
         justify_content="center"),
    rule(".word", font_family="Helvetica, Arial, sans-serif", font_size=SIZE, letter_spacing=1.5, color=CORE),
    rule(".added", position="absolute", inset=0, color=HALO, filter=BLUR, mix_blend_mode="plus-lighter",
         translate_y=HANG),
    rule(".tube", position="absolute", inset=0, background=[
        "radial-gradient(closest-side, transparent 101%, #00000057 150%)",
        f"repeating-linear-gradient(#0000001a 0 {PITCH / 2}px, transparent 0 {PITCH}px)",
    ]),
]


def panel(*content, label, code, caption):
    """What a construction makes, behind the glass of the tube."""
    return kit.figure(kit.well(*content, box(classes="tube")), label=label, code=code, caption=caption)


@sketch(size=(1000, 740))
class CrtBloom:
    def setup(self):
        core = text("PHOSPHOR", classes="word")
        under = text("PHOSPHOR", classes="word", filter=SHADOW)
        added = text("PHOSPHOR", classes="word added")
        return kit.stage(
            kit.section(
                "THE CONTROL",
                kit.comparison(
                    panel(under, label="HALO UNDER THE CORE", code=SHADOW,
                          caption="One node. The blurred coverage sits beneath the sharp letters."),
                    panel(box(added, core, position="relative"), label="HALO ADDED TO THE CORE",
                          code=f"{BLUR} + plus-lighter",
                          caption="Two layers. Their light adds where they overlap, lifting the bright core."),
                ),
                note=f"Identical word · {SIZE} px type · {SPREAD} px spread · {PITCH} px scanlines",
            ),
            kit.comparison(
                kit.section("SOURCE OVER", text(
                    "The sharp glyph covers the halo. This is a centred shadow, with its outline always tied to the "
                    "source.", classes="caption")),
                kit.section("ADDITIVE LIGHT", text(
                    "The halo contributes to the glyph as well as its surroundings. The static blurred layer is "
                    "retained as a texture.", classes="caption")),
            ),
            title="A shadow or a phosphor?",
            subtitle="Two ways to build a bloom, seen through the same tube",
            footer="Read the letter interiors as well as the spread: the compositing operation changes their "
                   "brightness.",
            ruled=True, stylesheet=STYLESHEET,
        )
