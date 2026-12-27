"""The table as light: what the sun, the page and the sheet of white light bring to it, less what each body takes and more what it throws.

It is one program that is asked at every pixel. The glass reads the same picture where it looks down on the table, so what is seen
through it is what lies there.
"""

import numpy as np

from sigil.compositor import shader

from .seen import Sheet, pixels
from .thrown import Thrown

PEAK = 14                                       # the most times brighter than bare that thrown light is drawn
STONE = 0.46, 0.425, 0.375                      # how much of each colour the table sends back

TABLE = """
fn shown(light: vec3<f32>) -> vec3<f32> {
    let held = clamp(light, vec3<f32>(0.0), vec3<f32>(1.0));
    return select(1.055 * pow(held, vec3<f32>(1.0 / 2.4)) - 0.055, held * 12.92, held <= vec3<f32>(0.0031308));
}

fn under_white(light: vec3<f32>) -> vec3<f32> {
    return select(light, 0.7 + 0.3 * (1.0 - exp(-(light - 0.7) / 0.9)), light > vec3<f32>(0.7));
}

// How much of the sun gets past something flat that stands upright, seen back along its light from a place on the table.
fn past(p: vec2<f32>, wall: vec4<f32>, turned: f32) -> f32 {
    let facing = vec2<f32>(sin(turned), cos(turned));
    let toward = dot(params.sun.xz, facing);
    let far = dot(p - wall.xy, facing) / toward;
    let back = p - params.sun.xz * far;
    let aside = abs(dot(back - wall.xy, vec2<f32>(facing.y, -facing.x)));
    let up = -params.sun.y * far;
    let soft = 0.004 + 0.012 * abs(far);
    let under = (1.0 - smoothstep(wall.z - soft, wall.z + soft, aside)) * (1.0 - smoothstep(wall.w - soft, wall.w + soft, up));
    return 1.0 - select(0.0, under, far > 0.0);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = params.corner + uv * params.size;
    var sun = past(p, params.walls[0], params.turns.x) * past(p, params.walls[1], params.turns.y);
    var taken = vec3<f32>(1.0);
    var thrown = vec3<f32>(0.0);
    let turn = params.turned;
    for (var index = 0u; index < params.bodies_count; index++) {
        let body = params.bodies[index];
        let off = p - body.xy;
        let place = vec2<f32>(cos(turn) * off.x - sin(turn) * off.y, sin(turn) * off.x + cos(turn) * off.y) / body.z + 0.5;
        if (all(place > vec2<f32>(0.004)) && all(place < vec2<f32>(0.996))) {
            let across = (place.x + f32(index)) / f32(params.bodies_count);
            taken *= pow(sample(input0, vec2<f32>(across, place.y / 2.0)).rgb, vec3<f32>(2.0));
            thrown += pow(sample(input0, vec2<f32>(across, 0.5 + place.y / 2.0)).rgb, vec3<f32>(2.0)) * params.peak;
        }
    }
    let sheet = pow(sample(input1, clamp(p / params.fan + 0.5, vec2<f32>(0.0), vec2<f32>(1.0))).rgb, vec3<f32>(2.0));
    let behind = max(p.y - params.walls[0].y, 0.0);
    let page = exp(-0.75 * behind) * (1.0 - smoothstep(params.walls[0].z - 0.5, params.walls[0].z + 1.0, abs(p.x)));
    let veins = noise(p * vec2<f32>(1.1, 2.6)) * 0.5 + noise(p * vec2<f32>(3.1, 7.3) + 9.0) * 0.3 + noise(p * vec2<f32>(13.0, 21.0)) * 0.2;
    let tooth = noise(p * 90.0) - 0.5;
    let stone = params.stone * (0.86 + 0.24 * veins + 0.05 * tooth);
    let light = params.lux * sun * (taken + thrown) + 0.05 + 0.32 * page * (0.35 + 0.65 * taken) + sheet * params.lamp;
    let sent = stone * light;
    // What is brighter than paper is brought under white, half with all colours alike, so that thrown light keeps its own, and half each by itself.
    let most = max(sent.r, max(sent.g, sent.b));
    let alike = sent * under_white(vec3<f32>(most)).r / max(most, 1e-4);
    return vec4<f32>(shown(mix(alike, under_white(sent), 0.6)), 1.0);
}
"""


def in_a_row(thrown: list[Thrown]):
    """What each body takes, and under it what it adds: one picture."""
    taken = np.concatenate([np.minimum(each.light, 1) for each in thrown], 1)
    added = np.concatenate([np.clip((each.light - 1) / PEAK, 0, 1) for each in thrown], 1)
    return pixels(np.sqrt(np.concatenate([taken, added])))


def ground(sheet: Sheet, sun, turned: float, bodies, drawings, fan, fan_wide: float, walls, *, lux: float, lamp: float):
    """The table as one composition. ``bodies`` are rows of where each stands and how wide its drawing is; ``walls`` stand upright on it."""
    return shader(TABLE, drawings, fan, corner=(sheet.middle[0] - sheet.wide / 2, sheet.middle[2] - sheet.high / 2), size=(sheet.wide, sheet.high),
                  sun=tuple(sun), turned=turned, bodies=bodies, peak=PEAK, fan=fan_wide, walls=[wall[:4] for wall in walls],
                  turns=tuple(wall[4] for wall in walls), stone=STONE, lux=lux, lamp=lamp)
