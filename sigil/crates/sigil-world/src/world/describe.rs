//! A scene told to the renderer: its camera, lights and objects made into
//! the renderer's entities, meshes and materials, with only what changed
//! since the scene before it made again.

use std::collections::HashMap;

use bevy::asset::RenderAssetUsages;
use bevy::camera::{ClearColorConfig, Exposure, Hdr, ScalingMode};
use bevy::core_pipeline::tonemapping::Tonemapping;
use bevy::light::cluster::{ClusterConfig, ClusterFarZMode, ClusterZConfig};
use bevy::mesh::{Indices, PrimitiveTopology};
use bevy::post_process::bloom::Bloom;
use bevy::prelude::*;
use sigil_core::{Error, Result};

use super::World;
use super::bodies::{Bodies, Body};
use super::finish::{Curve, Finish};
use super::shadows;
use super::textures::Worn;
use crate::scene::{self, Alpha, Light, Scene, Tonemap};

/// How far a light with no range of its own is told to reach. The renderer
/// takes some light off all the way to where it ends, which this is far
/// enough away for no scene to show.
const ENDLESS: f32 = 1.0e7;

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
            // A mesh the object was placed with was checked when it was.
            if self.objects.get(&object.key).is_none_or(|placed| placed.described.mesh != object.mesh) {
                check_mesh(&object.mesh, &object.key)?;
            }
        }
        if !(scene.exposure > 0.0 && scene.exposure.is_finite()) {
            return Err(Error::new(format!("a scene's exposure is more than 0, not {}", scene.exposure)));
        }
        check_depth(&scene.camera)?;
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

        if before.map(|before| &before.ambient) != Some(&scene.ambient) {
            let light = self.surroundings.light(&self.queue, &scene.ambient);
            world.entity_mut(self.camera).insert(light);
        }

        if self.lit != scene.lights {
            for entity in self.lights.drain(..) {
                world.despawn(entity);
            }
            for light in &scene.lights {
                self.lights.push(spawn_light(world, light));
            }
            self.lit = scene.lights.clone();
        }

        let mut kept = HashMap::with_capacity(scene.objects.len());
        for object in &scene.objects {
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
                    let relief = object.material.normal_texture.is_some();
                    if placed.described.mesh != object.mesh
                        || placed.described.material.normal_texture.is_some() != relief
                    {
                        let mesh = build_mesh(&object.mesh, relief);
                        let _ = world.resource_mut::<Assets<Mesh>>().insert(placed.mesh.id(), mesh);
                    }
                    if placed.described.material != object.material {
                        let material = build_material(&object.material, &self.textures);
                        let _ = world
                            .resource_mut::<Assets<Finish>>()
                            .insert(placed.material.id(), material);
                    }
                    world.entity_mut(placed.entity).insert(transform);
                    placed
                }
                None => {
                    let mesh = build_mesh(&object.mesh, object.material.normal_texture.is_some());
                    let mesh = world.resource_mut::<Assets<Mesh>>().add(mesh);
                    let material = world
                        .resource_mut::<Assets<Finish>>()
                        .add(build_material(&object.material, &self.textures));
                    let entity = if object.instances.is_some() {
                        world.spawn((transform, Visibility::default())).id()
                    } else {
                        world
                            .spawn((Mesh3d(mesh.clone()), MeshMaterial3d(material.clone()), transform))
                            .id()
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
                };
                if placed.described.material != object.material {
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
        let depth = shadows::Depth::of(&scene.camera, self.objects.values());
        let far = depth.deepest.max(scene.camera.far);
        let mut camera = world.entity_mut(self.camera);
        camera.insert(lit_parts(far));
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

pub(super) fn color(color: sigil_core::Color) -> Color {
    Color::srgba(color.r, color.g, color.b, color.a)
}

fn spawn_light(world: &mut bevy::ecs::world::World, light: &Light) -> Entity {
    match light {
        Light::Directional {
            direction,
            color: tint,
            illuminance,
            shadows: casts,
        } => world
            .spawn((
                DirectionalLight {
                    color: color(*tint),
                    illuminance: *illuminance,
                    shadow_maps_enabled: *casts,
                    shadow_normal_bias: shadows::LIFT,
                    shadow_depth_bias: shadows::NUDGE,
                    ..default()
                },
                Transform::IDENTITY.looking_to(Vec3::from(*direction), up_for(Vec3::from(*direction))),
            ))
            .id(),
        Light::Point {
            position,
            color: tint,
            intensity,
            range,
            shadows: casts,
        } => world
            .spawn((
                PointLight {
                    color: color(*tint),
                    intensity: *intensity,
                    range: range.unwrap_or(ENDLESS),
                    shadow_maps_enabled: *casts,
                    shadow_normal_bias: shadows::LIFT,
                    shadow_depth_bias: shadows::NUDGE,
                    shadow_map_near_z: shadows::NEAREST,
                    ..default()
                },
                Transform::from_translation(Vec3::from(*position)),
            ))
            .id(),
        Light::Spot {
            position,
            target,
            color: tint,
            intensity,
            range,
            inner_cone_angle,
            outer_cone_angle,
            shadows: casts,
        } => {
            let toward = Vec3::from(*target) - Vec3::from(*position);
            world
                .spawn((
                    SpotLight {
                        color: color(*tint),
                        intensity: *intensity,
                        range: range.unwrap_or(ENDLESS),
                        outer_angle: *outer_cone_angle,
                        inner_angle: *inner_cone_angle,
                        shadow_maps_enabled: *casts,
                        shadow_normal_bias: shadows::LIFT,
                        shadow_depth_bias: shadows::NUDGE,
                        shadow_map_near_z: shadows::NEAREST,
                        ..default()
                    },
                    Transform::from_translation(Vec3::from(*position)).looking_to(toward, up_for(toward)),
                ))
                .id()
        }
    }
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

/// Refuses a camera whose near and far do not hold a depth between them. One
/// with no perspective may see what is beside it and behind.
fn check_depth(camera: &scene::Camera) -> Result<()> {
    let scene::Camera { near, far, .. } = *camera;
    if !(far > 0.0 && far.is_finite()) {
        return Err(Error::new(format!("a camera's far is a finite number of more than 0, not {far}")));
    }
    if !(near.is_finite() && (near > 0.0 || camera.orthographic.is_some())) {
        return Err(Error::new(format!("a camera's near is a finite number of more than 0, not {near}")));
    }
    if near >= far {
        return Err(Error::new(format!("a camera's near is less than its far, and {near} is not less than {far}")));
    }
    Ok(())
}

/// An up direction that is never along `direction`, so that looking along
/// it is always defined.
fn up_for(direction: Vec3) -> Vec3 {
    if direction.normalize_or_zero().dot(Vec3::Y).abs() > 0.999 { Vec3::Z } else { Vec3::Y }
}

/// Refuses a mesh whose lists do not describe whole triangles.
fn check_mesh(mesh: &scene::Mesh, key: &str) -> Result<()> {
    let scene::Mesh::Triangles {
        positions,
        normals,
        uvs,
        indices,
    } = mesh
    else {
        return Ok(());
    };
    let count = positions.len();
    if normals.len() != count || uvs.len() != count {
        return Err(Error::new(format!(
            "the mesh of '{key}' has {count} positions, {} normals and {} texture coordinates: \
             there is one of each a point",
            normals.len(),
            uvs.len()
        )));
    }
    if indices.len() % 3 != 0 || indices.iter().any(|index| *index as usize >= count) {
        return Err(Error::new(format!(
            "the mesh of '{key}' has indices that are not whole triangles over its {count} points"
        )));
    }
    Ok(())
}

/// The mesh the renderer draws. A surface in relief needs to know which
/// way its texture runs across it at every point, which is worked out
/// here from the mesh's texture coordinates.
fn build_mesh(mesh: &scene::Mesh, relief: bool) -> Mesh {
    let built = unoriented(mesh);
    if !relief {
        return built;
    }
    // A mesh whose texture coordinates give no direction is drawn smooth.
    match built.clone().with_generated_tangents() {
        Ok(oriented) => oriented,
        Err(_) => built,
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

pub(super) fn build_material(material: &scene::Material, textures: &HashMap<String, Worn>) -> Finish {
    let texture = |name: &Option<String>| name.as_ref().and_then(|name| textures.get(name)).map(|worn| worn.handle.clone());
    // The renderer takes the light a surface gives off through the camera's
    // exposure; what it is given is what that leaves as stated at an
    // exposure of one.
    let [red, green, blue] = material.emissive.map(|part| part / Exposure::default().exposure());
    let base = StandardMaterial {
        base_color: color(material.color),
        base_color_texture: texture(&material.texture),
        emissive: LinearRgba::rgb(red, green, blue),
        emissive_exposure_weight: 1.0,
        emissive_texture: texture(&material.emissive_texture),
        metallic: material.metallic,
        perceptual_roughness: material.roughness,
        metallic_roughness_texture: texture(&material.surface_texture),
        normal_map_texture: texture(&material.normal_texture),
        unlit: material.unlit,
        double_sided: material.double_sided,
        cull_mode: if material.double_sided { None } else { Some(bevy::render::render_resource::Face::Back) },
        alpha_mode: match material.alpha {
            Alpha::Opaque => AlphaMode::Opaque,
            Alpha::Blend => AlphaMode::Blend,
            Alpha::Mask(threshold) => AlphaMode::Mask(threshold),
        },
        ..default()
    };
    Finish {
        base,
        extension: Curve { drawn: !material.unlit },
    }
}
