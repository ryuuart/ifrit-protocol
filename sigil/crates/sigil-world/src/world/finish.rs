//! The renderer's material with what it leaves out: a surface that is not
//! lit is not taken through the scene's tone curve either, one that is may
//! have a sheen or a thin film, its layers can be drawn, what is seen through one keeps its colour, a body can
//! have a colour of its own, and a frame that holds encoded colour is given it.

use bevy::asset::uuid_handle;
use bevy::mesh::MeshVertexBufferLayoutRef;
use bevy::pbr::{ExtendedMaterial, MaterialExtension, MaterialExtensionKey, MaterialExtensionPipeline, MeshPipelineKey};
use bevy::prelude::*;
use bevy::render::render_resource::{AsBindGroup, FragmentState, RenderPipelineDescriptor, ShaderType, SpecializedMeshPipelineError};
use bevy::shader::{Shader, ShaderDefVal};

use super::view::color;
use crate::exchange::NUMBERS;

/// The material every object is drawn in.
pub(super) type Finish = ExtendedMaterial<StandardMaterial, Added>;

/// The shader of every surface that is lit.
const FRAGMENT: Handle<Shader> = uuid_handle!("2f0c8d0e-6a5b-4b0f-9b57-0d3f0a1c7e41");
/// The shader of what a surface puts into a shadow map.
const CAST: Handle<Shader> = uuid_handle!("81f4c2b7-3d6e-4a19-a05c-e97d2b46f813");
const LIT: Handle<Shader> = uuid_handle!("0a4bb1f6-52d7-4e0c-8a39-c6e2f7d1936b");
const RECTANGLE: Handle<Shader> = uuid_handle!("c47b6f10-2e9d-4a83-b5d1-8f3a6c0e9b27");
const SOFT: Handle<Shader> = uuid_handle!("5e8a1c94-7f23-4d06-96be-2b7c0f4d8a65");
/// The shader of a surface that is not lit.
const UNLIT: Handle<Shader> = uuid_handle!("e2a6d8f1-4b7c-4c25-8d90-3f5b1e7a9c64");
const COLORED: Handle<Shader> = uuid_handle!("97c3e5b0-1f8a-4d62-ae47-6b2d0c9f8315");
const FILM: Handle<Shader> = uuid_handle!("47e0b8d2-6a35-4c9f-8d11-0f52c7a9e6b4");
const LAYERS: Handle<Shader> = uuid_handle!("d9f27c06-5b8e-4e13-90c4-2a7d1b6f3e58");
const THROUGH: Handle<Shader> = uuid_handle!("6d3e9a47-0c1b-4f58-b2a6-71e48c5f90d3");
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
            (CAST, include_str!("cast.wesl"), "embedded://sigil_world/world/cast.wesl"),
            (UNLIT, include_str!("unlit.wesl"), "embedded://sigil_world/world/unlit.wesl"),
            (COLORED, include_str!("colored.wesl"), "embedded://sigil_world/world/colored.wesl"),
            (FILM, include_str!("film.wesl"), "embedded://sigil_world/world/film.wesl"),
            (LAYERS, include_str!("layers.wesl"), "embedded://sigil_world/world/layers.wesl"),
            (LIT, include_str!("lit.wesl"), "embedded://sigil_world/world/lit.wesl"),
            (RECTANGLE, include_str!("rectangle.wesl"), "embedded://sigil_world/world/rectangle.wesl"),
            (SHEEN, include_str!("sheen.wesl"), "embedded://sigil_world/world/sheen.wesl"),
            (SOFT, include_str!("soft.wesl"), "embedded://sigil_world/world/soft.wesl"),
            (THROUGH, include_str!("through.wesl"), "embedded://sigil_world/world/through.wesl"),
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
#[bindless(index_table(range(50..56), binding(100)))]
pub(super) struct Added {
    lit: bool,
    /// How much there is of a clear coat, how rough it is and how much light the
    /// surface lets through, at every point. Its sampler reads all four of
    /// these, so where no amounts are drawn it is another of them.
    #[texture(51)]
    #[sampler(52)]
    amounts: Option<Handle<Image>>,
    /// Whether that one is of amounts.
    weighed: bool,
    /// Which way a clear coat faces at every point.
    #[texture(53)]
    coat_facing: Option<Handle<Image>>,
    /// The colour of a sheen at every point.
    #[texture(54)]
    sheen_colors: Option<Handle<Image>>,
    /// How much of a thin film there is and how thick it is at every point.
    #[texture(55)]
    film_drawn: Option<Handle<Image>>,
    /// A sheen that shows: linear red, green and blue, and how rough it is.
    sheen: Option<Vec4>,
    /// A thin film that shows: how much of one there is, its index of refraction, and how thick it is in nanometres.
    film: Option<Vec3>,
    /// How far glass that bends what is seen through it splits its colours.
    dispersion: f32,
    /// Whether the frame behind the surface is seen through it.
    through: bool,
    /// Whether each body has a colour of its own, which is its mesh tag, in
    /// place of the material's.
    colored: bool,
}

