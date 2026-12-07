//! Scenes rendered by Bevy with no window, one frame a call.

use std::collections::HashMap;
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::sync::OnceLock;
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
use bevy::render::render_resource::{Extent3d, PipelineCache, PollType, TextureDimension, TextureFormat};
use bevy::render::renderer::{RenderDevice, RenderQueue};
use bevy::render::texture::{ManualTextureView, ManualTextureViews};
use bevy::render::{RenderApp, RenderPlugin};
use bevy::window::ExitCondition;
use sigil_core::{Error, Result};

use crate::scene::{self, Alpha, Light, Scene, Tonemap};

/// How many times a frame is rendered again while the renderer is still
/// loading the shaders its pipelines are made from, before the frame is
/// taken as it is.
const PATIENCE: usize = 400;

/// The one texture view a world's camera renders into.
const TARGET: ManualTextureViewHandle = ManualTextureViewHandle(0);

/// The format of a world's frames: sRGB encoded, as every other surface is.
const FORMAT: wgpu::TextureFormat = wgpu::TextureFormat::Rgba8UnormSrgb;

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
    target: wgpu::Texture,
    camera: Entity,
    textures: HashMap<String, Handle<Image>>,
    objects: HashMap<String, Placed>,
    lights: Vec<Entity>,
    lit: Vec<Light>,
    described: Option<Scene>,
}

