"""One line set by its face's own table of pairs and by measuring its letters, apart and one over the other.

A face's kerning is a designer's table of pairs. Optical kerning is the
answer where there is none: each pair of letters in a word is closed, or
opened, until the narrowest distance between the two outlines is the one
the face's own even pair, two of its n, leaves. The table is switched off
while the outlines are measured, the two being answers to one question.

It is an approximation. A designer judges the white between two letters
as an area and a rhythm; this measures a distance, in bands down each
letter. A space keeps the width the face gave it.

The panel sets each pair both ways and lists how much the measured one is
the wider. Nothing moves.

EDIT THESE FIRST
  HEADLINE — the line both settings are shown on.
  TYPE — the face and the size it is set in, which is the size the differences are for.
  PAIRS — the pairs the panel measures.
"""

from functools import cache
from math import inf

from sigil import kit, motion, sketch
from sigil.elements import Tree, box, canvas, row, rule, text
from sigil.text import layout

HEADLINE = "WAVY. To AVA"
TYPE = dict(font_family="'Helvetica Neue', Helvetica, Arial, sans-serif", font_size=40)
PAIRS = ("AV", "VA", "To", "Y.", "WA", "av")

BANDS = 16  # the slices down a letter its edges are measured in
FURTHEST = 0.2 * TYPE["font_size"]  # no pair moves by more than this
WARM, COOL = "rgb(242 112 82 / 80%)", "rgb(102 194 250 / 80%)"

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(".figure", gap=4),
    rule(".label", color=kit.PALETTE.foreground),
    rule(".code", font_family=kit.SANS),
    rule(".well", margin_top=6),
    rule(".eyebrow", color=kit.PALETTE.foreground),
    rule(".output", font_family=kit.SANS, letter_spacing=0.5),
]


@cache
def profile(letter):
    """A letter's top, height and advance, and the ink's left and right edge in each band down it."""
    setting = layout(letter, **TYPE)
    outline = setting.outline(setting.glyphs[0])
    _, top, _, bottom = outline.bounds()
    bands = [[] for _ in range(BANDS)]
    for step in range(int(outline.length() * 20)):
        x, y = outline.point_at_length(step / 20)[:2]
        bands[min(BANDS - 1, int(BANDS * (y - top) / (bottom - top)))].append(x)
    return top, bottom - top, setting.width, [(min(band), max(band)) if band else (inf, -inf) for band in bands]


def distance(left, right):
    """The narrowest gap between two letters set side by side, infinite where they share no height."""
    if left.isspace() or right.isspace():
        return inf
    top, height, advance, edges = profile(left)
    other_top, other_height, _, other_edges = profile(right)
    narrowest = inf
    for band, (_, edge) in enumerate(edges):
        facing = (top + height * (band + 0.5) / BANDS - other_top) / other_height
        if 0 <= facing < 1:
            narrowest = min(narrowest, advance - edge + other_edges[int(facing * BANDS)][0])
    return narrowest


def set_line(words, optical):
    """A line's layout, where each of its glyphs goes, and how wide it comes to."""
    setting = layout(words, font_feature_settings='"kern" 0' if optical else None, **TYPE)
    placed, shift = [], 0.0
    for glyph, following in zip(setting.glyphs, words[1:] + " "):
        placed.append(setting.rest(glyph._replace(x=glyph.x + shift)))
        gap = distance(words[glyph.character], following) if optical else inf
        if gap < inf:
            shift += motion.clamp(distance("n", "n") - gap, -FURTHEST, FURTHEST)
    return setting, placed, setting.width + shift


def difference(words):
    return set_line(words, True)[2] - set_line(words, False)[2]


def specimen(label, note, *settings):
    """The headline once for each ``(colour, optical)``, one over the other."""
    def draw(graphics):
        for color, optical in settings:
            setting, placed, _ = set_line(HEADLINE, optical)
            graphics.fill(color)
            graphics.glyphs(setting, placed)

    return kit.figure(kit.well(canvas(draw, width=620, height=48), place="center start", width=660, height=86,
                               padding=(0, 20)), label=label, code=note)


def differences():
    rows = [part for pair in PAIRS for part in (
        box(height=1, background=kit.PALETTE.rule), kit.output({pair: f"{difference(pair):+.2f} px"}))]
    return kit.figure(
        kit.well(
            box(rows[1:], gap=8),
            box(text("WHOLE LINE", classes="eyebrow"),
                text(f"{difference(HEADLINE):+.2f}", classes="output", font_family=kit.MONO, font_size=42,
                     letter_spacing=0),
                text("px in total advance", classes="caption"), gap=4),
            text("The reference is the face's own even pair. Each difference accumulates along the line.",
                 classes="caption"),
            height=368, padding=22, gap=24),
        label="MEASURED DIFFERENCE", code="Optical advance minus font-table advance", width=332)


@sketch(size=(1100, 620))
class OpticalKerning:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        figure = kit.PALETTE.figure
        self.tree.render(kit.stage(
            row(box(specimen("FONT TABLE", "optical=False", (figure, False)),
                    specimen("OPTICAL FIT", "optical=True", (figure, True)),
                    specimen("SUPERIMPOSED", "Warm: font table · cool: optical fit", (WARM, False), (COOL, True)),
                    gap=18),
                differences(), gap=28, align_items="flex-start"),
            title="Optical kerning",
            subtitle="One line at 40 px · the designer's table and the measured alternative",
            footer="Optical kerning replaces the face's table. Negative deltas close a pair; positive deltas open it.",
        ))

    def draw(self):
        return self.tree
