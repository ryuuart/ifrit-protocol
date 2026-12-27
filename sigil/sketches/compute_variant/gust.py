"""A gust that sweeps the leaves over the ground, worked out by a program on the graphics device.

Every leaf is a column of a picture and every number it has is a row, held as
24 bits over red, green and blue. The program reads the picture before and
answers the next, so what a leaf had is still on the device when it is asked for
again. Each leaf looks at every other one, and at every stone, mound and post.

``stepped`` is the same rule in NumPy, for one step, to hold the program to.
"""

from collections.abc import Iterator
from functools import reduce

import numpy as np

from compute_variant.garden import FOOT, MOUNDS, Stone
from sigil import Session, io, sketch, use_time
from sigil.compositor import previous, shader
from sigil.elements import box
from sigil.signals import computed

STEP = 1 / 60                                   # seconds
IN_A_FRAME = 10                                 # how many steps one picture takes
BLOWS, WAY = 2.6, (0.985, -0.174)               # metres a second at its height, and which way: to the right and a little to the wall
CLEAR = 0.05                                    # how near two leaves lie before one slides off the other
REST = 1.1                                      # what wind a leaf lies still in, and up to as much again for one that is stuck fast
LOW, WIDE = np.array((-8.0, -8.0, -8.0, -8.0, 0.0, 0.0)), np.array((16.0, 16.0, 16.0, 16.0, 64.0, 16.0))
ROWS = "x", "z", "x a second", "z a second", "how many lie on it or under it", "how far it has gone"

SWEEP = """
fn number(texel: vec4<f32>) -> f32 {
    let bytes = round(texel * 255.0);
    return (bytes.r * 65536.0 + bytes.g * 256.0 + bytes.b) / 16777215.0;
}
fn texel(share: f32) -> vec4<f32> {
    let whole = u32(round(clamp(share, 0.0, 1.0) * 16777215.0));
    return vec4(vec3(f32(whole >> 16u), f32((whole >> 8u) & 255u), f32(whole & 255u)) / 255.0, 1.0);
}
fn place(leaf: i32) -> vec2<f32> {
    return 16.0 * vec2(number(textureLoad(input0, vec2(leaf, 0), 0)), number(textureLoad(input0, vec2(leaf, 1), 0))) - 8.0;
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let me = vec2<i32>(uv * vec2(params.count, 6.0));
    if (params.at < 0.0) { return textureLoad(input1, me, 0); }
    var at = place(me.x);
    var speed = 16.0 * vec2(number(textureLoad(input0, vec2(me.x, 2), 0)), number(textureLoad(input0, vec2(me.x, 3), 0))) - 8.0;
    var gone = 16.0 * number(textureLoad(input0, vec2(me.x, 5), 0));

    let swell = pow(sin(3.14159265 * params.at / params.long), 2.0);
    var wind = params.blows * swell * (params.way + 0.30 * vec2(sin(2.1 * at.y + 1.7 * params.at), cos(2.6 * at.x - 2.3 * params.at)));
    for (var each = 0u; each < params.stands_count; each++) {
        let stand = params.stands[each];
        let away = at - stand.xy;
        let lee = dot(away, params.way) / stand.w;
        let aside = abs(away.x * params.way.y - away.y * params.way.x) / stand.z;
        wind *= 1.0 - 0.8 * smoothstep(1.0, 0.5, aside) * smoothstep(0.0, 0.6, lee) * smoothstep(5.0, 1.0, lee);
    }
    if (length(wind) > params.rest * (1.0 + f32(me.x * 617 % 1000) / 1000.0)) { speed += (0.6 * wind - speed) * 5.0 * params.step; }
    else { speed *= exp(-14.0 * params.step); }

    var heap = 0.0;
    var slide = vec2(0.0);
    for (var other = 0; other < i32(params.count); other++) {
        let apart = at - place(other);
        let far = length(apart);
        if (other != me.x && far < params.clear) {
            heap += 1.0;
            slide += apart / max(far, 0.001) * (1.0 - far / params.clear);
        }
    }
    let most = 0.35 * params.step;
    let push = 0.10 * slide * params.step;
    var next = at + speed * params.step + push * min(1.0, most / max(length(push), 0.000001));

    let ragged = 1.03 + 0.24 * pow(f32(me.x * 7919 % 1009) / 1009.0, 2.0);
    for (var each = 0u; each < params.stones_count; each++) {
        let stone = params.stones[each];
        let turned = params.turns[each].xy;
        let away = next - stone.xy;
        let own = vec2(away.x * turned.x - away.y * turned.y, away.x * turned.y + away.y * turned.x) / stone.zw;
        let out = pow(pow(abs(own.x), 3.4) + pow(abs(own.y), 3.4), 1.0 / 3.4);
        let edge = sign(own) * pow(abs(own), vec2(2.4)) / stone.zw;
        let off = normalize(vec2(edge.x * turned.x + edge.y * turned.y, edge.y * turned.x - edge.x * turned.y) + vec2(0.0, 0.0000001));
        if (out > params.turns[each].z && out < ragged) {
            speed -= off * min(dot(speed, off), 0.0);
            next += off * (ragged - out) * min(stone.z, stone.w);
        }
    }
    next.y = max(next.y, params.foot);
    gone += length(next - at);
    var row = array<f32, 6>((next.x + 8.0) / 16.0, (next.y + 8.0) / 16.0, (speed.x + 8.0) / 16.0, (speed.y + 8.0) / 16.0, heap / 64.0, gone / 16.0);
    return texel(row[me.y]);
}
"""


