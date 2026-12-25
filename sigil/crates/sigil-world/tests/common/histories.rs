//! Kept scenes to which anything happens, by chance, with what was told of
//! them, from which another scene is made afresh.

use std::collections::{HashMap, HashSet};

use fastrand::Rng;
use sigil_core::Color;
use sigil_world::{
    Alpha, Ambient, Anisotropy, Body, Camera, Clearcoat, Instances, Iridescence, KeptScene, Light, Material, MaterialId, Mesh,
    NodeId, Place, Placing, Property, Rotation, Setting, Shadows, Thing, Transmission,
};

/// Under a sky.
pub fn setting() -> Setting {
    Setting {
        background: Color::rgba(0.6, 0.6, 0.7, 1.0),
        ambient: Ambient { brightness: 300.0, ..Ambient::default() },
        ..Setting::default()
    }
}

pub const EYE: Camera = Camera {
    position: [0.0, 1.0, 9.0],
    target: [0.0; 3],
    up: [0.0, 1.0, 0.0],
    fov: std::f32::consts::FRAC_PI_4,
    near: 0.1,
    far: 1000.0,
    orthographic: None,
};

pub fn lamp(position: [f32; 3], intensity: f32) -> Light {
    Light::Point { position, color: Color::WHITE, intensity, range: None, radius: 0.0, shadows: None }
}

/// A sun that casts shadows.
pub fn sun(direction: [f32; 3]) -> Light {
    Light::Directional { direction, color: Color::WHITE, illuminance: 2_000.0, angular_size: 0.0, shadows: Some(Shadows::default()) }
}

/// A camera, a lamp that casts no shadows and, where it is asked for, a sun
/// that does.
pub fn sight(sunny: bool) -> Vec<Said> {
    let mut things = vec![Said::Camera(EYE), Said::Light(lamp([3.0, 4.0, 5.0], 60_000.0))];
    if sunny {
        things.push(Said::Light(sun([-1.0, -2.0, -1.5])));
    }
    things
}

pub fn ball(radius: f32, color: Color) -> Look {
    Look { mesh: Mesh::Sphere { radius }, material: Material { color, ..Material::default() }, instances: None }
}

/// A body with its material as it is, and not by the name a scene has for it.
#[derive(Clone)]
pub struct Look {
    pub mesh: Mesh,
    pub material: Material,
    pub instances: Option<Instances>,
}

/// What is to be mounted, said without a scene.
#[derive(Clone)]
pub enum Said {
    Group(Vec<Said>),
    Body(Box<Look>),
    Light(Light),
    Camera(Camera),
}

pub fn thing(look: Look) -> Said {
    Said::Body(Box::new(look))
}

pub fn one_material(scene: &mut KeptScene, material: Material) -> MaterialId {
    scene.add_materials(vec![material]).unwrap()[0]
}

/// Mounts things, each body in a material of its own that goes with it.
pub fn mount(scene: &mut KeptScene, parent: Option<NodeId>, things: Vec<Said>) -> Vec<NodeId> {
    fn stands(said: Said, scene: &mut KeptScene, worn: &mut Vec<MaterialId>) -> Thing {
        match said {
            Said::Group(held) => Thing::Group(held.into_iter().map(|said| stands(said, scene, worn)).collect()),
            Said::Body(look) => {
                let Look { mesh, material, instances } = *look;
                let material = one_material(scene, material);
                worn.push(material);
                Thing::Body(Body { mesh, material, instances })
            }
            Said::Light(light) => Thing::Light(light),
            Said::Camera(camera) => Thing::Camera(camera),
        }
    }
    let mut worn = Vec::new();
    let things = things.into_iter().map(|said| stands(said, scene, &mut worn)).collect();
    let nodes = scene.mount(parent, things).unwrap();
    scene.release_materials(&worn).unwrap();
    nodes
}

pub fn at(position: [f32; 3]) -> Placing {
    Placing { position, ..Placing::default() }
}

