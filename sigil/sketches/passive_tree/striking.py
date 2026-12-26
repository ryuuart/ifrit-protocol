"""How the metal is made, and every kind of skill in every state it can be in."""

from collections import Counter

from sigil.color import mix, with_alpha
from sigil.compositor import shader
from sigil.elements import box, canvas, text

from .metal import FRAMES, leaf, reach_of, struck
from .page import NOTE, WORDS, Bench, cells, figure, say, within
from .pictures import ATTRIBUTES, put, seen_of
from .tree import (
    ATTRIBUTE,
    GATE,
    MAIN,
    NAMED,
    PILLAR,
    SETTING,
    SKILLS,
    SMALL,
    TREE,
)
from .tree import WORDS as SAID

METAL, STATES = cells(4, 13, 1, 3), cells(5, 10, 1, 6)
KINDS = (SMALL, ATTRIBUTE, NAMED, SETTING, PILLAR)


def pieces(kind):
    """How many bars, leaves and beads a frame is put together from."""
    count = Counter()
    for what, *sizes in FRAMES[kind][1]:
        count[what] += {"bar": 1, "leaves": sizes[0], "beads": sizes[1]}[what]
    return count


def compassed(pen, kind, color, weight, cross=None):
    """A frame as it is set out: two circles to a bar, the outline of a leaf, and the circle that beads lie on."""
    pen.no_fill()
    if cross:
        half = reach_of(kind) + 16
        pen.stroke(cross)
        pen.stroke_width(weight * 0.8)
        pen.stroke_dasharray((9, 7))
        pen.line(-half, 0, half, 0)
        pen.line(0, -half, 0, half)
        pen.stroke_dasharray(None)
    pen.stroke(color)
    pen.stroke_width(weight)
    for what, *sizes in FRAMES[kind][1]:
        if what == "bar":
            pen.circle(0, 0, sizes[0] - sizes[1] / 2)
            pen.circle(0, 0, sizes[0] + sizes[1] / 2)
        elif what == "leaves":
            for at in range(sizes[0]):
                pen.path(leaf(sizes[1] + 360 * at / sizes[0], *sizes[2:5]))
        else:
            pen.circle(0, 0, sizes[0])


