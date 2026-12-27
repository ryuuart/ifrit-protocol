"""What a glaze is made of, and what of light comes back through it: one program for every colour on the sheet.

A recipe says what is dissolved in the glass, which takes up light, and what hangs in it, which sends light back. The air of the kiln is
no part of it, and neither is the clay. The colour is what is left of light that went down through the glass to the clay and up again,
at every depth: nothing here is told a colour but the clays.
"""

from typing import NamedTuple

import numpy as np

from sigil.compositor import shader

DEEPEST = 6.0                                   # millimetres that a drawing of a depth can say
REDUCTION, OXIDATION = "reduction", "oxidation"                 # a kiln short of air, and one with air to spare

# What one per cent of a metal takes up of red, green and blue in a millimetre, there and back, by the air it was fired in.
OXIDES = {
    ("iron", REDUCTION): (0.40, 0.16, 0.24),
    ("iron", OXIDATION): (0.10, 0.36, 1.25),
    ("copper", REDUCTION): (1.9, 9.0, 8.4),
    ("copper", OXIDATION): (2.6, 0.55, 1.0),
    ("cobalt", REDUCTION): (5.4, 3.0, 0.35),
    ("cobalt", OXIDATION): (5.4, 3.0, 0.35),
    ("titanium", REDUCTION): (0.06, 0.20, 1.0),
    ("titanium", OXIDATION): (0.02, 0.10, 0.9),
}
PORCELAIN, STONEWARE, RED, BLACK = "#ece7dd", "#b3a591", "#9c5238", "#3a2f29"


def eased(share: float) -> float:
    share = min(max(share, 0), 1)
    return share * share * (3 - 2 * share)


class Glaze(NamedTuple):
    """A recipe, in per cent of each metal, and what the glass is like."""

    iron: float = 0
    copper: float = 0
    cobalt: float = 0
    milk: float = 0                             # fine droplets and bubbles, which send back blue more than red
    grains: float = 0                           # what did not melt, which sends back all of it
    lost: float = 0                             # millimetres at the surface that the copper has left
    rust: float = 0                             # how much of the clay's own iron comes out where the glaze is thin
    streaks: float = 0.5                        # how unevenly it was stirred by its own running
    gloss: float = 0.04                         # how rough its surface cooled
    titanium: float = 0                         # which there is some of in the ash of wood, and turns a green to olive
    zinc: float = 0                             # which takes up no light, and is what discs of crystal are made of

    @property
    def rusts(self) -> float:
        """How rusty it is where it is thin: iron that a glass can hardly dissolve comes out of it there first."""
        return min(self.rust + 0.85 * eased((self.iron - 4) / 4.5), 1)

    @property
    def crust(self) -> float:
        """How much of its face is iron that came out of the melt as it cooled, for there was more than any glass can hold."""
        return eased((self.iron - 9) / 3)

    @property
    def rough(self) -> float:
        """How rough its face is, with what came out on it."""
        return min(self.gloss + 0.38 * self.crust, 1)

    def takes(self, air: str) -> np.ndarray:
        """What a millimetre of it takes up of each colour."""
        iron = np.array(OXIDES["iron", air]) * self.iron
        if self.iron > 4:
            # Past what the glass can dissolve, the rest hangs in it in black grains.
            iron = np.array(OXIDES["iron", air]) * 4 + (self.iron - 4) * np.array((0.55, 1.2, 1.9))
        return 0.012 + iron + sum(getattr(self, metal) * np.array(OXIDES[metal, air]) for metal in ("copper", "cobalt", "titanium"))

    def sends(self, air: str) -> np.ndarray:
        """What a millimetre of it sends back of each colour."""
        red = 0.7 * self.copper * np.array((1.0, 0.15, 0.13)) if air == REDUCTION else 0
        return 0.02 + self.grains * np.array((1.0, 1.0, 0.96)) + self.milk * np.array((0.30, 0.62, 1.0)) + red


GLAZES = {
    "Clear": Glaze(iron=0.3, grains=0.02),
    "Celadon": Glaze(iron=1.5, milk=0.22, grains=0.10),
    "Honey": Glaze(iron=3.4, grains=0.01),
    "Oxblood": Glaze(iron=0.3, copper=0.55, grains=0.24, lost=0.13, streaks=1.3),
    "Iron black": Glaze(iron=9, streaks=1.1),
    "Jun": Glaze(iron=0.8, milk=2.6, grains=0.05, streaks=0.9),
    "Crystal": Glaze(iron=0.9, cobalt=0.04, grains=0.12, gloss=0.07, zinc=25),
    "Ash": Glaze(iron=1.8, titanium=2.6, grains=0.22, streaks=1.9, gloss=0.07),
    "Shino": Glaze(iron=0.14, grains=3.2, rust=0.6, gloss=0.22),
}

def comes_back(glaze: Glaze, depth: float, clay: str = PORCELAIN, air: str = REDUCTION) -> np.ndarray:
    """How much of red, green and blue comes back where a glaze is so deep, by the same law as LAW."""
    shown_ = np.array([int(clay[at:at + 2], 16) for at in (1, 3, 5)]) / 255
    ground = np.where(shown_ <= 0.04045, shown_ / 12.92, ((shown_ + 0.055) / 1.055) ** 2.4)
    sends, a = glaze.sends(air), 1 + glaze.takes(air) / glaze.sends(air)
    b = np.sqrt(a * a - 1)
    t = np.tanh(np.minimum(b * sends * depth, 20))
    back = (t * (1 - a * ground) + b * ground) / (t * (a - ground) + b)
    return 0.4 * back / (1 - 0.6 * back)


