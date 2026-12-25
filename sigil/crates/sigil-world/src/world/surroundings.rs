//! What surrounds a scene, mirrored and scattered by every surface: light of
//! one colour, light of a sky and a ground, or a picture of a place.

use std::collections::HashMap;

use bevy::app::{AppLabel, SubApps};
use bevy::asset::RenderAssetUsages;
use bevy::light::{AmbientLight, EnvironmentMapLight, GeneratedEnvironmentMapLight, GlobalAmbientLight};
use bevy::pbr::generate::{GeneratorBindGroups, GeneratorPipelines};
use bevy::prelude::*;
use bevy::render::RenderApp;
use bevy::render::render_asset::RenderAssets;
use bevy::render::render_resource::{
    Extent3d, PipelineCache, TextureDimension, TextureFormat, TextureUsages, TextureViewDescriptor,
    TextureViewDimension,
};
use bevy::render::sync_world::RenderEntity;
use bevy::render::texture::GpuImage;
use sigil_core::{Error, Result};

use super::World;
use super::sky::Sky;
use super::textures::Worn;
use crate::exchange::{Exchange, FACES, LIGHT, levels};
use crate::scene::{Ambient, Environment};
use crate::texel::{Texel, decoding, encoded, encoding};

/// How many texels a side of a cube of a sky and a ground has, and how many
/// levels: the last, which the roughest surface mirrors, is fine enough that
/// its texels are not seen.
const SOFT_SIDE: u32 = 32;
const SOFT_LEVELS: u32 = 4;

/// How far above and below the horizon a sky and a ground have met, for the
/// smoothest surface that mirrors them. Straight up is 1.
const HORIZON: f32 = 0.1;

/// A side of the cube a panorama is made into: no less than the renderer
/// filters well, and no more than a 4096 wide panorama fills.
const LEAST_SIDE: u32 = 64;
const MOST_SIDE: u32 = 1024;

/// What surrounds a scene, as the light its camera sees by.
///
/// workaround: the renderer's own ambient light goes through a fit made for
/// what a surface mirrors, which loses more than half of what a pale one
/// scatters. Surroundings come back from a white surface whole.
pub(super) struct Surroundings {
    /// Light that is the same colour whichever way it is looked at.
    even: Cube,
    /// What a surface mirrors of a sky and a ground, and what it scatters.
    ///
    /// workaround: the renderer's own gradient of a sky and a ground has one texel a
    /// face, so a surface that leans is lit as if it faced less far up or
    /// down than it does. These are fine enough to be right for every one.
    mirrored: Cube,
    scattered: Cube,
    panorama: Panorama,
}

impl Surroundings {
    /// Names the cubes to a renderer that has not taken a step yet, which
    /// then makes them in its first, so the first frame drawn has them.
    pub(super) fn new(world: &mut bevy::ecs::world::World) -> Self {
        world.insert_resource(GlobalAmbientLight::NONE);
        let mut images = world.resource_mut::<Assets<Image>>();
        Self {
            even: Cube::new(&mut images, 1, 1),
            mirrored: Cube::new(&mut images, SOFT_SIDE, SOFT_LEVELS),
            scattered: Cube::new(&mut images, SOFT_SIDE, 1),
            panorama: Panorama::default(),
        }
    }

    /// Takes hold of the cubes once the renderer has made them.
    pub(super) fn made(&mut self, apps: &SubApps) -> Result<()> {
        for cube in [&mut self.even, &mut self.mirrored, &mut self.scattered] {
            cube.texture = made(apps, &cube.handle);
            if cube.texture.is_none() {
                return Err(Error::new("the renderer made no texture for a scene's ambient light"));
            }
        }
        Ok(())
    }

