//! The edge of a body, seen in one, four or sixteen places of each pixel.
//! These need a graphics device and are skipped where `SIGIL_NO_GPU` is set.

use std::collections::BTreeSet;

use sigil_core::Color;
use sigil_world::{Light, Material, Mesh, Object, Samples, Scene, Shadows, World};

mod common;

use common::{Opened, SIZE, flat, object, pixel, unlit};

/// A board whose right edge leans two pixels over the height of the frame, by the
/// middle of the frame.
fn leaning(color: Color) -> Object {
    let lean = (2.0 / SIZE as f32).atan();
    Object {
        rotation: [0.0, 0.0, (lean / 2.0).sin(), (lean / 2.0).cos()],
        translation: [-2.0, 0.0, 0.0],
        ..object("board", Mesh::Rectangle { width: 4.0, height: 4.0 }, unlit(color))
    }
}

fn shown(world: &mut World, scene: &Scene, samples: Samples) -> Vec<u8> {
    world.sample(samples);
    world.render(scene).expect("renders")
}

#[test]
fn a_silhouette_steps_evenly_from_the_body_to_the_ground_with_sixteen_samples_a_pixel() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("starts");
    let scene = Scene { background: Color::WHITE, objects: vec![leaning(Color::BLACK)], ..flat() };
    let steps = |frame: &[u8]| -> BTreeSet<u8> {
        (0..SIZE).flat_map(|y| (0..SIZE).map(move |x| (x, y))).map(|(x, y)| pixel(frame, x, y)[0]).collect()
    };
    assert_eq!(steps(&shown(&mut world, &scene, Samples::One)), BTreeSet::from([0, 255]));
    assert!(steps(&shown(&mut world, &scene, Samples::Four)).len() <= 5);

    let frame = shown(&mut world, &scene, Samples::Sixteen);
    let steps = steps(&frame);
    assert!(steps.len() >= 8, "{steps:?}");
    // How much of the ground is left goes down as the edge draws over it, by
    // no more than some quarter of white at once.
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
