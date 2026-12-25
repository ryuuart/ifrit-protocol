//! A thing that is hidden is drawn, casts, lights and is met as one that is
//! not there, and is all it was once it is shown.

mod common;

use common::histories::{EYE, Look, Said, at, ball, lamp, mount, setting, thing};
use common::{Opened, SIZE};
use sigil_core::Color;
use sigil_world::{
    Alpha, Error, Instances, KeptScene, Light, Material, Mesh, NodeId, Place, Placing, Property, Ray, Rotation, Shadows, Thing,
    Transmission,
};

/// Draws a scene of some things under a sky, seen through a camera, with those
/// at some places among all that are mounted hidden.
fn drawn(opened: &Opened, things: &[Said], hidden: &[usize]) -> Vec<u8> {
    let (mut scene, nodes) = scene_of(things);
    hide(&mut scene, &nodes, hidden, false);
    opened.world(SIZE, SIZE).unwrap().render_kept(&mut scene).unwrap()
}

/// A scene of some things and a camera after them, and the names of all.
fn scene_of(things: &[Said]) -> (KeptScene, Vec<NodeId>) {
    let mut scene = KeptScene::new();
    scene.set_setting(setting()).unwrap();
    let nodes = mount(&mut scene, None, things.iter().cloned().chain([Said::Camera(EYE)]).collect());
    (scene, nodes)
}

fn hide(scene: &mut KeptScene, nodes: &[NodeId], which: &[usize], visible: bool) {
    let writes = which.iter().map(|index| (nodes[*index], Property::Visible(visible))).collect();
    assert_eq!(scene.set(writes).unwrap(), []);
}

/// A floor that things stand over and cast their shadows on.
fn floor() -> Said {
    thing(Look { mesh: Mesh::Box { size: [6.0, 0.2, 6.0], radius: 0.0 }, ..ball(1.0, Color::WHITE) })
}

/// A lamp of each kind over the floor, every one of which casts shadows.
fn lamps() -> [Light; 5] {
    let (color, shadows) = (Color::WHITE, Some(Shadows::default()));
    let (position, target) = ([0.5, 4.0, 1.0], [0.0; 3]);
    [
        Light::Directional { direction: [-0.3, -1.0, -0.2], color, illuminance: 3_000.0, angular_size: 0.0, shadows },
        Light::Point { position, color, intensity: 300_000.0, range: None, radius: 0.0, shadows },
        Light::Spot {
            position,
            target,
            color,
            intensity: 300_000.0,
            range: None,
            inner_cone_angle: 0.3,
            outer_cone_angle: 0.6,
            radius: 0.0,
            shadows,
        },
        Light::Rect { position, target, width: 1.0, height: 1.0, color, intensity: 100_000.0, range: None, shadows },
        Light::Disk { position, target, radius: 0.5, color, intensity: 100_000.0, range: None, shadows },
    ]
}

/// A ball above the floor.
fn above() -> Said {
    let place = Place { translation: [0.0, 1.0, 0.0], rotation: [0.0, 0.0, 0.0, 1.0], scale: [1.0; 3] };
    thing(Look { instances: Some(Instances::new(vec![place], None).unwrap()), ..ball(0.6, Color::rgb(0.8, 0.2, 0.1)) })
}

#[test]
fn a_hidden_body_draws_nothing_and_casts_no_shadow_whatever_lights_it() {
    let Some(opened) = Opened::new() else { return };
    for lit in lamps().map(Said::Light) {
        let with = [floor(), lit.clone(), above()];
        let without = drawn(&opened, &with[..2], &[]);
        assert!(drawn(&opened, &with, &[]) != without);
        assert!(drawn(&opened, &with, &[2]) == without);
    }
}

#[test]
fn a_hidden_body_far_off_or_high_up_leaves_the_shadows_of_a_sun_as_fine_as_they_are_without_it() {
    let Some(opened) = Opened::new() else { return };
    let off = |translation: [f32; 3]| {
        let place = Place { translation, rotation: [0.0, 0.0, 0.0, 1.0], scale: [1.0; 3] };
        thing(Look { instances: Some(Instances::new(vec![place], None).unwrap()), ..ball(0.6, Color::WHITE) })
    };
    for angular_size in [0.0, 0.1] {
        let sun = Light::Directional {
            direction: [-0.3, -1.0, -0.2],
            color: Color::WHITE,
            illuminance: 3_000.0,
            angular_size,
            shadows: Some(Shadows::default()),
        };
        let with = [floor(), above(), Said::Light(sun), off([0.0, 0.0, -400.0]), off([90.0, 300.0, 60.0])];
        let without = drawn(&opened, &with[..3], &[]);
        assert!(drawn(&opened, &with, &[3, 4]) == without);
    }
}

