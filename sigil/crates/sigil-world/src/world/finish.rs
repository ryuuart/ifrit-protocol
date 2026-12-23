//! The renderer's material with what it leaves out: a surface that is not
//! lit is not taken through the scene's tone curve either.

use bevy::mesh::MeshVertexBufferLayoutRef;
use bevy::pbr::{ExtendedMaterial, MaterialExtension, MaterialExtensionKey, MaterialExtensionPipeline};
use bevy::prelude::*;
use bevy::render::render_resource::{AsBindGroup, RenderPipelineDescriptor, SpecializedMeshPipelineError};

/// The material every object is drawn in.
pub(super) type Finish = ExtendedMaterial<StandardMaterial, Curve>;

/// Whether a surface's colour is brought into range by the tone curve.
///
/// The renderer draws the curve in the shader of each surface where the
/// frame has no bloom, and lit or not it draws it over all of them. Here a
/// surface is one or the other: what is lit is brought into range, and an
/// unlit one shows the colour it was given.
///
/// It gives the shader nothing. The renderer draws bodies of many
/// materials together only where every part of a material keeps its place
/// in a table, so this one has a place in one, at numbers the renderer's
/// own material does not use.
#[derive(Asset, TypePath, AsBindGroup, Clone, Debug)]
#[bind_group_data(Drawn)]
#[bindless(index_table(range(50..51), binding(100)))]
pub(super) struct Curve {
    pub(super) drawn: bool,
}

/// The renderer's material `base` with what a `material` asks for that it
/// leaves out.
pub(super) fn finish(base: StandardMaterial, material: &crate::scene::Material) -> Finish {
    Finish {
        base,
        extension: Curve { drawn: !material.unlit },
    }
}

/// What tells the pipelines of the two apart.
#[derive(Clone, Copy, Debug, Hash, PartialEq, Eq)]
pub(super) struct Drawn(bool);

impl From<&Curve> for Drawn {
    fn from(curve: &Curve) -> Self {
        Self(curve.drawn)
    }
}

impl MaterialExtension for Curve {
    fn specialize(
        _: &MaterialExtensionPipeline,
        descriptor: &mut RenderPipelineDescriptor,
        _: &MeshVertexBufferLayoutRef,
        key: MaterialExtensionKey<Self>,
    ) -> Result<(), SpecializedMeshPipelineError> {
        if let (false, Some(fragment)) = (key.bind_group_data.0, &mut descriptor.fragment) {
            fragment.shader_defs.retain(|define| *define != "TONEMAP_IN_SHADER".into());
        }
        Ok(())
    }
}
