//! Scenes rendered by Bevy with no window, one frame a call.

use std::collections::{HashMap, HashSet};
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::time::Duration;

use bevy::app::{AppLabel, SubApps, TerminalCtrlCHandlerPlugin};
use bevy::camera::{ManualTextureViewHandle, RenderTarget};
use bevy::core_pipeline::tonemapping::Tonemapping;
use bevy::light::cluster::GlobalClusterSettings;
use bevy::prelude::*;
use bevy::render::pipelined_rendering::PipelinedRenderingPlugin;
use bevy::render::error_handler::{RenderErrorHandler, RenderErrorPolicy};
use bevy::render::render_resource::{PipelineCache, PollType};
use bevy::render::renderer::{RenderAdapter, RenderAdapterInfo, RenderDevice, RenderInstance, RenderQueue};
use bevy::render::settings::RenderCreation;
use bevy::render::texture::{ManualTextureView, ManualTextureViews};
use bevy::render::{RenderApp, RenderPlugin};
use bevy::render::view::NoIndirectDrawing;
use bevy::window::ExitCondition;
use sigil_core::{Error, Result};

use crate::exchange::{self, Exchange, Rewrite};
use crate::kept::{self, KeptScene, NodeId};
use crate::scene::{Scene, Setting};
use crate::texel::{decoding, encoded, encoding};

mod bodies;
mod described;
mod finish;
mod lights;
mod materials;
mod meshes;
mod shadows;
mod sky;
mod stand;
mod steps;
mod surroundings;
mod textures;
mod through;
mod turns;
mod view;

use described::Described;
use lights::ForgetPlugin;
use meshes::Meshes;
use shadows::{DepthPlugin, Measured};
use sky::SkyPlugin;
use stand::{Painted, Standing};
use surroundings::Surroundings;
use textures::{Pixels, Worn};
use through::ThroughPlugin;
use turns::TurnsPlugin;

/// How many times a frame is rendered again while the renderer is still
/// loading the shaders its pipelines are made from, before the frame is
/// taken as it is.
const PATIENCE: usize = 400;

/// The one texture view a world's camera renders into.
const TARGET: ManualTextureViewHandle = ManualTextureViewHandle(0);

/// The format the renderer writes a frame through. It draws in that of the
/// view it is handed, so with no bloom that is one of plain numbers, and the
/// shader of each surface encodes what it gives: the samples of a pixel, and
/// a surface with what is seen past it, are then mixed as they are in every
/// other picture. A bloom has the renderer draw light in a texture of its own,
/// which the device encodes as sRGB on its way into the frame.
fn format(bloom: bool) -> wgpu::TextureFormat {
    if bloom { exchange::COLOUR } else { exchange::NUMBERS }
}

/// What the graphics device last objected to, kept for the render that
/// was under way to refuse with.
#[derive(Resource)]
struct Objection(String);

/// What the graphics device has objected to since a world last asked.
///
/// workaround: a device tells one listener of what it objects to, and the
/// renderer takes that place when a world starts, so of several worlds on a
/// device only the newest would hear. Each listens for itself while it
/// renders.
#[derive(Clone, Default)]
struct Objections(Arc<Mutex<Option<String>>>);

impl Objections {
    fn listen(&self, device: &wgpu::Device) {
        let heard = self.clone();
        // The first is kept: what follows it is often of its making.
        device.on_uncaptured_error(Arc::new(move |error| {
            let _ = heard.held().get_or_insert_with(|| error.to_string());
        }));
    }

    fn take(&self) -> Option<String> {
        self.held().take()
    }

    fn held(&self) -> MutexGuard<'_, Option<String>> {
        self.0.lock().unwrap_or_else(PoisonError::into_inner)
    }
}

