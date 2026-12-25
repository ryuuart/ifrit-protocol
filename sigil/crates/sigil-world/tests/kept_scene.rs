//! A scene whose things are mounted once and written to is drawn as one made
//! afresh, and costs what was written.

mod common;

use std::collections::HashMap;

use common::{Opened, SIZE, unlit};
use fastrand::Rng;
use sigil_core::Color;
use sigil_world::{
    Alpha, Ambient, Body, Camera, Counts, Error, Instances, KeptScene, Light, Material, Mesh, NodeId, Object, Place,
    Placing, Property, Rotation, Scene, Setting, Texel, Thing, Transmission,
};

/// Under a sky.
fn setting() -> Setting {
    Setting {
        background: Color::rgba(0.6, 0.6, 0.7, 1.0),
        ambient: Ambient { brightness: 300.0, ..Ambient::default() },
        ..Setting::default()
    }
}

const EYE: Camera = Camera {
    position: [0.0, 1.0, 9.0],
    target: [0.0; 3],
    up: [0.0, 1.0, 0.0],
    fov: std::f32::consts::FRAC_PI_4,
    near: 0.1,
    far: 1000.0,
    orthographic: None,
};

fn lamp(position: [f32; 3], intensity: f32) -> Light {
    Light::Point { position, color: Color::WHITE, intensity, range: None, radius: 0.0, shadows: false }
}

/// A sun that casts shadows.
fn sun(direction: [f32; 3]) -> Light {
    Light::Directional { direction, color: Color::WHITE, illuminance: 2_000.0, shadows: true }
}

/// A camera, a lamp that casts no shadows and, where it is asked for, a sun
/// that does.
fn sight(sunny: bool) -> Vec<Thing> {
    let mut things = vec![Thing::Camera(EYE), Thing::Light(lamp([3.0, 4.0, 5.0], 60_000.0))];
    if sunny {
        things.push(Thing::Light(sun([-1.0, -2.0, -1.5])));
    }
    things
}

fn ball(radius: f32, color: Color) -> Body {
    Body { mesh: Mesh::Sphere { radius }, material: Material { color, ..Material::default() }, instances: None }
}

fn thing(body: Body) -> Thing {
    Thing::Body(Box::new(body))
}

fn at(position: [f32; 3]) -> Placing {
    Placing { position, ..Placing::default() }
}

/// A kept scene with nothing in it but what it is seen through and lit by.
fn stage(sunny: bool) -> KeptScene {
    let mut scene = KeptScene::new();
    scene.set_setting(setting()).unwrap();
    let _ = scene.mount(None, sight(sunny)).unwrap();
    scene
}

/// A kept scene with a ball at each of some places, and the names of them.
fn balls(sunny: bool, places: &[[f32; 3]]) -> (KeptScene, Vec<NodeId>) {
    let mut scene = stage(sunny);
    let nodes = scene.mount(None, vec![thing(ball(0.4, Color::WHITE)); places.len()]).unwrap();
    let placed: Vec<_> = nodes.iter().copied().zip(places.iter().map(|place| at(*place))).collect();
    assert_eq!(scene.place(&placed).unwrap(), []);
    (scene, nodes)
}

fn since(before: Counts, after: Counts) -> Counts {
    Counts {
        placed: after.placed - before.placed,
        lights: after.lights - before.lights,
        meshes: after.meshes - before.meshes,
        painted: after.painted - before.painted,
        measured: after.measured - before.measured,
    }
}

/// What a kept scene was told, held as plain values to make another of. A
/// group is told as one that holds nothing: what it holds is told apart.
#[derive(Default)]
struct Told {
    things: HashMap<NodeId, (Option<NodeId>, Placing, Thing)>,
    held: HashMap<Option<NodeId>, Vec<NodeId>>,
    through: Option<NodeId>,
}

fn is_group(thing: &Thing) -> bool {
    matches!(thing, Thing::Group(_))
}

impl Told {
    fn within(&self, parent: Option<NodeId>) -> Vec<NodeId> {
        self.held.get(&parent).cloned().unwrap_or_default()
    }

    /// A thing with all it holds, in order.
    fn all_in(&self, node: NodeId) -> Vec<NodeId> {
        let held = self.within(Some(node)).into_iter().flat_map(|child| self.all_in(child));
        std::iter::once(node).chain(held).collect()
    }

    fn mounted(&mut self, parent: Option<NodeId>, node: NodeId, thing: Thing) {
        let _ = self.things.insert(node, (parent, Placing::default(), thing));
        self.held.entry(parent).or_default().push(node);
    }

    fn let_go(&mut self, node: NodeId) {
        let parent = self.things[&node].0;
        self.held.get_mut(&parent).unwrap().retain(|other| *other != node);
        for gone in self.all_in(node) {
            let _ = self.things.remove(&gone);
            let _ = self.held.remove(&Some(gone));
            self.through = self.through.filter(|through| *through != gone);
        }
    }

    fn thing(&self, node: NodeId) -> Thing {
        match &self.things[&node].2 {
            Thing::Group(_) => {
                Thing::Group(self.within(Some(node)).into_iter().map(|child| self.thing(child)).collect())
            }
            other => other.clone(),
        }
    }

