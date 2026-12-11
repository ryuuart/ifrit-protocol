//! Scenes rendered by Bevy with no window, one frame a call.

use std::collections::HashMap;
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::time::Duration;

use bevy::app::{AppLabel, SubApps, TerminalCtrlCHandlerPlugin};
use bevy::asset::RenderAssetUsages;
use bevy::camera::{ClearColorConfig, Hdr, ManualTextureViewHandle, RenderTarget, ScalingMode};
use bevy::core_pipeline::tonemapping::Tonemapping;
use bevy::image::{ImageAddressMode, ImageFilterMode, ImageSampler, ImageSamplerDescriptor};
use bevy::light::GlobalAmbientLight;
use bevy::mesh::{Indices, PrimitiveTopology};
use bevy::post_process::bloom::Bloom;
use bevy::prelude::*;
use bevy::render::pipelined_rendering::PipelinedRenderingPlugin;
use bevy::render::error_handler::{RenderErrorHandler, RenderErrorPolicy};
use bevy::render::render_asset::RenderAssets;
use bevy::render::render_resource::{Extent3d, PipelineCache, PollType, TextureDimension, TextureFormat, TextureUsages};
use bevy::render::renderer::{RenderAdapter, RenderAdapterInfo, RenderDevice, RenderInstance, RenderQueue};
use bevy::render::settings::RenderCreation;
use bevy::render::texture::{GpuImage, ManualTextureView, ManualTextureViews};
use bevy::render::{RenderApp, RenderPlugin};
use bevy::window::ExitCondition;
use sigil_core::{Error, Result};

use crate::exchange::{Exchange, levels};
use crate::texel::{Texel, decoding, encoded, encoding};
use crate::scene::{self, Alpha, Light, Scene, Tonemap};

/// How many times a frame is rendered again while the renderer is still
/// loading the shaders its pipelines are made from, before the frame is
/// taken as it is.
const PATIENCE: usize = 400;

/// The one texture view a world's camera renders into.
const TARGET: ManualTextureViewHandle = ManualTextureViewHandle(0);

/// The format the renderer writes a frame through: it writes light, and
/// the device encodes it as sRGB on the way in.
const FORMAT: wgpu::TextureFormat = wgpu::TextureFormat::Rgba8UnormSrgb;

/// A texture a material wears, under its name.
struct Worn {
    handle: Handle<Image>,
    width: u32,
    height: u32,
    texel: Texel,
    /// The texture on the device, once the renderer has made it.
    texture: Option<wgpu::Texture>,
}

/// Pixels a texture has been given and does not hold yet.
enum Pixels {
    Bytes(Vec<u8>),
    Texture(wgpu::TextureView),
}

/// What the graphics device last objected to, kept for the render that
/// was under way to refuse with.
#[derive(Resource)]
struct Objection(String);

struct Placed {
    entity: Entity,
    described: scene::Object,
    mesh: Handle<Mesh>,
    material: Handle<StandardMaterial>,
}

/// A renderer of scenes into frames of one size.
#[allow(missing_debug_implementations)]
pub struct World {
    apps: SubApps,
    device: wgpu::Device,
    queue: wgpu::Queue,
    width: u32,
    height: u32,
    /// The world's own frame: what [`World::render`] reads back, and what
    /// a frame over a see-through background is rendered into first.
    target: wgpu::Texture,
    /// The passes textures come in and a frame goes out by.
    exchange: Exchange,
    camera: Entity,
    textures: HashMap<String, Worn>,
    /// What each texture is to be filled with when the world next renders.
    waiting: HashMap<String, Pixels>,
    objects: HashMap<String, Placed>,
    lights: Vec<Entity>,
    lit: Vec<Light>,
    described: Option<Scene>,
}

