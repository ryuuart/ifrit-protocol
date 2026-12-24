//! A scene told to the renderer: its camera, lights and objects made into
//! the renderer's entities, meshes and materials, with only what changed
//! since the scene before it made again.

use std::collections::HashMap;

use bevy::asset::RenderAssetUsages;
use bevy::camera::{ClearColorConfig, Exposure, Hdr, ScalingMode};
use bevy::core_pipeline::tonemapping::Tonemapping;
use bevy::light::TransmittedShadowReceiver;
use bevy::light::cluster::{ClusterConfig, ClusterFarZMode, ClusterZConfig};
use bevy::mesh::{Indices, PrimitiveTopology, VertexAttributeValues};
use bevy::post_process::bloom::Bloom;
use bevy::pbr::{ScreenSpaceTransmission, ScreenSpaceTransmissionQuality};
use bevy::prelude::*;
use sigil_core::{Error, Result};

use super::World;
use super::bodies::{Bodies, Body};
use super::finish::Finish;
use super::lights::{ENDLESS, spawn_light};
use super::materials::{build_material, oriented, turned};
use super::shadows;
use super::turns::Turns;
use crate::scene::{self, Alpha, Light, Scene, Tonemap};

mod refusals;

use refusals::{check_depth, check_light, check_material, check_mesh};

pub(super) struct Placed {
    entity: Entity,
    pub(super) described: scene::Object,
    mesh: Handle<Mesh>,
    material: Handle<Finish>,
    /// How far the object reaches from its own origin, before it is scaled.
    pub(super) radius: f32,
    /// The bodies the object is drawn as, where it is drawn at many places.
    bodies: Option<Bodies>,
}

impl Placed {
    /// Every material the object is drawn in.
    pub(super) fn materials(&self) -> impl Iterator<Item = &Handle<Finish>> {
        std::iter::once(&self.material).chain(self.bodies.iter().flat_map(Bodies::materials))
    }

    /// Every entity the object is drawn as.
    fn drawn(&self) -> &[Entity] {
        self.bodies.as_ref().map_or(std::slice::from_ref(&self.entity), Bodies::entities)
    }
}

