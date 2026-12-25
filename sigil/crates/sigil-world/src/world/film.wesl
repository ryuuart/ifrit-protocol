//! The colours of a film as thin as a wave of light is long: a soap bubble,
//! oil on water, heated steel.
//!
//! What such a film mirrors is the light its two faces send back, added wave
//! to wave: a colour that turns with how thick the film is and with the angle it
//! is seen at. The measure is the Khronos sample renderer's and three.js's,
//! Belcour and Barla's sums of those waves over what an eye is sensitive to.
//! It answers what a surface mirrors at the angle it is seen at, and the
//! renderer's lighting is told what one mirrors head on and works out every
//! other angle from that, so the answer is turned back into it.

import bevy_pbr::{
    render::{
        pbr_lighting::F_Schlick_vec,
        pbr_types::PbrInput,
    },
};
import bevy_render::maths::PI;
import package::world::{layers, lit::HeadOn};

/// The film over a surface: how much of one there is, its index of refraction,
/// and how thick it is in nanometres.
struct Film {
    strength: f32,
    ior: f32,
    thickness: f32,
}

fn film_of(instance: u32, uv: vec2<f32>) -> Film {
    let stated = layers::given_of(instance).film;
    var film = Film(stated.x, stated.y, stated.z);
@if(FILM_DRAWN) {
    let drawn = layers::film_drawn(instance, uv);
    film.strength *= drawn.x;
    film.thickness *= drawn.y;
}
    // A film far thinner than a wave is none. The sum of the waves does not
    // come to the bare surface as one thins away, so it is brought in by hand.
    film.strength *= smoothstep(0.0, 20.0, film.thickness);
    return film;
}

/// How much light is mirrored head on where one index of refraction meets another.
fn between(under: vec3<f32>, over: f32) -> vec3<f32> {
    let step = (under - over) / (under + over);
    return step * step;
}

/// What an eye makes of the waves that have come `path` metres further, each
/// put off by `late`, in linear red, green and blue.
fn seen_as(path: f32, late: vec3<f32>) -> vec3<f32> {
    let phase = 2.0 * PI * path;
    let peak = vec3(5.4856e-13, 4.4201e-13, 5.2481e-13);
    let place = vec3(1.6810e6, 1.7953e6, 2.2084e6);
    let width = vec3(4.3278e9, 9.3046e9, 6.6121e9);
    var eye = peak * sqrt(2.0 * PI * width) * cos(place * phase + late) * exp(-phase * phase * width);
    eye.x += 9.7470e-14 * sqrt(2.0 * PI * 4.5282e9) * cos(2.2399e6 * phase + late.x) * exp(-4.5282e9 * phase * phase);
    eye /= 1.0685e-7;
    return vec3(
        dot(eye, vec3(3.2404542, -1.5371385, -0.4985314)),
        dot(eye, vec3(-0.9692660, 1.8760108, 0.0415560)),
        dot(eye, vec3(0.0556434, -0.2040259, 1.0572252)),
    );
}

/// What a film over a surface that mirrors `head_on` mirrors, seen at an angle of
/// which `along` is the cosine.
fn mirrored(film: Film, head_on: vec3<f32>, along: f32) -> vec3<f32> {
    let ior = film.ior;
    let inside = sqrt(1.0 - (1.0 - along * along) / (ior * ior));
    // The face of the film, and the face of what is under it.
    let face = F_Schlick_vec(between(vec3(ior), 1.0), 1.0, along);
    let root = sqrt(clamp(head_on, vec3(0.0), vec3(0.9999)));
    let under_ior = (1.0 + root) / (1.0 - root);
    let floor = F_Schlick_vec(between(under_ior, ior), 1.0, inside);
    // Light mirrored by what is denser is put off by half a wave.
    let late = PI + select(vec3(0.0), vec3(PI), under_ior < vec3(ior));
    let path = 2.0 * ior * film.thickness * 1.0e-9 * inside;

    let both = clamp(face * floor, vec3(1.0e-5), vec3(0.9999));
    let through = 1.0 - face;
    let settled = through * through * floor / (1.0 - both);
    var sum = face + settled;
    var wave = settled - through;
    for (var turn = 1.0; turn < 2.5; turn += 1.0) {
        wave *= sqrt(both);
        sum += wave * 2.0 * seen_as(turn * path, turn * late);
    }
    return max(sum, vec3(0.0));
}

/// What a surface that mirrors `head_on` mirrors head on with its film over it.
fn over(head_on: HeadOn, surface: PbrInput, instance: u32, uv: vec2<f32>) -> HeadOn {
    let film = film_of(instance, uv);
    let along = saturate(dot(surface.N, surface.V));
    let rise = min(pow(1.0 - along, 5.0), 0.9999);
    let covered = HeadOn(
        saturate((mirrored(film, head_on.dielectric, along) - rise) / (1.0 - rise)),
        saturate((mirrored(film, head_on.metallic, along) - rise) / (1.0 - rise)),
    );
    return HeadOn(
        mix(head_on.dielectric, covered.dielectric, film.strength),
        mix(head_on.metallic, covered.metallic, film.strength),
    );
}