impl World {
    /// Starts a renderer on a graphics device someone else opened, for
    /// frames of `width` by `height` pixels. Every texture the world makes
    /// or is handed is one of that device's, so whoever else draws on the
    /// device can read a world's frame, and a world theirs, with no copy.
    ///
    /// The renderer uses what the device was opened with and asks the
    /// adapter what that is; a device opened with all its adapter offers
    /// gives it everything it would have asked for itself.
    pub fn on(
        instance: wgpu::Instance,
        adapter: wgpu::Adapter,
        device: wgpu::Device,
        queue: wgpu::Queue,
        width: u32,
        height: u32,
    ) -> Result<Self> {
        check_size(width, height)?;
        let creation = RenderCreation::manual(
            RenderDevice::from(device.clone()),
            RenderQueue::new(queue.clone()),
            RenderAdapterInfo::new(adapter.get_info()),
            RenderAdapter::new(adapter),
            RenderInstance::new(instance),
        );
        // A renderer that cannot start panics; here that is a refusal the
        // caller can read.
        let started = catch_unwind(AssertUnwindSafe(|| {
            let mut app = App::new();
            app.add_plugins(
                DefaultPlugins
                    .set(WindowPlugin {
                        primary_window: None,
                        exit_condition: ExitCondition::DontExit,
                        ..default()
                    })
                    .set(RenderPlugin {
                        render_creation: creation,
                        // A pipeline is compiled where it is first needed,
                        // so no frame is drawn with part of it missing.
                        synchronous_pipeline_compilation: true,
                        ..default()
                    })
                    // Rendering happens inside each step the caller makes,
                    // on the caller's thread, and is finished when the step
                    // returns.
                    .disable::<PipelinedRenderingPlugin>()
                    // Interrupts belong to the program this renderer is
                    // part of.
                    .disable::<TerminalCtrlCHandlerPlugin>(),
            );
            // The device is shared, so what it objects to may be another
            // library's doing and is no reason to stop rendering worlds:
            // the objection is kept, and the render it fell in refuses
            // with it.
            app.insert_resource(RenderErrorHandler(|error, main, _| {
                main.insert_resource(Objection(format!("{:?}: {}", error.ty, error.description)));
                RenderErrorPolicy::Ignore
            }));
            app.finish();
            app.cleanup();
            let mut apps = std::mem::take(app.sub_apps_mut());
            // The renderer readies itself in its first step, and skips that
            // for good if the device objects to anything before it. Nothing
            // else has drawn on the device for this world yet, so the step
            // is taken here.
            apps.update();
            apps
        }));
        let Ok(mut apps) = started else {
            return Err(Error::new("the renderer of worlds could not start on the graphics device it was handed"));
        };

        let world = apps.main.world_mut();
        let target = target_texture(&device, width, height);
        aim(world, target.create_view(&wgpu::TextureViewDescriptor::default()), width, height);
        let exchange = Exchange::new(&device);
        let camera = world
            .spawn((
                Camera3d::default(),
                RenderTarget::TextureView(TARGET),
                Hdr,
                Tonemapping::TonyMcMapface,
                Transform::IDENTITY,
            ))
            .id();
        Ok(Self {
            apps,
            device,
            queue,
            width,
            height,
            target,
            exchange,
            camera,
            textures: HashMap::new(),
            waiting: HashMap::new(),
            objects: HashMap::new(),
            lights: Vec::new(),
            lit: Vec::new(),
            described: None,
        })
    }

    /// The frame's size in pixels.
    pub fn size(&self) -> (u32, u32) {
        (self.width, self.height)
    }

    /// Changes the size of the frames rendered from now on.
    pub fn resize(&mut self, width: u32, height: u32) -> Result<()> {
        check_size(width, height)?;
        if (width, height) == (self.width, self.height) {
            return Ok(());
        }
        self.target = target_texture(&self.device, width, height);
        self.width = width;
        self.height = height;
        Ok(())
    }

    /// Gives a texture name its pixels: `width * height` of red, green,
    /// blue and alpha, a byte each, top row first, read as `texel` says;
    /// colour is sRGB with its coverage apart. A name set again shows its
    /// new pixels from the next render.
    pub fn set_texture(&mut self, name: &str, width: u32, height: u32, rgba: Vec<u8>, texel: Texel) -> Result<()> {
        if width == 0 || height == 0 || rgba.len() != width as usize * height as usize * 4 {
            return Err(Error::new(format!(
                "the texture '{name}' is {width} by {height}, which is not what {} bytes hold",
                rgba.len()
            )));
        }
        self.shape(name, width, height, texel);
        let _ = self.waiting.insert(name.to_owned(), Pixels::Bytes(rgba));
        Ok(())
    }