    /// A scene made anew, in which all this is mounted at once.
    fn afresh(&self) -> KeptScene {
        let mut scene = KeptScene::new();
        scene.set_setting(setting()).unwrap();
        let top = self.within(None);
        let nodes = scene.mount(None, top.iter().map(|node| self.thing(*node)).collect()).unwrap();
        let before: Vec<NodeId> = top.iter().flat_map(|node| self.all_in(*node)).collect();
        let anew: HashMap<NodeId, NodeId> = before.into_iter().zip(nodes).collect();
        let placed = self.things.iter().filter(|(_, (_, _, thing))| matches!(thing, Thing::Group(_) | Thing::Body(_)));
        let places: Vec<_> = placed.map(|(node, (_, placing, _))| (anew[node], *placing)).collect();
        assert_eq!(scene.place(&places).unwrap(), []);
        scene.look_through(self.through.map(|through| anew[&through])).unwrap();
        scene
    }
}

fn some_material(chance: &mut Rng) -> Material {
    let color = Color::rgba(chance.f32(), chance.f32(), chance.f32(), 0.6);
    let plain = Material { color, roughness: 0.2 + 0.8 * chance.f32(), ..Material::default() };
    match chance.u8(0..5) {
        0 => Material { alpha: Alpha::Blend, ..plain },
        1 => Material { transmission: Some(Transmission::default()), ..plain },
        2 => Material { normal_texture: Some("lean".to_owned()), ..plain },
        3 => Material { transmission: Some(Transmission { factor: 0.0, diffuse: 0.5, ..Transmission::default() }), ..plain },
        _ => plain,
    }
}

fn some_mesh(chance: &mut Rng) -> Mesh {
    match chance.u8(0..4) {
        0 => Mesh::Sphere { radius: 0.5 },
        1 => Mesh::Sphere { radius: 0.3 + 0.5 * chance.f32() },
        2 => Mesh::Box { size: [0.8, 0.6, 1.0] },
        _ => Mesh::Torus { minor: 0.2, major: 0.6 },
    }
}

fn some_instances(chance: &mut Rng) -> Option<Instances> {
    chance.bool().then(|| {
        let places = (0..chance.usize(1..4)).map(|_| Place {
            translation: [chance.f32() - 0.5, chance.f32() - 0.5, chance.f32() - 0.5],
            rotation: [0.0, 0.0, 0.0, 1.0],
            scale: [0.6; 3],
        });
        let places: Vec<Place> = places.collect();
        let colors = places.iter().map(|_| Color::rgba(chance.f32(), 0.5, 0.5, 0.6)).collect();
        Instances::new(places, chance.bool().then_some(colors)).unwrap()
    })
}

fn some_placing(chance: &mut Rng) -> Placing {
    let mut part = |most: f32| (2.0 * chance.f32() - 1.0) * most;
    let position = [part(1.5), part(1.0), part(1.5)];
    let turns = [part(9.0), part(9.0), part(9.0)];
    let scale = [1.0 + part(0.4), 1.0 + part(0.4), 1.0 + part(0.4)];
    let rotation = if chance.bool() {
        Rotation::Turns(turns.map(f64::from))
    } else {
        Rotation::Quaternion([turns[0], turns[1], turns[2], 1.0])
    };
    Placing { position, rotation, scale }
}

/// Gives a thing a place no other has: of two surfaces in one plane it is not
/// told which is seen.
fn move_somewhere(chance: &mut Rng, scene: &mut KeptScene, told: &mut Told, node: NodeId) {
    let placing = some_placing(chance);
    assert_eq!(scene.place(&[(node, placing)]).unwrap(), []);
    told.things.get_mut(&node).unwrap().1 = placing;
}

fn some_light(chance: &mut Rng) -> Light {
    let mut part = |most: f32| (2.0 * chance.f32() - 1.0) * most;
    let (position, target) = ([part(3.0), 3.0 + part(2.0), 3.0 + part(2.0)], [part(1.0), part(1.0), 0.0]);
    let color = Color::rgb(1.0, 0.9, 0.7);
    match chance.u8(0..4) {
        0 => Light::Directional { direction: target, color, illuminance: 1_000.0, shadows: chance.bool() },
        1 => Light::Point { position, color, intensity: 30_000.0, range: None, radius: 0.2, shadows: chance.bool() },
        2 => Light::Spot {
            position,
            target,
            color,
            intensity: 30_000.0,
            range: Some(20.0),
            inner_cone_angle: 0.2,
            outer_cone_angle: 0.5,
            radius: 0.0,
            shadows: chance.bool(),
        },
        _ => Light::Rect { position, target, width: 2.0, height: 0.5, color, intensity: 10_000.0, range: None },
    }
}

fn some_camera(chance: &mut Rng) -> Camera {
    let position = [2.0 * chance.f32() - 1.0, 1.0, 6.0 + 4.0 * chance.f32()];
    Camera { position, fov: 0.6 + 0.4 * chance.f32(), orthographic: chance.bool().then_some(5.0), ..EYE }
}

