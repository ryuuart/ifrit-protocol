"""One firing: the heat by the hour, what a cup is at six of them, and one cup that goes through all of it."""

import numpy as np

from sigil import motion
from sigil.compositor import shader
from sigil.signals import computed
from sigil.surface import normal
from sigil.world import material, model, texture

from .flaws import pitted
from .flow import fired
from .forms import CUP
from .nets import cracks, crystals, drawn, grown, opened
from .recipe import DEEPEST, GLAZES, OXIDATION, PORCELAIN, Glaze
from .table import LOOP
from .ware import CRYSTAL, SMALL, crackle, discs
from .worn import EITHER, body, coated, colored, field, glazed, ground, picture

# Hours, and degrees. Up slowly to where the clay lets go of its water and turns, on to the top, down fast, a hold, and down.
HEAT = {0: 20, 2: 200, 4: 573, 5: 640, 8: 1040, 10.4: 1280, 11: 1280, 12: 1085, 15: 1070, 18: 600, 21: 240, 24: 60}
STARTS = 9.5                                    # the hour that the loop begins at


def heat(hour: float) -> float:
    return float(np.interp(hour, list(HEAT), list(HEAT.values())))


POWDER = Glaze(iron=0.5, grains=9, streaks=0, gloss=1)
SINTERED = Glaze(iron=0.7, grains=3.4, streaks=0.1, gloss=0.7)
BUBBLING = Glaze(iron=0.9, cobalt=0.04, grains=0.9, streaks=0.4, gloss=0.22)
MELTED = GLAZES["Crystal"]

LAID, CLAY = 0.8, PORCELAIN
SAID = [(1.0, "Powder", "Ground rock and clay, dry, and half as thick again as it will be."),
        (5.9, "Sintered", "The grains begin to hold where they touch. A brush still takes it off."),
        (9.9, "Boiling", "It has melted, and what is left of the gases comes up through it and bursts."),
        (11.0, "Run", "It is glass, it has healed, and it moves."),
        (15.0, "Grown", "Held at 1,080 °C, crystals grow from a few seeds."),
        (23.0, "Crazed", "Under some 600 °C it is stiff. From there on it can only be pulled.")]


def raw():
    return fired(CUP, 1.5 * LAID, 0, uneven=0.12, fine=SMALL)


def boiled(fine=SMALL):
    return pitted(pitted(pitted(fired(CUP, 1.1 * LAID, 1.2, fine=fine), 0.022, 0.42, seed=9, whole=True), 0.017, 0.42), 0.028, 0.10, seed=13)


def run(fine=SMALL):
    return fired(CUP, LAID, 9, fine=fine)


def cups() -> list:
    """The cup at each of the six hours of SAID."""
    made = run()
    states = [(raw(), POWDER, {"shine": 0}), (fired(CUP, 1.25 * LAID, 0.2, fine=SMALL), SINTERED, {"shine": 0.25}), (boiled(), BUBBLING, {}),
              (made, MELTED, {}), (made, MELTED, discs(made, MELTED)), (made, MELTED, {**discs(made, MELTED), **crackle(made, 0.13)})]
    return [(CUP, lambda coat=coat, glaze=glaze, said=said, **placed: glazed(coat, glaze, CLAY, OXIDATION, **said, **placed))
            for coat, glaze, said in states]