    /// Gives a texture name the pixels of a texture of the world's device,
    /// at that texture's size, with no copy off the device.
    ///
    /// `from` holds what a composition leaves: for [`Texel::Color`], sRGB
    /// colour multiplied by its coverage; for [`Texel::Data`], numbers as
    /// they are. It is read when the world next renders, so it must hold
    /// its pixels until then.
    pub fn set_texture_from(&mut self, name: &str, from: &wgpu::TextureView, texel: Texel) {
        let (width, height) = (from.texture().width(), from.texture().height());
        self.shape(name, width, height, texel);
        let _ = self.waiting.insert(name.to_owned(), Pixels::Texture(from.clone()));
    }

    /// Makes a name stand for a texture of a size and a kind, keeping the
    /// one it has when that is what it is already.
    fn shape(&mut self, name: &str, width: u32, height: u32, texel: Texel) {
        if let Some(worn) = self.textures.get(name)
            && (worn.width, worn.height, worn.texel) == (width, height, texel)
        {
            return;
        }
        // The texture has no pixels of its own: the renderer makes it
        // empty, and it is filled on the device, each smaller level from
        // the one above.
        let mut image = Image::new_uninit(
            Extent3d {
                width,
                height,
                depth_or_array_layers: 1,
            },
            TextureDimension::D2,
            match texel {
                Texel::Color => TextureFormat::Rgba8UnormSrgb,
                Texel::Data => TextureFormat::Rgba8Unorm,
            },
            RenderAssetUsages::RENDER_WORLD,
        );
        image.texture_descriptor.mip_level_count = levels(width, height);
        image.texture_descriptor.usage =
            TextureUsages::TEXTURE_BINDING | TextureUsages::RENDER_ATTACHMENT | TextureUsages::COPY_DST;
        if texel == Texel::Color {
            // Colour is given as its encoded numbers and averaged as light.
            image.texture_descriptor.view_formats = &[TextureFormat::Rgba8Unorm];
        }
        // A surface seen from the side or from far away reads from the
        // smaller levels, along the direction it is squeezed in.
        image.sampler = ImageSampler::Descriptor(ImageSamplerDescriptor {
            address_mode_u: ImageAddressMode::ClampToEdge,
            address_mode_v: ImageAddressMode::ClampToEdge,
            mag_filter: ImageFilterMode::Linear,
            min_filter: ImageFilterMode::Linear,
            mipmap_filter: ImageFilterMode::Linear,
            anisotropy_clamp: 16,
            ..default()
        });
        let world = self.apps.main.world_mut();
        match self.textures.get_mut(name) {
            Some(worn) => {
                let _ = world.resource_mut::<Assets<Image>>().insert(worn.handle.id(), image);
                (worn.width, worn.height, worn.texel, worn.texture) = (width, height, texel, None);
                // A material shows the texture a name now stands for once
                // the material itself is seen to have changed.
                let mut materials = world.resource_mut::<Assets<StandardMaterial>>();
                for placed in self.objects.values() {
                    let wears = placed.described.material.textures().any(|worn| worn == name);
                    if wears && let Some(material) = materials.get_mut(placed.material.id()) {
                        let _ = material.into_inner();
                    }
                }
            }
            None => {
                let handle = world.resource_mut::<Assets<Image>>().add(image);
                let _ = self.textures.insert(
                    name.to_owned(),
                    Worn {
                        handle,
                        width,
                        height,
                        texel,
                        texture: None,
                    },
                );
            }
        }
    }