/// What a kept scene was told, held as plain values to make another of. A
/// group is told as one that holds nothing: what it holds is told apart.
#[derive(Default)]
pub struct Told {
    pub things: HashMap<NodeId, (Option<NodeId>, Placing, Said)>,
    /// The material each body wears, and those there are to wear.
    pub wears: HashMap<NodeId, MaterialId>,
    pub materials: Vec<(MaterialId, Material)>,
    pub held: HashMap<Option<NodeId>, Vec<NodeId>>,
    pub through: Option<NodeId>,
    /// Those that are not visible.
    pub hidden: HashSet<NodeId>,
    /// What each says of whether it casts shadows and whether they fall on it.
    pub shades: HashMap<NodeId, [Option<bool>; 2]>,
}

pub fn is_group(thing: &Said) -> bool {
    matches!(thing, Said::Group(_))
}

impl Told {
    pub fn within(&self, parent: Option<NodeId>) -> Vec<NodeId> {
        self.held.get(&parent).cloned().unwrap_or_default()
    }

    /// A thing with all it holds, in order.
    pub fn all_in(&self, node: NodeId) -> Vec<NodeId> {
        let held = self.within(Some(node)).into_iter().flat_map(|child| self.all_in(child));
        std::iter::once(node).chain(held).collect()
    }

    pub fn mounted(&mut self, parent: Option<NodeId>, node: NodeId, thing: Said) {
        let _ = self.things.insert(node, (parent, Placing::default(), thing));
        self.held.entry(parent).or_default().push(node);
    }

    pub fn let_go(&mut self, node: NodeId) {
        let parent = self.things[&node].0;
        self.held.get_mut(&parent).unwrap().retain(|other| *other != node);
        for gone in self.all_in(node) {
            let _ = self.things.remove(&gone);
            let _ = self.held.remove(&Some(gone));
            let _ = self.wears.remove(&gone);
            let _ = self.hidden.remove(&gone);
            let _ = self.shades.remove(&gone);
            self.through = self.through.filter(|through| *through != gone);
        }
    }

    pub fn thing(&self, node: NodeId) -> Said {
        match &self.things[&node].2 {
            Said::Group(_) => {
                Said::Group(self.within(Some(node)).into_iter().map(|child| self.thing(child)).collect())
            }
            other => other.clone(),
        }
    }

    pub fn look(&mut self, node: NodeId) -> &mut Look {
        match &mut self.things.get_mut(&node).unwrap().2 {
            Said::Body(look) => look,
            _ => panic!("a body wears a material"),
        }
    }

    /// A scene made anew, in which all this is mounted at once, each body in a
    /// material that no other wears, and the name there of each thing here.
    pub fn afresh(&self) -> (KeptScene, HashMap<NodeId, NodeId>) {
        let mut scene = KeptScene::new();
        scene.set_setting(setting()).unwrap();
        let top = self.within(None);
        let nodes = mount(&mut scene, None, top.iter().map(|node| self.thing(*node)).collect());
        let before: Vec<NodeId> = top.iter().flat_map(|node| self.all_in(*node)).collect();
        let anew: HashMap<NodeId, NodeId> = before.into_iter().zip(nodes).collect();
        let placed = self.things.iter().filter(|(_, (_, _, thing))| matches!(thing, Said::Group(_) | Said::Body(_)));
        let places: Vec<_> = placed.map(|(node, (_, placing, _))| (anew[node], *placing)).collect();
        assert_eq!(scene.place(&places).unwrap(), []);
        let hidden = self.hidden.iter().map(|node| (anew[node], Property::Visible(false))).collect();
        assert_eq!(scene.set(hidden).unwrap(), []);
        let shades = self.shades.iter().flat_map(|(node, said)| shading(anew[node], *said)).collect();
        assert_eq!(scene.set(shades).unwrap(), []);
        scene.look_through(self.through.map(|through| anew[&through])).unwrap();
        (scene, anew)
    }
}

/// What a thing says of its part in the shadows, as it is written.
pub fn shading(node: NodeId, [casts, receives]: [Option<bool>; 2]) -> [(NodeId, Property); 2] {
    [(node, Property::CastShadow(casts)), (node, Property::ReceiveShadow(receives))]
}

