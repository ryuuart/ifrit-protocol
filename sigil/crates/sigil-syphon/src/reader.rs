use sigil_core::Result;

use crate::client::Client;
use crate::framework;

/// A publication read into a texture of this program's own.
///
/// A publication holds its frame bottom row first, in its own order of
/// colour, on a surface its publisher draws on again whenever it likes.
/// A reader keeps the newest frame the way a program keeps its own
/// textures: copied on the device into one the reader owns, top row
/// first, in the format the reader was made for. Its colour is carried
/// as the publication holds it, value for value.
///
/// Nothing is kept until a frame arrives, and what was kept is let go
/// when the publication leaves.
#[derive(Debug)]
pub struct Reader {
    client: Client,
    format: wgpu::TextureFormat,
    turned: Option<Turned>,
    kept: Option<wgpu::Texture>,
    changes: u64,
}

impl Reader {
    /// A reader of what `client` is open onto, keeping its frames in
    /// `format`.
    pub fn new(client: Client, format: wgpu::TextureFormat) -> Self {
        Self {
            client,
            format,
            turned: None,
            kept: None,
            changes: 0,
        }
    }

    /// Brings what is kept up to the publication's newest frame, and says
    /// whether what is kept changed: a newer frame was copied, or the
    /// publication left and its frame was let go.
    ///
    /// Called on the program's main thread it also turns that thread's
    /// run loop, which is how a program with no window hears of a
    /// publication that started after it; and it is what attaches to one,
    /// so a reader that reads every frame finds the publication when it
    /// comes.
    pub fn read(&mut self, device: &wgpu::Device, queue: &wgpu::Queue) -> Result<bool> {
        framework::turn();
        if self.kept.is_some() && self.client.attached() && !self.client.has_new_frame() {
            return Ok(false);
        }
        let Some(frame) = self.client.frame(device)? else {
            let left = self.kept.take().is_some();
            self.changes += u64::from(left);
            return Ok(left);
        };
        let size = frame.size();
        let kept = match &self.kept {
            Some(kept) if kept.size() == size => kept,
            _ => self.kept.insert(device.create_texture(&wgpu::TextureDescriptor {
                label: Some("syphon frame kept"),
                size,
                mip_level_count: 1,
                sample_count: 1,
                dimension: wgpu::TextureDimension::D2,
                format: self.format,
                usage: wgpu::TextureUsages::RENDER_ATTACHMENT
                    | wgpu::TextureUsages::TEXTURE_BINDING
                    | wgpu::TextureUsages::COPY_SRC,
                view_formats: &[self.format.add_srgb_suffix()],
            })),
        };
        // A frame whose format decodes its colour on the way out of the
        // texture is written through the view that encodes it again on
        // the way in, so the values kept are the values published.
        let written = if frame.format().is_srgb() {
            self.format.add_srgb_suffix()
        } else {
            self.format.remove_srgb_suffix()
        };
        let target = kept.create_view(&wgpu::TextureViewDescriptor {
            format: Some(written),
            ..wgpu::TextureViewDescriptor::default()
        });
        self.turned
            .get_or_insert_with(|| Turned::new(device))
            .draw(device, queue, &frame, &target, written);
        self.changes += 1;
        Ok(true)
    }

    /// The newest frame, top row first, or none while the publication is
    /// not there or has published nothing. The texture is drawn on again
    /// when a newer frame is read.
    pub fn texture(&self) -> Option<&wgpu::Texture> {
        self.kept.as_ref()
    }

    /// How many times what is kept has changed: a number that stays the
    /// same only while [`Reader::texture`] and its pixels do.
    pub fn changes(&self) -> u64 {
        self.changes
    }

    /// The client the frames are read through, which says what
    /// publication they come from.
    pub fn client(&self) -> &Client {
        &self.client
    }
}

/// Copies a texture into a target of the same size with its rows in the
/// other order: the target's top row is the texture's last. Each pixel
/// is read where it is and none is filtered.
const TURNED: &str = "
    @group(0) @binding(0) var frame: texture_2d<f32>;

    @vertex
    fn corner(@builtin(vertex_index) index: u32) -> @builtin(position) vec4<f32> {
        // One triangle that covers the target.
        let at = vec2<f32>(f32((index << 1u) & 2u), f32(index & 2u));
        return vec4<f32>(at * 2.0 - 1.0, 0.0, 1.0);
    }

    @fragment
    fn turned(@builtin(position) at: vec4<f32>) -> @location(0) vec4<f32> {
        let rows = i32(textureDimensions(frame).y);
        return textureLoad(frame, vec2<i32>(i32(at.x), rows - 1 - i32(at.y)), 0);
    }
";

/// The pass that copies a frame turned over, with the pipeline for each
/// format it has been asked to write.
#[derive(Debug)]
struct Turned {
    module: wgpu::ShaderModule,
    bindings: wgpu::BindGroupLayout,
    layout: wgpu::PipelineLayout,
    pipelines: Vec<(wgpu::TextureFormat, wgpu::RenderPipeline)>,
}

