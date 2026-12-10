use sigil_core::{Error, Result};

/// The format every texture a composition reads or writes is in.
pub const FORMAT: wgpu::TextureFormat = wgpu::TextureFormat::Rgba8Unorm;

/// A graphics device, and the helpers that carry pixels onto it and back.
///
/// Every library that draws for one composition draws on the same device,
/// which is what lets a texture made by one be read by another. A host that
/// already has a device wraps it with [`Gpu::from_device`]; with no host,
/// [`Gpu::headless`] opens the machine's own.
#[derive(Clone, Debug)]
pub struct Gpu {
    pub device: wgpu::Device,
    pub queue: wgpu::Queue,
    adapter: String,
}

impl Gpu {
    /// Opens the machine's graphics device with no window. A machine with
    /// no adapter at all, not even a software one, is refused with a
    /// sentence saying so.
    pub fn headless() -> Result<Self> {
        let instance = wgpu::Instance::default();
        let adapter = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions {
            power_preference: wgpu::PowerPreference::HighPerformance,
            ..wgpu::RequestAdapterOptions::default()
        }))
        .map_err(|problem| Error::new(format!("this machine offers no graphics adapter: {problem}")))?;
        let info = adapter.get_info();
        // A device is given the smallest limits every adapter meets unless
        // more is asked for. A frame may be as large as this adapter can
        // make a texture, and as large as it can make the buffer the frame
        // is read back through.
        let offered = adapter.limits();
        let (device, queue) = pollster::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
            label: Some("sigil"),
            required_limits: wgpu::Limits {
                max_texture_dimension_2d: offered.max_texture_dimension_2d,
                max_buffer_size: offered.max_buffer_size,
                ..wgpu::Limits::default()
            },
            ..wgpu::DeviceDescriptor::default()
        }))
        .map_err(|problem| {
            Error::new(format!("the graphics adapter '{}' refused a device: {problem}", info.name))
        })?;
        Ok(Self {
            device,
            queue,
            adapter: format!("{} ({:?})", info.name, info.backend),
        })
    }

    /// Wraps a device a host opened.
    pub fn from_device(device: wgpu::Device, queue: wgpu::Queue, adapter: impl Into<String>) -> Self {
        Self {
            device,
            queue,
            adapter: adapter.into(),
        }
    }

    /// The adapter's name and the graphics API it is driven through.
    pub fn adapter(&self) -> &str {
        &self.adapter
    }

    /// A texture a library can render into and a composition can read.
    pub fn texture(&self, width: u32, height: u32, label: &str) -> Result<wgpu::Texture> {
        let limit = self.device.limits().max_texture_dimension_2d;
        if width == 0 || height == 0 || width > limit || height > limit {
            return Err(Error::new(format!(
                "a texture of {width} by {height} pixels cannot be made: each side must be \
                 between 1 and {limit}"
            )));
        }
        Ok(self.device.create_texture(&wgpu::TextureDescriptor {
            label: Some(label),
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
                | wgpu::TextureUsages::TEXTURE_BINDING
                | wgpu::TextureUsages::COPY_SRC
                | wgpu::TextureUsages::COPY_DST,
            view_formats: &[],
        }))
    }

    /// A texture holding straight-alpha RGBA8 pixels, premultiplied on the
    /// way in as every texture a composition reads is.
    pub fn upload(&self, width: u32, height: u32, rgba: &[u8]) -> Result<wgpu::Texture> {
        if rgba.len() != width as usize * height as usize * 4 {
            return Err(Error::new(format!(
                "{} bytes are not the pixels of a {width} by {height} RGBA image",
                rgba.len()
            )));
        }
        let texture = self.texture(width, height, "sigil upload")?;
        let mut premultiplied = rgba.to_vec();
        for pixel in premultiplied.chunks_exact_mut(4) {
            let alpha = u32::from(pixel[3]);
            if alpha != 255 {
                for channel in &mut pixel[..3] {
                    *channel = ((u32::from(*channel) * alpha + 127) / 255) as u8;
                }
            }
        }
        self.queue.write_texture(
            texture.as_image_copy(),
            &premultiplied,
            wgpu::TexelCopyBufferLayout {
                offset: 0,
                bytes_per_row: Some(width * 4),
                rows_per_image: Some(height),
            },
            texture.size(),
        );
        Ok(texture)
    }

    /// The pixels of a texture as straight-alpha RGBA8, row by row from the
    /// top. Everything submitted to the device before the call is finished
    /// first.
    pub fn read(&self, texture: &wgpu::Texture) -> Result<Vec<u8>> {
        let size = texture.size();
        // A copy into a buffer lays each row on a 256-byte boundary.
        let row_bytes = size.width * 4;
        let padded_row_bytes = row_bytes.div_ceil(wgpu::COPY_BYTES_PER_ROW_ALIGNMENT)
            * wgpu::COPY_BYTES_PER_ROW_ALIGNMENT;
        let buffer = self.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("sigil readback"),
            size: u64::from(padded_row_bytes) * u64::from(size.height),
            usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
            mapped_at_creation: false,
        });
        let mut encoder = self
            .device
            .create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("sigil readback") });
        encoder.copy_texture_to_buffer(
            texture.as_image_copy(),
            wgpu::TexelCopyBufferInfo {
                buffer: &buffer,
                layout: wgpu::TexelCopyBufferLayout {
                    offset: 0,
                    bytes_per_row: Some(padded_row_bytes),
                    rows_per_image: Some(size.height),
                },
            },
            size,
        );
        self.queue.submit([encoder.finish()]);

        let slice = buffer.slice(..);
        let (sender, receiver) = std::sync::mpsc::channel();
        slice.map_async(wgpu::MapMode::Read, move |outcome| {
            let _ = sender.send(outcome);
        });
        self.device
            .poll(wgpu::PollType::wait_indefinitely())
            .map_err(|problem| Error::new(format!("the device stopped answering: {problem}")))?;
        receiver
            .recv()
            .map_err(|_| Error::new("the device dropped the read of its own pixels"))?
            .map_err(|problem| Error::new(format!("the pixels could not be read back: {problem}")))?;

        let mut rgba = Vec::with_capacity((row_bytes * size.height) as usize);
        {
            let mapped = slice
                .get_mapped_range()
                .map_err(|problem| Error::new(format!("the pixels could not be read back: {problem}")))?;
            for row in mapped.chunks_exact(padded_row_bytes as usize) {
                rgba.extend_from_slice(&row[..row_bytes as usize]);
            }
        }
        buffer.unmap();
        for pixel in rgba.chunks_exact_mut(4) {
            let alpha = u32::from(pixel[3]);
            if alpha != 0 && alpha != 255 {
                for channel in &mut pixel[..3] {
                    *channel = ((u32::from(*channel) * 255 + alpha / 2) / alpha).min(255) as u8;
                }
            }
        }
        Ok(rgba)
    }
}