impl World {
    /// Makes the renderer's entities match a scene, changing only what
    /// differs from the scene before it.
    pub(super) fn describe(&mut self, scene: &Scene) -> Result<()> {
        // A scene is refused whole, before anything of it is shown.
        let mut keys = std::collections::HashSet::with_capacity(scene.objects.len());
        for object in &scene.objects {
            if !keys.insert(object.key.as_str()) {
                return Err(Error::new(format!("two objects in the scene are keyed '{}'", object.key)));
            }
            for name in object.material.textures() {
                if !self.textures.contains_key(name) {
                    return Err(Error::new(format!(
                        "the object '{}' is textured with '{name}', which has been given no pixels",
                        object.key
                    )));
                }
            }
            check_material(&object.material, &object.key)?;
            // A mesh the object was placed with was checked when it was.
            if self.objects.get(&object.key).is_none_or(|placed| placed.described.mesh != object.mesh) {
                check_mesh(&object.mesh, &object.key)?;
            }
        }
        if let Some(environment) = &scene.environment
            && !self.textures.contains_key(&environment.texture)
        {
            return Err(Error::new(format!(
                "the scene's environment is the texture '{}', which has been given no pixels",
                environment.texture
            )));
        }
        if !(scene.exposure > 0.0 && scene.exposure.is_finite()) {
            return Err(Error::new(format!("a scene's exposure is more than 0, not {}", scene.exposure)));
        }
        check_depth(&scene.camera)?;
        for (index, light) in scene.lights.iter().enumerate() {
            check_light(light, index + 1)?;
        }
        let before = self.described.as_ref();
        let world = self.apps.main.world_mut();

        if before.map(|before| (&before.camera, &before.background, before.exposure, &before.bloom, before.tonemap))
            != Some((&scene.camera, &scene.background, scene.exposure, &scene.bloom, scene.tonemap))
        {
            let camera = &scene.camera;
            let transform = Transform::from_translation(Vec3::from(camera.position))
                .looking_at(Vec3::from(camera.target), Vec3::from(camera.up));
            let projection = match camera.orthographic {
                Some(height) => Projection::Orthographic(OrthographicProjection {
                    near: camera.near,
                    far: camera.far,
                    scaling_mode: ScalingMode::FixedVertical { viewport_height: height },
                    ..OrthographicProjection::default_3d()
                }),
                None => Projection::Perspective(PerspectiveProjection {
                    fov: camera.fov,
                    near: camera.near,
                    far: camera.far,
                    ..default()
                }),
            };
            let tonemapping = match scene.tonemap {
                Tonemap::None => Tonemapping::None,
                Tonemap::Reinhard => Tonemapping::Reinhard,
                Tonemap::ReinhardLuminance => Tonemapping::ReinhardLuminance,
                Tonemap::Aces => Tonemapping::AcesFitted,
                Tonemap::AgX => Tonemapping::AgX,
                Tonemap::Tony => Tonemapping::TonyMcMapface,
                Tonemap::Neutral => Tonemapping::KhronosPbrNeutral,
            };
            let mut entity = world.entity_mut(self.camera);
            // The renderer counts exposure in stops, each half the light.
            let exposure = Exposure {
                ev100: Exposure::default().ev100 - scene.exposure.log2(),
            };
            entity.insert((transform, projection, tonemapping, exposure));
            entity.get_mut::<Camera>().expect("the camera entity has a camera").clear_color =
                ClearColorConfig::Custom(color(scene.background));
            // A bloom spreads light that is brighter than white, so the frame
            // keeps such light until the bloom is over, and the tone curve is
            // drawn over all of it. With no bloom each surface is brought into
            // range as it is drawn, and what is not lit keeps its colour.
            match scene.bloom {
                Some(intensity) => {
                    let bloom = Bloom {
                        intensity,
                        ..Bloom::NATURAL
                    };
                    entity.insert((bloom, Hdr));
                }
                None => {
                    entity.remove::<(Bloom, Hdr)>();
                }
            }
        }

        if before.map(|before| (&before.ambient, &before.environment)) != Some((&scene.ambient, &scene.environment)) {
            let light = self.surroundings.light(&self.queue, &scene.ambient);
            world.entity_mut(self.camera).insert(light);
        }

        let rectangles = has_rectangles(&scene.lights);
        let relit = rectangles != has_rectangles(&self.lit);
        if self.lit != scene.lights {
            for entity in self.lights.drain(..) {
                world.despawn(entity);
            }
            for light in &scene.lights {
                self.lights.push(spawn_light(world, light));
            }
            self.lit = scene.lights.clone();
        }

        let anew = std::mem::take(&mut self.anew);
        let mut kept = HashMap::with_capacity(scene.objects.len());
        for object in &scene.objects {
            let reworn = relit || object.material.textures().any(|name| anew.contains(name));
            let transform = Transform {
                translation: Vec3::from(object.translation),
                rotation: Quat::from_array(object.rotation).normalize(),
                scale: Vec3::from(object.scale),
            };
            // An object drawn at many places has no body of its own, so one
            // that comes to be is made anew.
            let before = match self.objects.remove(&object.key) {
                Some(placed) if placed.bodies.is_some() != object.instances.is_some() => {
                    world.despawn(placed.entity);
                    None
                }
                before => before,
            };
            let mut placed = match before {
                Some(placed) => {
                    if placed.described.mesh != object.mesh
                        || oriented(&placed.described.material) != oriented(&object.material)
                        || turned(&placed.described.material) != turned(&object.material)
                    {
                        let mesh = build_mesh(&object.mesh, &object.material);
                        let _ = world.resource_mut::<Assets<Mesh>>().insert(placed.mesh.id(), mesh);
                    }
                    if reworn || placed.described.material != object.material {
                        let material = build_material(&object.material, &self.textures, rectangles);
                        let _ = world
                            .resource_mut::<Assets<Finish>>()
                            .insert(placed.material.id(), material);
                    }
                    world.entity_mut(placed.entity).insert(transform);
                    if placed.bodies.is_none() {
                        shade_from_behind(world, placed.entity, &object.material);
                    }
                    placed
                }
                None => {
                    let mesh = build_mesh(&object.mesh, &object.material);
                    let mesh = world.resource_mut::<Assets<Mesh>>().add(mesh);
                    let material = world
                        .resource_mut::<Assets<Finish>>()
                        .add(build_material(&object.material, &self.textures, rectangles));
                    let entity = if object.instances.is_some() {
                        world.spawn((transform, Visibility::default())).id()
                    } else {
                        let body = (Mesh3d(mesh.clone()), MeshMaterial3d(material.clone()), transform);
                        let entity = world.spawn(body).id();
                        shade_from_behind(world, entity, &object.material);
                        entity
                    };
                    Placed {
                        entity,
                        described: scene::Object {
                            instances: None,
                            ..object.clone()
                        },
                        mesh,
                        material,
                        radius: shadows::radius(object),
                        bodies: object.instances.is_some().then(Bodies::default),
                    }
                }
            };
            if placed.described.mesh != object.mesh || placed.described.instances != object.instances {
                placed.radius = shadows::radius(object);
            }
            if let (Some(bodies), Some(instances)) = (&mut placed.bodies, &object.instances) {
                let body = Body {
                    object: placed.entity,
                    mesh: &placed.mesh,
                    material: &placed.material,
                    described: &object.material,
                    textures: &self.textures,
                    rectangles,
                };
                if reworn || placed.described.material != object.material {
                    bodies.repaint(world, &body);
                }
                if placed.described.instances.as_ref() != Some(instances) {
                    bodies.place(world, instances, &body);
                }
            }
            placed.described = object.clone();
            kept.insert(object.key.clone(), placed);
        }
        for (_, gone) in self.objects.drain() {
            world.despawn(gone.entity);
        }
        self.objects = kept;
        let sheer = scene.objects.iter().filter(|object| {
            let material = &object.material;
            seen_through(material) || material.alpha == Alpha::Blend
        });
        let turns = sheer.flat_map(|object| self.objects[&object.key].drawn()).copied().collect();
        world.insert_resource(Turns(turns));
        let depth = shadows::Depth::of(&scene.camera, self.objects.values());
        let far = depth.deepest.max(scene.camera.far);
        let mut camera = world.entity_mut(self.camera);
        camera.insert(lit_parts(far));
        let steps = glasses(&scene.objects).min(LAYERS);
        if steps != camera.get::<ScreenSpaceTransmission>().map_or(0, |through| through.steps) {
            if steps == 0 {
                camera.remove::<ScreenSpaceTransmission>();
            } else {
                let quality = ScreenSpaceTransmissionQuality::High;
                camera.insert(ScreenSpaceTransmission { steps, quality });
            }
        }
        // With a perspective this cuts nothing off, and leaves out the lights
        // whose reach begins beyond it.
        if let Some(mut projection) = camera.get_mut::<Projection>()
            && let Projection::Perspective(perspective) = &mut *projection
        {
            perspective.far = far;
        }
        if scene.lights.iter().any(|light| matches!(light, Light::Directional { shadows: true, .. })) {
            let cascades = depth.cascades();
            for (entity, light) in self.lights.iter().zip(&scene.lights) {
                if matches!(light, Light::Directional { .. }) {
                    world.entity_mut(*entity).insert(cascades.clone());
                }
            }
        }
        self.described = Some(scene.clone());
        Ok(())
    }
}