impl Turned {
    fn new(device: &wgpu::Device) -> Self {
        let module = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("syphon frame turned"),
            source: wgpu::ShaderSource::Wgsl(TURNED.into()),
        });
        let bindings = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("syphon frame turned"),
            entries: &[wgpu::BindGroupLayoutEntry {
                binding: 0,
                visibility: wgpu::ShaderStages::FRAGMENT,
                ty: wgpu::BindingType::Texture {
                    sample_type: wgpu::TextureSampleType::Float { filterable: false },
                    view_dimension: wgpu::TextureViewDimension::D2,
                    multisampled: false,
                },
                count: None,
            }],
        });
        let layout = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
            label: Some("syphon frame turned"),
            bind_group_layouts: &[Some(&bindings)],
            immediate_size: 0,
        });
        Self {
            module,
            bindings,
            layout,
            pipelines: Vec::new(),
        }
    }

    /// Copies `frame` over the whole of `target`, a view in `format` of a
    /// texture of the frame's size, and hands the copy to the device.
    fn draw(
        &mut self,
        device: &wgpu::Device,
        queue: &wgpu::Queue,
        frame: &wgpu::Texture,
        target: &wgpu::TextureView,
        format: wgpu::TextureFormat,
    ) {
        if !self.pipelines.iter().any(|(written, _)| *written == format) {
            let pipeline = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
                label: Some("syphon frame turned"),
                layout: Some(&self.layout),
                vertex: wgpu::VertexState {
                    module: &self.module,
                    entry_point: Some("corner"),
                    compilation_options: wgpu::PipelineCompilationOptions::default(),
                    buffers: &[],
                },
                primitive: wgpu::PrimitiveState::default(),
                depth_stencil: None,
                multisample: wgpu::MultisampleState::default(),
                fragment: Some(wgpu::FragmentState {
                    module: &self.module,
                    entry_point: Some("turned"),
                    compilation_options: wgpu::PipelineCompilationOptions::default(),
                    targets: &[Some(wgpu::ColorTargetState {
                        format,
                        blend: None,
                        write_mask: wgpu::ColorWrites::ALL,
                    })],
                }),
                multiview_mask: None,
                cache: None,
            });
            self.pipelines.push((format, pipeline));
        }
        let pipeline = self
            .pipelines
            .iter()
            .find_map(|(written, pipeline)| (*written == format).then_some(pipeline))
            .expect("the pipeline for the format was made above");
        let frame = frame.create_view(&wgpu::TextureViewDescriptor::default());
        let bindings = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("syphon frame turned"),
            layout: &self.bindings,
            entries: &[wgpu::BindGroupEntry {
                binding: 0,
                resource: wgpu::BindingResource::TextureView(&frame),
            }],
        });
        let mut encoder =
            device.create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("syphon frame turned") });
        {
            let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("syphon frame turned"),
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view: target,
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
            pass.set_pipeline(pipeline);
            pass.set_bind_group(0, &bindings, &[]);
            pass.draw(0..3, 0..1);
        }
        queue.submit([encoder.finish()]);
    }
}

#[cfg(test)]
mod tests {
    use std::time::{Duration, Instant};

    use sigil_compositor::{FORMAT, Gpu};

    use super::*;
    use crate::Server;

    /// Reads until what the reader keeps changes, or fails when it does
    /// not.
    fn read_a_change(reader: &mut Reader, gpu: &Gpu) {
        let started = Instant::now();
        while !reader.read(&gpu.device, &gpu.queue).unwrap() {
            assert!(started.elapsed() < Duration::from_secs(5), "what the reader keeps did not change");
            std::thread::sleep(Duration::from_millis(10));
        }
    }

    /// Hands the device the pixels written to its textures so far.
    fn publish(server: &Server, gpu: &Gpu, pixels: &[u8]) {
        let frame = gpu.upload(2, 2, pixels).unwrap();
        gpu.queue.submit([]);
        server.publish(&gpu.queue, &frame).unwrap();
    }

    /// A reader keeps the frame published the way up it was published,
    /// keeps the next one in its place, counts each change, and keeps
    /// nothing once the publication has left.
    #[test]
    fn a_reader_keeps_the_newest_frame_the_way_up_it_was_published() {
        let Ok(gpu) = Gpu::headless() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let server = match Server::new(&gpu.device, "sigil-syphon reader test") {
            Ok(server) => server,
            Err(problem) => {
                eprintln!("skipped: {}", problem.message());
                return;
            }
        };
        let mut reader = Reader::new(Client::onto(server.description()).unwrap(), FORMAT);
        assert!(!reader.read(&gpu.device, &gpu.queue).unwrap() && reader.texture().is_none());
        assert_eq!(reader.changes(), 0);

        // Two rows of two: red and green above, blue and clear below.
        let first = [255, 0, 0, 255, 0, 255, 0, 255, 0, 0, 255, 255, 0, 0, 0, 0];
        publish(&server, &gpu, &first);
        read_a_change(&mut reader, &gpu);
        let kept = reader.texture().unwrap();
        assert_eq!((kept.width(), kept.height(), kept.format()), (2, 2, FORMAT));
        assert_eq!(gpu.read(kept).unwrap(), first);
        assert_eq!(reader.changes(), 1);
        assert!(!reader.read(&gpu.device, &gpu.queue).unwrap(), "a frame already kept was read again");

        let second = [255, 255, 255, 255, 0, 0, 0, 255, 255, 255, 0, 255, 0, 255, 255, 255];
        publish(&server, &gpu, &second);
        read_a_change(&mut reader, &gpu);
        assert_eq!(gpu.read(reader.texture().unwrap()).unwrap(), second);
        assert_eq!(reader.changes(), 2);

        drop(server);
        read_a_change(&mut reader, &gpu);
        assert!(reader.texture().is_none());
        assert_eq!(reader.changes(), 3);
    }
}
