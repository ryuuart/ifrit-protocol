"""The light over the bench: one list of panels, some of which are lamps, and the felt that things lie on."""

from math import cos, pi, radians, sin
from typing import NamedTuple

from sigil import Gradient, Graphics
from sigil.color import mix
from sigil.compositor import shader, stack
from sigil.world import directional_light, environment, group, material, plane, scene, texture

EXPOSURE = 998 * 1.35
FLAT = -pi / 2, 0, 0                            # how what stands up is laid down


class Panel(NamedTuple):
    around: float                               # degrees to the right of straight behind the bench
    up: float
    wide: float                                 # degrees, as it is seen from the bench
    high: float
    color: str
    lux: float = 0


PANELS = [
    Panel(-24, 47, 17, 44, "#fff6ea", 1.1),    # the key: narrow, so that what is flat and smooth shows it as a band with an edge
    Panel(82, 32, 66, 38, "#dcdad4", 0.3),
    Panel(138, 34, 12, 70, "#e8efff", 0.6),
    Panel(-104, 38, 74, 46, "#a9a6a0"),
    Panel(180, 13, 110, 17, "#c9c5bd", 0.2),    # low before the bench, for the steep near side of whatever stands on it
    Panel(20, 14, 60, 9, "#8f8c86"),
]
MORNING = [Panel(66, 17, 26, 20, "#ffd9a8", 3.6), Panel(-70, 40, 60, 40, "#7f95b8", 0.5), *PANELS[3:]]


def room(panels: list[Panel]):
    """A dark ceiling that is paler overhead, the felt below the level, and each panel as large as it is seen."""
    pen = Graphics(1024, 512)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#8b8985", 0), ("#3a3a3a", 0.24), ("#242425", 0.4), ("#1c1c1c", 0.5), ("#57524b", 0.53),
                                            ("#6a645b", 1)]))
    pen.rect(0, 0, 1024, 512)
    for each in panels:
        wide, high = 1024 * each.wide / 360, 512 * each.high / 180
        x, y = 1024 * ((0.5 + each.around / 360) % 1) - wide / 2, 512 * (0.5 - each.up / 180) - high / 2
        for whole in (-1024, 0, 1024):          # brightest near one side, as a cloth is with its bulb behind that side
            pen.fill(Gradient.linear(x + whole, 0, x + whole + wide, 0, [(mix("black", each.color, amount), at)
                                                                         for amount, at in ((0.8, 0), (1, 0.25), (0.35, 1))]))
            pen.rect(x + whole, y, wide, high, 6)
    return stack(pen).blurred(2)


def lamp(panel: Panel):
    """A panel's light comes from far off, all one way: a shine is drawn out of a sun or a bulb, and not of a rectangle that is near."""
    side, up = radians(panel.around), radians(panel.up)
    return directional_light((-sin(side) * cos(up), -sin(up), cos(side) * cos(up)), color=panel.color, intensity=panel.lux,
                             shadows=panel.lux > 1, angular_size=f"{min(panel.wide, 14)}deg")


def lit(*things, turn=0, panels=PANELS, **said):
    """Things among the panels, which have all turned by one angle. Those that are lamps light them too."""
    return scene(*things, group(*(lamp(each) for each in panels if each.lux), rotation=(0, turn, 0)), **{
        "environment": environment(texture(room(panels), 1024, 512), intensity=1.5, diffuse=0.85, rotation=turn), "exposure": EXPOSURE,
        "tonemap": "neutral", "background": "#55524c"} | said)


def felt(low=0.0, size=520):
    nap = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.size;
    let nap = noise(at * vec2(3.0, 1.2)) * 0.6 + noise(at * 5.0) * 0.4;
    let cloud = noise(at * 0.05) * 0.6 + noise(at * 0.2) * 0.4;
    return vec4(vec3(0.455, 0.435, 0.405) * (0.86 + 0.2 * nap + 0.12 * cloud), 1.0);
}
""", size=size)
    return plane(size, size, rotation=FLAT, position=(0, -low, 0), material=material(
        color_texture=texture(nap, size, size, density=5), roughness=1, specular=0.3))


def shade(x, y, wide, deep, turn=0.0, corner=6, dark=0.75):
    """The dark at the foot of a thing. What surrounds a scene lights the ground as if nothing stood on it, so that is taken away by hand."""
    pen = Graphics(128, 128)
    pen.no_stroke()
    pen.fill("black")
    pen.rect(24, 24, 80, 80, corner)
    worn = material("black", unlit=True, alpha_mode="blend", color_texture=texture(stack(pen).blurred(16).faded(1 - dark), 128, 128))
    return group(plane(1.6 * wide, 1.6 * deep, rotation=FLAT, cast_shadow=False, material=worn), position=(x, 0.05, y), rotation=(0, turn, 0))
