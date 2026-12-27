"""How the record is made: one drawing of where its groove runs, and the others that follow from it, each given to one word."""

from math import atan2

from sigil import kit
from sigil.elements import box, image, row, text
from sigil.world import camera, cuboid, group, material, plane

from surface_lobes.things import ACROSS, FOOT, GROOVE, LEANS, RADIUS, WORN, disc, post, pressing, vinyl

BARE = material("#070707", roughness=0.07)
TURNED = -0.66                                  # how far each is turned to the window, for a smooth one to mirror its edge
STEPS = [
    ("Where it is cut", "GROOVE", GROOVE, "White is groove, black is level: a lead-in, five gaps and the label. No word takes this one. "
     "The two on the right are worked out from it, so a gap moved here is moved in both.", BARE),
    ("What is printed", "color_texture=pressing()", None, "The label, on black. Vinyl is as black in a groove as in a gap, "
     "so color tells the two apart nowhere.",
     material(color_texture=pressing(), roughness=0.07)),
    ("How rough", "roughness_texture=WORN", WORN, "The gaps are glossy and paper is not. A groove is rougher where it is loud, "
     "for a loud passage is cut wider.", vinyl(None)),
    ("Which way it shines", "anisotropy_texture=ACROSS", ACROSS, "Red and green say a direction, out from the middle, "
     "for a groove has walls across it and none along it. Blue says how much, and is the first drawing again.", vinyl(ACROSS)),
]


def told(environment, lamps):
    """The drawings over the record as it is with each of them and those before it. ``lamps`` answers the lights for one picture."""
    side = 329

    def record(made):
        """One on a rail, seen from near, and turned so far to the window that a smooth one mirrors its edge."""
        near = 6.0
        return kit.studio(
            group(disc(made), rotation=(LEANS[0], TURNED, 0)), *post(-0.1, z=-0.14),
            cuboid(8, 0.12, 2.2, position=(0, FOOT - 0.06, 0), material=material("#c2c1be", roughness=0.8)),
            plane(8, 4, position=(0, 0.6, -1.1), material=material("#33322f", roughness=0.95)),
            camera((0, 0.5, near), (0, -0.09, 0), fov=2 * atan2(1.16 * RADIUS, near)), environment=environment, lamps=lamps(),
            width=side, height=side - 34, flex_shrink=0)

    def drawing(name, code, drawn, said, made):
        stands = kit.PALETTE.warm if drawn is GROOVE else kit.PALETTE.rule
        return box(
            box(text(name, font_size=13, font_weight=700),
                text(code, font_family=kit.MONO, font_size=10.5, color=stands if drawn is GROOVE else None), gap=3),
            row(image(drawn or pressing(), width=196, height=196, border=(3 if drawn is GROOVE else 1, "solid", stands), flex_shrink=0),
                text(said, classes="caption", flex_grow=1, flex_basis=0), width=side, gap=12), record(made), width=side, gap=8)

    return row(*(drawing(*step) for step in STEPS), justify_content="space-between")