#[test]
fn a_hidden_light_of_each_kind_lights_nothing() {
    let Some(opened) = Opened::new() else { return };
    // One that stays, so that what is soft of the others asks for nothing that is not there without them.
    let [.., soft] = lamps();
    for hidden in lamps().map(Said::Light) {
        let with = [floor(), above(), Said::Light(soft.clone()), hidden];
        let without = drawn(&opened, &with[..3], &[]);
        assert!(drawn(&opened, &with, &[]) != without);
        assert!(drawn(&opened, &with, &[3]) == without);
    }
}

#[test]
fn a_hidden_group_hides_all_it_holds_however_deep_and_one_that_is_visible_in_it_too() {
    let Some(opened) = Opened::new() else { return };
    let [_, shining, ..] = lamps();
    let inner = Said::Group(vec![above(), Said::Light(shining)]);
    let with = [floor(), Said::Group(vec![inner])];
    let without = drawn(&opened, &with[..1], &[]);
    assert!(drawn(&opened, &with, &[]) != without);
    // They are mounted as the floor, the outer group, the inner, the ball and the lamp.
    assert!(drawn(&opened, &with, &[1]) == without);
    let (mut scene, nodes) = scene_of(&with);
    hide(&mut scene, &nodes, &[1], false);
    hide(&mut scene, &nodes, &[2, 3, 4], true);
    let mut world = opened.world(SIZE, SIZE).unwrap();
    assert!(world.render_kept(&mut scene).unwrap() == without);
    // What goes over to a group that is not hidden is seen, and what comes back is not.
    let all = drawn(&opened, &with, &[]);
    scene.order(None, &[nodes[0], nodes[1], nodes[2], nodes[5]]).unwrap();
    assert!(world.render_kept(&mut scene).unwrap() == all);
    scene.order(Some(nodes[1]), &[nodes[2]]).unwrap();
    assert!(world.render_kept(&mut scene).unwrap() == without);
}

#[test]
fn a_camera_in_a_hidden_group_still_sees_and_is_not_hidden_itself() {
    let Some(opened) = Opened::new() else { return };
    let mut scene = KeptScene::new();
    scene.set_setting(setting()).unwrap();
    let nodes = mount(&mut scene, None, vec![Said::Group(vec![Said::Camera(EYE)]), floor(), Said::Light(lamp([1.0, 4.0, 2.0], 90_000.0))]);
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let before = world.render_kept(&mut scene).unwrap();
    hide(&mut scene, &nodes, &[0], false);
    assert!(world.render_kept(&mut scene).unwrap() == before);
    let refused = scene.set(vec![(nodes[1], Property::Visible(false))]).unwrap_err();
    assert!(matches!(refused, Error::Unfit { is: "a camera", .. }), "{refused}");
}

#[test]
fn a_hidden_pane_of_glass_or_of_colour_leaves_what_is_behind_it_as_it_is() {
    let Some(opened) = Opened::new() else { return };
    let glass = Material { transmission: Some(Transmission::default()), roughness: 0.3, ..Material::default() };
    let tinted = Material { alpha: Alpha::Blend, color: Color::rgba(0.1, 0.3, 0.9, 0.5), ..Material::default() };
    let pane = |material: &Material, z: f32| {
        let place = Place { translation: [0.0, 0.5, z], rotation: [0.0, 0.0, 0.0, 1.0], scale: [1.0; 3] };
        let instances = Some(Instances::new(vec![place], None).unwrap());
        thing(Look { mesh: Mesh::Rectangle { width: 2.0, height: 2.0 }, material: material.clone(), instances })
    };
    let lit = Said::Light(lamp([1.0, 4.0, 4.0], 90_000.0));
    for sheer in [glass, tinted] {
        let with = [floor(), above(), lit.clone(), pane(&sheer, 1.5), pane(&sheer, 2.0)];
        for shown in [3, 4] {
            let without = drawn(&opened, &with[..shown], &[]);
            let hidden: Vec<usize> = (shown..5).collect();
            assert!(drawn(&opened, &with, &hidden) == without);
        }
    }
}