/// Does one thing to a scene, and to what was told of it.
fn happen(chance: &mut Rng, scene: &mut KeptScene, told: &mut Told) {
    let mut nodes: Vec<NodeId> = told.things.keys().copied().collect();
    nodes.sort();
    let groups: Vec<Option<NodeId>> = std::iter::once(None)
        .chain(nodes.iter().copied().filter(|node| is_group(&told.things[node].2)).map(Some))
        .collect();
    let parent = groups[chance.usize(..groups.len())];
    let some = (!nodes.is_empty()).then(|| nodes[chance.usize(..nodes.len())]);
    match (chance.u8(0..14), some) {
        (0..=2, _) | (_, None) => {
            let body = Body { mesh: some_mesh(chance), material: some_material(chance), instances: some_instances(chance) };
            let node = scene.mount(parent, vec![thing(body.clone())]).unwrap()[0];
            told.mounted(parent, node, thing(body));
            move_somewhere(chance, scene, told, node);
        }
        (3, _) => {
            let body = Body { mesh: some_mesh(chance), material: some_material(chance), instances: None };
            let named = scene.mount(parent, vec![Thing::Group(vec![thing(body.clone())])]).unwrap();
            told.mounted(parent, named[0], Thing::Group(Vec::new()));
            told.mounted(Some(named[0]), named[1], thing(body));
            move_somewhere(chance, scene, told, named[1]);
        }
        (4, Some(node)) => {
            scene.release(&[node]).unwrap();
            told.let_go(node);
        }
        (5, Some(node)) => {
            // It goes to another holder, or to another place in the one it has.
            let into = parent.filter(|parent| !told.all_in(node).contains(parent));
            let before = told.things[&node].0;
            told.held.get_mut(&before).unwrap().retain(|other| *other != node);
            let mut held = told.within(into);
            held.insert(chance.usize(..=held.len()), node);
            scene.order(into, &held).unwrap();
            let _ = told.held.insert(into, held);
            told.things.get_mut(&node).unwrap().0 = into;
        }
        (6, _) => {
            let light = Thing::Light(some_light(chance));
            let node = scene.mount(parent, vec![light.clone()]).unwrap()[0];
            told.mounted(parent, node, light);
        }
        (7, _) => {
            let camera = Thing::Camera(some_camera(chance));
            let node = scene.mount(parent, vec![camera.clone()]).unwrap()[0];
            told.mounted(parent, node, camera);
            scene.look_through(Some(node)).unwrap();
            told.through = Some(node);
        }
        (kind, Some(node)) => {
            let property = match &mut told.things.get_mut(&node).unwrap().2 {
                Thing::Group(_) => return move_somewhere(chance, scene, told, node),
                Thing::Light(light) => {
                    *light = some_light(chance);
                    Property::Light(light.clone())
                }
                Thing::Camera(camera) => {
                    *camera = some_camera(chance);
                    Property::Camera(camera.clone())
                }
                Thing::Body(body) => match kind {
                    8 | 9 => return move_somewhere(chance, scene, told, node),
                    10 => {
                        body.mesh = some_mesh(chance);
                        Property::Mesh(body.mesh.clone())
                    }
                    11 | 12 => {
                        body.material = some_material(chance);
                        Property::Material(body.material.clone())
                    }
                    _ => {
                        body.instances = some_instances(chance);
                        Property::Instances(body.instances.clone())
                    }
                },
            };
            assert_eq!(scene.set(vec![(node, property)]).unwrap(), []);
        }
    }
}

#[test]
fn over_random_histories_a_kept_scene_is_drawn_as_one_made_afresh_from_where_it_ended() {
    let Some(opened) = Opened::new() else { return };
    let lean = || [128, 90, 240, 255].repeat(4);
    for seed in 0..6 {
        let mut chance = Rng::with_seed(seed);
        let mut world = opened.world(SIZE, SIZE).unwrap();
        world.set_texture("lean", 2, 2, lean(), Texel::Data).unwrap();
        let (mut scene, mut told) = (KeptScene::new(), Told::default());
        scene.set_setting(setting()).unwrap();
        for (node, thing) in scene.mount(None, sight(seed % 2 == 0)).unwrap().into_iter().zip(sight(seed % 2 == 0)) {
            told.mounted(None, node, thing);
        }
        for frame in 0..8 {
            for _ in 0..chance.usize(..6) {
                happen(&mut chance, &mut scene, &mut told);
            }
            assert_eq!(scene.len(), told.things.len());
            // One of several cameras is named, unless the one that was has gone.
            if scene.camera().is_err() {
                assert!(world.render_kept(&mut scene).unwrap_err().to_string().contains("cameras"));
                let mut nodes: Vec<NodeId> = told.things.keys().copied().collect();
                nodes.sort();
                told.through = nodes.into_iter().find(|node| matches!(told.things[node].2, Thing::Camera(_)));
                scene.look_through(told.through).unwrap();
            }
            let kept = world.render_kept(&mut scene).unwrap();
            let mut new = opened.world(SIZE, SIZE).unwrap();
            new.set_texture("lean", 2, 2, lean(), Texel::Data).unwrap();
            let afresh = new.render_kept(&mut told.afresh()).unwrap();
            assert!(kept == afresh, "history {seed} came apart in frame {frame}");
        }
    }
}

#[test]
fn a_kept_scene_and_a_described_one_of_the_same_things_are_one_frame() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let places = [[-1.0, 0.0, 0.0], [0.0, 0.5, 0.5], [1.0, 0.0, -1.0]];
    let (mut kept, _) = balls(true, &places);
    let Setting { background, ambient, environment, exposure, bloom, tonemap } = setting();
    let (camera, lights) = (EYE, vec![lamp([3.0, 4.0, 5.0], 60_000.0), sun([-1.0, -2.0, -1.5])]);
    let Body { mesh, material, instances } = ball(0.4, Color::WHITE);
    let objects = places.iter().enumerate().map(|(index, place)| Object {
        key: index.to_string(),
        mesh: mesh.clone(),
        material: material.clone(),
        translation: *place,
        rotation: [0.0, 0.0, 0.0, 1.0],
        scale: [1.0; 3],
        instances: instances.clone(),
    });
    let objects = objects.collect();
    let scene = Scene { camera, background, ambient, environment, lights, objects, exposure, bloom, tonemap };
    // Each stands up whole after the other, and is drawn as it was before.
    let first = world.render_kept(&mut kept).unwrap();
    assert!(first.iter().any(|part| *part != first[0]));
    assert!(world.render(&scene).unwrap() == first);
    assert!(world.render_kept(&mut kept).unwrap() == first);
}

