"""Brushes: one pear and one jug in one light, and what a tool, a hand, a tip, a paper and an order of strokes each make of it.

The drawing at the top is laid stroke by stroke by the clock, beside the list it is made from and the call that lays the
stroke that is being made. Click on it to hold the time. Everything after it varies one thing and holds the rest: the
same pear in sixteen tools on one sheet of paper; five things a hand does against nine settings of a brush; eight tips
against no grain, a grain on the tip and a grain in the paper; a page and elements put down like stamps; ten ways to
cover a jug, which has a hole in its handle, in ten tools; five covers over one another in both orders; five lines through
ten fields, moving; inks of light on a dark ground; paint thick enough to be lit; and a sheet to draw on with the pointer,
which keeps what is drawn.

What a tool hides, how much paper is left bare and how far two orders are apart is counted from the pixels.

The paper is made here, in ``brushes/paper.py``: strokes are laid once on nothing, how much they cover is taken for how
hard the hand pressed, and the hills of the paper decide what of that is touched. ``sigil.brush`` lays all the strokes.
Its own ``paper`` is a stencil on a stroke that is done, and the third section shows what that comes to.

EDIT THESE FIRST
  brushes/head.py     LAYING      the rows of the drawing: what each draws, with what, how hard for which light, and how long.
                      STILL       the pear and the jug: where they stand on the table, and how large.
  brushes/forms.py    WINDOW      where the light comes from. Everything drawn in this light follows it.
                      PEAR, JUG   the outlines that are turned into a pear and a jug.
  brushes/paper.py    TOOTH       how fine the hills of the paper are.
                      MEETS       how each kind of stick meets them: how soft it is, how it takes a hollow, how far down it gets.
  brushes/tools.py    TOOLS       a tool more is a pear more.
  brushes/hand.py     LEANED_ON, LAID_DOWN, ROLLED, SWUNG    what the hand does along a stroke.
                      RANGE       what each setting of a brush goes through. KNOWN names the crossings that are real tools.
  brushes/tips.py     TIPS        any picture as a tip, and ticket(), the page that is one of them.
  brushes/stamps.py   postage(), proof()    what is put down like a stamp: one picture of the first, and one for every call of the second.
  brushes/covers.py   WAYS        how a region is covered: a call each, a row each.
  brushes/order.py    COVERS      what lies over what.
  brushes/fields.py   FIELDS      a function each, of the place and the time. LINES is what goes through them.
  brushes/dark.py     PIGMENTS    the lights that the ribbons carry.
  brushes/thick.py    MIXED, BODY the paint on the palette, from dark to light, and how thick each is laid.
"""

from brushes import covers, dark, fields, hand, head, order, pad, pears, thick, tips

from sigil import kit, sketch, use_time
from sigil.elements import Element, rule

HEIGHT = 9530
SHARP = 1.7              # pixels to a unit: a whole number of them each way, and no side over the 16,384 a picture may have


@sketch(size=(1440, HEIGHT), pixel_ratio=SHARP, capture_at=30.5, fps=30, tags=("Drawing/Brushes",))
def brushes() -> Element:
    time = use_time()
    strokes, drawing = head.head(time)
    return kit.stage(
        drawing,
        kit.section("One pear, sixteen tools, one sheet of paper", pears.part(time), index="1",
                    note="The paper is made here. A tool meets it by the word before its name. Bars: hidden by one pass, in red, to six, held lightly and then pressed.",
                    code="sheet.passage(how, ink).lay(draw)"),
        kit.section("What the hand does, and what it drives", hand.part(time), index="2",
                    note="One brush, one line, and one word that differs. Where a crossing is a tool that somebody makes, it is named.",
                    code='replace(PLAIN, size_by=Drive("pressure"))'),
        kit.section("Tip and grain", tips.part(time), index="3",
                    note="A mark is a picture laid down over and over, on something that is not flat.", code="Brush(tip=picture)"),
        kit.section("A jug has a hole in its handle", covers.part(time), index="4",
                    note="Any way of covering it, with any tool, and how much of the jug that hides.", code="sheet.passage(how, ink).lay(way)"),
        kit.section("A stack, in both orders", order.part(time), index="5",
                    note="The pear at the left is laid first. Across the middle of the table each pair meets itself the other way about.", code="sheet.passage(how, ink).lay(draw)"),
        kit.section("Any line through any field", fields.part(time), index="6",
                    note="Moving. A field with a middle tears whatever lies round it.", code="bent(path, field, time)"),
        kit.section("On a dark ground", dark.part(time), index="7",
                    note="Moving. Light adds: where two ribbons cross it is brighter than either.", code='blend_mode="screen"   "plus-lighter"'),
        kit.section("Paint that stands up", thick.part(time), index="8",
                    note="The still life in colour, with a light along the canvas.", code="kit.studio(plane(..., material=relief(...)))"),
        kit.section("Draw here", pad.part(time), index="9",
                    note="What you lay stays. Until you do, a hand that the clock moves draws a pear.", code="on_pointer_move=draw"),
        title="Brushes",
        subtitle=f"One light, {strokes} strokes, on a paper made for this sheet. The same pear and jug all the way down.",
        footer="Not shown: wet paint that mixes with what it lies on, colour that is lifted on to the brush, and a pen that tells how hard it is held. A brush here has no word for them.",
        stylesheet=[kit.STYLESHEET, rule(".code", font_size=10.5), rule(".listing", font_size=10.5, white_space="pre-wrap")])
