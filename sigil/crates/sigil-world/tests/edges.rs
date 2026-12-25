//! The edge of a body, seen in one, four or sixteen places of each pixel.
//! These need a graphics device and are skipped where `SIGIL_NO_GPU` is set.

use std::collections::BTreeSet;

use sigil_core::Color;
use sigil_world::{Alpha, Light, Material, Mesh, Object, Samples, Scene, Shadows, World};

mod common;

use common::{Opened, SIZE, flat, object, pixel, unlit};

/// A board whose right edge leans by so much and goes through the middle of the
/// frame.
fn leaning_by(lean: f32, color: Color) -> Object {
    Object {
        rotation: [0.0, 0.0, (lean / 2.0).sin(), (lean / 2.0).cos()],
        translation: [-2.0, 0.0, 0.0],
        ..object("board", Mesh::Rectangle { width: 4.0, height: 4.0 }, unlit(color))
    }
}

/// One whose edge leans two pixels over the height of the frame.
fn leaning(color: Color) -> Object {
    leaning_by((2.0 / SIZE as f32).atan(), color)
}

fn shown(world: &mut World, scene: &Scene, samples: Samples) -> Vec<u8> {
    world.sample(samples);
    world.render(scene).expect("renders")
}

#[test]
fn a_silhouette_goes_from_the_body_to_the_ground_in_even_steps_one_for_each_sample_of_a_pixel() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("starts");
    let scene = Scene { background: Color::WHITE, objects: vec![leaning(Color::BLACK)], ..flat() };
    let steps = |frame: &[u8]| -> BTreeSet<u8> {
        (0..SIZE).flat_map(|y| (0..SIZE).map(move |x| (x, y))).map(|(x, y)| pixel(frame, x, y)[0]).collect()
    };
    assert_eq!(steps(&shown(&mut world, &scene, Samples::One)), BTreeSet::from([0, 255]));
    for (samples, among) in [(Samples::Four, 4_u8), (Samples::Sixteen, 16)] {
        // Of an edge that leans by each of several angles.
        let steps: BTreeSet<u8> = (1..6)
            .flat_map(|lean| {
                let aslant = Scene { objects: vec![leaning_by(0.1 * lean as f32, Color::BLACK)], ..scene.clone() };
                steps(&shown(&mut world, &aslant, samples))
            })
            .collect();
        let even = (0..=among).map(|step| f32::from(step) / f32::from(among) * 255.0);
        assert_eq!(steps.len(), usize::from(among) + 1, "{steps:?}");
        assert!(steps.iter().zip(even).all(|(step, even)| (f32::from(*step) - even).abs() <= 1.0), "{steps:?}");
    }

    // How much of the ground is left goes down as the edge draws over it, by
    // no more than some quarter of white at once.
    let frame = shown(&mut world, &scene, Samples::Sixteen);
    let along: Vec<u32> = (0..SIZE).map(|y| (0..SIZE).map(|x| u32::from(pixel(&frame, x, y)[0])).sum()).collect();
    for pair in along.windows(2) {
        assert!(pair[0].checked_sub(pair[1]).is_some_and(|step| step <= 72), "{along:?}");
    }
    let rows = along[0].abs_diff(along[SIZE as usize - 1]);
    assert!((400..=600).contains(&rows), "the edge leans two pixels: {rows}");
}

#[test]
fn a_frame_of_sixteen_samples_is_the_same_read_back_and_left_on_the_device_and_an_edge_over_nothing_keeps_its_colour() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("starts");
    world.sample(Samples::Sixteen);
    let orange = Color::rgba(1.0, 0.58, 0.2, 1.0);
    let scene = Scene { background: Color::TRANSPARENT, objects: vec![leaning(orange)], ..flat() };
    let frame = world.render(&scene).expect("renders");
    let texture = opened.texture(SIZE, SIZE);
    world.render_into(&scene, &texture.create_view(&Default::default())).expect("renders");
    let left = opened.read(&texture);

    let mut parted = 0;
    for (straight, covered) in frame.as_chunks::<4>().0.iter().zip(left.as_chunks::<4>().0) {
        assert_eq!(straight[3], covered[3]);
        let share = f32::from(covered[3]) / 255.0;
        if (0.1..0.9).contains(&share) {
            parted += 1;
        }
        for part in 0..3 {
            let want = [255.0, 148.0, 51.0][part];
            assert!((f32::from(covered[part]) - want * share).abs() <= 2.0, "{covered:?}");
            assert!(share < 0.1 || (f32::from(straight[part]) - want).abs() <= 10.0, "{straight:?}");
        }
    }
    assert!(parted > SIZE as usize / 4, "{parted}");
}