    /// The light a camera sees by under `ambient`, where a scene has no
    /// environment to stand in place of it. The cubes are coloured on the
    /// device, ahead of whatever is submitted next, so a colour is seen in
    /// the frame it is given for.
    pub(super) fn light(&self, queue: &wgpu::Queue, ambient: &Ambient) -> EnvironmentMapLight {
        let byte = |part: f32| (part.clamp(0.0, 1.0) * 255.0).round() as u8;
        let color = ambient.color;
        let color = [color.r, color.g, color.b].map(byte);
        let (scattered, mirrored) = match ambient.ground {
            None => {
                self.even.fill(queue, |_, _| color);
                (&self.even, &self.even)
            }
            Some(ground) => {
                let (decode, encode) = (decoding(), encoding());
                let light = |byte: u8| decode[usize::from(byte)];
                let sky = color.map(light);
                let ground = [ground.r, ground.g, ground.b].map(byte).map(light);
                // The light of half a ball of sky over half a ball of ground
                // falls on a surface in the shares it is turned to each, and
                // that share runs evenly with how far up it faces.
                let met = |up: f32| {
                    let share = (0.5 + 0.5 * up).clamp(0.0, 1.0);
                    std::array::from_fn(|part| encoded(encode, ground[part] + (sky[part] - ground[part]) * share))
                };
                self.scattered.fill(queue, |_, up| met(up));
                // The rougher the surface, the wider its picture of the
                // horizon is spread, until it is what the surface scatters.
                self.mirrored.fill(queue, |level, up| {
                    let rough = level as f32 / (SOFT_LEVELS - 1) as f32;
                    met(up / (HORIZON + (1.0 - HORIZON) * rough))
                });
                (&self.scattered, &self.mirrored)
            }
        };
        EnvironmentMapLight {
            diffuse_map: scattered.handle.clone(),
            specular_map: mirrored.handle.clone(),
            intensity: ambient.brightness,
            ..default()
        }
    }

    /// Refuses an environment that cannot be shown. One whose texture has
    /// been given no pixels is refused with the rest of the scene.
    pub(super) fn check(&self, apps: &SubApps, environment: &Environment, textures: &HashMap<String, Worn>) -> Result<()> {
        let Environment {
            texture,
            brightness,
            diffuse,
            specular,
            rotation,
            ..
        } = environment;
        for (what, amount) in [("brightness", brightness), ("diffuse", diffuse), ("specular", specular)] {
            if !(*amount >= 0.0 && amount.is_finite()) {
                return Err(Error::new(format!("an environment's {what} is a finite number of 0 or more, not {amount}")));
            }
        }
        if !rotation.is_finite() {
            return Err(Error::new(format!("an environment's rotation is a finite number of radians, not {rotation}")));
        }
        if textures.get(texture).is_some_and(|worn| worn.texel != Texel::Color) {
            return Err(Error::new(format!(
                "the scene's environment is the texture '{texture}', which was given as numbers: a panorama \
                 is given as colour"
            )));
        }
        // The renderer leaves its filter out on a device that cannot run it.
        if renderer(apps).is_none_or(|renderer| !renderer.contains_resource::<GeneratorPipelines>()) {
            return Err(Error::new(
                "the graphics device cannot filter an environment, which takes compute shaders that write six \
                 textures at once: light the scene with its ambient light",
            ));
        }
        Ok(())
    }

    /// Whether the renderer has yet to make what a panorama is filled into.
    pub(super) fn unmade(&self) -> bool {
        let Panorama { texture, scattered_texture, maps, filter, .. } = &self.panorama;
        filter.is_some() && (texture.is_none() || scattered_texture.is_none() || maps.is_none())
    }

    /// Takes hold of what a panorama is filled into, after a step.
    pub(super) fn panorama_made(&mut self, apps: &SubApps) {
        let panorama = &mut self.panorama;
        if let (Some(filter), Some(cube)) = (panorama.filter, &panorama.cube) {
            panorama.texture = made(apps, cube);
            panorama.scattered_texture = panorama.scattered.as_ref().and_then(|scattered| made(apps, scattered));
            panorama.maps = apps.main.world().get::<EnvironmentMapLight>(filter).cloned();
        }
    }

    /// Records the cube of a panorama that is to be filtered. Its texture
    /// has been filled, in what is recorded or before it.
    pub(super) fn fill(
        &mut self,
        device: &wgpu::Device,
        encoder: &mut wgpu::CommandEncoder,
        exchange: &Exchange,
        textures: &HashMap<String, Worn>,
    ) -> Result<()> {
        let panorama = &self.panorama;
        if panorama.filter.is_none() {
            return Ok(());
        }
        let from = panorama.name.as_ref().and_then(|name| textures.get(name)).and_then(|worn| worn.texture.as_ref());
        let into = (&panorama.texture, &panorama.scattered_texture, &panorama.maps);
        let (Some(from), (Some(cube), Some(scattered), Some(_))) = (from, into) else {
            return Err(Error::new("the renderer made no textures for a scene's environment to be filtered into"));
        };
        exchange.surround(device, encoder, from, cube, scattered);
        Ok(())
    }

    /// Whether a panorama is waiting for the renderer to filter it.
    pub(super) fn filtering(&self) -> bool {
        self.panorama.filter.is_some()
    }

