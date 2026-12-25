//! The surroundings of a scene seen where no object is.

use bevy::asset::{RenderAssetUsages, embedded_asset};
use bevy::camera::visibility::NoFrustumCulling;
use bevy::light::{NotShadowCaster, NotShadowReceiver};
use bevy::mesh::{MeshVertexBufferLayoutRef, PrimitiveTopology};
use bevy::pbr::{MaterialPipeline, MaterialPipelineKey};
use bevy::prelude::*;
use bevy::render::render_resource::{AsBindGroup, RenderPipelineDescriptor, SpecializedMeshPipelineError};
use bevy::shader::ShaderRef;

use crate::exchange::NUMBERS;
use crate::scene::Environment;

/// What the surroundings are drawn in: light, taken through the exposure of
/// the camera and the tone curve as the light of a surface is.
///
/// workaround: the renderer's own `Skybox` is not brought into range by the tone curve in
/// a frame with no bloom, where the curve is drawn in the shader of each
/// surface, so what is seen would not be what a mirror beside it shows. This
/// is one more surface, whose shader draws the curve where the others do.
#[derive(Asset, TypePath, AsBindGroup, Clone, Debug, PartialEq)]
pub(super) struct Seen {
    #[uniform(0)]
    turn: Vec2,
    #[uniform(0)]
    brightness: f32,
    #[texture(1, dimension = "cube")]
    #[sampler(2)]
    cube: Handle<Image>,
}

const SHADER: &str = "embedded://sigil_world/world/sky.wesl";

impl Material for Seen {
    fn vertex_shader() -> ShaderRef {
        SHADER.into()
    }

    fn fragment_shader() -> ShaderRef {
        SHADER.into()
    }

    fn enable_prepass() -> bool {
        false
    }

    fn enable_shadows() -> bool {
        false
    }

    fn specialize(
        _: &MaterialPipeline,
        descriptor: &mut RenderPipelineDescriptor,
        layout: &MeshVertexBufferLayoutRef,
        key: MaterialPipelineKey<Self>,
    ) -> Result<(), SpecializedMeshPipelineError> {
        descriptor.vertex.buffers = vec![layout.0.get_layout(&[Mesh::ATTRIBUTE_POSITION.at_shader_location(0)])?];
        descriptor.primitive.cull_mode = None;
        if key.mesh_key.target_format() == NUMBERS
            && let Some(fragment) = &mut descriptor.fragment
        {
            fragment.shader_defs.push("ENCODED".into());
        }
        // It hides nothing, not even what is as far off as it is.
        if let Some(depth) = &mut descriptor.depth_stencil {
            depth.depth_write_enabled = Some(false);
        }
        Ok(())
    }
}

/// Teaches the renderer to draw surroundings.
pub(super) struct SkyPlugin;

impl Plugin for SkyPlugin {
    fn build(&self, app: &mut App) {
        embedded_asset!(app, "sky.wesl");
        app.add_plugins(MaterialPlugin::<Seen>::default());
    }
}

/// The sheet the surroundings are seen on, there while they are shown.
pub(super) struct Sky {
    entity: Entity,
    material: Handle<Seen>,
    seen: Seen,
}

impl Sky {
    /// Shows `cube` as `environment` says to look at it.
    pub(super) fn new(world: &mut bevy::ecs::world::World, cube: &Handle<Image>, environment: &Environment) -> Self {
        // One triangle that holds the whole frame, in the frame's own
        // measures: what of it is outside the frame is cut off.
        let sheet = Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::RENDER_WORLD)
            .with_inserted_attribute(
                Mesh::ATTRIBUTE_POSITION,
                vec![[-1.0, -1.0, 0.0], [3.0, -1.0, 0.0], [-1.0, 3.0, 0.0]],
            );
        let sheet = world.resource_mut::<Assets<Mesh>>().add(sheet);
        let seen = seen(cube, environment);
        let material = world.resource_mut::<Assets<Seen>>().add(seen.clone());
        let entity = world
            .spawn((
                Mesh3d(sheet),
                MeshMaterial3d(material.clone()),
                NoFrustumCulling,
                NotShadowCaster,
                NotShadowReceiver,
            ))
            .id();
        Self { entity, material, seen }
    }

    /// Shows `cube` from now on, or shows it another way.
    pub(super) fn change(
        &mut self,
        world: &mut bevy::ecs::world::World,
        cube: &Handle<Image>,
        environment: &Environment,
    ) {
        let seen = seen(cube, environment);
        if self.seen != seen {
            let _ = world.resource_mut::<Assets<Seen>>().insert(self.material.id(), seen.clone());
            self.seen = seen;
        }
    }

    pub(super) fn remove(self, world: &mut bevy::ecs::world::World) {
        world.despawn(self.entity);
    }
}

fn seen(cube: &Handle<Image>, environment: &Environment) -> Seen {
    Seen {
        turn: Vec2::from_angle(environment.rotation),
        brightness: environment.brightness,
        cube: cube.clone(),
    }
}