#[test]
fn a_see_through_surface_is_the_same_over_a_colour_and_over_nothing_laid_on_that_colour() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("starts");
    let ground = [Color::rgb(0.75, 0.5, 0.1), Color::rgb(0.05, 0.2, 0.6)];
    let sheet = |key: &str, color, x: f32| Object {
        translation: [x, 0.0, 0.0],
        ..object(key, Mesh::Rectangle { width: 1.0, height: 1.0 }, Material { alpha: Alpha::Blend, ..unlit(color) })
    };
    // Two that overlap in the middle of the frame.
    let objects = vec![sheet("red", Color::rgba(0.9, 0.1, 0.1, 0.4), -0.3), sheet("green", Color::rgba(0.1, 0.8, 0.3, 0.7), 0.3)];
    for samples in [Samples::Four, Samples::Sixteen] {
        let over_nothing = Scene { background: Color::TRANSPARENT, objects: objects.clone(), ..flat() };
        let texture = opened.texture(SIZE, SIZE);
        world.sample(samples);
        world.render_into(&over_nothing, &texture.create_view(&Default::default())).expect("renders");
        let covered = opened.read(&texture);
        for color in ground {
            let frame = shown(&mut world, &Scene { background: color, ..over_nothing.clone() }, samples);
            for [x, y] in [[8, 32], [32, 32], [56, 32], [32, 2]] {
                let (there, laid) = (pixel(&frame, x, y), pixel(&covered, x, y));
                let left = 1.0 - f32::from(laid[3]) / 255.0;
                for (part, ground) in [color.r, color.g, color.b].into_iter().enumerate() {
                    let want = f32::from(laid[part]) + 255.0 * ground * left;
                    assert!((f32::from(there[part]) - want).abs() <= 2.0, "at {x} {y}: {there:?}, {laid:?}");
                }
            }
        }
    }
}

#[test]
fn a_half_covered_background_keeps_its_colour_and_its_coverage() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("starts");
    let scene = Scene { background: Color::rgba(0.4, 0.6, 1.0, 0.5), ..flat() };
    for samples in [Samples::Four, Samples::Sixteen] {
        let shown = pixel(&shown(&mut world, &scene, samples), 32, 32);
        assert!(shown.iter().zip([102, 153, 255, 128]).all(|(got, want)| got.abs_diff(want) <= 2), "{shown:?}");
    }
}

#[test]
fn a_world_told_to_look_in_more_or_fewer_places_draws_what_a_new_one_does() {
    let Some(opened) = Opened::new() else { return };
    let mut kept = opened.world(SIZE, SIZE).expect("starts");
    let scene = Scene {
        background: Color::BLACK,
        lights: vec![Light::Rect {
            position: [0.0, 0.0, 4.0],
            target: [0.0; 3],
            width: 2.0,
            height: 2.0,
            color: Color::WHITE,
            intensity: 40_000.0,
            range: None,
            shadows: Some(Shadows::default()),
        }],
        objects: vec![
            object("wall", Mesh::Rectangle { width: 4.0, height: 4.0 }, Material { roughness: 1.0, ..Material::default() }),
            Object {
                translation: [-0.6, 0.0, 1.0],
                ..object("board", Mesh::Box { size: [1.0, 1.0, 0.02], radius: 0.0 }, Material::default())
            },
        ],
        ..flat()
    };
    let mut seen = Vec::new();
    for samples in [Samples::Four, Samples::Sixteen, Samples::One, Samples::Sixteen, Samples::Four] {
        let mut fresh = opened.world(SIZE, SIZE).expect("starts");
        let frame = shown(&mut kept, &scene, samples);
        assert_eq!(kept.samples(), samples);
        assert!(frame == shown(&mut fresh, &scene, samples), "{samples:?}");
        seen.push(frame);
    }
    assert!(seen[0] == seen[4] && seen[1] == seen[3] && seen[0] != seen[1]);
}