    /// Whether a panorama would be filtered in the step taken next: the
    /// renderer passes over its filter while it is still loading it.
    pub(super) fn ready(&self, apps: &SubApps) -> bool {
        renderer(apps).is_some_and(|renderer| {
            let (Some(cache), Some(pipelines)) =
                (renderer.get_resource::<PipelineCache>(), renderer.get_resource::<GeneratorPipelines>())
            else {
                return false;
            };
            [
                pipelines.copy,
                pipelines.downsample_first,
                pipelines.downsample_second,
                pipelines.radiance,
                pipelines.irradiance,
            ]
            .into_iter()
            .all(|pipeline| cache.get_compute_pipeline(pipeline).is_some())
        })
    }

    /// Ends the filtering after a step that was ready for it, if the
    /// renderer had all it filters from and into in that step.
    pub(super) fn filtered(&mut self, apps: &mut SubApps) {
        let Some(filter) = self.panorama.filter else {
            return;
        };
        let bound = apps
            .main
            .world()
            .get::<RenderEntity>(filter)
            .map(RenderEntity::id)
            .and_then(|filter| renderer(apps)?.get::<GeneratorBindGroups>(filter))
            .is_some();
        if bound {
            apps.main.world_mut().despawn(filter);
            self.panorama.filter = None;
        }
    }

    /// Has the panorama filtered again when it is next drawn, after a frame
    /// the device objected to.
    pub(super) fn doubt(&mut self) {
        self.panorama.doubted = true;
    }

    /// Lets go of what was made of a panorama whose texture is forgotten.
    pub(super) fn retain(&mut self, world: &mut bevy::ecs::world::World, textures: &HashMap<String, Worn>) {
        if self.panorama.name.as_ref().is_some_and(|name| !textures.contains_key(name)) {
            self.panorama.clear(world);
        }
    }
}

/// How much of what surrounds the scene a surface scatters and how much it
/// mirrors, for the camera to have the shader told.
///
/// workaround: the renderer weighs what a surface scatters of an
/// `EnvironmentMapLight` and what it mirrors by one `intensity`, and has no
/// other number for either. Its own ambient light is a colour that the shader
/// of every surface is handed with the view, and that no shader here adds, so
/// its red and its green hold the two.
pub(super) fn weighed(environment: Option<&Environment>) -> AmbientLight {
    let (diffuse, specular) = environment.map_or((1.0, 1.0), |around| (around.diffuse, around.specular));
    AmbientLight { color: Color::linear_rgb(diffuse, specular, 0.0), brightness: 1.0, ..default() }
}

impl World {
    /// Readies the panorama of a scene that has an environment to be filled
    /// and filtered, where what is kept is not of its pixels.
    pub(super) fn turn_to_panorama(&mut self, environment: Option<&Environment>) {
        let world = self.apps.main.world_mut();
        let panorama = &mut self.surroundings.panorama;
        let named = environment.map(|environment| environment.texture.as_str());
        let Some((name, worn)) = named.and_then(|name| Some((name, self.textures.get(name)?))) else {
            let given = panorama.name.as_ref().is_some_and(|name| self.waiting.contains_key(name));
            panorama.leave(world, given);
            return;
        };
        panorama.see(world, name, worn, self.waiting.contains_key(name));
    }

    /// Lights the scene by its environment, and shows it where it is shown.
    pub(super) fn surround(&mut self, environment: Option<&Environment>) {
        let world = self.apps.main.world_mut();
        let panorama = &mut self.surroundings.panorama;
        let (Some(environment), Some(cube), Some(maps)) = (environment, &panorama.cube, &panorama.maps) else {
            return;
        };
        world.entity_mut(self.camera).insert(EnvironmentMapLight {
            diffuse_map: panorama.scattered.clone().unwrap_or_default(),
            intensity: environment.brightness,
            rotation: Quat::from_rotation_y(environment.rotation),
            ..maps.clone()
        });
        match (&mut panorama.sky, environment.shown) {
            (None, true) => panorama.sky = Some(Sky::new(world, cube, environment)),
            (Some(sky), true) => sky.change(world, cube, environment),
            (Some(_), false) => panorama.hide(world),
            (None, false) => {}
        }
    }
}