/// A renderer of scenes into frames of one size.
#[allow(missing_debug_implementations)]
pub struct World {
    apps: SubApps,
    device: wgpu::Device,
    queue: wgpu::Queue,
    width: u32,
    height: u32,
    /// How many places of each pixel are looked at.
    samples: Samples,
    /// The world's own frame: what [`World::render`] reads back, and what
    /// a frame over a see-through background is rendered into first.
    target: wgpu::Texture,
    /// What a frame of sixteen samples a pixel is rendered into, twice as
    /// fine each way as the frame.
    fine: Option<wgpu::Texture>,
    /// The passes textures come in and a frame goes out by.
    exchange: Exchange,
    camera: Entity,
    surroundings: Surroundings,
    textures: HashMap<String, Worn>,
    /// What each texture is to be filled with when the world next renders.
    waiting: HashMap<String, Pixels>,
    /// The names that have come to stand for a texture made since the last
    /// scene was shown: what already wears one is to be shown the new one.
    anew: HashSet<String>,
    /// Whether a texture was forgotten since a scene was last shown.
    forgot: bool,
    /// The number that tells this world from others.
    number: u64,
    /// The number of the scene that was last shown, whose things these are.
    shows: Option<u64>,
    standing: Standing,
    painted: Painted,
    meshes: Meshes,
    /// The setting of the scene that was last shown.
    setting: Option<Setting>,
    /// How many times a scene was shown.
    shown: u64,
    described: Described,
    counts: Counts,
    objections: Objections,
}

/// How many places of each pixel of a frame are looked at, which is how many
/// steps the edge of a body has from what is before it to what is behind.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum Samples {
    /// One: a pixel is on a body or off it.
    One,
    /// Four at the edge of a body, and its surface once.
    #[default]
    Four,
    /// Sixteen at the edge of a body, and its surface four times, which takes
    /// up to four times as long to draw. A frame whose sides are over half of
    /// the longest texture the device has is drawn as with four.
    //
    // The renderer has nothing between the two that serves. Eight samples it
    // knows, and the graphics devices of the Mac do not have. Its `Fxaa` and its
    // `Smaa` smooth a finished picture, whose samples are one number a pixel by
    // then, and find edges by contrast: the thin strokes of small type are taken
    // for edges and paled, however many samples there were. Over one sample a
    // pixel, which is what `Smaa` is made for, a bar less than a pixel wide is a
    // row of dashes already and stays one. What goes by the frames before has none
    // to go by in one drawn once.
    Sixteen,
}

/// What a world did for its renderer since it was made. Each number only
/// goes up, so what was done in between is one reading less another.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Counts {
    /// Bodies, groups and lights that stood already and were placed elsewhere,
    /// one write of a transform each.
    pub placed: u64,
    /// Lights made, or written for anything but where they are.
    pub lights: u64,
    /// Meshes made or written.
    pub meshes: u64,
    /// Materials made or written, each once however many bodies wear it, and
    /// once more where some of them have colours of their own and some have not.
    pub painted: u64,
    /// Times how deep the scene is was worked out, which goes through every
    /// body.
    pub measured: u64,
}

