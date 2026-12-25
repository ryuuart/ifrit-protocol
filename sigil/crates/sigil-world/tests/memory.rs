//! What a world holds of the device stands while its lights go on changing.

mod common;

use common::{Opened, SIZE, object};
use sigil_core::Color;
use sigil_world::{Light, Material, Mesh, Object, Scene};

/// The lights of a frame, each with shadows and each somewhere else than in
/// the frame before.
fn turning(frame: usize) -> [Light; 3] {
    let (across, along) = (frame as f32 * 0.05).sin_cos();
    let color = Color::WHITE;
    let position = [3.0 * across, 4.0, 3.0 * along];
    [
        Light::Directional { direction: [across, -1.0, along], color, illuminance: 5_000.0, shadows: true },
        Light::Point { position, color, intensity: 60_000.0, range: None, radius: 0.0, shadows: true },
        Light::Spot {
            position,
            target: [0.0; 3],
            color,
            intensity: 60_000.0,
            range: None,
            inner_cone_angle: 0.3,
            outer_cone_angle: 0.6,
            radius: 0.0,
            shadows: true,
        },
    ]
}

/// What the device holds after `frames` frames and after ten times as many.
fn held(frames: usize, lights: impl Fn(usize) -> Vec<Light>) -> Option<[[usize; 3]; 2]> {
    let opened = Opened::new()?;
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let bodies: Vec<Object> = (0..5)
        .map(|index| Object {
            translation: [index as f32 - 2.0, 0.0, 0.0],
            ..object(&index.to_string(), Mesh::Sphere { radius: 0.4 }, Material::default())
        })
        .collect();
    let mut after = |frames: std::ops::Range<usize>| {
        for frame in frames {
            let _ = world.render(&Scene { lights: lights(frame), objects: bodies.clone(), ..Scene::default() }).unwrap();
        }
        opened.holds()
    };
    Some([after(0..frames), after(frames..frames * 10)])
}

#[test]
fn the_device_holds_no_more_after_hundreds_of_frames_of_lights_that_turn() {
    let Some([early, late]) = held(30, |frame| turning(frame).to_vec()) else { return };
    assert_eq!(early, late, "buffers, textures and groups of them");
}

#[test]
fn the_device_holds_no_more_after_hundreds_of_lights_that_came_and_went() {
    // Of three kinds, one is there at a time, so none is the light of the frame before.
    let Some([early, late]) = held(30, |frame| vec![turning(frame)[frame % 3].clone()]) else { return };
    assert_eq!(early, late, "buffers, textures and groups of them");
}
