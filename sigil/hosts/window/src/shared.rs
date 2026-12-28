//! The frame as a texture the sketch's process shares.
//!
//! On a Mac a sketch run with `--syphon` publishes each frame as a
//! texture on the graphics device, and says so in its status with the
//! publication's identity. The window's renderer reads that texture on its
//! own device and draws it into an image a sprite shows, so a frame
//! reaches the window without its pixels crossing a CPU in either process.
//!
//! The window and its renderer run apart, so they tell one another what
//! they know through [`Shared`]: the window says which publication to
//! read and which image to draw it into, and the renderer says how large
//! the publication's frame is and when the image holds one.
//!
//! On any other system nothing is published, [`Shared::available`] says
//! so, and the window shows the pixels it is sent.

use std::sync::{Arc, Mutex};

use bevy::prelude::*;

/// What the window and its renderer tell one another.
#[derive(Debug, Default)]
struct State {
    /// The publication to read, by its identity.
    sought: Option<String>,
    /// The image to draw the publication's frame into.
    image: Option<AssetId<Image>>,
    /// How many pixels the publication's frame is, while there is one.
    size: Option<(u32, u32)>,
    /// Whether a frame of the publication was drawn into the image.
    drawn: bool,
}

/// The line between the window and its renderer about the shared texture.
#[derive(Resource, Clone, Debug, Default)]
pub struct Shared(Arc<Mutex<State>>);

impl Shared {
    /// Whether this program can read a shared texture on this machine.
    pub fn available() -> bool {
        #[cfg(target_os = "macos")]
        {
            sigil_syphon::available()
        }
        #[cfg(not(target_os = "macos"))]
        false
    }

    /// Says which publication to read, or none, and the image its frame is
    /// drawn into.
    pub fn seek(&self, identity: Option<&str>, image: AssetId<Image>) {
        let mut state = self.0.lock().expect("the shared state's lock holds");
        if state.sought.as_deref() != identity {
            state.sought = identity.map(str::to_owned);
            state.size = None;
            state.drawn = false;
        }
        state.image = Some(image);
    }

    /// How many pixels the publication's frame is, while there is one to
    /// read.
    pub fn size(&self) -> Option<(u32, u32)> {
        self.0.lock().expect("the shared state's lock holds").size
    }

    /// Whether the image shows the publication. One that comes to be of
    /// another size goes on being shown: the frame that has that size is drawn
    /// into the image in the same turn of the renderer that first has the image
    /// at it.
    pub fn shown(&self) -> bool {
        self.0.lock().expect("the shared state's lock holds").drawn
    }

    /// What the renderer found: how large the publication's frame is, `None`
    /// where there is none, and whether it has drawn it into the image.
    #[cfg_attr(not(target_os = "macos"), allow(dead_code))]
    fn found(&self, size: Option<(u32, u32)>, drawn: bool) {
        let mut state = self.0.lock().expect("the shared state's lock holds");
        state.size = size;
        state.drawn = size.is_some() && (drawn || state.drawn);
    }
}

/// Reads the shared texture in the renderer, where there is one to read.
#[derive(Debug)]
pub struct SharedPlugin;

impl Plugin for SharedPlugin {
    fn build(&self, app: &mut App) {
        let shared = Shared::default();
        app.insert_resource(shared.clone());
        // Without the reader no frame's size is ever told, so the window
        // keeps to the pixels it is sent.
        #[cfg(target_os = "macos")]
        if Shared::available() {
            reader::build(app, shared);
        }
    }
}

#[cfg(target_os = "macos")]
mod reader {
    use std::sync::Mutex;

    use bevy::prelude::*;
    use bevy::render::render_asset::RenderAssets;
    use bevy::render::render_resource::TextureId;
    use bevy::render::renderer::{RenderDevice, RenderQueue};
    use bevy::render::texture::GpuImage;
    use bevy::render::{Render, RenderApp, RenderSystems};

    use super::Shared;

    pub(super) fn build(app: &mut App, shared: Shared) {
        let Some(render) = app.get_sub_app_mut(RenderApp) else {
            return;
        };
        render
            .insert_resource(shared)
            .init_resource::<Reader>()
            .add_systems(Render, read.in_set(RenderSystems::PrepareResources));
    }