/// What the shader is given of a material.
#[derive(Clone, Default, ShaderType)]
struct Given {
    sheen: Vec4,
    film: Vec4,
}

impl From<&Added> for Given {
    fn from(added: &Added) -> Self {
        Self {
            sheen: added.sheen.unwrap_or_default(),
            film: added.film.unwrap_or_default().extend(added.dispersion),
        }
    }
}

/// The renderer's material `base` with what a `material` asks for that it
/// leaves out, for bodies in its colour or, `colored`, each in one of its own.
/// The colour of `base` is then white. `texture` finds a texture by its name.
///
/// The renderer's material has the maps of a clear coat and of what is let
/// through itself. With them it has more textures and samplers than a device
/// whose tables hold 1024 of the two together takes in one, as those of an M1
/// and an M2 are: its part is then bound outside the table and this one in it,
/// which the device refuses. A table of its own has room for these.
pub(super) fn finish(
    base: StandardMaterial,
    material: &crate::scene::Material,
    texture: impl Fn(&Option<String>) -> Option<Handle<Image>>,
    colored: bool,
) -> Finish {
    let coated = !material.unlit && base.clearcoat > 0.0;
    let through = base.specular_transmission > 0.0;
    let sheen = material.sheen.and_then(|sheen| {
        let tint = color(sheen.color).to_linear().to_vec3();
        // Light is what makes a sheen, and a black one sends none back.
        (!material.unlit && tint.max_element() > 0.0).then(|| tint.extend(sheen.roughness))
    });
    let amounts = texture(&material.layer_texture).filter(|_| coated || through);
    let coat_facing = texture(&material.clearcoat_normal_texture).filter(|_| coated);
    let sheen_colors = texture(&material.sheen_texture).filter(|_| sheen.is_some());
    let film = material.iridescence.filter(|film| !material.unlit && film.factor > 0.0);
    let film_drawn = texture(&material.iridescence_texture).filter(|_| film.is_some());
    let glass = material.transmission.as_ref().filter(|glass| through && glass.thickness > 0.0);
    let extension = Added {
        lit: !material.unlit,
        weighed: amounts.is_some(),
        amounts: amounts.or(coat_facing.clone()).or(sheen_colors.clone()).or(film_drawn.clone()),
        coat_facing,
        sheen_colors,
        film_drawn,
        sheen,
        film: film.map(|film| Vec3::new(film.factor, film.ior, film.thickness)),
        dispersion: glass.map_or(0.0, |glass| glass.dispersion),
        through,
        colored,
    };
    Finish { base, extension }
}

/// What tells the pipelines of materials apart.
#[derive(Clone, Copy, Debug, Hash, PartialEq, Eq)]
pub(super) struct Kind {
    lit: bool,
    weighed: bool,
    coat_facing: bool,
    sheen_colors: bool,
    film_drawn: bool,
    sheen: bool,
    film: bool,
    dispersed: bool,
    through: bool,
    colored: bool,
}

