"""One sheet of brass and all that is cut from it, each part over the opening that it came out of."""

from collections.abc import Callable, Mapping
from functools import lru_cache
from math import pi, sin, tau
from typing import NamedTuple

from path_booleans.workshop import grown, kept_above, pieces, placed, together
from sigil import Path, kit, paths, solids, use_time
from sigil.signals import computed
from sigil.world import camera, group, material, model

UNIT = 0.02                                     # of the scene, to a millimetre
THICK, EASED = 2.4, 0.2                         # the sheet, and how much of an edge is broken
DOWN, MOVING = 0.9, 1.3                         # seconds that a part lies in its opening, and that it takes to come to it


class Part(NamedTuple):
    """An outline, where its middle lies on the sheet, how high it stands over it, and how its faces are finished."""

    outline: Path
    x: float
    y: float
    high: float
    finish: str = "dressed"
    meets: float = 0                            # how far it goes to the right as it rises, to touch its neighbour
    turns: float = 0                            # how far it goes round before it comes back, in turns


# The sheet and all that comes of it are one metal: rolled as it was bought, dressed where a part has been rubbed down, and brighter and
# smoother still on every wall that the cutter has just made. The key alone has been lacquered.
FINISHES: Mapping[str, Callable] = {
    "rolled": lambda: material("#a58347", metallic=1, roughness=0.54),
    "dressed": lambda: material("#dba94c", metallic=1, roughness=0.27),
    "fresh": lambda: material("#f7d488", metallic=1, roughness=0.18),
    "lacquered": lambda: material("#e4002b", roughness=0.42, clearcoat=0.6, clearcoat_roughness=0.12),
}


# What lies flat mirrors what stands behind it as high as the eye. So a broad soft face stands there, brighter at one side for the metal
# to go from light to dark across the sheet.
PANELS = kit.LIGHT_PANELS | {
    "Behind": kit.LightPanel("164deg", "47deg", 6, 3.4, 2.4, "#fff8ea", 480),
}


class Nest(NamedTuple):
    """What cutting some parts out of a sheet comes to."""

    skeleton: Path
    slugs: Path
    kerf: float
    parts: float
    length: float


@lru_cache
def solid(outline: Path | str, sides: bool):
    outline = Path.from_svg(outline)
    return solids.extrude(outline, THICK, bevel_size=EASED, bevel_segments=2, parts="sides" if sides else ("front", "back"))


def body(outline: Path, face: str, wall: str | None = None):
    """An outline as thick as the sheet, lying flat with its foot at 0. Its walls may be of another finish than its faces."""
    written = outline.to_svg()
    return group(model(solid(written, False), material=FINISHES[face]()), model(solid(written, True), material=FINISHES[wall or face]()),
                 rotation=(-pi / 2, 0, 0), scale=UNIT, position=(0, THICK * UNIT / 2, 0))


def nested(sheet: Path, parts: Mapping[str, Part], kerf: float) -> Nest:
    """A sheet cut round every part with a tool as wide as the kerf, whose path is half of that outside the part."""
    laid = {name: placed(part.outline, part.x, part.y) for name, part in parts.items()}
    room = {name: grown(outline, kerf) for name, outline in laid.items()}
    for at, name in enumerate(room):
        if paths.subtract(room[name], sheet).segments():
            raise ValueError(f"the {name} runs off the sheet: move it, or make the sheet larger")
        for other in [*room][:at]:
            if paths.intersect(room[name], room[other]).segments():
                raise ValueError(f"the {name} runs into the {other}: move one of them")
    skeleton, *slugs = pieces(paths.subtract(sheet, *room.values()))
    return Nest(skeleton, kept_above(together(slugs), 0.5), sum(paths.subtract(room[name], laid[name]).area() for name in laid),
                sum(outline.area() for outline in laid.values()), sum(grown(outline, kerf / 2).length() for outline in laid.values()))


class Round:
    """Where every part is at each time of a round: one after another goes down into its opening and comes up again.

    Those that turn do so together, and only while all of them are up. They go round and come back, so that each is over its
    opening as it was cut, teeth, bore and slot, before any of them goes down.
    """

    def __init__(self, parts: Mapping[str, Part], loop: float):
        self.parts, self.loop = [*parts.values()], loop
        self.away = DOWN / 2 + MOVING
        down = [self.lowest(at) for at, part in enumerate(self.parts) if part.turns]
        self.still = (min(down) - self.away, max(down) + self.away) if down else (0, 0)

    def lowest(self, at: int) -> float:
        """When a part lies in its opening."""
        return self.loop * (at + 0.5) / len(self.parts)

    def risen(self, at: int, time: float) -> float:
        """How much of its way up a part is, from 0 in the sheet to 1."""
        away = abs((time - self.lowest(at) + self.loop / 2) % self.loop - self.loop / 2)
        return _eased((away - DOWN / 2) / MOVING)

    def turned(self, at: int, time: float) -> float:
        """How far round a part is, in radians."""
        start, end = self.still
        share = min(1, (time - end) % self.loop / (self.loop - end + start))
        return tau * self.parts[at].turns * sin(pi * share) ** 2

    def place(self, at: int, time: float) -> tuple[float, float, float]:
        """Where it is, in millimetres: along the sheet, over it, and down it. It goes straight up out of its opening before it goes aside."""
        part, up = self.parts[at], self.risen(at, time)
        clear = min(0.9, 1.2 * THICK * UNIT / part.high)
        return part.x + part.meets * _eased((up - clear) / (1 - clear)), part.high / UNIT * up, part.y


def _eased(share: float) -> float:
    share = min(1, max(0, share))
    return share * share * (3 - 2 * share)


def stage(sheet: Path, parts: Mapping[str, Part], nest: Nest, loop: float, height: float):
    """The sheet on the paper, in a studio, with its parts over it."""
    time, moves = use_time(), Round(parts, loop)

    def lifted(at: int, part: Part):
        def place():
            x, up, y = moves.place(at, time())
            return UNIT * x, 0.012 + UNIT * up, UNIT * y
        return group(body(part.outline, part.finish, "fresh" if part.finish == "dressed" else None),
                     position=computed(place), rotation=computed(lambda: (0, -moves.turned(at, time()), 0)) if part.turns else (0, 0, 0))

    return kit.studio(
        group(body(nest.skeleton, "rolled", "fresh"), body(nest.slugs, "rolled", "fresh"),
              # The walls of the skeleton are one part, the rim that was there and the cuts that were not, so the rim is covered by its own.
              group(model(solids.extrude(grown(sheet, 0.05), THICK, bevel_size=EASED, parts="sides"), material=FINISHES["rolled"]()),
                    rotation=(-pi / 2, 0, 0), scale=UNIT, position=(0, THICK * UNIT / 2, 0)),
              position=(0, 0.012, 0)),
        *(lifted(at, part) for at, part in enumerate(parts.values())),
        camera((0.36, 4.5, 4.1), (0.02, 0.08, 0.06), fov="29.5deg"),
        panels=PANELS, reach=2.2, floor=0, height=height, flex_shrink=0)