    /// The renderer's end: the client of the publication, and what draws
    /// its frame into the image.
    #[derive(Resource, Default)]
    struct Reader {
        /// The publication being read, by its identity, with its client. A
        /// client may move between threads but is used by one at a time,
        /// which the lock states.
        client: Mutex<Option<(String, sigil_syphon::Client)>>,
        upright: Option<Upright>,
        /// The texture a frame was last drawn into: an image made again is
        /// another texture, which holds nothing until it is drawn into.
        target: Option<TextureId>,
    }

    fn read(
        device: Res<RenderDevice>,
        queue: Res<RenderQueue>,
        images: Res<RenderAssets<GpuImage>>,
        shared: Res<Shared>,
        mut reader: ResMut<Reader>,
    ) {
        let (sought, image) = {
            let state = shared.0.lock().expect("the shared state's lock holds");
            (state.sought.clone(), state.image)
        };
        let Reader { client, upright, target } = &mut *reader;
        let client = client.get_mut().expect("the client's lock holds");
        if client.as_ref().map(|(identity, _)| identity) != sought.as_ref() {
            *client = sought.and_then(|identity| {
                let client = sigil_syphon::Client::identified(&identity).ok()?;
                Some((identity, client))
            });
            *target = None;
        }
        let Some((_, client)) = client.as_mut() else {
            shared.found(None, false);
            return;
        };
        let into = image.and_then(|image| images.get(image));
        let empty = into.is_some_and(|into| Some(into.texture.id()) != *target);
        if client.attached() && !client.has_new_frame() && !empty {
            return;
        }
        let Ok(Some(frame)) = client.frame(device.wgpu_device()) else {
            shared.found(None, false);
            *target = None;
            return;
        };
        let size = (frame.width(), frame.height());
        // The window makes the image the frame's size once it is told it.
        let fits = into.filter(|into| (into.texture.width(), into.texture.height()) == size);
        let Some(into) = fits else {
            shared.found(Some(size), false);
            return;
        };
        let device = device.wgpu_device();
        upright
            .get_or_insert_with(|| Upright::new(device))
            .draw(device, &queue, &frame, &into.texture);
        *target = Some(into.texture.id());
        shared.found(Some(size), true);
    }

    /// A shared frame arrives with its first row at the picture's bottom
    /// and its colour multiplied by its alpha. A sprite takes a picture
    /// the other way up with its colour not multiplied, which is also how
    /// the pixels the window is otherwise sent arrive, so the frame is
    /// drawn across turned over and divided through.
    const UPRIGHT: &str = "
        @group(0) @binding(0) var frame: texture_2d<f32>;
        @group(0) @binding(1) var frame_sampler: sampler;

        struct Corner {
            @builtin(position) position: vec4<f32>,
            @location(0) uv: vec2<f32>,
        }

        @vertex
        fn vertex(@builtin(vertex_index) index: u32) -> Corner {
            // One triangle that covers the target.
            let at = vec2<f32>(f32((index << 1u) & 2u), f32(index & 2u));
            var corner: Corner;
            corner.position = vec4<f32>(at * 2.0 - 1.0, 0.0, 1.0);
            // The target's top is the frame's last row.
            corner.uv = at;
            return corner;
        }

        @fragment
        fn fragment(corner: Corner) -> @location(0) vec4<f32> {
            let color = textureSample(frame, frame_sampler, corner.uv);
            if color.a <= 0.0 {
                return vec4<f32>(0.0);
            }
            return vec4<f32>(color.rgb / color.a, color.a);
        }
    ";

    /// Draws a shared frame into an image a sprite shows.
    struct Upright {
        pipeline: wgpu::RenderPipeline,
        layout: wgpu::BindGroupLayout,
        sampler: wgpu::Sampler,
    }