#[test]
fn a_scene_another_world_showed_is_stood_up_whole() {
    let Some(opened) = Opened::new() else { return };
    let (mut one, mut other) = (opened.world(SIZE, SIZE).unwrap(), opened.world(SIZE, SIZE).unwrap());
    let (mut scene, nodes) = balls(true, &[[-1.0, 0.0, 0.0], [1.0, 0.0, 0.0]]);
    let _ = one.render_kept(&mut scene).unwrap();
    let _ = scene.place(&[(nodes[0], at([-1.0, 1.0, 0.0]))]).unwrap();
    // What moved is told to the one that shows the scene next, and to the first none the less.
    let moved = other.render_kept(&mut scene).unwrap();
    assert!(one.render_kept(&mut scene).unwrap() == moved);
}

#[test]
fn one_moved_body_writes_one_transform_and_nothing_else() {
    let Some(opened) = Opened::new() else { return };
    let places: Vec<[f32; 3]> = (0..100).map(|index| [index as f32 * 0.1 - 5.0, 0.0, 0.0]).collect();
    for sunny in [false, true] {
        let mut world = opened.world(SIZE, SIZE).unwrap();
        let (mut scene, nodes) = balls(sunny, &places);
        let _ = world.render_kept(&mut scene).unwrap();
        let stood = world.counts();
        assert_eq!((stood.meshes, stood.painted), (1, 100), "bodies of one shape share its mesh");

        let _ = world.render_kept(&mut scene).unwrap();
        assert_eq!(since(stood, world.counts()), Counts::default(), "a frame nothing was written for");
        let revision = scene.revision();
        let _ = scene.place(&[(nodes[7], at(places[7]))]).unwrap();
        assert_eq!(scene.revision(), revision, "a body was given the place it has");

        let _ = scene.place(&[(nodes[7], at([0.0, 1.0, 0.0]))]).unwrap();
        assert!(scene.revision() > revision);
        let _ = world.render_kept(&mut scene).unwrap();
        let moved = Counts { placed: 1, measured: 1, ..Counts::default() };
        assert_eq!(since(stood, world.counts()), moved);
    }
}

#[test]
fn how_deep_a_scene_is_is_worked_out_only_where_a_light_asks_and_something_moved() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut scene = KeptScene::new();
    scene.set_setting(setting()).unwrap();
    let lights = scene.mount(None, sight(true)).unwrap()[1..].to_vec();
    let nodes = scene.mount(None, vec![thing(ball(0.4, Color::WHITE)); 3]).unwrap();
    let _ = world.render_kept(&mut scene).unwrap();
    let mut measured = |scene: &mut KeptScene| {
        let before = world.counts().measured;
        let _ = world.render_kept(scene).unwrap();
        world.counts().measured - before
    };
    assert_eq!(measured(&mut scene), 0);
    let painted = Property::Material(Material { color: Color::BLACK, ..Material::default() });
    let _ = scene.set(vec![(nodes[0], painted)]).unwrap();
    assert_eq!(measured(&mut scene), 0, "a body was painted");
    let _ = scene.set(vec![(nodes[0], Property::Mesh(Mesh::Sphere { radius: 2.0 }))]).unwrap();
    assert_eq!(measured(&mut scene), 1, "a body grew");
    scene.release(&nodes[..1]).unwrap();
    assert_eq!(measured(&mut scene), 1, "a body went");
    scene.release(&lights).unwrap();
    let _ = scene.place(&[(nodes[1], at([0.0, 0.0, -400.0]))]).unwrap();
    assert_eq!(measured(&mut scene), 0, "there was no light");
    let lights = scene.mount(None, sight(true)[1..].to_vec()).unwrap();
    assert_eq!(measured(&mut scene), 1, "lights came, and a body had moved before them");
    let turned = Property::Light(sun([1.0, -2.0, -1.5]));
    let _ = scene.set(vec![(lights[1], turned)]).unwrap();
    assert_eq!(measured(&mut scene), 0, "a sun turned");
    let _ = scene.mount(None, vec![Thing::Light(sun([1.0, -2.0, 1.5]))]).unwrap();
    assert_eq!(measured(&mut scene), 1, "another sun came");
}

#[test]
fn a_name_of_a_thing_let_go_is_refused_and_stops_no_other() {
    let mut scene = KeptScene::new();
    let nodes = scene.mount(None, vec![thing(ball(1.0, Color::WHITE)); 3]).unwrap();
    scene.release(&nodes[..1]).unwrap();
    let (gone, stays) = (nodes[0], nodes[1]);
    let revision = scene.revision();

    assert_eq!(scene.place(&[(gone, at([1.0; 3])), (stays, at([1.0; 3]))]).unwrap(), [gone]);
    assert_eq!(scene.revision(), revision + 1, "the other was not placed");
    let red = || Property::Material(Material { color: Color::rgb(1.0, 0.0, 0.0), ..Material::default() });
    assert_eq!(scene.set(vec![(gone, red()), (stays, red())]).unwrap(), [gone]);
    assert_eq!(scene.revision(), revision + 2, "the other was not painted");

    // What says how things are held cannot be done in part.
    assert_eq!(scene.release(&[stays, gone]), Err(Error::Unknown(gone)));
    assert_eq!(scene.order(None, &[gone, stays, nodes[2]]), Err(Error::Unknown(gone)));
    assert_eq!(scene.mount(Some(gone), vec![Thing::Group(Vec::new())]), Err(Error::Unknown(gone)));
    assert_eq!((scene.len(), scene.revision()), (2, revision + 2));

    // The name never comes to mean another thing.
    let later = scene.mount(None, vec![thing(ball(1.0, Color::WHITE)); 8]).unwrap();
    assert!(!later.contains(&gone));
    assert!(Error::Unknown(gone).to_string().contains(&gone.to_string()));
}

