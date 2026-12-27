//! One renderer with a camera and a layer for each of many scenes.

use std::collections::HashMap;
use std::time::Duration;

use bevy::app::{AppLabel, SubApps, TerminalCtrlCHandlerPlugin};
use bevy::asset::RenderAssetUsages;
use bevy::camera::visibility::{RenderLayers, VisibleEntities};
use bevy::camera::{ClearColorConfig, ManualTextureViewHandle, RenderTarget};
use bevy::core_pipeline::tonemapping::Tonemapping;
use bevy::image::{ImageAddressMode, ImageFilterMode, ImageSampler, ImageSamplerDescriptor};
use bevy::light::cluster::{ClusterConfig, GlobalClusterSettings};
use bevy::light::{DirectionalLightShadowMap, PointLightShadowMap};
use bevy::math::DQuat;
use bevy::prelude::*;
use bevy::render::pipelined_rendering::PipelinedRenderingPlugin;
use bevy::render::render_asset::RenderAssets;
use bevy::render::render_resource::{
    Extent3d, PipelineCache, TextureDimension, TextureFormat, TextureUsages, TextureViewDescriptor, TextureViewDimension,
};
use bevy::render::renderer::{RenderAdapter, RenderAdapterInfo, RenderDevice, RenderInstance, RenderQueue};
use bevy::render::settings::RenderCreation;
use bevy::render::texture::{GpuImage, ManualTextureView, ManualTextureViews};
use bevy::render::view::NoIndirectDrawing;
use bevy::render::{RenderApp, RenderPlugin};
use bevy::window::ExitCondition;

use super::finish::{Finish, Finishing};
use super::materials::build_material;
use super::steps;
use super::textures::Worn;
use super::turns::{Turns, TurnsPlugin};
use crate::common::{HIGH, Opened, SHEET, SHEETS, WIDE, drawing, eye, named, pushed, turned, worn};
use crate::source::exchange::{Exchange, NUMBERS, levels};
use sigil_world::Texel;

/// How many times a frame is taken again while the renderer reads its shaders.
const PATIENCE: usize = 400;

/// What one scene is to the renderer.
struct Shown {
    camera: Entity,
    /// What holds its sheets.
    group: Entity,
}

pub(crate) struct Renderer {
    apps: SubApps,
    scenes: Vec<Shown>,
}

impl Renderer {
    /// A renderer of so many scenes, each into a frame of its own, that runs its
    /// systems on the thread that asks for a frame, as a world does, or
    /// `on_many`.
    pub(crate) fn new(opened: &Opened, frames: &[wgpu::Texture], on_many: bool) -> Self {
        let mut app = App::new();
        app.add_plugins(
            DefaultPlugins
                .set(WindowPlugin { primary_window: None, exit_condition: ExitCondition::DontExit, ..default() })
                .set(RenderPlugin {
                    render_creation: RenderCreation::manual(
                        RenderDevice::from(opened.device.clone()),
                        RenderQueue::new(opened.queue.clone()),
                        RenderAdapterInfo::new(opened.adapter.get_info()),
                        RenderAdapter::new(opened.adapter.clone()),
                        RenderInstance::new(opened.instance.clone()),
                    ),
                    synchronous_pipeline_compilation: true,
                    ..default()
                })
                .disable::<PipelinedRenderingPlugin>()
                .disable::<TerminalCtrlCHandlerPlugin>(),
        );
        app.add_plugins((Finishing, TurnsPlugin));
        app.finish();
        app.cleanup();
        if !on_many {
            steps::on_one_thread(&mut app);
        }
        app.insert_resource(GlobalAmbientLight::NONE);
        app.insert_resource(PointLightShadowMap { size: 1 });
        app.insert_resource(DirectionalLightShadowMap { size: 1 });
        app.world_mut().resource_mut::<GlobalClusterSettings>().gpu_clustering = None;
        let mut apps = std::mem::take(app.sub_apps_mut());
        apps.update();

        let world = apps.main.world_mut();
        let around = world.resource_mut::<Assets<Image>>().add(white());
        let mut images = HashMap::new();
        for scene in 0..frames.len() {
            for sheet in 0..SHEETS {
                let handle = world.resource_mut::<Assets<Image>>().add(empty());
                let _ = images.insert(named(scene, sheet), Worn { handle });
            }
        }
        let mesh: Mesh = Rectangle::new(SHEET[0] as f32, SHEET[1] as f32).into();
        let mesh = world.resource_mut::<Assets<Mesh>>().add(mesh);
        let mut turns = Vec::new();
        let scenes = frames.iter().enumerate().map(|(number, frame)| {
            let layer = RenderLayers::layer(number + 1);
            let sheets: Vec<_> = (0..SHEETS)
                .map(|sheet| {
                    let made = build_material(&worn(named(number, sheet)), &images, false);
                    let material = world.resource_mut::<Assets<Finish>>().add(made);
                    let stands = Transform::from_translation(pushed(sheet).into());
                    world.spawn((Mesh3d(mesh.clone()), MeshMaterial3d(material), stands, layer.clone())).id()
                })
                .collect();
            turns.extend(&sheets);
            let group = world.spawn((Transform::IDENTITY, Visibility::Inherited)).add_children(&sheets).id();
            let target = ManualTextureViewHandle(number as u32);
            let view = frame.create_view(&wgpu::TextureViewDescriptor { format: Some(NUMBERS), ..default() });
            let size = UVec2::new(frame.width(), frame.height());
            let view = ManualTextureView { texture_view: view.into(), size, view_format: NUMBERS };
            let _ = world.resource_mut::<ManualTextureViews>().insert(target, view);
            let eye = eye(1);
            let camera = world
                .spawn((
                    Camera3d::default(),
                    Camera { clear_color: ClearColorConfig::Custom(Color::NONE), ..default() },
                    Projection::Perspective(PerspectiveProjection { fov: eye.fov, near: eye.near, far: eye.far, ..default() }),
                    Transform::from_translation(eye.position.into()),
                    RenderTarget::TextureView(target),
                    NoIndirectDrawing,
                    Tonemapping::TonyMcMapface,
                    Msaa::Sample4,
                    ClusterConfig::Single,
                    layer,
                    EnvironmentMapLight { diffuse_map: around.clone(), specular_map: around.clone(), intensity: 0.0, ..default() },
                ))
                .id();
            Shown { camera, group }
        });
        let scenes = scenes.collect();
        world.insert_resource(Turns(turns));
        let mut renderer = Self { apps, scenes };
        renderer.apps.update();
        renderer.fill(opened, &images);
        renderer
    }