/// How many times at most the frame is copied for what is seen through a
/// surface. Bodies seen through are drawn from the farthest to the nearest,
/// and those drawn from one copy are not seen through each other.
const LAYERS: usize = 4;

/// How many bodies of a scene the frame behind them is seen through.
fn glasses(objects: &[scene::Object]) -> usize {
    let bodies = |object: &scene::Object| object.instances.as_ref().map_or(1, |instances| instances.places().len());
    objects.iter().filter(|object| seen_through(&object.material)).map(bodies).sum()
}

/// Whether the frame behind a surface is seen through it.
fn seen_through(material: &scene::Material) -> bool {
    !material.unlit && material.transmission.as_ref().is_some_and(|transmission| transmission.factor > 0.0)
}

fn has_rectangles(lights: &[Light]) -> bool {
    lights.iter().any(|light| matches!(light, Light::Rect { .. }))
}

/// Has the light that comes through a body from behind blocked by what
/// stands in its way, where the body's material lets such light through.
pub(super) fn shade_from_behind(world: &mut bevy::ecs::world::World, body: Entity, material: &scene::Material) {
    let through = material.transmission.as_ref().is_some_and(|transmission| transmission.diffuse > 0.0);
    let mut body = world.entity_mut(body);
    if through != body.contains::<TransmittedShadowReceiver>() {
        if through {
            body.insert(TransmittedShadowReceiver);
        } else {
            body.remove::<TransmittedShadowReceiver>();
        }
    }
}

