"""One sheet of steel and all that is cut from it, each part over the opening that it came out of."""

from collections.abc import Callable, Mapping
from functools import lru_cache
from math import pi, tau
from typing import NamedTuple

from path_booleans.workshop import grown, kept_above, pieces, placed, together
from sigil import Path, kit, paths, solids, use_time
from sigil.signals import computed
from sigil.world import camera, group, material, model

UNIT = 0.02                                     # of the scene, to a millimetre
THICK, EASED = 2.4, 0.2                         # the sheet, and how much of an edge is broken
DOWN, MOVING = 0.9, 1.3                         # seconds that a part lies in its opening, and that it takes to come to it


class Part(NamedTuple):
    """An outline, where its middle lies on the sheet, what it is made of, how high it stands, and its turn from the one before."""

    outline: Path
    x: float
    y: float
    finish: str
    high: float
    meets: float = 0                            # how far it goes to the right as it rises, to touch its neighbour
    speed: float = 0                            # turns in a round


FINISHES: Mapping[str, Callable] = {
    "steel": lambda: material("#b4b8bd", metallic=1, roughness=0.36),
    "brass": lambda: material("#cfa75c", metallic=1, roughness=0.3),
    "red": lambda: material("#e4002b", roughness=0.42, clearcoat=0.6, clearcoat_roughness=0.12),
    "fibre": lambda: material("#33322f", roughness=0.9),
    "card": lambda: material("#c79a5b", roughness=0.78),
    "copper": lambda: material("#c9805a", metallic=1, roughness=0.34),
    "fresh": lambda: material("#e4e6e8", metallic=1, roughness=0.16),
    "rolled": lambda: material("#55565a", metallic=0.6, roughness=0.7),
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


def stage(sheet: Path, parts: Mapping[str, Part], nest: Nest, loop: float, height: float):
    """The sheet on the paper, in a studio. One part after another goes down into its opening and comes up again."""
    time = use_time()

    def risen(at: int) -> float:
        """How much of its way up a part is, from 0 in the sheet to 1. The turn of each comes at its own time in the round."""
        away = abs((time() - loop * (at + 0.5) / len(parts) + loop / 2) % loop - loop / 2)
        share = min(1, max(0, (away - DOWN / 2) / MOVING))
        return share * share * (3 - 2 * share)

    def lifted(at: int, part: Part):
        def place():
            up = risen(at)
            return UNIT * (part.x + part.meets * up), 0.012 + part.high * up, UNIT * part.y
        turn = computed(lambda: (0, -tau * part.speed * time() / loop, 0)) if part.speed else (0, 0, 0)
        return group(body(part.outline, part.finish, "fresh" if part.finish in ("steel", "brass", "copper") else None),
                     position=computed(place), rotation=turn)

    return kit.studio(
        group(body(nest.skeleton, "steel", "fresh"), body(nest.slugs, "steel", "fresh"),
              # The walls of the skeleton are one part, the rim that was there and the cuts that were not, so the rim is covered by its own.
              group(model(solids.extrude(grown(sheet, 0.05), THICK, bevel_size=EASED, parts="sides"), material=FINISHES["rolled"]()),
                    rotation=(-pi / 2, 0, 0), scale=UNIT, position=(0, THICK * UNIT / 2, 0)),
              position=(0, 0.012, 0)),
        *(lifted(at, part) for at, part in enumerate(parts.values())),
        camera((0.5, 3.9, 4.5), (0.02, 0.16, 0.0), fov="29.5deg"),
        reach=2.2, floor=0, height=height, flex_shrink=0)