#[test]
fn what_cannot_be_is_refused_whole() {
    let mut scene = KeptScene::new();
    let named = scene.mount(None, vec![Thing::Group(vec![Thing::Group(Vec::new())]), thing(ball(1.0, Color::WHITE))]);
    let [outer, inner, body] = named.unwrap()[..] else { panic!("three things were mounted") };
    let revision = scene.revision();
    let refused = |refused: Result<Vec<NodeId>, Error>, says: &str| {
        let refused = refused.unwrap_err().to_string();
        assert!(refused.contains(says), "{refused}");
    };

    let nowhere = at([f32::NAN, 0.0, 0.0]);
    refused(scene.place(&[(body, at([1.0; 3])), (inner, nowhere)]), &format!("node {inner} takes a position"));
    let unturned = Placing { rotation: Rotation::Quaternion([0.0; 4]), ..Placing::default() };
    refused(scene.place(&[(body, unturned)]), "a quaternion");
    let endless = Placing { rotation: Rotation::Turns([f64::INFINITY, 0.0, 0.0]), ..Placing::default() };
    refused(scene.place(&[(body, endless)]), "radians");

    let rough = Material { roughness: 2.0, ..Material::default() };
    let small = Property::Mesh(Mesh::Sphere { radius: 0.1 });
    refused(scene.set(vec![(body, small.clone()), (body, Property::Material(rough.clone()))]), "a roughness of 2");
    assert_eq!(scene.set(vec![(body, small.clone()), (outer, small)]), Err(Error::Unfit { node: outer, is: "a group", what: "a mesh" }));
    let broken = Body { material: rough, ..ball(1.0, Color::WHITE) };
    let group = Thing::Group(vec![thing(ball(1.0, Color::WHITE)), thing(broken)]);
    refused(scene.mount(None, vec![group]), "thing 3 of those mounted has a roughness");

    assert_eq!(scene.mount(Some(body), Vec::new()), Err(Error::HoldsNothing { node: body, is: "a body" }));
    assert_eq!(scene.order(None, &[outer]), Err(Error::LeftOut(body)));
    assert_eq!(scene.order(None, &[outer, body, outer]), Err(Error::Twice(outer)));
    assert_eq!(scene.order(Some(inner), &[outer]), Err(Error::Inside { node: outer, holds: inner }));
    assert!(scene.set_setting(Setting { exposure: 0.0, ..Setting::default() }).is_err());
    assert_eq!((scene.len(), scene.revision()), (3, revision));
}

#[test]
fn a_thing_that_is_not_there_to_wear_is_named_and_the_scene_shown_once_it_is() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let sheet = Body {
        mesh: Mesh::Rectangle { width: 20.0, height: 20.0 },
        material: Material { texture: Some("paint".to_owned()), ..unlit(Color::WHITE) },
        instances: None,
    };
    let mut scene = KeptScene::new();
    let node = scene.mount(None, vec![thing(sheet)]).unwrap()[0];
    assert_eq!(scene.textures().unwrap().get("paint"), Some(&Texel::Color));
    for color in [[255, 0, 0, 255], [0, 255, 0, 255]] {
        let refused = world.render_kept(&mut scene).unwrap_err().to_string();
        assert!(refused.contains(&format!("node {node}")) && refused.contains("'paint'"), "{refused}");
        world.set_texture("paint", 1, 1, color.to_vec(), Texel::Color).unwrap();
        assert_eq!(common::pixel(&world.render_kept(&mut scene).unwrap(), SIZE / 2, SIZE / 2), color);
        world.retain_textures(|_| false);
    }
    let both = Material { texture: Some("paint".to_owned()), normal_texture: Some("paint".to_owned()), ..unlit(Color::WHITE) };
    let _ = scene.set(vec![(node, Property::Material(both))]).unwrap();
    assert!(scene.textures().unwrap_err().to_string().contains("both as colour and as a map of numbers"));
}

/// Where the middle of what is white in a frame is, in pixels.
fn middle(frame: &[u8]) -> [f32; 2] {
    let (mut sum, mut count) = ([0.0; 2], 0.0);
    for y in 0..SIZE {
        for x in 0..SIZE {
            if common::pixel(frame, x, y)[0] > 128 {
                sum = [sum[0] + x as f32 + 0.5, sum[1] + y as f32 + 0.5];
                count += 1.0;
            }
        }
    }
    sum.map(|part| part / count)
}