pub fn some_material(chance: &mut Rng) -> Material {
    let color = Color::rgba(chance.f32(), chance.f32(), chance.f32(), 0.6);
    let plain = Material { color, roughness: 0.2 + 0.8 * chance.f32(), ..Material::default() };
    match chance.u8(0..8) {
        0 => Material { alpha: Alpha::Blend, ..plain },
        1 => Material { transmission: Some(Transmission::default()), ..plain },
        2 => Material { normal_texture: Some("lean".to_owned()), ..plain },
        3 => Material { transmission: Some(Transmission { factor: 0.0, diffuse: 0.5, ..Transmission::default() }), ..plain },
        4 => Material {
            clearcoat: Some(Clearcoat { factor: 1.0, roughness: 0.4 }),
            layer_texture: chance.bool().then(|| "lean".to_owned()),
            clearcoat_normal_texture: chance.bool().then(|| "lean".to_owned()),
            ..plain
        },
        5 => Material {
            anisotropy: Some(Anisotropy { strength: 0.6, rotation: 0.3 }),
            anisotropy_texture: chance.bool().then(|| "lean".to_owned()),
            ..plain
        },
        6 => Material {
            iridescence: Some(Iridescence { thickness: chance.f32() * 800.0, ..Iridescence::default() }),
            iridescence_texture: chance.bool().then(|| "lean".to_owned()),
            ..plain
        },
        _ => plain,
    }
}

pub fn some_mesh(chance: &mut Rng) -> Mesh {
    match chance.u8(0..4) {
        0 => Mesh::Sphere { radius: 0.5 },
        1 => Mesh::Sphere { radius: 0.3 + 0.5 * chance.f32() },
        2 => Mesh::Box { size: [0.8, 0.6, 1.0], radius: 0.0 },
        _ => Mesh::Torus { minor: 0.2, major: 0.6 },
    }
}

