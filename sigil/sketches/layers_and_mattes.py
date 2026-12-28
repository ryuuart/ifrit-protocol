"""Layers and mattes: a shot is strips laid one on another, and each says how it meets what is beneath it and what holds it out.

One shot runs through the whole sheet: a woman at a window on a night of rain, in eight strips. It is laid whole, then taken apart, cut, blended,
grouped, put in another order, and at last carried out with nothing beneath it. Press a strip or its row and it leaves the shot. Pull at the red
square under the edge. Press a name in the last of section 7 and it goes up by one.

EDIT THESE FIRST: HAIR, here, is how far a matte is from fitting. In the modules beside this file, ``shot.strips`` is the shot from the street up, and
``shot.EYE``, ``AWAY`` and ``GIVEN_BACK`` say where the room stands in the glass and how bright. ``cuts.PLATES`` are what a matte is read from,
``blends.GROUPS`` the blends, ``groups.SAID`` what is tried for a group, ``order.ORDERS`` the orders of the strips, and ``bare.MARK`` the colour of the mark.
"""

from sigil import kit, sketch, use_time
from sigil.elements import image, rule
from sigil.signals import computed, signal

from layers_and_mattes import apart, bare, blends, cuts, edge, groups, order, shot, titles

HAIR = 1.5                                      # units that a matte is too large or too small by

STYLESHEET = [
    kit.STYLESHEET,
    rule(".strip_row", display="grid", column_gap=12, padding=(5, 0), border_width=(1, 0, 0, 0), border_color=kit.PALETTE.rule, font_size=12, line_height=1.25),
    rule(".strip_row.out", color=kit.PALETTE.warm, text_decoration="line-through"),
    rule(".strip_heads", display="grid", column_gap=12, padding=(0, 0, 5), font_size=11, color=kit.PALETTE.ash),
    rule(".cell_1", font_weight=700),
    rule(".cell_2", font_family=kit.MONO, font_size=11),
    rule(".cell_3", font_family=kit.MONO, font_size=11),
    rule(".over", font_size=12.5, font_weight=600),
    rule(".title", font_size=72),
]


@sketch(size=(1360, 7930), pixel_ratio=2, capture_at=2.5, tags=("Compositing",))
def layers_and_mattes():
    time = use_time()
    out = signal(frozenset())

    def toggle(name: str):
        def press(event) -> None:
            # The sheet behind the one that is pressed would hear of it too.
            event.stop_propagation()
            out.set(out() ^ {name})
        return press

    return kit.stage(
        kit.figure(image(computed(lambda: shot.shot(time(), out())), width=shot.WIDTH, height=shot.HEIGHT),
                   caption=f"The light along her face is made by a matte: she is cut out of herself, moved away and blurred. The glass gives back {shot.GIVEN_BACK:.0%} of the room, "
                           "four times what a pane does, so that it is seen on paper. She looks the same way in it, for the glass is behind her and not before her."),
        kit.section("The same eight, standing apart", apart.standing(out, toggle), apart.read(out, toggle), index=1,
                    note="A strip that is light is judged on black, one that is pigment on white, and one that covers on a checkerboard. Press one, and it leaves the shot."),
        kit.section("What cuts it", cuts.crossing(), index=2, note="A matte is a number from 0 to 1 at every place, and three things can give it. In red, the one that serves."),
        kit.section("From a green wall to a window", cuts.from_the_wall(), minor=True),
        kit.section("What may be a matte", cuts.may_be_one(time), minor=True, note="Whatever has an edge, hard or soft, or is lighter in one place than in another."),
        kit.columns(kit.section("The same, declared of an element", cuts.declared(), minor=True),
                    kit.section("How light a colour is", cuts.weights(), minor=True), spans=(8, 4)),
        kit.section("The edge, sixteen times as large", edge.seven(HAIR), index=3, note=f"{HAIR:g} units too large or too small."),
        kit.columns(kit.numeral(f"{edge.dip():.0%}", caption="of what is under everything shows at each pixel that is half covered, where two mattes fit and the second strip is laid over and not added"),
                    edge.halves(), edge.by_hand(), spans=(4, 3, 5)),
        kit.section("Light is added, pigment multiplied", blends.crossing(), blends.true_uses(), index=4, note="Every blend on three grounds. A red line marks the black, the grey or the white that a blend leaves alone."),
        kit.section("As one, or each", groups.as_one(), index=5, note="What is said of a box is said of the picture that all it holds comes to. Said of each part, it is said again where two overlap."),
        kit.section("A dissolve is not two fades", groups.dissolve(time), minor=True),
        kit.columns(kit.section("What rubs out", groups.rubbed(), minor=True), kit.section("What makes a group", groups.who_parts(), minor=True), spans=(7, 5)),
        kit.columns(kit.section("Which lies on top", order.lies(), index=6), kit.section("What spills", groups.cut_off()), spans=(7, 5)),
        kit.section("Put about a point that holds still", order.put(), minor=True),
        kit.columns(kit.section("Not to be seen", order.absent(), minor=True), kit.section("Along a path", order.runs(time), minor=True), spans=(6, 6)),
        kit.section("Five strips in another order", order.seven(), index=7, note="No strip is changed. Only the one in red has moved."),
        kit.section("The last strip taken away", bare.carried(time), bare.over_others(time), bare.wrong(), index=8, note="What is left covers in some places, half covers in others, and adds light in others still."),
        kit.section("Words over a lit scene", titles.one_stack(), index=9),
        title="Layers and mattes",
        footer="Not shown: a feather or a choke given to a matte by name, a matte that is a text or is placed within its box, and a blend made in light rather than in the numbers of a screen.",
        subtitle="A shot is strips laid one on another. Each says how it meets what is beneath it, and what holds it out.",
        stylesheet=STYLESHEET,
    )
