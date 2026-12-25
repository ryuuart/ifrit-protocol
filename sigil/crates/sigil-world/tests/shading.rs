//! A body that casts no shadow and one that none falls on, whatever lights
//! them, and a group that says either for what it holds.

mod common;

use common::histories::{EYE, Look, Said, at, ball, lamp, mount, shading, thing};
use common::{Opened, SIZE, light, pixel};
use sigil_core::Color;
use sigil_world::{
    Ambient, Anisotropy, Camera, KeptScene, Light, Material, Mesh, NodeId, Property, Setting, Shadows, Sheen, Tonemap, Transmission,
    World,
};

/// A light of each kind over the origin, all of which cast shadows: hard ones,
/// and as soft as a light that has a size casts them.
fn lights() -> Vec<Light> {
    let (color, shadows) = (Color::WHITE, Some(Shadows::default()));
    let (position, target) = ([0.0, 6.0, 0.0], [0.0; 3]);
    let sized = |radius: f32| {
        [
            Light::Directional { direction: [0.0, -1.0, 0.0], color, illuminance: 800.0, angular_size: radius, shadows },
            Light::Point { position, color, intensity: 400_000.0, range: None, radius, shadows },
            Light::Spot {
                position,
                target,
                color,
                intensity: 400_000.0,
                range: None,
                inner_cone_angle: 0.8,
                outer_cone_angle: 0.9,
                radius,
                shadows,
            },
        ]
    };
    let mut lights: Vec<Light> = sized(0.0).into_iter().chain(sized(0.1)).collect();
    lights.extend([0.05, 0.6].map(|side| Light::Rect {
        position,
        target,
        width: side,
        height: side,
        color,
        intensity: 60_000.0,
        range: None,
        shadows,
    }));
    lights
}

/// What a floor may be made of, each of which takes its shadows in another
/// part of the shader.
fn floors() -> [Material; 4] {
    let plain = || Material { roughness: 0.8, ..Material::default() };
    [
        plain(),
        Material { sheen: Some(Sheen { color: Color::WHITE, roughness: 0.5 }), ..plain() },
        Material { anisotropy: Some(Anisotropy { strength: 0.6, rotation: 0.0 }), ..plain() },
        Material { transmission: Some(Transmission { factor: 0.0, diffuse: 0.5, ..Transmission::default() }), ..plain() },
    ]
}

/// A floor seen straight down from under two balls that stand over it, one to
/// the left and one to the right, and the names of the camera, the light, the
/// floor and the balls.
fn stage(floor: Material, lit: Light) -> (KeptScene, [NodeId; 5]) {
    let mut scene = KeptScene::new();
    scene.set_setting(Setting {
        ambient: Ambient { brightness: 20.0, ..Ambient::default() },
        tonemap: Tonemap::None,
        ..Setting::default()
    })
    .unwrap();
    // As wide as it is high: four units.
    let eye = Camera { position: [0.0, 1.0, 0.0], up: [0.0, 0.0, -1.0], orthographic: Some(4.0), ..EYE };
    let floor = Look { mesh: Mesh::Box { size: [8.0, 0.2, 8.0], radius: 0.0 }, material: floor, instances: None };
    let nodes = mount(&mut scene, None, vec![
        Said::Camera(eye),
        Said::Light(lit),
        thing(floor),
        thing(ball(0.4, Color::WHITE)),
        thing(ball(0.4, Color::WHITE)),
    ]);
    let _ = scene.place(&[(nodes[3], at([-0.8, 1.5, 0.0])), (nodes[4], at([0.8, 1.5, 0.0]))]).unwrap();
    (scene, nodes.try_into().unwrap())
}

/// How bright the floor is under the ball to the left, under the one to the
/// right, and between them.
fn seen(world: &mut World, scene: &mut KeptScene) -> [f32; 3] {
    let frame = world.render_kept(scene).unwrap();
    // The shadows are cast a little wider apart than the balls stand, but for a sun's.
    [SIZE / 2 - 15, SIZE / 2 + 15, SIZE / 2].map(|x| light(pixel(&frame, x, SIZE / 2))[1])
}

fn say(scene: &mut KeptScene, node: NodeId, said: [Option<bool>; 2]) {
    assert_eq!(scene.set(shading(node, said).to_vec()).unwrap(), []);
}

const CASTS_NONE: [Option<bool>; 2] = [Some(false), None];
const TAKES_NONE: [Option<bool>; 2] = [None, Some(false)];
const UNSAID: [Option<bool>; 2] = [None; 2];

