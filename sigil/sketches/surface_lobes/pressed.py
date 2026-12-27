"""How the record is made: one drawing of where its groove runs, and the others that follow from it, each given to one word."""

from math import atan2

from sigil import kit
from sigil.elements import box, image, row, text
from sigil.world import camera, group, material

from surface_lobes.things import ACROSS, GROOVE, LEANS, RADIUS, WORN, disc, pressing, vinyl

BARE = material("#070707", roughness=0.2)
STEPS = [
    ("Where it is cut", "GROOVE", GROOVE, "White is groove, black is level: a lead-in, five gaps and the label. No word takes this one. "
     "The two on the right are worked out from it, so a gap moved here is moved in both.", BARE),
    ("What is printed", "color_texture=pressing()", None, "The label, on black. Vinyl is as black in a groove as in a gap, "
     "so color tells the two apart nowhere.",
     material(color_texture=pressing(), roughness=0.2)),
    ("How rough", "roughness_texture=WORN", WORN, "The gaps are glossy and paper is not. A groove is rougher where it is loud, "
     "for a loud passage is cut wider.", vinyl(None)),
    ("Which way it shines", "anisotropy_texture=ACROSS", ACROSS, "Red and green say a direction, out from the middle, "
     "for a groove has walls across it and none along it. Blue says how much, and is the first drawing again.", vinyl(ACROSS)),
]


def told(environment, lamps):
    """The drawings over the record as it is with each of them and those before it. ``lamps`` answers the lights for one picture."""
    side, high, gap = 300, 270, 1360 / len(STEPS)

    def record(made):
        """One seen from near, and turned so far to the window that a smooth one mirrors its edge."""
        near, turn = 5.2, -0.66
        return kit.studio(group(disc(made), rotation=(LEANS[0], turn, 0)), camera((0, 0.4, near), fov=2 * atan2(1.16 * RADIUS, near)),
                          environment=environment, lamps=lamps(), width=side, height=high, background=kit.PALETTE.background, flex_shrink=0)

    def drawing(name, code, drawn, said, made):
        stands = kit.PALETTE.warm if drawn is GROOVE else kit.PALETTE.rule
        return box(
            box(text(name, font_size=13, font_weight=700),
                text(code, font_family=kit.MONO, font_size=10.5, color=stands if drawn is GROOVE else None), gap=3),
            image(drawn or pressing(), width=side, height=side, border=(3 if drawn is GROOVE else 1, "solid", stands)),
            text(said, classes="caption", width=side, height=58), record(made), width=gap, gap=8)

    return row(*(drawing(*step) for step in STEPS))