BLENDED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let mixed = sample(input0, uv) * params.shares.x + sample(input1, uv) * params.shares.y + sample(input2, uv) * params.shares.z;
    return vec4<f32>(mixed.rgb, 1.0);
}
"""


# What a hot body sends out by itself, at so many degrees: its red, green and blue, and how much of it against the light of the window.
GLOW = {520: (1, 0.02, 0, 0), 640: (1, 0.04, 0, 0.06), 800: (1, 0.10, 0.005, 0.2), 950: (1, 0.21, 0.02, 0.5), 1080: (1, 0.32, 0.05, 0.9),
        1280: (1, 0.50, 0.14, 2.0)}
# What takes up light gives it out. So deep glass glows more than thin, and a pale crystal less than the melt round it.
GLOWING = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let field = sample(input0, uv);
    let crystal = clamp(2.0 * sample(input1, uv).r - 1.0, 0.0, 1.0);
    let depth = (field.r + field.g / 255.0) * params.deepest;
    let gives = mix(0.45 + 0.55 * smoothstep(0.0, 1.4, depth), 0.30, 0.75 * crystal);
    // From inside a pot comes also what its walls send to one another.
    return vec4<f32>(vec3<f32>(gives * (1.45 - 0.45 * sample(input2, uv).b)), 1.0);
}
"""


def glow(degrees: float) -> tuple[tuple[float, float, float], float]:
    """The colour that a body glows in at so many degrees, and how strongly: nothing under the heat that is first seen in the dark."""
    red, green, blue, strength = (float(np.interp(degrees, list(GLOW), part)) for part in zip(*GLOW.values()))
    return tuple(part ** (1 / 2.2) for part in (red, green, blue)), strength


def hour_of(time):
    return computed(lambda: (STARTS + 24 * time() / LOOP) % 24)


def live(hour):
    """A cup in the kiln, followed: the depth goes from what was laid on to what boiled and to what ran, and every word goes with it."""
    fine = (448, 896)
    laid, boil, end = fired(CUP, 1.5 * LAID, 0, uneven=0.12, fine=fine), boiled(fine), run(fine)
    depths, place = [field(each) for each in (laid, boil, end)], ground(end)
    fronts, net = picture(crystals(end, count=22)), drawn(end, cracks(end, 0.13))
    high, wide = fine
    step = motion.smoothstep

    def shares() -> tuple[float, float, float]:
        boils, runs = step(8.2, 9.7, hour()), step(9.9, 10.9, hour())
        return (1 - boils, boils * (1 - runs), runs)

    def recipe() -> Glaze:
        dry, boils, runs = shares()
        sinters = step(4.8, 6.2, hour())
        return Glaze(*(dry * ((1 - sinters) * one + sinters * two) + boils * three + runs * four
                       for one, two, three, four in zip(POWDER, SINTERED, BUBBLING, MELTED)))

    def depth():
        return shader(BLENDED, *depths, shares=shares())

    def held() -> float:
        """How many hours of the hold are over: it is from the twelfth to the fifteenth."""
        return min(max(hour() - 12, 0), 3)

    def cracked():
        return opened(net, 1.02 * step(18.5, 23.5, hour()) - 0.01)

    made = material(
        roughness=0.9, specular=0.35, clearcoat_roughness=computed(lambda: recipe().gloss),
        color_texture=computed(lambda: texture(colored(depth(), place, recipe(), CLAY, OXIDATION, net=cracked(), **CRYSTAL,
                                                       event=grown(fronts, held())), 2048, 1024)),
        emissive=computed(lambda: glow(heat(hour()))[0]), emissive_strength=computed(lambda: glow(heat(hour()))[1]),
        emissive_texture=computed(lambda: texture(shader(GLOWING, depth(), grown(fronts, held()), place, deepest=DEEPEST), wide, high)),
        clearcoat_texture=computed(lambda: texture(coated(depth(), place, 1 - shares()[0] * (1 - 0.25 * step(4.8, 6.2, hour()))), wide, high)),
        clearcoat_normal_texture=computed(lambda: texture(normal(shader(EITHER, cracked()), depth=-0.12), 2048, 1024)))
    return CUP, lambda **placed: model(body(end), material=made, **placed)


def said_at(hour: float) -> tuple[str, str]:
    """The name of what a cup is at an hour, and what happens in it."""
    ends = (4.8, 8.9, 10.2, 11.8, 18.5, 25)
    for end, (_, name, words) in zip(ends, SAID):
        if hour < end:
            return name, words
    return SAID[-1][1:]