impl World {
    /// The most pixels a frame may have either way.
    pub const LARGEST_SIDE: u32 = 8192;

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
            app.add_plugins(finish::Finishing);
            app.add_plugins(SkyPlugin);
            app.add_plugins(ThroughPlugin);
            app.add_plugins(TurnsPlugin);
            app.add_plugins(DepthPlugin);
            app.add_plugins(ForgetPlugin);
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
            steps::on_one_thread(&mut app);
            // workaround: the renderer can find on the device which lights
            // reach which part of the frame, and then goes by what it read
            // back from the frames before: lights are left out of the first
            // frames, and of those after many lights come at once. Found on
            // the processor, they are found from the frame's own scene.
            app.world_mut().resource_mut::<GlobalClusterSettings>().gpu_clustering = None;
            let surroundings = Surroundings::new(app.world_mut());
            let mut apps = std::mem::take(app.sub_apps_mut());
            // The renderer readies itself in its first step, and skips that
            // for good if the device objects to anything before it. Nothing
            // else has drawn on the device for this world yet, so the step
            // is taken here.
            apps.update();
            (apps, surroundings)
        }));
        let Ok((mut apps, mut surroundings)) = started else {
            return Err(Error::new("the renderer of worlds could not start on the graphics device it was handed"));
        };

        surroundings.made(&apps)?;
        let world = apps.main.world_mut();
        let target = target_texture(&device, width, height);
        aim(world, &target, false);
        let exchange = Exchange::new(&device);
        let camera = world
            .spawn((
                Camera3d::default(),
                // Left to the device, the bodies of one draw take their places
                // in it in whatever order it gets to them, so those that are
                // seen through would be drawn in another order now and then.
                NoIndirectDrawing,
                RenderTarget::TextureView(TARGET),
                Tonemapping::TonyMcMapface,
                Msaa::Sample4,
                shadows::lit_parts(crate::Camera::default().far),
                Transform::IDENTITY,
            ))
            .id();
        // workaround: the renderer culls what a lamp and a spot shade on the
        // device whatever the camera says, and tells the device how large
        // bodies are only where a camera leaves its draws to it, so a body
        // whose middle a light does not reach would shade nothing. This camera
        // draws nothing and is there to be that one.
        let _ = world.spawn(Camera { is_active: false, ..Camera::default() });
        Ok(Self {
            apps,
            device,
            queue,
            width,
            height,
            samples: Samples::default(),
            target,
            fine: None,
            exchange,
            camera,
            surroundings,
            textures: HashMap::new(),
            waiting: HashMap::new(),
            anew: HashSet::new(),
            forgot: false,
            number: kept::number(),
            shows: None,
            standing: Standing::new(),
            painted: Painted::new(),
            meshes: Meshes::default(),
            setting: None,
            shown: 0,
            described: Described::default(),
            counts: Counts::default(),
            objections: Objections::default(),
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
        self.refine();
        Ok(())
    }

    /// How many places of each pixel are looked at.
    pub fn samples(&self) -> Samples {
        self.samples
    }

    /// Says how many places of each pixel are looked at from now on, four
    /// unless it is said.
    pub fn sample(&mut self, samples: Samples) {
        if samples == self.samples {
            return;
        }
        self.samples = samples;
        let each = if samples == Samples::One { Msaa::Off } else { Msaa::Sample4 };
        let _ = self.apps.main.world_mut().entity_mut(self.camera).insert(each);
        self.refine();
    }

    /// Makes the finer frame the size and the samples ask for, or lets go of
    /// the one there was.
    fn refine(&mut self) {
        let (width, height) = (2 * self.width, 2 * self.height);
        let before = self.fine.is_some();
        let fits = width.max(height) <= self.device.limits().max_texture_dimension_2d;
        self.fine = (self.samples == Samples::Sixteen && fits).then(|| target_texture(&self.device, width, height));
        if self.fine.is_some() != before {
            // A light is told how fine a frame it is seen in, so what stands
            // is stood up again.
            self.shows = None;
        }
    }

    /// What the world did so far.
    pub fn counts(&self) -> Counts {
        let measured = self.apps.main.world().resource::<Measured>().0;
        Counts { meshes: self.meshes.built, measured, ..self.counts }
    }

    /// Renders a scene and returns the frame as straight sRGB red, green,
    /// blue and alpha, a byte each, top row first.
    ///
    /// What the scene says is brought by comparison into one the world keeps,
    /// which is then shown as [`render_kept`](Self::render_kept) shows one.
    pub fn render(&mut self, scene: &Scene) -> Result<Vec<u8>> {
        self.described(scene, |world, kept, named| world.show(kept, named))
    }

    /// Renders a scene into a texture of the world's device, where it
    /// stays: encoded colour multiplied by its coverage, as a composition
    /// reads a texture.
    ///
    /// `target` is a view of a texture of the frame's size in
    /// `Rgba8Unorm` that may also be viewed as `Rgba8UnormSrgb`, which is
    /// how one with a bloom is written. The frame is on the device's queue when
    /// this returns, ahead of anything submitted after.
    pub fn render_into(&mut self, scene: &Scene, target: &wgpu::TextureView) -> Result<()> {
        self.described(scene, |world, kept, named| world.show_into(kept, named, target))
    }

    /// Renders a kept scene as [`render`](Self::render) does a described
    /// one.
    ///
    /// The world makes what changed since it last showed the scene. After
    /// another scene, described or kept, it lets go of all that stood in
    /// that one and stands this one up whole.
    pub fn render_kept(&mut self, scene: &mut KeptScene) -> Result<Vec<u8>> {
        self.show(scene, &|node| format!("node {node}"))
    }

    /// Renders a kept scene into a texture of the world's device, as
    /// [`render_into`](Self::render_into) does a described one.
    pub fn render_kept_into(&mut self, scene: &mut KeptScene, target: &wgpu::TextureView) -> Result<()> {
        self.show_into(scene, &|node| format!("node {node}"), target)
    }

    /// Brings a described scene into the one kept for it, and shows that.
    fn described<T>(
        &mut self,
        scene: &Scene,
        show: impl FnOnce(&mut Self, &mut KeptScene, &dyn Fn(NodeId) -> String) -> Result<T>,
    ) -> Result<T> {
        let mut described = std::mem::take(&mut self.described);
        let shown = match described.describe(scene) {
            Ok(()) => show(self, &mut described.kept, &|node| described.keys.named(node)),
            Err(refused) => Err(refused.into()),
        };
        self.described = described;
        shown
    }

    fn show(&mut self, scene: &mut KeptScene, named: &dyn Fn(NodeId) -> String) -> Result<Vec<u8>> {
        if self.fine.is_some() {
            let own = seen_as(&self.target, exchange::NUMBERS);
            self.show_into(scene, named, &own)?;
        } else {
            let own = self.target.clone();
            self.draw(scene, named, &own)?;
        }
        self.read()
    }

    fn show_into(
        &mut self,
        scene: &mut KeptScene,
        named: &dyn Fn(NodeId) -> String,
        target: &wgpu::TextureView,
    ) -> Result<()> {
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
        let bloom = scene.setting().bloom.is_some();
        if let Some(fine) = self.fine.clone() {
            self.draw(scene, named, &fine)?;
            let gather = if bloom { &self.exchange.gather_light } else { &self.exchange.gather };
            self.carry(gather, &fine, bloom, target);
        } else if bloom && scene.setting().background.a < 1.0 {
            // Under a bloom and over a see-through background the renderer
            // leaves light multiplied by its coverage, which is not what
            // encoded colour multiplied by its coverage holds; the frame is
            // rendered apart and carried over.
            let own = self.target.clone();
            self.draw(scene, named, &own)?;
            self.carry(&self.exchange.uncover, &own, bloom, target);
        } else {
            self.draw(scene, named, texture)?;
        }
        Ok(())
    }

    /// Has the device write `target` from a frame that was rendered apart.
    fn carry(&self, pass: &Rewrite, from: &wgpu::Texture, bloom: bool, target: &wgpu::TextureView) {
        let from = seen_as(from, format(bloom));
        let mut encoder = self.device.create_command_encoder(&wgpu::CommandEncoderDescriptor {
            label: Some("sigil world frame"),
        });
        pass.run(&self.device, &mut encoder, &from, target);
        let _ = self.queue.submit([encoder.finish()]);
    }

    /// The graphics device the world renders on, and its queue.
    pub fn device(&self) -> (&wgpu::Device, &wgpu::Queue) {
        (&self.device, &self.queue)
    }

    /// Renders a scene into a texture, as [`format`] says.
    fn draw(
        &mut self,
        scene: &mut KeptScene,
        named: &dyn Fn(NodeId) -> String,
        into: &wgpu::Texture,
    ) -> Result<()> {
        self.objections.listen(&self.device);
        if let Some(environment) = &scene.setting().environment {
            self.surroundings.check(&self.apps, environment, &self.textures)?;
        }
        self.stand(scene, named)?;
        let environment = scene.setting().environment.as_ref();
        self.turn_to_panorama(environment);
        let world = self.apps.main.world_mut();
        aim(world, into, scene.setting().bloom.is_some());
        // The camera sizes itself from its target when the target is set.
        world.entity_mut(self.camera).insert(RenderTarget::TextureView(TARGET));
        self.fill()?;
        self.surround(environment);
        let render = RenderApp.intern();
        for _ in 0..PATIENCE {
            let filters = self.surroundings.filtering() && self.surroundings.ready(&self.apps);
            self.apps.update();
            if filters {
                self.surroundings.filtered(&mut self.apps);
            }
            let loading = self
                .apps
                .sub_apps
                .get(&render)
                .and_then(|app| app.world().get_resource::<PipelineCache>())
                .is_some_and(|cache| cache.waiting_pipelines().next().is_some());
            // A panorama is filtered ahead of the frame, in the same step, so
            // the frame of the step that filtered it shows it.
            if !loading && !self.surroundings.filtering() {
                break;
            }
            // Shaders are read on other threads; a moment lets them land.
            std::thread::sleep(Duration::from_millis(2));
        }
        let told = self.apps.main.world_mut().remove_resource::<Objection>().map(|Objection(objection)| objection);
        match self.objections.take().or(told) {
            Some(objection) => {
                self.surroundings.doubt();
                Err(Error::new(format!(
                    "the graphics device objected while a world rendered ({objection}); the device is \
                     shared, so the cause may lie with whatever else draws on it"
                )))
            }
            None if self.surroundings.filtering() => {
                Err(Error::new("the renderer did not come to filter the scene's environment"))
            }
            None => Ok(()),
        }
    }

    /// The target's pixels, copied off the device.
    ///
    /// The renderer's own `Readback` reads an image that is an asset of its
    /// own, and the target is a texture of the device that it was shown a view
    /// of. A frame gathered from a finer one is written once the renderer is
    /// done, so within its frame there would be nothing to read yet.
    fn read(&self) -> Result<Vec<u8>> {
        // Rows in a copy are padded to the device's row alignment.
        let row = self.width as usize * 4;
        let padded = RenderDevice::align_copy_bytes_per_row(row);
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
        // Over a see-through background a frame holds encoded colour multiplied
        // by its coverage, but for one that the renderer left under a bloom,
        // which holds light so; the frame is handed on undone of that.
        let bloom = self.setting.as_ref().is_some_and(|setting| setting.bloom.is_some());
        let encoded_so = self.fine.is_some() || !bloom;
        if self.setting.as_ref().is_some_and(|setting| setting.background.a < 1.0) {
            let (decode, encode) = (decoding(), encoding());
            for pixel in pixels.as_chunks_mut::<4>().0 {
                let alpha = pixel[3];
                if alpha == 0 || alpha == 255 {
                    continue;
                }
                let covered = f32::from(alpha) / 255.0;
                for channel in &mut pixel[..3] {
                    *channel = if encoded_so {
                        (f32::from(*channel) / covered).round().min(255.0) as u8
                    } else {
                        encoded(encode, decode[*channel as usize] / covered)
                    };
                }
            }
        }
        Ok(pixels)
    }
}