/// A panorama made into a cube, and that cube filtered for every roughness
/// a surface mirrors it with.
///
/// What is kept is of one texture's pixels, known by the texture's name, and
/// is made again when a scene names another, or that name has been given
/// pixels since: the same panorama from frame to frame is filtered once,
/// however it is turned, lit or shown. It is kept while a scene has no
/// environment, and let go when its texture is forgotten.
#[derive(Default)]
struct Panorama {
    /// The texture it is made of.
    name: Option<String>,
    /// Whether what is kept may not be what its texture shows.
    doubted: bool,
    side: u32,
    cube: Option<Handle<Image>>,
    /// The cube on the device, once the renderer has made it.
    texture: Option<wgpu::Texture>,
    /// What a matte surface scatters of the cube.
    ///
    /// workaround: the renderer works this out from directions it takes by
    /// chance, others for each way a surface can face, and a matte
    /// body lit by it is blotched. This weighs everything there is.
    scattered: Option<Handle<Image>>,
    scattered_texture: Option<wgpu::Texture>,
    /// What the renderer filters the cube into, once it has made them.
    maps: Option<EnvironmentMapLight>,
    /// What the renderer filters, there until it has.
    ///
    /// workaround: the renderer filters every frame whatever it is asked to
    /// filter, changed or not, so it is asked with an entity of its own that
    /// is gone again once the cube has been filtered.
    filter: Option<Entity>,
    sky: Option<Sky>,
}

impl Panorama {
    /// Turns to the texture `name`; `given` says that it is about to be
    /// filled with new pixels.
    fn see(&mut self, world: &mut bevy::ecs::world::World, name: &str, worn: &Worn, given: bool) {
        // A quarter of the way round lies on one face, and half of the way up.
        let side = (worn.width / 4).max(worn.height / 2).clamp(LEAST_SIDE, MOST_SIDE).next_power_of_two();
        if self.name.as_deref() == Some(name) && self.side == side && !given && !self.doubted {
            return;
        }
        if self.cube.is_none() || self.side != side {
            self.clear(world);
            self.side = side;
            let mut images = world.resource_mut::<Assets<Image>>();
            let mut drawn = |mut image: Image| {
                image.texture_descriptor.usage = TextureUsages::TEXTURE_BINDING | TextureUsages::RENDER_ATTACHMENT;
                Some(images.add(image))
            };
            self.cube = drawn(cube_image(side, levels(side, side), TextureFormat::Rgba8UnormSrgb));
            self.scattered = drawn(cube_image(SOFT_SIDE, 1, LIGHT));
        }
        self.name = Some(name.to_owned());
        self.doubted = false;
        self.stop(world);
        // Each texel of what the renderer makes looks in one set of directions
        // moved by a chance of its own, so a small bright spot comes out strewn
        // over a rough surface. The renderer's feature `bluenoise_texture` takes
        // that chance from a drawing of noise it carries in place of numbers it
        // works out. The directions are as few and each texel as far off: the
        // specks lie elsewhere, as many and as bright, and either way they are the
        // same in every frame, so that none evens out another's. So the feature is
        // off.
        let mut filter = world.spawn(GeneratedEnvironmentMapLight {
            environment_map: self.cube.clone().unwrap_or_default(),
            ..default()
        });
        // The renderer makes what it filters into where it finds none.
        if let Some(maps) = &self.maps {
            filter.insert(maps.clone());
        }
        self.filter = Some(filter.id());
    }

    /// Hides the panorama, and keeps what was made of it while that is what
    /// its texture shows; `given` as for one that is seen.
    fn leave(&mut self, world: &mut bevy::ecs::world::World, given: bool) {
        self.hide(world);
        self.doubted |= given || self.filter.is_some();
        self.stop(world);
    }

    fn hide(&mut self, world: &mut bevy::ecs::world::World) {
        if let Some(sky) = self.sky.take() {
            sky.remove(world);
        }
    }

    fn stop(&mut self, world: &mut bevy::ecs::world::World) {
        if let Some(filter) = self.filter.take() {
            world.despawn(filter);
        }
    }

    fn clear(&mut self, world: &mut bevy::ecs::world::World) {
        self.hide(world);
        self.stop(world);
        *self = Self::default();
    }
}

/// A cube filled on the processor.
struct Cube {
    handle: Handle<Image>,
    side: u32,
    levels: u32,
    /// The cube on the device, once the renderer has made it.
    texture: Option<wgpu::Texture>,
}

impl Cube {
    fn new(images: &mut Assets<Image>, side: u32, levels: u32) -> Self {
        let mut image = cube_image(side, levels, TextureFormat::Rgba8UnormSrgb);
        image.texture_descriptor.usage = TextureUsages::TEXTURE_BINDING | TextureUsages::COPY_DST;
        Self {
            handle: images.add(image),
            side,
            levels,
            texture: None,
        }
    }