def standing(stones: tuple[Stone, ...], posts: np.ndarray) -> dict:
    """What the wind meets: a stone, a mound or a post by its middle and its half widths, its turn, and from where in it a leaf is put out.

    A leaf that began on a stone may leave it. None can stand inside a mound or a post."""
    rows = [(stone.x, stone.z, stone.wide, stone.deep) for stone in stones] + [(x, z, wide, wide) for x, z, wide, _ in MOUNDS] + [(x, z, 0.045, 0.045) for x, _, z in posts]
    turns = [(np.cos(stone.turned), np.sin(stone.turned), 0.94) for stone in stones] + [(1.0, 0.0, 0.0)] * (len(MOUNDS) + len(posts))
    stands = [(stone.x, stone.z, stone.wide, 0.12) for stone in stones] + [(x, z, wide, high) for x, z, wide, high in MOUNDS]
    return {"stones": np.array(rows), "turns": np.array(turns), "stands": np.array(stands)}


def held(numbers: np.ndarray):
    """A row of numbers for each leaf, as a picture."""
    whole = np.round(np.clip((numbers - LOW) / WIDE, 0, 1) * (2 ** 24 - 1)).astype(np.uint32).T
    return io.image(np.stack([whole >> 16, whole >> 8 & 255, whole & 255], -1).astype(np.uint8))


def told(picture) -> np.ndarray:
    """The numbers of every leaf, as they come back."""
    bytes_ = io.to_array(picture)[..., :3].astype(np.uint32)
    return ((bytes_ @ np.array((65536, 256, 1), np.uint32)) / (2 ** 24 - 1)).T * WIDE + LOW


def swept(at: np.ndarray, stands: dict, long: float, clear=CLEAR) -> Iterator[np.ndarray]:
    """The leaves after every picture of a gust, from where they lie before it. Nothing but the answer leaves the device."""
    start = held(np.column_stack([at, np.zeros((len(at), 4))]))
    meets = dict(stands, count=float(len(at)), step=STEP, long=long, blows=BLOWS, way=WAY, rest=REST, clear=clear, foot=FOOT)

    @sketch(size=(len(at), len(ROWS)), pixel_ratio=1)
    def leaves():
        time = use_time()

        def picture():
            begun = (round(time() / STEP) - IN_A_FRAME) * STEP
            return reduce(lambda before, each: shader(SWEEP, before, start, at=begun + each * STEP if begun >= 0 else -1.0, **meets),
                          range(IN_A_FRAME), previous())
        return box(width="100%", height="100%", background=computed(picture))

    session = Session(leaves)
    for frame in range(round(long / STEP / IN_A_FRAME) + 1):
        yield told(session.frame(frame * IN_A_FRAME * STEP).draw("device", pixel_ratio=1).image())
    session.finish()