pub fn some_instances(chance: &mut Rng) -> Option<Instances> {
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

pub fn some_placing(chance: &mut Rng) -> Placing {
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
pub fn move_somewhere(chance: &mut Rng, scene: &mut KeptScene, told: &mut Told, node: NodeId) {
    let placing = some_placing(chance);
    assert_eq!(scene.place(&[(node, placing)]).unwrap(), []);
    told.things.get_mut(&node).unwrap().1 = placing;
}

pub fn some_light(chance: &mut Rng) -> Light {
    let mut part = |most: f32| (2.0 * chance.f32() - 1.0) * most;
    let (position, target) = ([part(3.0), 3.0 + part(2.0), 3.0 + part(2.0)], [part(1.0), part(1.0), 0.0]);
    let color = Color::rgb(1.0, 0.9, 0.7);
    match chance.u8(0..5) {
        0 => Light::Directional { direction: target, color, illuminance: 1_000.0, angular_size: 0.0, shadows: chance.bool().then(Shadows::default) },
        1 => Light::Point { position, color, intensity: 30_000.0, range: None, radius: 0.2, shadows: chance.bool().then(Shadows::default) },
        2 => Light::Spot {
            position,
            target,
            color,
            intensity: 30_000.0,
            range: Some(20.0),
            inner_cone_angle: 0.2,
            outer_cone_angle: 0.5,
            radius: 0.0,
            shadows: chance.bool().then(Shadows::default),
        },
        3 => Light::Disk { position, target, radius: 0.8, color, intensity: 10_000.0, range: None, shadows: None },
        _ => Light::Rect { position, target, width: 2.0, height: 0.5, color, intensity: 10_000.0, range: None, shadows: None },
    }
}

pub fn some_camera(chance: &mut Rng) -> Camera {
    let position = [2.0 * chance.f32() - 1.0, 1.0, 6.0 + 4.0 * chance.f32()];
    Camera { position, fov: 0.6 + 0.4 * chance.f32(), orthographic: chance.bool().then_some(5.0), ..EYE }
}

/// A material that bodies may wear already, or another.
pub fn material_to_wear(chance: &mut Rng, scene: &mut KeptScene, told: &mut Told) -> (MaterialId, Material) {
    if !told.materials.is_empty() && chance.u8(0..3) > 0 {
        return told.materials[chance.usize(..told.materials.len())].clone();
    }
    let material = some_material(chance);
    told.materials.push((one_material(scene, material.clone()), material));
    told.materials[told.materials.len() - 1].clone()
}

/// Mounts a body somewhere.
pub fn come(chance: &mut Rng, scene: &mut KeptScene, told: &mut Told, parent: Option<NodeId>) {
    let (id, material) = material_to_wear(chance, scene, told);
    let look = Look { mesh: some_mesh(chance), material, instances: some_instances(chance) };
    let body = Body { mesh: look.mesh.clone(), material: id, instances: look.instances.clone() };
    let node = scene.mount(parent, vec![Thing::Body(body)]).unwrap()[0];
    told.mounted(parent, node, thing(look));
    let _ = told.wears.insert(node, id);
    move_somewhere(chance, scene, told, node);
}

/// Does one thing to a scene, and to what was told of it.
pub fn happen(chance: &mut Rng, scene: &mut KeptScene, told: &mut Told) {
    let mut nodes: Vec<NodeId> = told.things.keys().copied().collect();
    nodes.sort();
    let groups: Vec<Option<NodeId>> = std::iter::once(None)
        .chain(nodes.iter().copied().filter(|node| is_group(&told.things[node].2)).map(Some))
        .collect();
    let parent = groups[chance.usize(..groups.len())];
    let some = (!nodes.is_empty()).then(|| nodes[chance.usize(..nodes.len())]);
    match (chance.u8(0..24), some) {
        (0..=2, _) | (_, None) => come(chance, scene, told, parent),
        (3, _) => {
            let group = scene.mount(parent, vec![Thing::Group(Vec::new())]).unwrap()[0];
            told.mounted(parent, group, Said::Group(Vec::new()));
            come(chance, scene, told, Some(group));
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
            let light = some_light(chance);
            let node = scene.mount(parent, vec![Thing::Light(light.clone())]).unwrap()[0];
            told.mounted(parent, node, Said::Light(light));
        }
        (7, _) => {
            let camera = some_camera(chance);
            let node = scene.mount(parent, vec![Thing::Camera(camera.clone())]).unwrap()[0];
            told.mounted(parent, node, Said::Camera(camera));
            scene.look_through(Some(node)).unwrap();
            told.through = Some(node);
        }
        (14..=16, _) if !told.materials.is_empty() => {
            let place = chance.usize(..told.materials.len());
            let (id, material) = (told.materials[place].0, some_material(chance));
            assert_eq!(scene.set_materials(vec![(id, material.clone())]).unwrap(), []);
            told.materials[place].1 = material.clone();
            let wearing: Vec<NodeId> = told.wears.iter().filter(|(_, worn)| **worn == id).map(|(node, _)| *node).collect();
            for node in wearing {
                told.look(node).material = material.clone();
            }
        }
        (17, _) if !told.materials.is_empty() => {
            let (id, material) = told.materials.swap_remove(chance.usize(..told.materials.len()));
            scene.release_materials(&[id]).unwrap();
            assert_eq!(scene.set_materials(vec![(id, material)]).unwrap(), [id]);
        }
        (21.., Some(node)) if matches!(told.things[&node].2, Said::Group(_) | Said::Body(_)) => {
            let said = [(); 2].map(|()| [None, Some(false), Some(true)][chance.usize(..3)]);
            assert_eq!(scene.set(shading(node, said).to_vec()).unwrap(), []);
            let _ = told.shades.insert(node, said);
        }
        (18.., Some(node)) if !matches!(told.things[&node].2, Said::Camera(_)) => {
            let visible = !told.hidden.insert(node) && told.hidden.remove(&node);
            assert_eq!(scene.set(vec![(node, Property::Visible(visible))]).unwrap(), []);
        }
        (11 | 12, Some(node)) if told.wears.contains_key(&node) => {
            let (id, material) = material_to_wear(chance, scene, told);
            assert_eq!(scene.set(vec![(node, Property::Material(id))]).unwrap(), []);
            told.look(node).material = material;
            let _ = told.wears.insert(node, id);
        }
        (kind, Some(node)) => {
            let property = match &mut told.things.get_mut(&node).unwrap().2 {
                Said::Group(_) => return move_somewhere(chance, scene, told, node),
                Said::Light(light) => {
                    *light = some_light(chance);
                    Property::Light(light.clone())
                }
                Said::Camera(camera) => {
                    *camera = some_camera(chance);
                    Property::Camera(camera.clone())
                }
                Said::Body(body) => match kind {
                    8 | 9 => return move_somewhere(chance, scene, told, node),
                    10 => {
                        body.mesh = some_mesh(chance);
                        Property::Mesh(body.mesh.clone())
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