fn check_size(width: u32, height: u32) -> Result<()> {
    if width == 0 || height == 0 || width.max(height) > World::LARGEST_SIDE {
        return Err(Error::new(format!(
            "a world frame is from 1 to {} pixels each way, not {width} by {height}",
            World::LARGEST_SIDE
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
        format: exchange::COLOUR,
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT
            | wgpu::TextureUsages::COPY_SRC
            | wgpu::TextureUsages::TEXTURE_BINDING,
        view_formats: &[exchange::NUMBERS],
    })
}

fn seen_as(texture: &wgpu::Texture, format: wgpu::TextureFormat) -> wgpu::TextureView {
    texture.create_view(&wgpu::TextureViewDescriptor {
        format: Some(format),
        ..wgpu::TextureViewDescriptor::default()
    })
}

/// Has the world's camera render into a texture.
fn aim(world: &mut bevy::ecs::world::World, texture: &wgpu::Texture, bloom: bool) {
    let view_format = format(bloom);
    world.resource_mut::<ManualTextureViews>().insert(
        TARGET,
        ManualTextureView {
            texture_view: seen_as(texture, view_format).into(),
            size: UVec2::new(texture.width(), texture.height()),
            view_format,
        },
    );
}

/// A small world for a test, or none where `SIGIL_NO_GPU` skips those that
/// need a graphics device.
#[cfg(test)]
pub(crate) fn on_a_device() -> Option<World> {
    if std::env::var_os("SIGIL_NO_GPU").is_some() {
        return None;
    }
    let instance = wgpu::Instance::default();
    let adapter = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions::default()))
        .expect("a graphics adapter, or SIGIL_NO_GPU to skip");
    let (device, queue) = pollster::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
        required_features: adapter.features() - wgpu::Features::all_experimental_mask(),
        required_limits: adapter.limits(),
        ..wgpu::DeviceDescriptor::default()
    }))
    .expect("a device from the adapter");
    Some(World::on(instance, adapter, device, queue, 16, 16).expect("a world on the device"))
}
