//! What the functions a program calls without writing them answer, read back
//! from the device.
//!
//! These cases need a graphics adapter; a software one serves. On a machine
//! with none, setting `SIGIL_NO_GPU` skips them instead of failing them.

use std::collections::HashMap;

use sigil_compositor::{Compositor, FORMAT, Frame, Gpu, Node, Shader};

/// How many places each way a program is asked at, and what the first is.
const SIDE: u32 = 24;
const FIRST: f32 = -9.0;

/// What `value(at)`, which `program` writes with whatever it is worked out
/// from, answers at the places `step` apart from (`FIRST`, `FIRST`), row by
/// row, to 24 bits.
fn answered(gpu: &Gpu, program: &str, step: f32) -> sigil_core::Result<Vec<f32>> {
    let wgsl = format!(
        "{program}
fn shade(uv: vec2<f32>) -> vec4<f32> {{
    let whole = u32(value(floor(uv * {SIDE}.0) * {step:?} + {FIRST:?}) * 16777215.0);
    return vec4<f32>(vec3<f32>(vec3<u32>(whole >> 16u, whole >> 8u, whole) & vec3<u32>(255u)) / 255.0, 1.0);
}}"
    );
    let target = gpu.texture(SIDE, SIDE, "answers")?;
    let mut encoder = gpu.device.create_command_encoder(&Default::default());
    let mut frame =
        Frame { width: SIDE, height: SIDE, part: None, scale: 1.0, time: 0.0, run: 0, surfaces: HashMap::new() };
    let node = Node::Shader(Shader { wgsl, inputs: vec![], uniforms: vec![] });
    Compositor::new(gpu, FORMAT).render(&node, &mut frame, &target.create_view(&Default::default()), &mut encoder)?;
    gpu.queue.submit([encoder.finish()]);
    let read = gpu.read(&target)?;
    Ok(read
        .as_chunks::<4>()
        .0
        .iter()
        .map(|[high, middle, low, _]| u32::from_be_bytes([0, *high, *middle, *low]) as f32 / 16_777_215.0)
        .collect())
}

fn device() -> Option<Gpu> {
    if std::env::var_os("SIGIL_NO_GPU").is_some() {
        eprintln!("skipped: SIGIL_NO_GPU is set");
        return None;
    }
    Some(Gpu::headless().expect("a graphics adapter, or SIGIL_NO_GPU set to skip"))
}

/// The places `answered` asks at, in its order.
fn places(step: f32) -> impl Iterator<Item = [f32; 2]> {
    (0..SIDE * SIDE).map(move |index| [index % SIDE, index / SIDE].map(|along| along as f32 * step + FIRST))
}

/// The number by chance of a place, worked out here as a program does.
fn chance(place: [f32; 2]) -> f32 {
    let mixed = |bits: u32| (bits ^ (bits >> 16)).wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
    let [mut x, mut y] = place.map(|along| mixed(if along == 0.0 { 0 } else { along.to_bits() }));
    let mut z = mixed(0);
    let mut turn = || {
        x = x.wrapping_add(y.wrapping_mul(z));
        y = y.wrapping_add(z.wrapping_mul(x));
        z = z.wrapping_add(x.wrapping_mul(y));
        let drawn = x;
        [x, y, z] = [x, y, z].map(|part| part ^ (part >> 16));
        drawn
    };
    turn();
    (turn() >> 8) as f32 / 16_777_216.0
}

fn assert_near(answers: &[f32], expected: impl Iterator<Item = f32>, within: f32) {
    for (index, (answer, expected)) in answers.iter().zip(expected).enumerate() {
        assert!((answer - expected).abs() <= within, "{answer} for {expected} at {index}");
    }
}

/// A device that works it out otherwise fails here.
#[test]
fn a_number_by_chance_is_the_one_the_place_has_on_every_device() {
    let Some(gpu) = device() else { return };
    // Between whole places too, and where a place is written as less than nought.
    for (value, step) in [("chance(at)", 1.0), ("chance(at)", 0.25), ("chance(-1.0 * at)", 1.0)] {
        let answers = answered(&gpu, &format!("fn value(at: vec2<f32>) -> f32 {{ return {value}; }}"), step).unwrap();
        let turned = if value.contains('-') { -1.0 } else { 1.0 };
        assert_near(&answers, places(step).map(|place| chance(place.map(|along| turned * along))), 2e-7);
        let mean = answers.iter().sum::<f32>() / answers.len() as f32;
        assert!((mean - 0.5).abs() < 0.05, "{mean}");
    }
}

#[test]
fn a_noise_is_chance_at_whole_places_and_goes_between_them() {
    let Some(gpu) = device() else { return };
    let program = "fn value(at: vec2<f32>) -> f32 { return noise(at); }";
    assert_near(&answered(&gpu, program, 1.0).unwrap(), places(1.0).map(chance), 1e-6);
    let between = |[x, y]: [f32; 2]| {
        let mix = |from: f32, to: f32, part: f32| from + (to - from) * part * part * (3.0 - 2.0 * part);
        let (left, top) = (x.floor(), y.floor());
        let across = |row: f32| mix(chance([left, row]), chance([left + 1.0, row]), x - left);
        mix(across(top), across(top + 1.0), y - top)
    };
    assert_near(&answered(&gpu, program, 0.25).unwrap(), places(0.25).map(between), 1e-6);
}