impl World {
    /// Opens the machine's graphics device and readies a frame of
    /// `width` by `height` pixels.
    pub fn new(width: u32, height: u32) -> Result<Self> {
        check_size(width, height)?;
        // The renderer panics where it finds no adapter; here that is a
        // refusal the caller can read.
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
            app.finish();
            app.cleanup();
            std::mem::take(app.sub_apps_mut())
        }));
        let Ok(mut apps) = started else {
            return Err(Error::new("this machine offers no graphics adapter a world can render on"));
        };

        let world = apps.main.world_mut();
        let Some(device) = world.get_resource::<RenderDevice>() else {
            return Err(Error::new("this machine offers no graphics adapter a world can render on"));
        };
        let device = device.wgpu_device().clone();
        let queue: wgpu::Queue = (**world.resource::<RenderQueue>()).clone();
        let target = target_texture(&device, width, height);
        show(world, &target, width, height);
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
            camera,
            textures: HashMap::new(),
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
        let world = self.apps.main.world_mut();
        show(world, &self.target, width, height);
        // The camera sizes itself from its target when the target is set.
        world.entity_mut(self.camera).insert(RenderTarget::TextureView(TARGET));
        self.width = width;
        self.height = height;
        Ok(())
    }

    /// Gives a texture name its pixels: `width * height` of straight sRGB
    /// red, green, blue and alpha, a byte each, top row first. A name set
    /// again shows its new pixels from the next render.
    pub fn set_texture(&mut self, name: &str, width: u32, height: u32, rgba: Vec<u8>) -> Result<()> {
        if width == 0 || height == 0 || rgba.len() != width as usize * height as usize * 4 {
            return Err(Error::new(format!(
                "the texture '{name}' is {width} by {height}, which is not what {} bytes hold",
                rgba.len()
            )));
        }
        let (data, levels) = with_smaller_levels(width, height, rgba);
        let mut image = Image::new_uninit(
            Extent3d {
                width,
                height,
                depth_or_array_layers: 1,
            },
            TextureDimension::D2,
            TextureFormat::Rgba8UnormSrgb,
            RenderAssetUsages::RENDER_WORLD,
        );
        image.data = Some(data);
        image.texture_descriptor.mip_level_count = levels;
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
        match self.textures.get(name) {
            Some(handle) => {
                let _ = world.resource_mut::<Assets<Image>>().insert(handle.id(), image);
                // A material shows a texture's new pixels once the
                // material itself is seen to have changed.
                let mut materials = world.resource_mut::<Assets<StandardMaterial>>();
                for placed in self.objects.values() {
                    let wears = [&placed.described.material.texture, &placed.described.material.emissive_texture]
                        .into_iter()
                        .flatten()
                        .any(|worn| worn == name);
                    if wears && let Some(material) = materials.get_mut(placed.material.id()) {
                        let _ = material.into_inner();
                    }
                }
            }
            None => {
                let handle = world.resource_mut::<Assets<Image>>().add(image);
                self.textures.insert(name.to_owned(), handle);
            }
        }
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
    }

    /// Renders a scene and returns the frame as straight sRGB red, green,
    /// blue and alpha, a byte each, top row first.
    pub fn render(&mut self, scene: &Scene) -> Result<Vec<u8>> {
        self.describe(scene)?;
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
        self.read()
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
            for name in [&object.material.texture, &object.material.emissive_texture].into_iter().flatten() {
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
                    if placed.described.mesh != object.mesh {
                        let mesh = build_mesh(&object.mesh);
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
                    let mesh = world.resource_mut::<Assets<Mesh>>().add(build_mesh(&object.mesh));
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

/// Makes a texture the one the world's camera renders into.
fn show(world: &mut bevy::ecs::world::World, target: &wgpu::Texture, width: u32, height: u32) {
    let view = target.create_view(&wgpu::TextureViewDescriptor::default());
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

fn build_mesh(mesh: &scene::Mesh) -> Mesh {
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

fn build_material(material: &scene::Material, textures: &HashMap<String, Handle<Image>>) -> StandardMaterial {
    let texture = |name: &Option<String>| name.as_ref().and_then(|name| textures.get(name)).cloned();
    let [red, green, blue] = material.emissive;
    StandardMaterial {
        base_color: color(material.color),
        base_color_texture: texture(&material.texture),
        emissive: LinearRgba::rgb(red, green, blue),
        emissive_texture: texture(&material.emissive_texture),
        metallic: material.metallic,
        perceptual_roughness: material.roughness,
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

/// A texture's pixels followed by each smaller level of it, down to one
/// pixel, and how many levels that is.
///
/// Bevy makes smaller levels in a compute pass over storage textures, which
/// an sRGB texture cannot be bound as, so the levels are made here. Each
/// pixel of a level is the mean of the four above it, taken in linear light
/// and weighted by coverage, so that a see-through edge keeps its colour.
fn with_smaller_levels(width: u32, height: u32, mut data: Vec<u8>) -> (Vec<u8>, u32) {
    let (decode, encode) = (decoding(), encoding());
    let (mut width, mut height) = (width as usize, height as usize);
    let mut start = 0;
    let mut levels = 1;
    while width > 1 || height > 1 {
        let (below_width, below_height) = ((width / 2).max(1), (height / 2).max(1));
        let mut below = Vec::with_capacity(below_width * below_height * 4);
        let above = &data[start..];
        for y in 0..below_height {
            let rows = [y * 2, (y * 2 + 1).min(height - 1)];
            for x in 0..below_width {
                let columns = [x * 2, (x * 2 + 1).min(width - 1)];
                let mut sum = [0.0_f32; 4];
                for row in rows {
                    for column in columns {
                        let at = (row * width + column) * 4;
                        let covered = f32::from(above[at + 3]) / 255.0;
                        for channel in 0..3 {
                            sum[channel] += decode[above[at + channel] as usize] * covered;
                        }
                        sum[3] += covered;
                    }
                }
                for channel in 0..3 {
                    let light = if sum[3] > 0.0 { sum[channel] / sum[3] } else { 0.0 };
                    below.push(encoded(encode, light));
                }
                below.push((sum[3] * 0.25 * 255.0).round() as u8);
            }
        }
        start = data.len();
        data.extend_from_slice(&below);
        (width, height) = (below_width, below_height);
        levels += 1;
    }
    (data, levels)
}

/// How finely linear light is divided where it is turned back into sRGB.
const ENCODING_STEPS: usize = 4096;

/// Linear light for each sRGB byte.
fn decoding() -> &'static [f32; 256] {
    static TABLE: OnceLock<[f32; 256]> = OnceLock::new();
    TABLE.get_or_init(|| {
        std::array::from_fn(|byte| {
            let encoded = byte as f32 / 255.0;
            if encoded <= 0.04045 { encoded / 12.92 } else { ((encoded + 0.055) / 1.055).powf(2.4) }
        })
    })
}

/// The sRGB byte for linear light from nothing to one, in even steps.
fn encoding() -> &'static [u8] {
    static TABLE: OnceLock<Vec<u8>> = OnceLock::new();
    TABLE.get_or_init(|| {
        (0..=ENCODING_STEPS)
            .map(|step| {
                let light = step as f32 / ENCODING_STEPS as f32;
                let encoded = if light <= 0.003_130_8 { light * 12.92 } else { 1.055 * light.powf(1.0 / 2.4) - 0.055 };
                (encoded * 255.0).round() as u8
            })
            .collect()
    })
}

fn encoded(table: &[u8], light: f32) -> u8 {
    table[(light.clamp(0.0, 1.0) * ENCODING_STEPS as f32).round() as usize]
}