#[test]
fn a_place_is_in_the_space_of_what_holds_it() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut scene = KeptScene::new();
    // Eight units from bottom to top, so eight pixels a unit.
    let camera = Camera { orthographic: Some(8.0), ..Camera::default() };
    let camera = scene.mount(None, vec![Thing::Camera(camera)]).unwrap()[0];
    let dot = Body { material: unlit(Color::WHITE), ..ball(0.3, Color::WHITE) };
    let named = scene.mount(None, vec![Thing::Group(vec![thing(dot)])]).unwrap();
    let (arm, dot) = (named[0], named[1]);
    let mut shows = |scene: &mut KeptScene, x: f32, y: f32| {
        let [across, down] = middle(&world.render_kept(scene).unwrap());
        let [wide, high] = [32.0 + 8.0 * x, 32.0 - 8.0 * y];
        assert!((across - wide).abs() < 0.6 && (down - high).abs() < 0.6, "at {across}, {down} and not {wide}, {high}");
    };

    let quarter = std::f64::consts::FRAC_PI_2;
    let turned = |turn: f64| Placing { position: [1.0, 0.0, 0.0], rotation: Rotation::Turns([0.0, 0.0, turn]), scale: [2.0; 3] };
    let _ = scene.place(&[(dot, at([1.0, 0.0, 0.0])), (arm, turned(0.0))]).unwrap();
    shows(&mut scene, 3.0, 0.0);
    // Turns go on past a whole one.
    for times in 1..=5_u8 {
        let _ = scene.place(&[(arm, turned(f64::from(times) * quarter))]).unwrap();
        let [x, y] = [[1.0, 2.0], [-1.0, 0.0], [1.0, -2.0], [3.0, 0.0]][usize::from(times - 1) % 4];
        shows(&mut scene, x, y);
    }
    // One that goes to another holder keeps its placing, and stands in the space of that one; the one it was in may go.
    scene.order(None, &[camera, arm, dot]).unwrap();
    scene.release(&[arm]).unwrap();
    shows(&mut scene, 1.0, 0.0);
}

#[test]
fn turns_are_made_about_x_then_y_then_z() {
    let (x, y, z) = (0.4_f32, -1.1_f32, 2.3_f32);
    let about = |angle: f32, axis: usize| {
        let mut parts = [0.0, 0.0, 0.0, (angle / 2.0).cos()];
        parts[axis] = (angle / 2.0).sin();
        parts
    };
    // The turn that is one followed by another.
    let after = |[bx, by, bz, bw]: [f32; 4], [ax, ay, az, aw]: [f32; 4]| {
        [
            aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz,
        ]
    };
    let whole = after(after(about(x, 0), about(y, 1)), about(z, 2));
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut shown = |rotation: Rotation| {
        let mut scene = stage(false);
        let body = Body { mesh: Mesh::Box { size: [1.0, 2.0, 3.0] }, ..ball(1.0, Color::WHITE) };
        let node = scene.mount(None, vec![thing(body)]).unwrap()[0];
        let _ = scene.place(&[(node, Placing { rotation, ..Placing::default() })]).unwrap();
        world.render_kept(&mut scene).unwrap()
    };
    let (turns, quaternion) =
        (shown(Rotation::Turns([x, y, z].map(f64::from))), shown(Rotation::Quaternion(whole)));
    let furthest = turns.iter().zip(&quaternion).map(|(one, other)| one.abs_diff(*other)).max();
    assert!(furthest <= Some(2), "{furthest:?}");
}

#[test]
fn a_shape_that_changes_leaves_its_equals_alone_and_one_that_goes_on_changing_has_its_own_mesh() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let places = [[-1.5, 0.0, 0.0], [0.0, 0.0, 0.0], [1.5, 0.0, 0.0]];
    let (mut scene, nodes) = balls(false, &places);
    let _ = world.render_kept(&mut scene).unwrap();
    for (frame, radius) in [0.5, 0.6, 0.7, 0.8].into_iter().enumerate() {
        let before = world.counts();
        let _ = scene.set(vec![(nodes[1], Property::Mesh(Mesh::Sphere { radius }))]).unwrap();
        let kept = world.render_kept(&mut scene).unwrap();
        assert_eq!(since(before, world.counts()), Counts { meshes: 1, ..since(before, world.counts()) });
        let (mut new, anew) = balls(false, &places);
        let _ = new.set(vec![(anew[1], Property::Mesh(Mesh::Sphere { radius }))]).unwrap();
        assert!(kept == opened.world(SIZE, SIZE).unwrap().render_kept(&mut new).unwrap(), "frame {frame}");
    }
}

/// Draws a scene in which some things were mounted and some groups placed.
fn drawn(opened: &Opened, things: Vec<Thing>, places: &[(usize, Placing)]) -> Vec<u8> {
    let mut scene = KeptScene::new();
    scene.set_setting(setting()).unwrap();
    let nodes = scene.mount(None, things).unwrap();
    let places: Vec<_> = places.iter().map(|(place, placing)| (nodes[*place], *placing)).collect();
    let _ = scene.place(&places).unwrap();
    opened.world(SIZE, SIZE).unwrap().render_kept(&mut scene).unwrap()
}

/// A quarter turn about y that also moves and scales what it holds.
const CARRIES: Placing = Placing {
    position: [1.0, 2.0, 0.0],
    rotation: Rotation::Turns([0.0, std::f64::consts::FRAC_PI_2, 0.0]),
    scale: [2.0; 3],
};

fn alike(one: &[u8], other: &[u8]) -> bool {
    one.iter().zip(other).all(|(one, other)| one.abs_diff(*other) <= 1)
}

/// A light with a position, a target and a direction, of which it has some.
type Aimed = fn([f32; 3], [f32; 3], [f32; 3]) -> Light;