#[test]
fn a_ray_passes_over_what_is_hidden_and_what_is_in_a_hidden_group() {
    let (mut scene, nodes) = scene_of(&[thing(ball(1.0, Color::WHITE)), Said::Group(vec![thing(ball(1.0, Color::WHITE))])]);
    assert_eq!(scene.place(&[(nodes[1], at([0.0, 0.0, 3.0]))]).unwrap(), []);
    let met = |scene: &KeptScene| -> Vec<NodeId> {
        let ray = Ray { origin: [0.0, 0.0, 9.0], direction: [0.0, 0.0, -1.0] };
        let (along, seen) = (scene.raycast(&ray).unwrap(), scene.raycast_from([32.0, 27.0], [64.0, 64.0]).unwrap());
        assert_eq!(along.iter().map(|met| met.body).collect::<Vec<_>>(), seen.iter().map(|met| met.body).collect::<Vec<_>>());
        along.into_iter().map(|met| met.body).collect()
    };
    assert_eq!(met(&scene), [nodes[2], nodes[0]]);
    hide(&mut scene, &nodes, &[1], false);
    assert_eq!(met(&scene), [nodes[0]]);
    hide(&mut scene, &nodes, &[1], true);
    hide(&mut scene, &nodes, &[0], false);
    assert_eq!(met(&scene), [nodes[2]]);
}

#[test]
fn where_a_hidden_thing_is_and_what_it_takes_up_is_still_answered() {
    let (mut scene, nodes) = scene_of(&[Said::Group(vec![thing(ball(0.5, Color::WHITE))])]);
    let placing = Placing { rotation: Rotation::Turns([0.0, 1.0, 0.0]), ..at([1.0, 2.0, 3.0]) };
    assert_eq!(scene.place(&[(nodes[0], placing)]).unwrap(), []);
    let asked = |scene: &KeptScene| {
        nodes[..2].iter().map(|node| (scene.to_global(*node, [0.1, 0.2, 0.3]).unwrap(), scene.bounds(*node).unwrap())).collect::<Vec<_>>()
    };
    let before = asked(&scene);
    hide(&mut scene, &nodes, &[0, 1], false);
    assert_eq!(asked(&scene), before);
}

#[test]
fn saying_again_what_is_so_of_whether_a_thing_is_seen_changes_nothing() {
    let (mut scene, nodes) = scene_of(&[floor()]);
    let revision = scene.revision();
    hide(&mut scene, &nodes, &[0], true);
    assert_eq!(scene.revision(), revision);
    hide(&mut scene, &nodes, &[0], false);
    assert_eq!(scene.revision(), revision + 1);
}

#[test]
fn hidden_lights_are_not_counted_among_those_a_scene_can_have_until_they_are_shown() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let maps = world.device().0.limits().max_texture_array_layers as usize;
    let [sun, lamp, spot, window, _] = lamps();
    // More of each than there may be, of which the first is seen: ten suns, a
    // map for each spot, and six for each lamp and each rectangle.
    for (light, count, says) in [(sun, 11, "11 suns"), (lamp, maps / 6 + 1, "point lights"), (spot, maps + 1, "spot lights"), (window, maps / 6 + 1, "rectangles")] {
        let one = [floor(), Said::Light(light.clone())];
        let alone = drawn(&opened, &one, &[]);
        let many: Vec<_> = std::iter::once(floor()).chain(vec![Said::Light(light.clone()); count]).collect();
        let (mut scene, nodes) = scene_of(&many);
        let others: Vec<_> = (2..=count).collect();
        hide(&mut scene, &nodes, &others, false);
        assert!(world.render_kept(&mut scene).unwrap() == alone, "{says}");
        hide(&mut scene, &nodes, &others, true);
        let refused = world.render_kept(&mut scene).unwrap_err().to_string();
        assert!(refused.contains(says), "{refused}");
        hide(&mut scene, &nodes, &others, false);
        assert!(world.render_kept(&mut scene).unwrap() == alone, "{says}, hidden again");

        // In a group that is hidden they are too.
        let (mut scene, _) = scene_of(&one);
        let group = scene.mount(None, vec![Thing::Group(Vec::new())]).unwrap()[0];
        assert_eq!(scene.set(vec![(group, Property::Visible(false))]).unwrap(), []);
        let _ = scene.mount(Some(group), vec![Thing::Light(light); count]).unwrap();
        assert!(world.render_kept(&mut scene).unwrap() == alone, "{says}, in a hidden group");
    }
}
