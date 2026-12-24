"""A shadow or a phosphor: one word bloomed two ways, seen through the same tube.

Both panels hold the same word in the same two colours, its halo spread
as far. On the left the halo is a filter on the word and lies under the
letters, a shadow that falls nowhere. On the right it is the word again,
blurred and laid over the first, its light added to the letters as well as
to the ground, so they burn brighter than they were drawn. Over each panel
lies the glass of a tube: dark lines at a pitch, and corners that fall
away. Nothing moves.

EDIT THESE FIRST
  SPREAD — how far both halos reach, as the deviation of their blur.
  PITCH — how far one scanline is from the next.
  CORE, HALO — the two colours. On the right they add, so a dim halo is
    enough.
"""

from functools import partial

from sigil import kit, sketch
from sigil.elements import box, rule, text
from sigil.filters import glow

SPREAD = 14
PITCH = 6
CORE, HALO = "#9df2ff", "#2a7f96"

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(".stage", padding=(40, 40, 22)),
    rule(".header", gap=9),
    rule(".content", gap=24),
    rule(".comparison", gap=40),
    rule(".well", position="relative", height=320, background="#05080d", align_items="center",
         justify_content="center"),
    rule(".word", font_family="Helvetica, Arial, sans-serif", font_size=62, letter_spacing=1.5, color=CORE),
    rule(".tube", position="absolute", inset=0, background=[
        "radial-gradient(closest-side, transparent 101%, #00000057 150%)",
        f"repeating-linear-gradient(#0000001a 0 {PITCH / 2}px, transparent 0 {PITCH}px)",
    ]),
]


def word(**declared):
    return text("PHOSPHOR", classes="word", **declared)


def panel(*content, label, code, caption):
    """What a construction makes, behind the glass of the tube."""
    return kit.figure(kit.well(*content, box(classes="tube")), label=label, code=code, caption=caption)


@sketch(size=(1000, 740))
class CrtBloom:
    def draw(self):
        under = word(filter=partial(glow, radius=2 * SPREAD, color=HALO))
        added = box(
            word(),
            word(color=HALO, position="absolute", inset=0, filter=f"blur({SPREAD}px)", mix_blend_mode="plus-lighter"),
            position="relative",
        )
        return kit.stage(
            kit.section(
                "THE CONTROL",
                kit.comparison(
                    panel(under, label="HALO UNDER THE CORE", code=f"glow(radius={2 * SPREAD}, color=HALO)",
                          caption="One element. The blurred coverage sits beneath the sharp letters."),
                    panel(added, label="HALO ADDED TO THE CORE", code=f"blur({SPREAD}px) + plus-lighter",
                          caption="Two layers. Their light adds where they overlap, lifting the bright core."),
                ),
                note=f"Identical word · 62 px type · {SPREAD} px spread · {PITCH} px scanlines",
            ),
            kit.comparison(
                kit.section("SOURCE OVER", text(
                    "The sharp glyph covers the halo. This is a centred shadow, with its outline always tied to the "
                    "source.", classes="caption")),
                kit.section("ADDITIVE LIGHT", text(
                    "The halo contributes to the glyph as well as its surroundings. The static blurred layer is kept "
                    "as a recording.", classes="caption")),
            ),
            title="A shadow or a phosphor?",
            subtitle="Two ways to build a bloom, seen through the same tube",
            footer="Read the letter interiors as well as the spread: the compositing operation changes their "
                   "brightness.",
            ruled=True, stylesheet=STYLESHEET,
        )