#[test]
fn a_light_in_a_group_shines_from_where_the_group_takes_it_and_toward_a_target_in_the_groups_space() {
    let Some(opened) = Opened::new() else { return };
    let color = Color::WHITE;
    // A point of the group's space at (x, y, z) is at (1 + 2 z, 2 + 2 y, -2 x) in the scene's.
    let kinds: [Aimed; 4] = [
        |_, _, direction| sun(direction),
        |position, _, _| lamp(position, 60_000.0),
        |position, target, _| Light::Spot {
            position,
            target,
            color: Color::WHITE,
            intensity: 90_000.0,
            range: Some(9.0),
            inner_cone_angle: 0.1,
            outer_cone_angle: 0.4,
            radius: 0.0,
            shadows: true,
        },
        |position, target, _| Light::Rect {
            position,
            target,
            width: 3.0,
            height: 0.5,
            color: Color::WHITE,
            intensity: 60_000.0,
            range: None,
        },
    ];
    let shining = |light: Light| {
        let body = Body { mesh: Mesh::Box { size: [1.0, 1.0, 1.0] }, ..ball(1.0, color) };
        let polished = Body { material: Material { roughness: 0.1, metallic: 1.0, ..Material::default() }, ..ball(0.8, color) };
        vec![Thing::Camera(EYE), Thing::Group(vec![Thing::Light(light)]), thing(body), Thing::Group(vec![thing(polished)])]
    };
    let dark = drawn(&opened, vec![Thing::Camera(EYE)], &[]);
    for (kind, light) in kinds.into_iter().enumerate() {
        let held = shining(light([-1.5, 0.5, 1.0], [0.0, -1.0, -0.5], [0.5, -1.0, -0.5]));
        let freely = shining(light([3.0, 3.0, 3.0], [0.0; 3], [-1.0, -2.0, -1.0]));
        let aside = (3, at([1.5, 0.0, 0.0]));
        let (held, freely) = (drawn(&opened, held, &[(1, CARRIES), aside]), drawn(&opened, freely, &[aside]));
        assert!(alike(&held, &freely), "a light of kind {kind}");
        assert!(!alike(&held, &dark));
    }
}

#[test]
fn a_rectangle_of_light_is_rolled_with_its_group() {
    let Some(opened) = Opened::new() else { return };
    let mirrored = |width: f32, height: f32, roll: f64| {
        let light = Light::Rect {
            position: [0.0, 0.0, 6.0],
            target: [0.0; 3],
            width,
            height,
            color: Color::WHITE,
            intensity: 60_000.0,
            range: None,
        };
        let ball = Body { material: Material { roughness: 0.1, metallic: 1.0, ..Material::default() }, ..ball(1.0, Color::WHITE) };
        let things = vec![Thing::Camera(EYE), Thing::Group(vec![Thing::Light(light)]), thing(ball)];
        drawn(&opened, things, &[(1, Placing { rotation: Rotation::Turns([0.0, 0.0, roll]), ..Placing::default() })])
    };
    let rolled = mirrored(4.0, 0.5, std::f64::consts::FRAC_PI_2);
    assert!(alike(&rolled, &mirrored(0.5, 4.0, 0.0)));
    assert!(!alike(&rolled, &mirrored(4.0, 0.5, 0.0)));
}

#[test]
fn a_group_that_moves_takes_its_lights_and_camera_with_it_frame_by_frame() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut scene = KeptScene::new();
    scene.set_setting(setting()).unwrap();
    let rig = || Thing::Group(vec![Thing::Group(vec![Thing::Light(sun([-1.0, -2.0, -1.5]))]), Thing::Camera(EYE)]);
    let body = || thing(Body { mesh: Mesh::Box { size: [1.0, 2.0, 1.0] }, ..ball(1.0, Color::WHITE) });
    let nodes = scene.mount(None, vec![rig(), body()]).unwrap();
    let mut before = world.render_kept(&mut scene).unwrap();
    for step in 1..4 {
        let turned = Placing { rotation: Rotation::Turns([0.0, 0.3 * f64::from(step), 0.0]), ..Placing::default() };
        let _ = scene.place(&[(nodes[0], turned)]).unwrap();
        let counts = world.counts();
        let kept = world.render_kept(&mut scene).unwrap();
        // The group and its sun, and no light is made.
        assert_eq!(since(counts, world.counts()), Counts { placed: 2, measured: 1, ..Counts::default() });
        assert!(kept == drawn(&opened, vec![rig(), body()], &[(0, turned)]), "step {step}");
        assert!(kept != before);
        before = kept;
    }
    // Let go of, the group takes them away.
    scene.release(&nodes[..1]).unwrap();
    assert!(world.render_kept(&mut scene).unwrap() == drawn(&opened, vec![body()], &[]));
}

#[test]
fn a_scale_of_what_holds_a_light_or_a_camera_moves_it_and_leaves_its_measures() {
    let Some(opened) = Opened::new() else { return };
    let seen = |scale: f32, by: f32| {
        let near = |point: [f32; 3]| point.map(|part| part / by);
        let light = Light::Point {
            position: near([1.0, 2.0, 3.0]),
            color: Color::WHITE,
            intensity: 60_000.0,
            range: Some(4.0),
            radius: 0.5,
            shadows: true,
        };
        let camera = Camera { position: near(EYE.position), ..EYE };
        let polished = Body { material: Material { roughness: 0.2, ..Material::default() }, ..ball(1.0, Color::WHITE) };
        let things = vec![Thing::Group(vec![Thing::Light(light), Thing::Camera(camera)]), thing(polished)];
        drawn(&opened, things, &[(0, Placing { scale: [scale; 3], ..Placing::default() })])
    };
    assert!(alike(&seen(1.0, 1.0), &seen(4.0, 4.0)));
}