    /// Fills every texture that has been given pixels since the last
    /// render, the renderer making first those it has not made yet.
    fn fill(&mut self) -> Result<()> {
        if self.waiting.is_empty() {
            return Ok(());
        }
        if self.textures.values().any(|worn| worn.texture.is_none()) {
            // The renderer makes a texture in the step after the one it
            // hears of it in; what that step draws is drawn over.
            self.apps.update();
            let made = self
                .apps
                .sub_apps
                .get(&RenderApp.intern())
                .and_then(|app| app.world().get_resource::<RenderAssets<GpuImage>>());
            for worn in self.textures.values_mut().filter(|worn| worn.texture.is_none()) {
                worn.texture = made
                    .and_then(|made| made.get(worn.handle.id()))
                    .map(|made| (*made.texture).clone());
            }
        }
        let mut encoder = self.device.create_command_encoder(&wgpu::CommandEncoderDescriptor {
            label: Some("sigil world textures"),
        });
        for (name, pixels) in self.waiting.drain() {
            let Some(worn) = self.textures.get(&name) else {
                continue;
            };
            let Some(texture) = &worn.texture else {
                return Err(Error::new(format!("the renderer made no texture for '{name}' to be filled")));
            };
            match pixels {
                Pixels::Bytes(rgba) => self.queue.write_texture(
                    texture.as_image_copy(),
                    &rgba,
                    wgpu::TexelCopyBufferLayout {
                        offset: 0,
                        bytes_per_row: Some(worn.width * 4),
                        rows_per_image: Some(worn.height),
                    },
                    wgpu::Extent3d {
                        width: worn.width,
                        height: worn.height,
                        depth_or_array_layers: 1,
                    },
                ),
                Pixels::Texture(from) => self.exchange.fill(&self.device, &mut encoder, &from, texture, worn.texel),
            }
            self.exchange.smaller_levels(&self.device, &mut encoder, texture, worn.texel);
        }
        let _ = self.queue.submit([encoder.finish()]);
        Ok(())
    }

    /// Whether a texture name has been given pixels.
    pub fn has_texture(&self, name: &str) -> bool {
        self.textures.contains_key(name)
    }

    /// Forgets every texture `keep` does not answer for. A scene rendered
    /// afterwards that still wears a forgotten texture is refused.
    pub fn retain_textures(&mut self, mut keep: impl FnMut(&str) -> bool) {
        self.textures.retain(|name, _| keep(name));
        self.waiting.retain(|name, _| self.textures.contains_key(name));
    }

    /// Renders a scene and returns the frame as straight sRGB red, green,
    /// blue and alpha, a byte each, top row first.
    pub fn render(&mut self, scene: &Scene) -> Result<Vec<u8>> {
        let own = self.target.create_view(&wgpu::TextureViewDescriptor::default());
        self.draw(scene, own)?;
        self.read()
    }

    /// Renders a scene into a texture of the world's device, where it
    /// stays: encoded colour multiplied by its coverage, as a composition
    /// reads a texture.
    ///
    /// `target` is a view of a texture of the frame's size in
    /// `Rgba8Unorm` that may also be viewed as `Rgba8UnormSrgb`, which is
    /// how the renderer writes it. The frame is on the device's queue when
    /// this returns, ahead of anything submitted after.
    pub fn render_into(&mut self, scene: &Scene, target: &wgpu::TextureView) -> Result<()> {
        let texture = target.texture();
        if (texture.width(), texture.height()) != (self.width, self.height) {
            return Err(Error::new(format!(
                "a world of {} by {} pixels cannot render into a texture of {} by {}",
                self.width,
                self.height,
                texture.width(),
                texture.height()
            )));
        }
        if scene.background.a < 1.0 {
            // Over a see-through background the renderer leaves light
            // multiplied by its coverage, which is not what encoded colour
            // multiplied by its coverage holds; the frame is rendered
            // apart and carried over.
            let own = self.target.create_view(&wgpu::TextureViewDescriptor::default());
            self.draw(scene, own.clone())?;
            let mut encoder = self.device.create_command_encoder(&wgpu::CommandEncoderDescriptor {
                label: Some("sigil world frame"),
            });
            self.exchange.uncover.run(&self.device, &mut encoder, &own, target);
            let _ = self.queue.submit([encoder.finish()]);
        } else {
            let lit = texture.create_view(&wgpu::TextureViewDescriptor {
                format: Some(FORMAT),
                ..wgpu::TextureViewDescriptor::default()
            });
            self.draw(scene, lit)?;
        }
        Ok(())
    }

    /// The graphics device the world renders on, and its queue.
    pub fn device(&self) -> (&wgpu::Device, &wgpu::Queue) {
        (&self.device, &self.queue)
    }