LINEAR = """
fn linear(shown: vec3<f32>) -> vec3<f32> {
    return select(pow((shown + 0.055) / 1.055, vec3<f32>(2.4)), shown / 12.92, shown <= vec3<f32>(0.04045));
}
fn shown(light: vec3<f32>) -> vec3<f32> {
    let held = clamp(light, vec3<f32>(0.0), vec3<f32>(1.0));
    return select(1.055 * pow(held, vec3<f32>(1.0 / 2.4)) - 0.055, held * 12.92, held <= vec3<f32>(0.0031308));
}
"""

# The law. Light goes down through a layer that takes some of it and sends some back, to a ground that sends back the rest, and up.
# Under its surface a glass turns six parts in ten of that down again, which is why clay under glass looks wet.
LAW = """
fn through(depth: f32, takes: vec3<f32>, sends: vec3<f32>, ground: vec3<f32>) -> vec3<f32> {
    let a = 1.0 + takes / sends;
    let b = sqrt(a * a - 1.0);
    let t = tanh(clamp(b * sends * depth, vec3<f32>(0.0), vec3<f32>(20.0)));
    let back = (t * (1.0 - a * ground) + b * ground) / (t * (a - ground) + b);
    return 0.4 * back / (1.0 - 0.6 * back);
}
"""

# Iron that came out over the whole of a face: the red of a persimmon, and brighter where the melt was stirred more.
CRUSTED = """
fn crusted(stirred: f32) -> vec3<f32> {
    return vec3<f32>(0.30, 0.066, 0.017) * (0.45 + 1.1 * stirred);
}
"""

COLOR = LINEAR + LAW + CRUSTED + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let field = sample(input0, uv);
    let place = sample(input1, uv);
    let net = sample(input2, uv);
    let event = sample(input3, uv);
    let depth = (field.r + field.g / 255.0) * params.deepest;
    let stirred = exp2((field.b - 0.5) * 2.0 * params.streaks);
    var clay = linear(params.clay.rgb) * (0.55 + 0.9 * place.r);
    clay = mix(clay, clay * vec3<f32>(1.14, 0.75, 0.53), place.g);
    let colored = max(depth - params.lost * (0.6 + 0.8 * field.b), 0.0);
    var light = through(colored, params.takes * stirred + params.brushed * event.b, params.sends, clay);
    let rust = params.rust * exp(-depth / 0.24) * smoothstep(0.02, 0.10, depth) * (0.6 + 0.8 * field.b);
    light = mix(light, vec3<f32>(0.15, 0.048, 0.016), clamp(rust, 0.0, 1.0));
    light = mix(light, crusted(field.b), params.crust * smoothstep(0.12, 0.45, depth));
    light = mix(clay, light, smoothstep(0.01, 0.06, depth));
    // What has come to the surface, on glass or on bare clay, and then what has soaked into the first cracks and into the later ones.
    let there = select(event.r, clamp(2.0 * event.r - 1.0, 0.0, 1.0), params.spent > 0.0);
    light = mix(light, light * 1.7 + 0.09, params.spent * clamp(2.0 * event.r, 0.0, 1.0) * (1.0 - there));
    let tint = mix(linear(params.bloom.rgb / max(params.bloom.a, 0.001)), linear(params.turned.rgb / max(params.turned.a, 0.001)), event.b);
    light = mix(light, tint * (0.2 + 1.55 * event.g), there * params.bloom.a);
    light = mix(light, light * linear(params.late.rgb), net.g);
    light = mix(light, light * linear(params.early.rgb), net.r);
    light = light * (0.12 + 0.88 * place.b);
    return vec4<f32>(shown(light), 1.0);
}
"""

COATED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let field = sample(input0, uv);
    let depth = (field.r + field.g / 255.0) * params.deepest;
    let place = sample(input1, uv);
    return vec4<f32>(vec3<f32>(smoothstep(0.015, 0.09, depth) * smoothstep(0.0, 0.5, place.b) * params.shine), 1.0);
}
"""

STRIP = LINEAR + LAW + CRUSTED + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let depth = uv.x * params.longest;
    var light = through(max(depth - params.lost, 0.0), params.takes, params.sends, linear(params.clay.rgb));
    let rust = params.rust * exp(-depth / 0.24) * smoothstep(0.02, 0.10, depth);
    light = mix(light, vec3<f32>(0.15, 0.048, 0.016), rust);
    light = mix(light, crusted(0.5), params.crust * smoothstep(0.12, 0.45, depth));
    return vec4<f32>(shown(mix(linear(params.clay.rgb), light, smoothstep(0.01, 0.06, depth))), 1.0);
}
"""


def strip_of(glaze: Glaze, clay: str = PORCELAIN, air: str = REDUCTION, longest: float = 3):
    """Every colour a glaze has, from none of it at the left to so many millimetres at the right."""
    return shader(STRIP, takes=tuple(glaze.takes(air)), sends=tuple(glaze.sends(air)), lost=glaze.lost, rust=glaze.rusts,
                  crust=glaze.crust, clay=clay, longest=longest)
