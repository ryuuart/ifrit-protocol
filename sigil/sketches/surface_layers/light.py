"""The studio the sheet stands in: its panels, and the paper that is ground and wall in one."""

from math import cos, pi, sin

from sigil import Gradient, Graphics, kit
from sigil.kit import LightPanel
from sigil.world import group, material, parametric, plane

# A tall key at the left, so that one bright shape crosses every coat on a jar and changes at each edge, and a strong one
# behind for what light goes through.
PANELS = {
    "Key": LightPanel("-50deg", "26deg", 5.2, 1.5, 4.2, "#fff4e6", 2540, shadows=True),
    "Strip": LightPanel("62deg", "10deg", 4.6, 0.4, 4.6, "#e8f0ff", 1500),
    "Rim": LightPanel("-126deg", "18deg", 6.8, 0.6, 5, "#ffffff", 2300),
    "Over": LightPanel("180deg", "62deg", 3.6, 4.2, 0.8, "#f4f6ff", 1270, shadows=True),
    "Fill": LightPanel("8deg", "17deg", 7, 9, 4.4, "#ffe6cf", 345),
}
PAPER, WALL = "#a39d94", "#6f6a63"


def paper(wide: float = 18, high: float = 8, back: float = -3.0, front: float = 4.6, bend: float = 2.2):
    """One sheet that lies on the ground and goes up behind in a curve, darker toward the top."""
    upright, turn = high - bend, bend * pi / 2
    length = upright + turn + front - back - bend

    def at(u, v):
        across, past = wide * (u - 0.5), length * v - upright
        if past < 0:
            return across, bend - past, back
        around = min(pi / 2, past / bend)
        return across, bend * (1 - sin(around)), back + bend * (1 - cos(around)) + max(0, past - turn)

    graded = Graphics(16, 512)
    graded.no_stroke()
    graded.fill(Gradient.linear(0, 0, 0, 512, [(WALL, 0.44), (PAPER, 0.64)]))
    graded.rect(0, 0, 16, 512)
    return parametric(at, width_segments=2, height_segments=140, material=material(color_texture=graded, roughness=0.75, specular=0.3))


def lit(*things, panels=PANELS, back: float = -3.0, larger: float = 1.0, **said):
    """Things on the paper among the panels, which are turned to a place a little over it.

    With ``larger`` the studio is so many times as large, and what stands in it lies by so much nearer its middle. The things
    are not made smaller for that: a dye is as deep as its body is scaled, so a small one would be paler.
    """
    return kit.studio(*things, group(paper(back=back), scale=larger), panels=panels, reach=larger, target=(0, 0.5 * larger, 0), ground=PAPER,
                      **{"background": WALL} | said)


def shade(wide: float, deep: float, at=(0.0, 0.0), dark: float = 0.85):
    """The dark about a foot. What surrounds a scene lights the ground under a body as if nothing stood there, so what little
    would reach it is taken away by hand."""
    pen = Graphics(128, 128)
    pen.no_stroke()
    pen.fill(Gradient.radial(64, 64, 64, [(f"rgb(12 10 8 / {dark * share:.3f})", place)
                                          for share, place in ((1, 0), (0.85, 0.5), (0.25, 0.75), (0, 1))]))
    pen.circle(64, 64, 64)
    return plane(wide, deep, position=(at[0], 0.004, at[1]), rotation=(-pi / 2, 0, 0), cast_shadow=False,
                 material=material(color_texture=pen, unlit=True, alpha_mode="blend"))
