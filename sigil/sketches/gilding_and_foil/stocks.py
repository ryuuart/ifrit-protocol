"""What is printed on: three sheets the library has ready, and three grains drawn here, a laid sheet with its chains, a cloth and a skin."""

from sigil.compositor import shader
from sigil.finishing import COTTON, LAID, SMOOTH, Stock

CLOTH_COLOR, SKIN_COLOR = "#123a37", "#5e2417"

# Threads over and under one another, some thicker than others along all their length, as they are spun.
WEAVE = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.size / params.thread;
    let cell = floor(at);
    let within = fract(at) - 0.5;
    let over = fract((cell.x + cell.y) * 0.5) < 0.25;
    let spun = 0.75 + 0.35 * noise(vec2<f32>(at.x * 0.02, cell.y * 1.7)) + 0.2 * noise(vec2<f32>(cell.x * 1.3, at.y * 0.03));
    let along = select(within.y, within.x, over);
    let across = select(within.x, within.y, over);
    let high = sqrt(max(0.0, 1.0 - 3.4 * across * across)) * (1.0 - 1.5 * along * along) * spun;
    return vec4<f32>(vec3<f32>(clamp(high, 0.0, 1.0)), 1.0);
}
"""

# Pebbles with creases between them: how much nearer a place is to its own pebble than to the next.
PEBBLES = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.size / params.pebble;
    var nearest = 9.0;
    var next = 9.0;
    for (var place = 0; place < 9; place++) {
        let cell = floor(at) + vec2<f32>(f32(place % 3), f32(place / 3)) - 1.0;
        let far = distance(at, cell + 0.15 + 0.7 * vec2<f32>(chance(cell), chance(cell + 17.0)));
        if (far < nearest) { next = nearest; nearest = far; } else if (far < next) { next = far; }
    }
    return vec4<f32>(vec3<f32>(smoothstep(0.0, 0.45, next - nearest)), 1.0);
}
"""

# A mould of wires laid across, sewn to a few that run down: the pulp lies thin over each of them.
MOULD = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.size;
    let felt = 0.5 * noise(at * 0.62) + 0.3 * noise(at * 1.4 + 9.0) + 0.2 * noise(at * 3.1);
    let wire = 0.5 + 0.5 * cos(6.2831853 * (at.y + 0.5 * noise(at * 0.03)) / params.wire);
    let aside = abs(fract(at.x / params.chain) - 0.5) * params.chain;
    let sewn = smoothstep(3.4, 0.6, aside);
    return vec4<f32>(vec3<f32>(clamp(0.18 + 0.42 * felt + 0.40 * wire - 0.34 * sewn, 0.0, 1.0)), 1.0);
}
"""


# A grain of one's own is stretched over the whole sheet, so each is told how large that is to be drawn in its units.

def cloth(width: float, height: float, thread: float = 3.2, tooth: float = 0.95) -> Stock:
    """Book cloth, a thread so many units wide."""
    return Stock(CLOTH_COLOR, roughness=0.9, tooth=tooth, fibres=0, grain=shader(WEAVE, size=(width, height), thread=thread))


def goatskin(width: float, height: float, pebble: float = 7.0) -> Stock:
    return Stock(SKIN_COLOR, roughness=0.6, tooth=0.7, fibres=0, grain=shader(PEBBLES, size=(width, height), pebble=pebble))


def laid(width: float, height: float, wire: float = 4.4, chain: float = 100.0) -> Stock:
    """A laid sheet folded to a page: the wires lie across it and the chains down it. Those of ``LAID`` lie one way alone, down the sheet."""
    return Stock("#efe7d6", roughness=0.95, tooth=0.30, fibres=0, grain=shader(MOULD, size=(width, height), wire=wire, chain=chain))


#: Every stock of the sheet by its name, each made for a sheet of a size.
STOCKS = {
    "smooth": lambda width, height: SMOOTH,
    "cotton": lambda width, height: COTTON,
    "laid": lambda width, height: LAID,
    "laid, chained": laid,
    "cloth": cloth,
    "goatskin": goatskin,
}