    /// Fills every level with what `color` gives for a level and for how far
    /// up a texel lies as seen from the middle, from -1 straight below to 1
    /// straight above.
    fn fill(&self, queue: &wgpu::Queue, color: impl Fn(u32, f32) -> [u8; 3]) {
        let Some(texture) = &self.texture else {
            return;
        };
        for level in 0..self.levels {
            let side = self.side >> level;
            let at = |texel: u32| (texel as f32 + 0.5) / side as f32 * 2.0 - 1.0;
            let mut texels = Vec::with_capacity((side * side * FACES * 4) as usize);
            for face in 0..FACES {
                for down in 0..side {
                    for across in 0..side {
                        let (x, y) = (at(across), at(down));
                        let up = match face {
                            2 => 1.0,
                            3 => -1.0,
                            _ => -y,
                        };
                        let [red, green, blue] = color(level, up / (1.0 + x * x + y * y).sqrt());
                        texels.extend([red, green, blue, 255]);
                    }
                }
            }
            queue.write_texture(
                wgpu::TexelCopyTextureInfo {
                    mip_level: level,
                    ..texture.as_image_copy()
                },
                &texels,
                wgpu::TexelCopyBufferLayout {
                    offset: 0,
                    bytes_per_row: Some(side * 4),
                    rows_per_image: Some(side),
                },
                wgpu::Extent3d {
                    width: side,
                    height: side,
                    depth_or_array_layers: FACES,
                },
            );
        }
    }
}

/// An empty cube of `format`.
fn cube_image(side: u32, levels: u32, format: TextureFormat) -> Image {
    let mut image = Image::new_uninit(
        Extent3d {
            width: side,
            height: side,
            depth_or_array_layers: FACES,
        },
        TextureDimension::D2,
        format,
        RenderAssetUsages::RENDER_WORLD,
    );
    image.texture_descriptor.mip_level_count = levels;
    image.texture_view_descriptor = Some(TextureViewDescriptor {
        dimension: Some(TextureViewDimension::Cube),
        ..default()
    });
    image
}

fn renderer(apps: &SubApps) -> Option<&bevy::ecs::world::World> {
    apps.sub_apps.get(&RenderApp.intern()).map(|app| app.world())
}

/// The texture on the device the renderer has made for `image`, if it has.
fn made(apps: &SubApps, image: &Handle<Image>) -> Option<wgpu::Texture> {
    renderer(apps)?
        .get_resource::<RenderAssets<GpuImage>>()?
        .get(image.id())
        .map(|made| (*made.texture).clone())
}

#[cfg(test)]
mod tests {
    use crate::world::on_a_device;
    use crate::{Environment, Material, Mesh, Object, Scene, Texel};

    #[test]
    fn a_panorama_is_filtered_again_only_when_it_is_given_pixels_or_another_is_named() {
        let Some(mut world) = on_a_device() else { return };
        let texels = |color: [u8; 4]| color.repeat(8);
        for name in ["place", "other"] {
            world.set_texture(name, 4, 2, texels([255, 0, 0, 255]), Texel::Color).unwrap();
        }
        let scene = |texture: &str, rotation: f32, brightness: f32| Scene {
            environment: Some(Environment { texture: texture.to_owned(), brightness, diffuse: 1.0, specular: 1.0, rotation, shown: true }),
            objects: vec![Object {
                key: "ball".to_owned(),
                mesh: Mesh::Sphere { radius: 1.0 },
                material: Material::default(),
                translation: [0.0; 3],
                rotation: [0.0, 0.0, 0.0, 1.0],
                scale: [1.0; 3],
                instances: None,
                cast_shadow: true,
                receive_shadow: true,
            }],
            ..Scene::default()
        };
        let green = |frame: Vec<u8>| frame[1] > frame[0];
        assert!(!green(world.render(&scene("place", 0.0, 900.0)).unwrap()));

        // Pixels the world was not told of are seen only once it has looked
        // at the texture again.
        for worn in world.textures.values() {
            let texture = worn.texture.as_ref().unwrap();
            world.queue.write_texture(
                texture.as_image_copy(),
                &texels([0, 255, 0, 255]),
                wgpu::TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(16), rows_per_image: Some(2) },
                texture.size(),
            );
        }
        for same in [
            scene("place", 0.0, 900.0),
            scene("place", 1.0, 900.0),
            scene("place", 1.0, 500.0),
            Scene::default(),
            scene("place", 0.0, 900.0),
        ] {
            assert!(!green(world.render(&same).unwrap()), "the same panorama was filtered again");
        }
        assert!(green(world.render(&scene("other", 0.0, 900.0)).unwrap()), "another panorama was not filtered");
        assert!(green(world.render(&scene("place", 0.0, 900.0)).unwrap()));
        world.set_texture("place", 4, 2, texels([255, 0, 0, 255]), Texel::Color).unwrap();
        assert!(!green(world.render(&scene("place", 0.0, 900.0)).unwrap()), "new pixels were not filtered");
    }
}