impl From<&Added> for Kind {
    fn from(added: &Added) -> Self {
        Self {
            lit: added.lit,
            weighed: added.weighed,
            coat_facing: added.coat_facing.is_some(),
            sheen_colors: added.sheen_colors.is_some(),
            film_drawn: added.film_drawn.is_some(),
            sheen: added.sheen.is_some(),
            film: added.film.is_some(),
            dispersed: added.dispersion > 0.0,
            through: added.through,
            colored: added.colored,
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
        // The passes that find shadows, and how deep the scene is behind
        // glass, come this way too, and are of a surface's shape and not its
        // light. The renderer has no shader of
        // fragments there for a surface with no holes.
        if descriptor.vertex.shader_defs.contains(&ShaderDefVal::from("PREPASS_PIPELINE")) {
            let shader_defs = descriptor.vertex.shader_defs.clone();
            let cast = descriptor.fragment.get_or_insert_with(|| FragmentState { shader_defs, ..default() });
            cast.shader = CAST;
            if kind.colored {
                cast.shader_defs.push("COLORED".into());
            }
            return Ok(());
        }
        let Some(fragment) = &mut descriptor.fragment else {
            return Ok(());
        };
        let defines = &mut fragment.shader_defs;
        // What the renderer calls this filter is here a scene with soft
        // shadows, whose others are filtered as in one without.
        if key.mesh_key.intersection(MeshPipelineKey::SHADOW_FILTER_METHOD_RESERVED_BITS)
            == MeshPipelineKey::SHADOW_FILTER_METHOD_TEMPORAL
        {
            let told = ShaderDefVal::from("SHADOW_FILTER_METHOD_TEMPORAL");
            defines.retain(|define| *define != told);
            defines.extend(["SHADOW_FILTER_METHOD_GAUSSIAN".into(), "SOFT".into()]);
        }
        // Into a frame of plain numbers each surface writes encoded colour.
        if key.mesh_key.target_format() == NUMBERS {
            defines.push("ENCODED".into());
        }
        let in_range = ShaderDefVal::from("TONEMAP_IN_SHADER");
        if !kind.lit {
            defines.retain(|define| *define != in_range);
        }
        if kind.through {
            // workaround: the renderer's own stage for what is seen through is left out,
            // and with it the curve, which would be drawn over what is seen
            // through as well: the shader draws it over the surface alone.
            if defines.contains(&in_range) {
                defines.push("THROUGH_IN_RANGE".into());
            }
            let stage = ShaderDefVal::from("STANDARD_MATERIAL_SPECULAR_TRANSMISSION");
            defines.retain(|define| *define != in_range && *define != stage);
        }
        for (added, define) in [
            (kind.weighed, "AMOUNTS"),
            (kind.coat_facing, "COAT_FACING"),
            (kind.sheen_colors, "SHEEN_COLORS"),
            (kind.film_drawn, "FILM_DRAWN"),
            (kind.sheen, "SHEEN"),
            (kind.film, "FILM"),
            (kind.dispersed, "DISPERSED"),
            (kind.through, "THROUGH"),
            (kind.colored, "COLORED"),
        ] {
            if added {
                defines.push(define.into());
            }
        }
        fragment.shader = if kind.lit { FRAGMENT } else { UNLIT };
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use bevy::app::AppLabel;
    use bevy::pbr::StandardMaterial;
    use bevy::render::RenderApp;
    use bevy::render::render_resource::{
        AsBindGroup, BindGroupLayoutEntry, BindingType, PipelineCache, PipelineDescriptor,
    };
    use bevy::render::renderer::RenderDevice;
    use bevy::shader::ShaderDefVal;

    use sigil_core::Color;

    use super::Added;
    use crate::world::on_a_device;
    use crate::{Light, Material, Mesh, Object, Scene, Shadows};

    #[test]
    fn both_parts_of_a_material_are_bound_in_one_table() {
        let Some(world) = on_a_device() else { return };
        let device = world.apps.sub_apps.get(&RenderApp.intern()).unwrap().world().resource::<RenderDevice>();
        // The renderer counts 64 of each texture and each sampler a part of a
        // material has. A part that is not in the table while the other is
        // leaves the device a group of bindings it refuses.
        assert!(StandardMaterial::bindless_supported(device), "seven textures and their samplers");
        assert!(Added::bindless_supported(device), "four textures and a sampler");
        // Some devices have room for hundreds of thousands and some for 1024,
        // so what fits the one this runs on is held to the least as well.
        let bound = |entries: Vec<BindGroupLayoutEntry>| {
            entries.iter().filter(|entry| matches!(entry.ty, BindingType::Texture { .. } | BindingType::Sampler(_))).count()
        };
        for (part, count) in [
            ("the renderer's", bound(StandardMaterial::bind_group_layout_entries(device, true))),
            ("the added", bound(Added::bind_group_layout_entries(device, true))),
        ] {
            assert!((1..=1024 / 64).contains(&count), "{part} part of a material has {count} textures and samplers");
        }
    }

    #[test]
    fn only_a_scene_with_a_light_whose_shadows_are_soft_is_drawn_with_the_part_for_them() {
        let Some(mut world) = on_a_device() else { return };
        let mut parts = |radius: f32, shadows: Option<Shadows>| {
            let lamp = Light::Point {
                position: [0.0, 3.0, 3.0],
                color: Color::WHITE,
                intensity: 10_000.0,
                range: None,
                radius,
                shadows,
            };
            let ball = Object {
                key: "ball".to_owned(),
                mesh: Mesh::Sphere { radius: 1.0 },
                material: Material::default(),
                translation: [0.0; 3],
                rotation: [0.0, 0.0, 0.0, 1.0],
                scale: [1.0; 3],
                instances: None,
                cast_shadow: true,
                receive_shadow: true,
            };
            world.render(&Scene { lights: vec![lamp], objects: vec![ball], ..Scene::default() }).unwrap();
            let renderer = world.apps.sub_apps.get(&RenderApp.intern()).unwrap().world();
            let soft = ShaderDefVal::from("SOFT");
            let made = renderer.resource::<PipelineCache>().pipelines();
            made.filter(|made| match &made.descriptor {
                PipelineDescriptor::RenderPipelineDescriptor(made) => {
                    made.fragment.as_ref().is_some_and(|fragment| fragment.shader_defs.contains(&soft))
                }
                _ => false,
            })
            .count()
        };
        assert_eq!(parts(0.0, Some(Shadows::default())), 0, "a light with no size");
        assert_eq!(parts(0.5, None), 0, "one that casts no shadows");
        assert_eq!(parts(0.5, Some(Shadows::default())), 1, "one with a size that casts them");
    }
}