# `surface.height` shows a relief as a grey picture of itself for a drawing it raised, and these heights are drawn by hand.
HEIGHTS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let here = sample(input0, uv);
    return vec4<f32>(mix(vec3<f32>(0.039, 0.039, 0.043), vec3<f32>(0.90, 0.86, 0.78) * (0.10 + 0.90 * here.r), here.g), 1.0);
}
"""


def metal(number_of, showing):
    """The frame of a pillar, from its circles to the light of what is taken falling on it."""
    colors, (width, height) = showing.colors, within(METAL)
    wide, tall, kind = width / 2, height / 2, PILLAR
    size = min(wide, tall - 20)
    scale = (size - 8) / 2 / reach_of(kind)
    raised, cold, warmed = (Bench(wide, size) for _ in range(3))
    for bench in (raised, cold, warmed):
        with bench.at(wide / 2, size / 2, scale) as pens:
            pens[0].instances(struck(kind, "flat"), [(0, 0)], tint=[colors.iron])
            pens[1].draw(struck(kind, "raised"))
    # A way that is taken runs by it at the right, and gives the light.
    for pen, paint in (warmed.dress, [(mix(colors.taken, "#ffffff", 0.3), 1.2), (colors.taken, 2.8)]), (warmed.glow, [(with_alpha(colors.taken, 0.9), 6)]):
        pen.no_fill()
        pen.stroke(paint)
        pen.line(wide / 2 + size / 2 + 4, 4, wide / 2 + size / 2 + 4, size - 4)

    def circles(pen):
        pen.translate(wide / 2, size / 2)
        pen.scale(scale)
        compassed(pen, kind, colors.struck, 1 / scale, colors.faint)

    count = pieces(kind)
    at = lambda place: {"position": "absolute", "left": place % 2 * wide, "top": place // 2 * tall, "width": wide, "height": size}
    pictures = canvas(circles, **at(0)), box(background=shader(HEIGHTS, raised.stands, size=(wide, size)), **at(1)), box(background=cold.shown(), **at(2)), box(background=warmed.shown(), **at(3))
    return figure(
        number_of, "How the metal is made", "not shaded by hand", METAL, colors, *pictures,
        *[text(name, font_size=WORDS, color=colors.cream, text_align="center", line_height=1, position="absolute", left=place % 2 * wide, top=place // 2 * tall + size + 1, width=wide)
          for place, name in enumerate(("set out", "whiter is higher", "one cold light", "lit from beside"))],
        count=f"{count['leaves']} leaves, {count['bar']} bars, {count['beads']} beads")


ROWS = ("set out", "raised", "not taken", "within reach", "looked at", "taken", "weapons I", "weapons II", "found", "asked")


def states(number_of, showing, cluster, pillar):
    """Every kind at its true size beside the others, from its circles through each state that the screen has."""
    colors, (width, height) = showing.colors, within(STATES)
    aside, scale = 80, 0.196
    step, top, tall = (width - aside) / len(KINDS), 64, (height - 64 - 42) / len(ROWS)
    asked = next(iter(showing.play.asked_at), next(one for one, skill in enumerate(SKILLS) if skill.kind == ATTRIBUTE))
    shown = {SMALL: next(one for one in cluster.skills if SKILLS[one].kind == SMALL), ATTRIBUTE: asked, NAMED: (cluster.named or [None])[0],
             SETTING: next(one for one, skill in enumerate(SKILLS) if skill.kind == SETTING), PILLAR: pillar}
    if shown[NAMED] is None:
        shown[NAMED] = next(one for one, skill in enumerate(SKILLS) if skill.kind == NAMED)
    paints = {"looked at": colors.way, "taken": colors.taken, "weapons I": colors.first, "weapons II": colors.second}
    bench = Bench(width, height)
    said = showing.play.chosen.get(asked, "dexterity")
    choices = {"taken": said, "weapons I": "strength", "weapons II": "dexterity"}
    for place, kind in enumerate(KINDS):
        skill, x = SKILLS[shown[kind]], aside + (place + 0.5) * step
        for down, state in enumerate(ROWS):
            y = top + (down + 0.5) * tall
            if state == "asked" or (state.startswith("weapons") and kind in (SETTING, PILLAR)):
                continue
            with bench.at(x, y, scale) as (cold, stands, dress, glow):
                if state == "set out":
                    compassed(cold, kind, colors.struck, 1 / scale, colors.faint)
                    continue
                stands.draw(struck(kind, "raised"))
                cold.instances(struck(kind, "flat"), [(0, 0)], tint=[colors.reach if state == "within reach" else "#8b8474" if state == "raised" else colors.iron])
                if state == "raised":
                    continue
                put(cold, seen_of(skill, False), kind, [(0, 0)])
                if state == "found":
                    dress.no_fill()
                    dress.stroke([(with_alpha(colors.found, alpha), wide) for alpha, wide in ((0.95, 5), (0.2, 14), (0.08, 28))])
                    dress.circle(0, 0, FRAMES[kind][0] + (24 if kind in (SMALL, ATTRIBUTE) else 36))
                if state in paints:
                    dress.instances(struck(kind, "flat"), [(0, 0)], tint=[paints[state]])
                    glow.instances(struck(kind, "bare"), [(0, 0)], tint=[with_alpha(paints[state], 0.28)])
                    # A setting that is only looked at has no stone in it yet, and an attribute has not been asked.
                    put(dress, seen_of(skill, not (kind == SETTING and state == "looked at"), choices.get(state)), kind, [(0, 0)])
    # An attribute alone asks something, which of the three it is to be, and here it is answered.
    y = top + (ROWS.index("asked") + 0.5) * tall
    for at, attribute in enumerate(ATTRIBUTES):
        with bench.at(aside + step * (0.62 + 0.62 * at), y, scale * 1.15) as (cold, stands, dress, glow):
            stands.draw(struck(ATTRIBUTE, "raised"))
            cold.instances(struck(ATTRIBUTE, "flat"), [(0, 0)], tint=[colors.reach])
            dress.draw(seen_of(SKILLS[asked], True, attribute))
            if attribute == said:
                dress.instances(struck(ATTRIBUTE, "bare"), [(0, 0)], tint=[colors.taken])
                glow.instances(struck(ATTRIBUTE, "bare"), [(0, 0)], tint=[with_alpha(colors.taken, 0.4)])

    main = [SKILLS[one] for one in MAIN]
    count = Counter(skill.kind for skill in main)
    tones = {"not taken": "#8b8474", "within reach": "#b09156", "found": colors.found, "asked": colors.cream, **paints}

    def labels(pen):
        for down, state in enumerate(ROWS):
            say(pen, state, 0, top + (down + 0.5) * tall + 4, tones.get(state, colors.struck), NOTE)
            if state.startswith("weapons"):
                for place in (3, 4):
                    say(pen, "\u2013", aside + (place + 0.5) * step, top + (down + 0.5) * tall + 4, colors.ash, WORDS, "center")
        say(pen, "which of the three", aside + step * 2.45, top + 9.5 * tall - 3, colors.ash, NOTE)
        say(pen, "it is to be", aside + step * 2.45, top + 9.5 * tall + 14, colors.ash, NOTE)
        # How wide each is, measured across.
        say(pen, "units across", 0, 35, colors.ash, NOTE)
        for place, kind in enumerate(KINDS):
            x, half = aside + (place + 0.5) * step, reach_of(kind) * scale
            say(pen, f"{2 * reach_of(kind):.0f}", x, 35, colors.cream, NOTE, "center")
            # The longest of the names fills its column, and stands nearer to the shortest.
            say(pen, SAID["kinds"][TREE["kinds"][kind]], x - 4 * (kind == ATTRIBUTE), 15, colors.cream, NOTE, "center")
            pen.stroke(colors.struck)
            pen.stroke_width(1)
            pen.line(x - half, 46, x + half, 46)
            for end in (x - half, x + half):
                pen.line(end, 43, end, 49)
            foot = top + tall * len(ROWS)
            for line, (value, color) in enumerate(((f"{count[kind]:,}", colors.cream), (f"{count[kind] / len(main):.1%}", colors.ash))):
                say(pen, value, x, foot + 18 + 19 * line, color, NOTE, "center")
        for line, name in enumerate(("how many", "share")):
            say(pen, name, 0, top + tall * len(ROWS) + 18 + 19 * line, colors.ash, NOTE)

    return figure(number_of, "Every kind in every state", f"at one scale; {count[GATE]} gates make up the {len(main):,}", STATES, colors,
                  box(position="absolute", inset=0, background=bench.shown()), canvas(labels, position="absolute", inset=0),
                  count=f"{len(KINDS)} kinds")