#[test]
fn a_body_that_casts_no_shadow_leaves_the_ground_under_it_lit_while_its_neighbours_shadow_stands() {
    let Some(opened) = Opened::new() else { return };
    for lit in lights() {
        let mut world = opened.world(SIZE, SIZE).unwrap();
        let (mut scene, [.., left, right]) = stage(floors()[0].clone(), lit.clone());
        let both = seen(&mut world, &mut scene);
        assert!(both[0] < 0.6 * both[2] && both[1] < 0.6 * both[2], "{lit:?}: {both:?}");
        say(&mut scene, left, CASTS_NONE);
        let one = seen(&mut world, &mut scene);
        assert!(one[0] > 0.9 * one[2] && (one[1] - both[1]).abs() < 0.02, "{lit:?}: {one:?} after {both:?}");
        say(&mut scene, right, CASTS_NONE);
        say(&mut scene, left, UNSAID);
        let other = seen(&mut world, &mut scene);
        assert!(other[1] > 0.9 * other[2] && (other[0] - both[0]).abs() < 0.02, "{lit:?}: {other:?} after {both:?}");
    }
}

#[test]
fn a_body_that_takes_no_shadow_is_as_bright_under_anothers_as_beside_it() {
    let Some(opened) = Opened::new() else { return };
    for lit in lights() {
        for floor in floors() {
            let mut world = opened.world(SIZE, SIZE).unwrap();
            let (mut scene, [_, _, floor, left, right]) = stage(floor, lit.clone());
            let shaded = seen(&mut world, &mut scene);
            assert!(shaded[0] < 0.7 * shaded[2], "{lit:?}: {shaded:?}");
            say(&mut scene, floor, TAKES_NONE);
            let bare = world.render_kept(&mut scene).unwrap();
            scene.release(&[left, right]).unwrap();
            assert!(world.render_kept(&mut scene).unwrap() == bare, "{lit:?} of a floor that takes no shadow");
        }
    }
}

#[test]
fn a_group_says_it_for_all_it_holds_and_what_it_holds_may_say_otherwise() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let (mut scene, [eye, lamp, floor, left, right]) = stage(Material::default(), lights()[1].clone());
    let groups = mount(&mut scene, None, vec![Said::Group(vec![Said::Group(Vec::new())]), Said::Group(Vec::new())]);
    let [outer, inner, other] = groups[..] else { panic!("three groups were mounted") };
    let casts = |seen: [f32; 3]| [seen[0] < 0.6 * seen[2], seen[1] < 0.6 * seen[2]];
    scene.order(Some(inner), &[left, right]).unwrap();
    assert_eq!(casts(seen(&mut world, &mut scene)), [true, true]);
    say(&mut scene, outer, CASTS_NONE);
    assert_eq!(casts(seen(&mut world, &mut scene)), [false, false], "the outer group says it for all in the inner one");
    say(&mut scene, left, [Some(true), None]);
    assert_eq!(casts(seen(&mut world, &mut scene)), [true, false], "one says otherwise for itself");
    say(&mut scene, inner, [Some(true), None]);
    say(&mut scene, left, UNSAID);
    assert_eq!(casts(seen(&mut world, &mut scene)), [true, true], "the nearest group that says anything has it");
    say(&mut scene, inner, UNSAID);
    // One that goes to another group does as that says, and so does what a group that goes holds.
    scene.order(Some(other), &[right]).unwrap();
    assert_eq!(casts(seen(&mut world, &mut scene)), [false, true]);
    scene.order(Some(other), &[right, inner]).unwrap();
    assert_eq!(casts(seen(&mut world, &mut scene)), [true, true]);
    scene.order(Some(outer), &[inner]).unwrap();
    assert_eq!(casts(seen(&mut world, &mut scene)), [false, true]);
    say(&mut scene, outer, UNSAID);
    assert_eq!(casts(seen(&mut world, &mut scene)), [true, true]);
    say(&mut scene, other, TAKES_NONE);
    scene.order(Some(other), &[right, floor]).unwrap();
    assert_eq!(casts(seen(&mut world, &mut scene)), [false, false], "the floor takes no shadow in a group that says so");
    scene.order(None, &[eye, lamp, outer, other, floor]).unwrap();
    assert_eq!(casts(seen(&mut world, &mut scene)), [true, true]);
}

#[test]
fn neither_is_said_of_a_light_or_a_camera() {
    let mut scene = KeptScene::new();
    let nodes = mount(&mut scene, None, vec![Said::Camera(EYE), Said::Light(lamp([0.0; 3], 1.0))]);
    for node in nodes {
        let refused = scene.set(vec![(node, Property::CastShadow(Some(false)))]).unwrap_err().to_string();
        assert!(refused.contains("whether it casts shadows"), "{refused}");
        let refused = scene.set(vec![(node, Property::ReceiveShadow(None))]).unwrap_err().to_string();
        assert!(refused.contains("whether shadows fall on it"), "{refused}");
    }
}