#[test]
fn a_cloud_is_a_mean_of_layers_of_noise_each_half_as_strong_as_the_one_before() {
    let Some(gpu) = device() else { return };
    let asked = |value: &str| {
        answered(&gpu, &format!("fn value(at: vec2<f32>) -> f32 {{ return {value}; }}"), 0.25).unwrap()
    };
    let noise = asked("noise(at)");
    assert_near(&asked("cloud(at, 1)"), noise.iter().copied(), 1e-6);
    assert_near(&asked("cloud(at, 0)"), noise.iter().copied(), 1e-6);
    let finer = asked("noise(at * 2.13 + 7.1)");
    let mean = noise.iter().zip(finer).map(|(broad, fine)| (2.0 * broad + fine) / 3.0);
    assert_near(&asked("cloud(at, 2)"), mean, 1e-6);
}

#[test]
fn a_program_that_writes_one_of_the_names_has_its_own_and_what_is_laid_over_it() {
    let Some(gpu) = device() else { return };
    let asked = |program: &str| answered(&gpu, program, 1.0).unwrap();
    let all = |value: f32| std::iter::repeat(value);
    let own = "fn chance(at: vec2<f32>, salt: f32) -> f32 { return salt; }
        fn noise(at: vec3<f32>) -> f32 { return chance(at.xy, 0.25); }
        fn cloud(at: vec2<f32>) -> f32 { return noise(vec3<f32>(at, 0.0)); }";
    assert_near(&asked(&format!("{own} fn value(at: vec2<f32>) -> f32 {{ return cloud(at); }}")), all(0.25), 1e-6);
    let beneath = "fn chance(at: vec2<f32>) -> f32 { return 0.75; }
        fn value(at: vec2<f32>) -> f32 { return cloud(at, 3); }";
    assert_near(&asked(beneath), all(0.75), 1e-6);
}

/// What the device's refusal of `program` is told with.
fn refusal(gpu: &Gpu, program: &str) -> String {
    answered(gpu, program, 1.0).unwrap_err().to_string()
}

#[test]
fn a_program_whose_own_name_the_library_cannot_call_is_told_which_to_rename() {
    let Some(gpu) = device() else { return };
    for (own, called) in [
        ("fn chance(at: vec2<f32>, salt: f32) -> f32 { return salt; }", "chance"),
        ("fn chance(at: vec2<f32>) -> vec3<f32> { return at.xyx; }", "chance"),
        ("const chance = 0.3;", "chance"),
        ("var<private> chance: f32;", "chance"),
        ("fn mix(inks: vec2<f32>) -> f32 { return inks.x; }", "mix"),
        ("const floor = 0.3;", "floor"),
    ] {
        let said = refusal(&gpu, &format!("{own} fn value(at: vec2<f32>) -> f32 {{ return noise(at); }}"));
        let meant = format!("noise, which the program has without writing it, cannot call the program's own {called}:");
        assert!(said.starts_with(&meant), "{said}");
    }
}

/// The program's own `chance` is right in each, and is named on the line of
/// the mistake.
#[test]
fn a_mistake_beside_a_programs_own_function_is_told_as_the_mistake_it_is() {
    let Some(gpu) = device() else { return };
    let own = "fn chance(at: vec2<f32>) -> f32 { return fract(at.x * 0.37); }";
    for (program, mistake) in [
        (format!("{own}\nfn value(at: vec2<f32>) -> f32 {{ return noise(at) * chance(at) * inkk; }}"), "inkk"),
        (format!("{own}\nfn value(at: vec2<f32>) -> f32 {{ let whole: i32 = chance(at); return noise(at); }}"), "whole"),
        (format!("{own}\nfn value(at: vec2<f32>) -> f32 {{ return noise(chance(at)); }}"), "noise(chance(at))"),
        ("\nfn chance(at: vec2<f32>) -> f32 { return at; } fn value(at: vec2<f32>) -> f32 { return noise(at); }".to_owned(), "at"),
    ] {
        let said = refusal(&gpu, &program);
        assert!(said.starts_with("the device refused") && said.contains(mistake), "{said}");
        assert!(said.contains(":2:"), "the line is the author's: {said}");
    }
}

#[test]
fn a_program_that_declares_a_name_that_every_program_has_is_told_so() {
    let Some(gpu) = device() else { return };
    for name in ["sample", "vertex", "Params"] {
        let said = refusal(&gpu, &format!("struct {name} {{ wide: f32 }} fn value(at: vec2<f32>) -> f32 {{ return noise(at); }}"));
        assert!(said.starts_with(&format!("the program declares {name}, a name that every program has already")), "{said}");
    }
}