    /// Renders a scene into `view`, which the renderer writes light through.
    fn draw(&mut self, scene: &Scene, view: wgpu::TextureView) -> Result<()> {
        self.describe(scene)?;
        let world = self.apps.main.world_mut();
        aim(world, view, self.width, self.height);
        // The camera sizes itself from its target when the target is set.
        world.entity_mut(self.camera).insert(RenderTarget::TextureView(TARGET));
        self.fill()?;
        let render = RenderApp.intern();
        for _ in 0..PATIENCE {
            self.apps.update();
            let loading = self
                .apps
                .sub_apps
                .get(&render)
                .and_then(|app| app.world().get_resource::<PipelineCache>())
                .is_some_and(|cache| cache.waiting_pipelines().next().is_some());
            if !loading {
                break;
            }
            // Shaders are read on other threads; a moment lets them land.
            std::thread::sleep(Duration::from_millis(2));
        }
        match self.apps.main.world_mut().remove_resource::<Objection>() {
            Some(Objection(objection)) => Err(Error::new(format!(
                "the graphics device objected while a world rendered ({objection}); the device is \
                 shared, so the cause may lie with whatever else draws on it"
            ))),
            None => Ok(()),
        }
    }

    /// The target's pixels, copied off the device.
    fn read(&self) -> Result<Vec<u8>> {
        // Rows in a copy are padded to the device's row alignment.
        let row = self.width as usize * 4;
        let align = wgpu::COPY_BYTES_PER_ROW_ALIGNMENT as usize;
        let padded = row.div_ceil(align) * align;
        let buffer = self.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("sigil world frame"),
            size: (padded * self.height as usize) as u64,
            usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
            mapped_at_creation: false,
        });
        let mut encoder = self.device.create_command_encoder(&wgpu::CommandEncoderDescriptor {
            label: Some("sigil world frame"),
        });
        encoder.copy_texture_to_buffer(
            self.target.as_image_copy(),
            wgpu::TexelCopyBufferInfo {
                buffer: &buffer,
                layout: wgpu::TexelCopyBufferLayout {
                    offset: 0,
                    bytes_per_row: Some(padded as u32),
                    rows_per_image: Some(self.height),
                },
            },
            wgpu::Extent3d {
                width: self.width,
                height: self.height,
                depth_or_array_layers: 1,
            },
        );
        self.queue.submit([encoder.finish()]);
        buffer.slice(..).map_async(wgpu::MapMode::Read, |_| {});
        self.device
            .poll(PollType::Wait {
                submission_index: None,
                timeout: None,
            })
            .map_err(|problem| Error::new(format!("the graphics device stopped answering: {problem}")))?;
        let mapped = buffer
            .slice(..)
            .get_mapped_range()
            .map_err(|problem| Error::new(format!("the graphics device kept the frame's pixels: {problem}")))?;
        let mut pixels = Vec::with_capacity(row * self.height as usize);
        for line in mapped.chunks(padded) {
            pixels.extend_from_slice(&line[..row]);
        }
        // Over a see-through background the renderer leaves colour
        // multiplied by its coverage; the frame is handed on undone of that.
        if self.described.as_ref().is_some_and(|scene| scene.background.a < 1.0) {
            let (decode, encode) = (decoding(), encoding());
            for pixel in pixels.chunks_exact_mut(4) {
                let alpha = pixel[3];
                if alpha == 0 || alpha == 255 {
                    continue;
                }
                let covered = f32::from(alpha) / 255.0;
                for channel in &mut pixel[..3] {
                    *channel = encoded(encode, decode[*channel as usize] / covered);
                }
            }
        }
        Ok(pixels)
    }

    /// Makes the renderer's entities match a scene, changing only what
    /// differs from the scene before it.
    fn describe(&mut self, scene: &Scene) -> Result<()> {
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
            check_mesh(&object.mesh, &object.key)?;
        }
        let before = self.described.as_ref();
        let world = self.apps.main.world_mut();

        if before.map(|before| (&before.camera, &before.background, &before.bloom, before.tonemap))
            != Some((&scene.camera, &scene.background, &scene.bloom, scene.tonemap))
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
                Tonemap::Aces => Tonemapping::AcesFitted,
                Tonemap::AgX => Tonemapping::AgX,
                Tonemap::Tony => Tonemapping::TonyMcMapface,
            };
            let mut entity = world.entity_mut(self.camera);
            entity.insert((transform, projection, tonemapping));
            entity.get_mut::<Camera>().expect("the camera entity has a camera").clear_color =
                ClearColorConfig::Custom(color(scene.background));
            match scene.bloom {
                Some(intensity) => {
                    entity.insert(Bloom {
                        intensity,
                        ..Bloom::NATURAL
                    });
                }
                None => {
                    entity.remove::<Bloom>();
                }
            }
        }

        if before.map(|before| &before.ambient) != Some(&scene.ambient) {
            world.insert_resource(GlobalAmbientLight {
                color: color(scene.ambient.color),
                brightness: scene.ambient.brightness,
                ..default()
            });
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
            let placed = match self.objects.remove(&object.key) {
                Some(mut placed) => {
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
                            .resource_mut::<Assets<StandardMaterial>>()
                            .insert(placed.material.id(), material);
                    }
                    world.entity_mut(placed.entity).insert(transform);
                    placed.described = object.clone();
                    placed
                }
                None => {
                    let mesh = build_mesh(&object.mesh, object.material.normal_texture.is_some());
                    let mesh = world.resource_mut::<Assets<Mesh>>().add(mesh);
                    let material = world
                        .resource_mut::<Assets<StandardMaterial>>()
                        .add(build_material(&object.material, &self.textures));
                    let entity = world
                        .spawn((Mesh3d(mesh.clone()), MeshMaterial3d(material.clone()), transform))
                        .id();
                    Placed {
                        entity,
                        described: object.clone(),
                        mesh,
                        material,
                    }
                }
            };
            kept.insert(object.key.clone(), placed);
        }
        for (_, gone) in self.objects.drain() {
            world.despawn(gone.entity);
        }
        self.objects = kept;
        self.described = Some(scene.clone());
        Ok(())
    }
}