#[test]
fn one_light_that_is_dimmed_writes_one_light_and_one_that_moves_one_transform() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut scene = KeptScene::new();
    let lamps: Vec<Thing> = (0..3).map(|index| Thing::Light(lamp([index as f32, 2.0, 3.0], 60_000.0))).collect();
    let nodes = scene.mount(None, lamps).unwrap();
    let _ = scene.mount(None, vec![thing(ball(1.0, Color::WHITE))]).unwrap();
    let bright = world.render_kept(&mut scene).unwrap();
    let stood = world.counts();
    assert_eq!(stood.lights, 3);

    let dimmed = || Property::Light(lamp([1.0, 2.0, 3.0], 6_000.0));
    let _ = scene.set(vec![(nodes[1], dimmed())]).unwrap();
    let dim = world.render_kept(&mut scene).unwrap();
    assert!(dim != bright);
    assert_eq!(since(stood, world.counts()), Counts { lights: 1, ..Counts::default() });
    let revision = scene.revision();
    let _ = scene.set(vec![(nodes[1], dimmed())]).unwrap();
    assert_eq!(scene.revision(), revision, "a light was given what it has");

    let stood = world.counts();
    let _ = scene.set(vec![(nodes[1], Property::Light(lamp([1.0, 2.0, -3.0], 6_000.0)))]).unwrap();
    assert!(world.render_kept(&mut scene).unwrap() != dim);
    assert_eq!(since(stood, world.counts()).placed, 1);
}

#[test]
fn a_scene_is_seen_through_its_only_camera_or_the_one_that_is_named() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let body = || thing(Body { mesh: Mesh::Torus { minor: 0.4, major: 1.0 }, ..ball(1.0, Color::WHITE) });
    let through = |camera: Camera| drawn(&opened, vec![Thing::Camera(camera), body()], &[]);
    let above = Camera { position: [0.0, 8.0, 0.1], fov: 0.4, ..EYE };

    let mut scene = KeptScene::new();
    scene.set_setting(setting()).unwrap();
    let node = scene.mount(None, vec![body()]).unwrap()[0];
    assert_eq!(scene.camera(), Ok(None));
    assert!(world.render_kept(&mut scene).unwrap() == through(Camera::default()), "no camera");
    let first = scene.mount(None, vec![Thing::Camera(EYE)]).unwrap()[0];
    assert_eq!(scene.camera(), Ok(Some(first)));
    assert!(world.render_kept(&mut scene).unwrap() == through(EYE), "the only one");

    let second = scene.mount(None, vec![Thing::Camera(above.clone())]).unwrap()[0];
    assert_eq!(scene.camera(), Err(Error::Cameras(2)));
    assert!(world.render_kept(&mut scene).unwrap_err().to_string().contains("2 cameras"));
    scene.look_through(Some(second)).unwrap();
    assert!(world.render_kept(&mut scene).unwrap() == through(above), "the second");
    // The name goes with the camera, and the other is the only one again.
    scene.release(&[second]).unwrap();
    assert!(world.render_kept(&mut scene).unwrap() == through(EYE), "the first again");
    assert_eq!(scene.look_through(Some(second)), Err(Error::Unknown(second)));
    assert_eq!(scene.look_through(Some(node)), Err(Error::NoCamera { node, is: "a body" }));
}

#[test]
fn a_light_or_a_camera_that_cannot_be_is_refused_whole() {
    let mut scene = KeptScene::new();
    let nodes = scene.mount(None, vec![Thing::Light(lamp([0.0; 3], 1.0)), Thing::Camera(EYE)]).unwrap();
    let (light, camera) = (nodes[0], nodes[1]);
    let revision = scene.revision();
    let says = |refused: Error, says: String| assert!(refused.to_string().contains(&says), "{refused}");

    let nowhere = Property::Light(lamp([0.0, f32::NAN, 0.0], 1.0));
    let brighter = Property::Light(lamp([0.0; 3], 2.0));
    let refused = scene.set(vec![(light, brighter), (light, nowhere)]).unwrap_err();
    says(refused, format!("node {light} has a position with a part of NaN"));
    let flat = Property::Camera(Camera { near: 5.0, far: 5.0, ..EYE });
    says(scene.set(vec![(camera, flat)]).unwrap_err(), format!("node {camera} has a near of 5"));
    let endless = Thing::Camera(Camera { far: f32::INFINITY, ..EYE });
    says(scene.mount(None, vec![endless]).unwrap_err(), "thing 1 of those mounted has a far".to_owned());
    let other = scene.set(vec![(light, Property::Camera(EYE))]);
    assert_eq!(other, Err(Error::Unfit { node: light, is: "a light", what: "a camera" }));
    says(scene.place(&[(light, at([1.0; 3]))]).unwrap_err(), "its own position".to_owned());
    assert_eq!(scene.mount(Some(camera), Vec::new()), Err(Error::HoldsNothing { node: camera, is: "a camera" }));

    let suns = |count: usize| vec![Thing::Group(vec![Thing::Light(sun([0.0, -1.0, 0.0])); count])];
    says(scene.mount(None, suns(11)).unwrap_err(), "11 suns".to_owned());
    assert_eq!(scene.revision(), revision);
    let _ = scene.mount(None, suns(10)).unwrap();
    says(scene.set(vec![(light, Property::Light(sun([1.0; 3])))]).unwrap_err(), "11 suns".to_owned());
}