    impl Upright {
        fn new(device: &wgpu::Device) -> Self {
            let module = device.create_shader_module(wgpu::ShaderModuleDescriptor {
                label: Some("sigil shared frame"),
                source: wgpu::ShaderSource::Wgsl(UPRIGHT.into()),
            });
            let layout = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
                label: Some("sigil shared frame"),
                entries: &[
                    wgpu::BindGroupLayoutEntry {
                        binding: 0,
                        visibility: wgpu::ShaderStages::FRAGMENT,
                        ty: wgpu::BindingType::Texture {
                            sample_type: wgpu::TextureSampleType::Float { filterable: true },
                            view_dimension: wgpu::TextureViewDimension::D2,
                            multisampled: false,
                        },
                        count: None,
                    },
                    wgpu::BindGroupLayoutEntry {
                        binding: 1,
                        visibility: wgpu::ShaderStages::FRAGMENT,
                        ty: wgpu::BindingType::Sampler(wgpu::SamplerBindingType::Filtering),
                        count: None,
                    },
                ],
            });
            let pipeline_layout = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
                label: Some("sigil shared frame"),
                bind_group_layouts: &[Some(&layout)],
                immediate_size: 0,
            });
            let pipeline = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
                label: Some("sigil shared frame"),
                layout: Some(&pipeline_layout),
                vertex: wgpu::VertexState {
                    module: &module,
                    entry_point: Some("vertex"),
                    compilation_options: wgpu::PipelineCompilationOptions::default(),
                    buffers: &[],
                },
                primitive: wgpu::PrimitiveState::default(),
                depth_stencil: None,
                multisample: wgpu::MultisampleState::default(),
                fragment: Some(wgpu::FragmentState {
                    module: &module,
                    entry_point: Some("fragment"),
                    compilation_options: wgpu::PipelineCompilationOptions::default(),
                    targets: &[Some(wgpu::ColorTargetState {
                        format: super::FORMAT,
                        blend: None,
                        write_mask: wgpu::ColorWrites::ALL,
                    })],
                }),
                multiview_mask: None,
                cache: None,
            });
            let sampler = device.create_sampler(&wgpu::SamplerDescriptor {
                label: Some("sigil shared frame"),
                ..wgpu::SamplerDescriptor::default()
            });
            Self {
                pipeline,
                layout,
                sampler,
            }
        }

        fn draw(&self, device: &wgpu::Device, queue: &wgpu::Queue, frame: &wgpu::Texture, into: &wgpu::Texture) {
            let frame = frame.create_view(&wgpu::TextureViewDescriptor::default());
            let into = into.create_view(&wgpu::TextureViewDescriptor::default());
            let bindings = device.create_bind_group(&wgpu::BindGroupDescriptor {
                label: Some("sigil shared frame"),
                layout: &self.layout,
                entries: &[
                    wgpu::BindGroupEntry {
                        binding: 0,
                        resource: wgpu::BindingResource::TextureView(&frame),
                    },
                    wgpu::BindGroupEntry {
                        binding: 1,
                        resource: wgpu::BindingResource::Sampler(&self.sampler),
                    },
                ],
            });
            let mut encoder = device.create_command_encoder(&wgpu::CommandEncoderDescriptor {
                label: Some("sigil shared frame"),
            });
            {
                let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                    label: Some("sigil shared frame"),
                    color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                        view: &into,
                        depth_slice: None,
                        resolve_target: None,
                        ops: wgpu::Operations {
                            load: wgpu::LoadOp::Clear(wgpu::Color::TRANSPARENT),
                            store: wgpu::StoreOp::Store,
                        },
                    })],
                    depth_stencil_attachment: None,
                    timestamp_writes: None,
                    occlusion_query_set: None,
                    multiview_mask: None,
                });
                pass.set_pipeline(&self.pipeline);
                pass.set_bind_group(0, &bindings, &[]);
                pass.draw(0..3, 0..1);
            }
            queue.submit([encoder.finish()]);
        }
    }
}

/// The format of the image a shared frame is drawn into: the frame's
/// colour as it is encoded, which the sprite reads through a view that
/// decodes it.
#[cfg(target_os = "macos")]
const FORMAT: wgpu::TextureFormat = wgpu::TextureFormat::Rgba8Unorm;

/// An image of `width` by `height` pixels for a shared frame to be drawn
/// into and a sprite to show.
pub fn image(width: u32, height: u32) -> Image {
    use bevy::render::render_resource::TextureFormat;

    Image::new_target_texture(width, height, TextureFormat::Rgba8Unorm, Some(TextureFormat::Rgba8UnormSrgb))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_publication_is_shown_through_a_change_of_its_size_and_until_it_goes() {
        let shared = Shared::default();
        shared.seek(Some("one"), AssetId::default());
        shared.found(Some((8, 4)), false);
        assert!(!shared.shown());
        shared.found(Some((8, 4)), true);
        shared.found(Some((2, 1)), false);
        assert_eq!((shared.shown(), shared.size()), (true, Some((2, 1))));
        shared.found(None, false);
        shared.found(Some((2, 1)), false);
        assert!(!shared.shown());
        shared.found(Some((2, 1)), true);
        shared.seek(Some("another"), AssetId::default());
        assert_eq!((shared.shown(), shared.size()), (false, None));
    }
}
