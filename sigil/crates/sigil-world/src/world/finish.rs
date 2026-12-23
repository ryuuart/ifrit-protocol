//! The renderer's material with what it leaves out: a surface that is not
//! lit is not taken through the scene's tone curve either, and one may have
//! a sheen.

use bevy::asset::uuid_handle;
use bevy::mesh::MeshVertexBufferLayoutRef;
use bevy::pbr::{ExtendedMaterial, MaterialExtension, MaterialExtensionKey, MaterialExtensionPipeline};
use bevy::prelude::*;
use bevy::render::render_resource::{AsBindGroup, RenderPipelineDescriptor, ShaderType, SpecializedMeshPipelineError};
use bevy::shader::{Shader, ShaderDefVal};

use super::describe::color;

/// The material every object is drawn in.
pub(super) type Finish = ExtendedMaterial<StandardMaterial, Added>;

/// The shader of a surface that has more than the renderer's material.
const FRAGMENT: Handle<Shader> = uuid_handle!("2f0c8d0e-6a5b-4b0f-9b57-0d3f0a1c7e41");
const SHEEN: Handle<Shader> = uuid_handle!("b1d7a5c2-93fe-4c39-8a0a-5a6f6c2e9d18");

/// Tells the renderer of the material and of its shaders, which have to be
/// there before a surface is drawn that wants them.
pub(super) struct Finishing;

impl Plugin for Finishing {
    fn build(&self, app: &mut App) {
        app.add_plugins(MaterialPlugin::<Finish>::default());
        let mut shaders = app.world_mut().resource_mut::<Assets<Shader>>();
        // A shader is imported by the path it is given here.
        for (handle, source, path) in [
            (FRAGMENT, include_str!("finish.wesl"), "embedded://sigil_world/world/finish.wesl"),
            (SHEEN, include_str!("sheen.wesl"), "embedded://sigil_world/world/sheen.wesl"),
        ] {
            shaders
                .insert(handle.id(), Shader::from_wesl(source, path))
                .expect("a handle that is a number of its own always has room");
        }
    }
}

/// What a surface has that the renderer's material leaves out.
///
/// The renderer draws the tone curve in the shader of each surface where the
/// frame has no bloom, and lit or not it draws it over all of them. Here a
/// surface is one or the other: what is lit is brought into range, and an
/// unlit one shows the colour it was given.
///
/// The renderer draws bodies of many materials together only where every
/// part of a material keeps its place in a table, so what the shader is
/// given is in one, at numbers the renderer's own material does not use.
#[derive(Asset, TypePath, AsBindGroup, Clone, Debug)]
#[bind_group_data(Kind)]
#[data(50, Given, binding_array(101))]
#[bindless(index_table(range(50..51), binding(100)))]
pub(super) struct Added {
    lit: bool,
    /// A sheen that shows: linear red, green and blue, and how rough it is.
    sheen: Option<Vec4>,
}

/// What the shader is given of a material.
#[derive(Clone, Default, ShaderType)]
struct Given {
    sheen: Vec4,
}

impl From<&Added> for Given {
    fn from(added: &Added) -> Self {
        Self {
            sheen: added.sheen.unwrap_or_default(),
        }
    }
}

/// The renderer's material `base` with what a `material` asks for that it
/// leaves out.
pub(super) fn finish(base: StandardMaterial, material: &crate::scene::Material) -> Finish {
    let sheen = material.sheen.and_then(|sheen| {
        let tint = color(sheen.color).to_linear().to_vec3();
        // Light is what makes a sheen, and a black one sends none back.
        (!material.unlit && tint.max_element() > 0.0).then(|| tint.extend(sheen.roughness))
    });
    Finish {
        base,
        extension: Added {
            lit: !material.unlit,
            sheen,
        },
    }
}

/// What tells the pipelines of materials apart.
#[derive(Clone, Copy, Debug, Hash, PartialEq, Eq)]
pub(super) struct Kind {
    lit: bool,
    sheen: bool,
}

impl From<&Added> for Kind {
    fn from(added: &Added) -> Self {
        Self {
            lit: added.lit,
            sheen: added.sheen.is_some(),
        }
    }
}

impl MaterialExtension for Added {
    fn specialize(
        _: &MaterialExtensionPipeline,
        descriptor: &mut RenderPipelineDescriptor,
        _: &MeshVertexBufferLayoutRef,
        key: MaterialExtensionKey<Self>,
    ) -> Result<(), SpecializedMeshPipelineError> {
        let kind = key.bind_group_data;
        let Some(fragment) = &mut descriptor.fragment else {
            return Ok(());
        };
        // The passes that find depths and shadows come this way too, and are
        // of a surface's shape and not its light.
        if fragment.shader_defs.contains(&ShaderDefVal::from("PREPASS_PIPELINE")) {
            return Ok(());
        }
        if !kind.lit {
            fragment.shader_defs.retain(|define| *define != "TONEMAP_IN_SHADER".into());
        }
        // Every other surface keeps the renderer's own shader, and costs what
        // it would with nothing added.
        if kind.sheen {
            fragment.shader = FRAGMENT;
            fragment.shader_defs.push("SHEEN".into());
        }
        Ok(())
    }
}
