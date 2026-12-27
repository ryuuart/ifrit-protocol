"""Where it stands: panels of light, a sheet of paper that goes up behind, and lamps that brushed metal answers."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace
from math import atan, cos, pi, radians, sin

from sigil import Gradient, Graphics, kit
from sigil.kit import LightPanel
from sigil.world import camera, directional_light, group, lumens, material, parametric, plane, point_light

PAPER, WALL = "#8e8a84", "#5d5a56"
#: The studio, in units of how far the instrument reaches. The panel in front mirrors the dark between the key and the fill.
PANELS: Mapping[str, LightPanel] = {
    "Key": LightPanel("-46deg", "38deg", 5.5, 1.5, 3.0, "#fff6ea", 2900, shadows=True),
    "Strip": LightPanel("58deg", "14deg", 5, 0.45, 5, "#e9f0ff", 1100),
    "Rim": LightPanel("-132deg", "34deg", 6, 0.6, 5, "#ffffff", 900),
    "Over": LightPanel("180deg", "76deg", 5, 6, 2.2, "#f6f8ff", 900, shadows=True),
    "Fill": LightPanel("30deg", "20deg", 6, 3.4, 3.0, "#fff1e4", 420),
}
REACH = 118.0
#: The panels a brush answers. Each is a ball of light as well, for a rectangle is not drawn out in brushed metal.
BALLS = {"Key": 0.5, "Strip": 0.75, "Rim": 0.5, "Fill": 0.6}


def balls(panels: Mapping[str, LightPanel], reach: float, turn, target, size: float = 0.35):
    """workaround: a rectangle of light is mirrored in brushed metal as if it had not been brushed, so some of the light of each panel
    named in BALLS comes from a ball where the panel stands."""
    lamps = []
    for name, share in BALLS.items():
        if name in panels:
            each = panels[name]
            away = each.distance * reach
            lamps.append(point_light(tuple(away * part for part in each.direction), color=each.color, radius=size * reach,
                                     intensity=lumens(share * each.illuminance, away), shadows=False))
    return group(*lamps, position=target, rotation=(0, turn, 0))


def suns(panels: Mapping[str, LightPanel], turn):
    """The same light from so far off that everything has it alike, each as wide as its panel is seen. A rectangle that stands a long way off
    lays a coarse shadow, since its map of what is in the way is of all that is round it."""
    return group(*(directional_light(tuple(-part for part in each.direction), color=each.color, intensity=each.illuminance, shadows=each.shadows,
                                     angular_size=0.7 * atan(min(each.width, each.height, 1.6) / each.distance))
                   for each in panels.values()), rotation=(0, turn, 0))


def dimmed(panels: Mapping[str, LightPanel]) -> Mapping[str, LightPanel]:
    """The panels with only the light that their balls leave them. They are as bright in a mirror as they were."""
    return {name: replace(each, illuminance=each.illuminance * (1 - BALLS.get(name, 0))) for name, each in panels.items()}


def paper(reach: float, color: str = PAPER, wall: str = WALL):
    """One sheet, level under the subject and turned up behind it, with no edge to be seen."""
    wide, back, front, bend, high = 26 * reach, -3.4 * reach, 9 * reach, 2.6 * reach, 9 * reach
    turn, upright = bend * pi / 2, high - bend
    length = upright + turn + front - back - bend

    def at(u: float, v: float):
        across, past = wide * (u - 0.5), length * v - upright
        if past < 0:
            return across, bend - past, back
        around = min(pi / 2, past / bend)
        return across, bend * (1 - sin(around)), back + bend * (1 - cos(around)) + max(0.0, past - turn)

    graded = Graphics(8, 512)
    graded.no_stroke()
    graded.fill(Gradient.linear(0, 0, 0, 512, [(wall, 0.30), (color, 0.56)]))
    graded.rect(0, 0, 8, 512)
    return parametric(at, width_segments=2, height_segments=120, cast_shadow=False,
                      material=material(color_texture=graded, roughness=0.9, specular=0.2))


def stand(*things, panels: Mapping[str, LightPanel] = PANELS, reach: float = REACH, turn=0.0, target=(0, 40, 0), ground: str = PAPER,
          wall: str = WALL, floor: bool = True, spun: bool = True, far: bool = False, **said):
    """Things in the studio. ``spun`` has the light that brushed metal needs, and ``far`` has it come from far off."""
    lamps = suns(panels, turn) if far else [kit.studio_lamps(dimmed(panels) if spun else panels, reach=reach, target=target, turn=turn),
             balls(panels, reach, turn, target) if spun else []]
    return kit.studio(*things, paper(reach, ground, wall) if floor else [], panels=panels, reach=reach, turn=turn, target=target, ground=ground,
                      **{"background": wall, "lamps": lamps} | said)


#: What stands over and before a bench: a wider bank, so that a dished mirror has an edge of it to show, and the light that paper gives back.
BENCH = {**PANELS, "Over": replace(PANELS["Over"], height=3.6), "Paper": LightPanel("0deg", "-24deg", 5, 6, 2, "#e8dccb", 260)}


def row(things: Sequence, pitch: float, high: float, *, tall: float = 8, lean: float = 38, turn: float = -24, light=0.0,
        panels: Mapping[str, LightPanel] = BENCH,
        ground: str = "#8b8781", **said):
    """Small pieces on one sheet of paper, ``pitch`` apart, seen from above and all from one side, whatever place they have in the row.

    Each has the same light. What is ``tall`` over the paper is in the middle of the picture by its middle. A piece
    has its back on the paper and is turned by ``turn`` where it lies.
    """
    lay = -radians(lean)
    wide = pitch * len(things)
    lying = group(*(group(thing, position=(pitch * (at - (len(things) - 1) / 2), 0, 0), rotation=(0, 0, radians(turn))) for at, thing in enumerate(things)),
                  plane(2.4 * wide, 14 * high, material=material(ground, roughness=0.9, specular=0.2), cast_shadow=False),
                  rotation=(lay, 0, 0), position=(0, -tall / 2 * sin(-lay), 0))
    return stand(lying, camera((0, 0, 1600), (0, 0, 0), orthographic=high, near=200, far=4000), panels=panels, reach=700, turn=light, target=(0, 0, 0),
                 ground=ground, floor=False, far=True, **{"background": ground} | said)