    /// Gives every drawing its pixels, and the smaller ones a sheet that is far off is read from.
    fn fill(&self, opened: &Opened, images: &HashMap<String, Worn>) {
        let made = self.renderer().resource::<RenderAssets<GpuImage>>();
        let exchange = Exchange::new(&opened.device);
        let mut encoder = opened.device.create_command_encoder(&wgpu::CommandEncoderDescriptor::default());
        let [width, height] = SHEET;
        for scene in 0..self.scenes.len() {
            for sheet in 0..SHEETS {
                let texture = &made.get(images[&named(scene, sheet)].handle.id()).expect("a texture the renderer made").texture;
                let layout = wgpu::TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(4 * width), rows_per_image: Some(height) };
                let size = wgpu::Extent3d { width, height, depth_or_array_layers: 1 };
                opened.queue.write_texture(texture.as_image_copy(), &drawing(scene, sheet), layout, size);
                exchange.smaller_levels(&opened.device, &mut encoder, texture, Texel::Color);
            }
        }
        let _ = opened.queue.submit([encoder.finish()]);
    }

    fn renderer(&self) -> &World {
        self.apps.sub_apps.get(&RenderApp.intern()).expect("the renderer runs").world()
    }

    /// Turns some of the scenes to where they are in a frame, and draws all that are awake in one step.
    pub(crate) fn draw(&mut self, moving: std::ops::Range<usize>, frame: usize) {
        for number in moving {
            // Turned as a placing is, to the last digit.
            let [level, upright] = turned(number, frame).map(f64::from);
            let turned = DQuat::from_rotation_y(upright) * DQuat::from_rotation_x(level);
            let stands = Transform::from_rotation(turned.as_quat().normalize());
            let group = self.scenes[number].group;
            let _ = self.apps.main.world_mut().entity_mut(group).insert(stands);
        }
        for _ in 0..PATIENCE {
            self.apps.update();
            if self.renderer().resource::<PipelineCache>().waiting_pipelines().next().is_none() {
                break;
            }
            std::thread::sleep(Duration::from_millis(2));
        }
    }

    /// Has some of the scenes be drawn no more, or drawn again. The renderer goes
    /// through the parts of a view and what was seen in it whether or not its camera
    /// is one that draws, so both are taken from it.
    pub(crate) fn wake(&mut self, scenes: std::ops::Range<usize>, awake: bool) {
        let world = self.apps.main.world_mut();
        for Shown { camera, group } in &self.scenes[scenes] {
            let _ = world.entity_mut(*group).insert(if awake { Visibility::Inherited } else { Visibility::Hidden });
            let mut camera = world.entity_mut(*camera);
            camera.get_mut::<Camera>().expect("a camera").is_active = awake;
            let _ = camera.insert(if awake { ClusterConfig::Single } else { ClusterConfig::None });
            if !awake {
                let _ = camera.insert(VisibleEntities::default());
            }
        }
    }
}

/// A texture for a drawing, made as a world makes one.
fn empty() -> Image {
    let [width, height] = SHEET;
    let size = Extent3d { width, height, depth_or_array_layers: 1 };
    let mut image =
        Image::new_uninit(size, TextureDimension::D2, TextureFormat::Rgba8UnormSrgb, RenderAssetUsages::RENDER_WORLD);
    image.texture_descriptor.mip_level_count = levels(width, height);
    image.texture_descriptor.usage = TextureUsages::TEXTURE_BINDING | TextureUsages::RENDER_ATTACHMENT | TextureUsages::COPY_DST;
    image.texture_descriptor.view_formats = &[TextureFormat::Rgba8Unorm];
    image.sampler = ImageSampler::Descriptor(ImageSamplerDescriptor {
        address_mode_u: ImageAddressMode::ClampToEdge,
        address_mode_v: ImageAddressMode::ClampToEdge,
        mag_filter: ImageFilterMode::Linear,
        min_filter: ImageFilterMode::Linear,
        mipmap_filter: ImageFilterMode::Linear,
        anisotropy_clamp: 16,
        ..default()
    });
    image
}

/// Surroundings of one colour.
fn white() -> Image {
    let size = Extent3d { width: 1, height: 1, depth_or_array_layers: 6 };
    let mut cube =
        Image::new_fill(size, TextureDimension::D2, &[255; 4], TextureFormat::Rgba8UnormSrgb, RenderAssetUsages::RENDER_WORLD);
    cube.texture_view_descriptor = Some(TextureViewDescriptor { dimension: Some(TextureViewDimension::Cube), ..default() });
    cube
}