def smooth(low, high, value) -> np.ndarray:
    share = np.clip((value - low) / (high - low), 0, 1)
    return share * share * (3 - 2 * share)


def stepped(numbers: np.ndarray, stands: dict, at_time: float, long: float, clear=CLEAR) -> np.ndarray:
    """One step of the same rule on the processor."""
    at, speed, gone = numbers[:, :2], numbers[:, 2:4].copy(), numbers[:, 5]
    way = np.array(WAY)
    eddy = np.column_stack([np.sin(2.1 * at[:, 1] + 1.7 * at_time), np.cos(2.6 * at[:, 0] - 2.3 * at_time)])
    wind = BLOWS * np.sin(np.pi * at_time / long) ** 2 * (way + 0.30 * eddy)
    for x, z, wide, high in stands["stands"]:
        away = at - (x, z)
        lee, aside = away @ way / high, np.abs(away[:, 0] * way[1] - away[:, 1] * way[0]) / wide
        wind *= (1 - 0.8 * smooth(1, 0.5, aside) * smooth(0, 0.6, lee) * smooth(5, 1, lee))[:, None]
    blown = np.linalg.norm(wind, axis=1) > REST * (1 + np.arange(len(at)) * 617 % 1000 / 1000)
    speed = np.where(blown[:, None], speed + (0.6 * wind - speed) * 5 * STEP, speed * np.exp(-14 * STEP))

    heap, slide = np.zeros(len(at)), np.zeros_like(at)
    # In order across the garden, a hundred at a time, so that only those of the same strip are asked.
    order = np.argsort(at[:, 0])
    across = at[order, 0]
    for first in range(0, len(at), 100):
        some = order[first:first + 100]
        others = order[np.searchsorted(across, at[some[0], 0] - clear):np.searchsorted(across, at[some[-1], 0] + clear, side="right")]
        between = at[some, None] - at[None, others]
        far = np.where(some[:, None] == others[None], np.inf, np.linalg.norm(between, axis=2))
        near = far < clear
        heap[some] = near.sum(1)
        slide[some] = (between / np.maximum(far, 0.001)[..., None] * np.where(near, 1 - far / clear, 0)[..., None]).sum(1)
    push = 0.10 * slide * STEP
    then = at + speed * STEP + push * np.minimum(1, 0.35 * STEP / np.maximum(np.linalg.norm(push, axis=1), 1e-6))[:, None]

    ragged = 1.03 + 0.24 * (np.arange(len(at)) * 7919 % 1009 / 1009) ** 2
    for (x, z, wide, deep), (cosine, sine, inner) in zip(stands["stones"], stands["turns"]):
        away, half = then - (x, z), np.array((wide, deep))
        own = np.column_stack([away[:, 0] * cosine - away[:, 1] * sine, away[:, 0] * sine + away[:, 1] * cosine]) / half
        out = (np.abs(own) ** 3.4).sum(1) ** (1 / 3.4)
        edge = np.sign(own) * np.abs(own) ** 2.4 / half
        off = np.column_stack([edge[:, 0] * cosine + edge[:, 1] * sine, edge[:, 1] * cosine - edge[:, 0] * sine]) + (0, 1e-7)
        off /= np.linalg.norm(off, axis=1, keepdims=True)
        met = ((out > inner) & (out < ragged))[:, None]
        speed = np.where(met, speed - off * np.minimum((speed * off).sum(1), 0)[:, None], speed)
        then = np.where(met, then + off * (ragged - out)[:, None] * min(wide, deep), then)
    then[:, 1] = np.maximum(then[:, 1], FOOT)
    return np.column_stack([then, speed, heap, gone + np.linalg.norm(then - at, axis=1)])
