"""A finish follows an edge: chrome, resin, enamel, neon, type pressed into paper, and what each of them asks of an outline.

A finish is a list of coats laid from the back to the front, and each goes by
the edge of the one beneath it. All that a badge maker, a gel domer or a
chromer does can be said in three things: where the edge is, how far a place
is from it and which way it lies, and the room that is mirrored. The head is
one emblem in five coats, beside a ball of steel that shows the room. The
window that is a bent white patch on the letters is the one that lies faint
over the enamel and small in the gel, and as the room turns all three go
together.

Under it chrome and gel are taken apart, any finish is put on any outline, and
one finish is stretched over a page, a row, a word and a letter. Then distance
by itself, which a border, a glow, a shadow and a slope each read their own
way, and a shadow, which says how high a thing stands. Last come the cases that
break: an edge wider than the stroke, a picture too faint to have an edge,
letters that join, and a size that changes.

An element's paint goes by its box or by the path it is given, and by nothing
that it shows. So letters are finished as outlines here, and stop being text,
and the bird, which was only drawn, has its edge traced from its pixels.

EDIT THESE FIRST
  ROOM, in finish_on_outline/room.py: where each panel stands, how large it is and how many lux it brings. Move the window, and
    every highlight on the sheet has moved.
  FINISHES, OUTLINES, in finish_on_outline/crossing.py: the rows and the columns. A line more is a row or a column more.
  WORD, FOLD, BEVEL, GLASS, in finish_on_outline/emblem.py: what the emblem says, how its metal leans and what its glass is cut with.
  SHARES, BODY, TINT, in finish_on_outline/finishes.py: the gel, each length a share of how thick it is, and its colours.
  REST, SWING, LOOP: how far the room is turned, how far it goes to each side of that, in degrees, and the seconds of a round.
    A SWING of 0 holds it.
"""

from math import radians, sin, tau

from sigil import kit, sketch, use_time
from sigil.elements import rule
from sigil.signals import computed

from finish_on_outline import apart, breaking, crossing, distances
from finish_on_outline.emblem import stage
from finish_on_outline.finishes import INK, NIGHT, RED, STONE

REST, SWING, LOOP = 8, 8, 14

STYLESHEET = [
    kit.STYLESHEET,
    rule(".on_stone", variables={"kit-ash": INK, "kit-rule": "#5d5953"}),
    rule(".over_column", align_items="center", gap=2),
    rule(".measured_as", font_size=11, color=kit.PALETTE.ash),
    rule(".beside_row", gap=4, justify_content="center"),
    rule(".edge_of", font_size=12.5, font_weight=600, text_align="center"),
    rule(".at_height.live", color=RED, font_weight=700),
]


@sketch(size=(1360, 7670), pixel_ratio=2, capture_at=2.5, tags=("Paint/Finishes",))
def finish_on_outline():
    time = use_time()
    turn = computed(lambda: radians(REST + SWING * sin(tau * time() / LOOP)))
    pills, live, trace = breaking.sizes(time)
    alone = "Above, each step alone. Under it, over all those before it."
    return kit.stage(
        stage(turn),
        kit.section("Chrome, a step at a time", apart.apart(apart.STEPS_OF_CHROME, apart.chromed, STONE), note=alone, code="paint=chrome(thick)"),
        kit.section("Gel, a step at a time", apart.apart(apart.STEPS_OF_GEL, apart.gelled, NIGHT), note=alone, code="paint=gel(thick)"),
        kit.columns(
            kit.section("The gel, large", apart.large(), note="Its lengths, and at the right the stops of its body.", code=f"gel({apart.LARGE})"),
            kit.section("Its lengths are shares of its height", apart.shares(80),
                        kit.section("Its body is one blue", apart.stops(), minor=True, code="tint(other, amount)"),
                        note="All but its outline, which is one unit. Where the window lies is said by nobody: it follows from the round and the room."),
            spans=(8, 4)),
        kit.section("What a step goes by", apart.told(), apart.said_three_ways(),
                    note="The element's outline, a shape it is handed, or for what the element holds a cut. And an outline is said in three ways."),
        kit.section("Any finish on any outline", crossing.crossing(), note="Each row is one list of steps and each column one outline.",
                    code="dressed(FINISHES[row], OUTLINES[column])"),
        kit.section("The box a finish is stretched over", crossing.which_box(),
                    note="One ramp, and one room. The marks under each say where it begins and how far it runs, and the wave where the horizon is."),
        kit.columns(
            kit.section("One distance, read four ways", kit.comparison(
                kit.figure(distances.contours(), caption="A line every four units, from the edge in and from the edge out. On the side a corner points to they go round it, and on the side it opens to they meet in a crease, within the letter and without.",
                           code="fills.distance(outline, …, repeat=True)"),
                kit.figure(distances.readings(), caption="How much of each there is, by how far away the edge is. A border is a band of it, a glow dies with it, "
                           "a shadow is a glow that was moved, and a slope climbs with it."))),
            kit.section("The room a glow needs", kit.numeral(f"{distances.room(glow=distances.WIDE_GLOW):.0f}", "units", caption=f"on every side, for a glow of {distances.WIDE_GLOW}. "
                                                                 f"A star 120 wide needs a box of {120 + 2 * distances.room(glow=distances.WIDE_GLOW):.0f}."),
                        distances.reserved()),
            spans=(8, 4)),
        kit.comparison(
            kit.figure(distances.dressed_star(call, ground), label=name, code=kit.source(call), caption=said)
            for name, call, ground, said in distances.STARS),
        kit.section("A shadow says how high", distances.heights(), note="One badge lifted off its card. The light is the window's: where it stands says how far the shadow goes, "
                    "and how wide it is how soft.", code="lifted(height)"),
        kit.section("The words a shadow has", distances.words_for_it(), note="The last three each put one shadow under a thing that can be seen through."),
        kit.columns(
            kit.section("An edge wider than the stroke", breaking.wider(), note="One letter in one silver, lit from the top left, and wider and wider edges."),
            kit.section("Across its thickest stroke", kit.numeral(f"{breaking.STEM:.1f}", color=INK, font_size=84, caption="units from its edge to its middle, and no edge goes deeper"),
                        breaking.through_the_stem(), breaking.left_flat()),
            spans=(9, 3)),
        kit.columns(
            kit.section("A picture too faint to have an edge", breaking.faint(), note="The red line is laid along whatever edge is found.", code="silhouette(drawing, least=0.5)"),
            kit.section("How opaque it is", breaking.covers(), note="Along a line through the eye, from 45 in 100 up."),
            spans=(9, 3)),
        kit.section("Letters that join", breaking.joined(), note="A script on the wing of a car is one casting."),
        kit.columns(
            kit.section("At any height", pills, note="All but the outline is a share of how thick it is, and the last, 140 high, is 112 thick.", code="suited(gel)"),
            kit.section("At one that changes", live, trace, note="On a ground that does too."),
            spans=(9, 3)),
        title="A finish follows an edge",
        subtitle="Each coat is laid along the edge of the one beneath it. Chrome, enamel and resin shine with a room, and all three with the same one.",
        footer="Not shown: a text or a drawing that finds its own edge. Letters are given here as outlines and the bird's is traced by the sketch, since paint goes by a box or by a path.",
        stylesheet=STYLESHEET,
    )