pub(super) fn color(color: sigil_core::Color) -> Color {
    Color::srgba(color.r, color.g, color.b, color.a)
}

/// The parts of a view that are each lit by the lights that reach them, as
/// many as the renderer makes of its own accord. They lie as deep as the
/// view and the scene do, and not as deep as the lights of the frame before
/// reached.
fn lit_parts(far: f32) -> ClusterConfig {
    let far = far.min(ENDLESS);
    ClusterConfig::FixedZ {
        total: 4096,
        z_slices: 24,
        z_config: ClusterZConfig {
            first_slice_depth: far / 200.0,
            far_z_mode: ClusterFarZMode::Constant(far),
        },
        dynamic_resizing: true,
    }
}

/// The mesh the renderer draws. A surface in relief, and one whose shine is
/// drawn out along it, need to know which way its texture runs across it at
/// every point, which is worked out here from the mesh's texture coordinates.
fn build_mesh(mesh: &scene::Mesh, material: &scene::Material) -> Mesh {
    let built = unoriented(mesh);
    if !oriented(material) {
        return built;
    }
    // A mesh whose texture coordinates give no direction is drawn smooth.
    let Ok(mut oriented) = built.clone().with_generated_tangents() else { return built };
    if turned(material) {
        lay_down(&mut oriented);
    }
    oriented
}

/// Gives every point whose texture runs across the surface no way at all a
/// way along the surface: a shine is drawn out along one, whichever it is.
fn lay_down(mesh: &mut Mesh) {
    let Some(VertexAttributeValues::Float32x3(normals)) = mesh.attribute(Mesh::ATTRIBUTE_NORMAL) else { return };
    let normals = normals.clone();
    let Some(VertexAttributeValues::Float32x4(tangents)) = mesh.attribute_mut(Mesh::ATTRIBUTE_TANGENT) else { return };
    for (tangent, normal) in tangents.iter_mut().zip(normals) {
        let normal = Vec3::from(normal).normalize_or(Vec3::Z);
        let [x, y, z, side] = *tangent;
        if Vec3::new(x, y, z).cross(normal).length_squared() < 1.0e-6 {
            let [x, y, z] = normal.any_orthonormal_vector().to_array();
            *tangent = [x, y, z, if side < 0.0 { -1.0 } else { 1.0 }];
        }
    }
}

fn unoriented(mesh: &scene::Mesh) -> Mesh {
    match mesh {
        scene::Mesh::Rectangle { width, height } => Rectangle::new(*width, *height).into(),
        scene::Mesh::Box { size } => Cuboid::new(size[0], size[1], size[2]).into(),
        scene::Mesh::Sphere { radius } => Sphere::new(*radius).mesh().uv(64, 32),
        scene::Mesh::Cylinder { radius, height } => Cylinder::new(*radius, *height).mesh().resolution(64).build(),
        scene::Mesh::Torus { minor, major } => Torus::new(*major - *minor, *major + *minor).into(),
        scene::Mesh::Triangles {
            positions,
            normals,
            uvs,
            indices,
        } => Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::RENDER_WORLD)
            .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, positions.to_vec())
            .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, normals.to_vec())
            .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, uvs.to_vec())
            .with_inserted_indices(Indices::U32(indices.to_vec())),
    }
}