fn check_size(width: u32, height: u32) -> Result<()> {
    if width == 0 || height == 0 || width > 8192 || height > 8192 {
        return Err(Error::new(format!(
            "a world frame is from 1 to 8192 pixels each way, not {width} by {height}"
        )));
    }
    Ok(())
}

fn target_texture(device: &wgpu::Device, width: u32, height: u32) -> wgpu::Texture {
    device.create_texture(&wgpu::TextureDescriptor {
        label: Some("sigil world frame"),
        size: wgpu::Extent3d {
            width,
            height,
            depth_or_array_layers: 1,
        },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format: FORMAT,
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT
            | wgpu::TextureUsages::COPY_SRC
            | wgpu::TextureUsages::TEXTURE_BINDING,
        view_formats: &[],
    })
}

/// Makes a view the one the world's camera renders into.
fn aim(world: &mut bevy::ecs::world::World, view: wgpu::TextureView, width: u32, height: u32) {
    world.resource_mut::<ManualTextureViews>().insert(
        TARGET,
        ManualTextureView {
            texture_view: view.into(),
            size: UVec2::new(width, height),
            view_format: FORMAT,
        },
    );
}

fn color(color: sigil_core::Color) -> Color {
    Color::srgba(color.r, color.g, color.b, color.a)
}

fn spawn_light(world: &mut bevy::ecs::world::World, light: &Light) -> Entity {
    match light {
        Light::Directional {
            direction,
            color: tint,
            illuminance,
            shadows,
        } => world
            .spawn((
                DirectionalLight {
                    color: color(*tint),
                    illuminance: *illuminance,
                    shadow_maps_enabled: *shadows,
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
            shadows,
        } => world
            .spawn((
                PointLight {
                    color: color(*tint),
                    intensity: *intensity,
                    range: *range,
                    shadow_maps_enabled: *shadows,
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
            angle,
            shadows,
        } => {
            let toward = Vec3::from(*target) - Vec3::from(*position);
            world
                .spawn((
                    SpotLight {
                        color: color(*tint),
                        intensity: *intensity,
                        range: *range,
                        outer_angle: *angle,
                        inner_angle: *angle * 0.8,
                        shadow_maps_enabled: *shadows,
                        ..default()
                    },
                    Transform::from_translation(Vec3::from(*position)).looking_to(toward, up_for(toward)),
                ))
                .id()
        }
    }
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
            .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, positions.clone())
            .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, normals.clone())
            .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, uvs.clone())
            .with_inserted_indices(Indices::U32(indices.clone())),
    }
}

fn build_material(material: &scene::Material, textures: &HashMap<String, Worn>) -> StandardMaterial {
    let texture = |name: &Option<String>| name.as_ref().and_then(|name| textures.get(name)).map(|worn| worn.handle.clone());
    let [red, green, blue] = material.emissive;
    StandardMaterial {
        base_color: color(material.color),
        base_color_texture: texture(&material.texture),
        emissive: LinearRgba::rgb(red, green, blue),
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
    }
}
