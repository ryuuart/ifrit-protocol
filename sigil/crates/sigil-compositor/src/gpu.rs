use std::sync::{Arc, Mutex, OnceLock, PoisonError};

use sigil_core::{Error, Result};

/// The format every texture a composition reads or writes is in.
pub const FORMAT: wgpu::TextureFormat = wgpu::TextureFormat::Rgba8Unorm;

/// A graphics device, and the helpers that carry pixels onto it and back.
///
/// Every library that draws for one composition draws on the same device,
/// which is what lets a texture made by one be read by another. A host that
/// already has a device wraps it with [`Gpu::from_device`]; with no host,
/// [`Gpu::headless`] opens the machine's own.
///
/// The instance and the adapter the device came from are kept beside it,
/// for a renderer that is started on a device and asks the adapter what
/// the device can do.
#[derive(Clone, Debug)]
pub struct Gpu {
    pub instance: wgpu::Instance,
    pub adapter: wgpu::Adapter,
    pub device: wgpu::Device,
    pub queue: wgpu::Queue,
    name: String,
    /// What was said of the device when it was lost.
    lost: Arc<OnceLock<String>>,
    /// Where the frame handed over last ends among all that the device was
    /// handed, one for every copy of this.
    ended: Arc<Mutex<Option<wgpu::SubmissionIndex>>>,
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
        // A device does only what it was asked for when it was opened, and
        // every renderer that will draw on this one asks for its own: a
        // rasteriser of pictures for little, a 3D renderer for whatever the
        // adapter has. So the device is opened with all the adapter offers,
        // short of what is still experimental, and with the adapter's own
        // limits, which also lets a frame be as large as the adapter can
        // make a texture.
        let mut features = adapter.features() - wgpu::Features::all_experimental_mask();
        if info.device_type == wgpu::DeviceType::DiscreteGpu {
            // Mapping a buffer that is also drawn from keeps it in memory
            // both sides can reach, which a separate card pays for on
            // every use.
            features.remove(wgpu::Features::MAPPABLE_PRIMARY_BUFFERS);
        }
        let (device, queue) = pollster::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
            label: Some("sigil"),
            required_features: features,
            required_limits: adapter.limits(),
            ..wgpu::DeviceDescriptor::default()
        }))
        .map_err(|problem| {
            Error::new(format!("the graphics adapter '{}' refused a device: {problem}", info.name))
        })?;
        Ok(Self::from_device(instance, adapter, device, queue))
    }

    /// Wraps a device a host opened, with the instance and the adapter it
    /// opened it from. The device tells what is made here when it is lost, in
    /// place of whoever asked it to before.
    pub fn from_device(
        instance: wgpu::Instance,
        adapter: wgpu::Adapter,
        device: wgpu::Device,
        queue: wgpu::Queue,
    ) -> Self {
        let info = adapter.get_info();
        let lost = Arc::new(OnceLock::new());
        let told = lost.clone();
        device.set_device_lost_callback(move |reason, said| {
            let _ = told.set(if said.is_empty() { format!("{reason:?}") } else { said });
        });
        Self {
            instance,
            adapter,
            device,
            queue,
            name: format!("{} ({:?})", info.name, info.backend),
            lost,
            ended: Arc::default(),
        }
    }

    /// Does `work`, which hands the device commands, and answers what it does,
    /// or an error with the device's own words where the device refused any of
    /// it: what it was handed is not valid, there is no memory for it, or the
    /// device is lost, as it is when it was handed more than it takes, after
    /// which nothing is drawn on it again. Without this the first two end the
    /// program and the last is met by whatever next asks for pixels.
    ///
    /// Only what the thread that calls this hands the device is heard, and a
    /// renderer within `work` that listens to the device for itself hears
    /// nothing.
    pub fn watched<T>(&self, work: impl FnOnce() -> Result<T>) -> Result<T> {
        self.standing()?;
        let filters = [wgpu::ErrorFilter::Validation, wgpu::ErrorFilter::OutOfMemory, wgpu::ErrorFilter::Internal];
        let scopes = filters.map(|filter| self.device.push_error_scope(filter));
        // workaround: `wgpu` panics where it writes into a buffer of a device that
        // was lost a moment before. Nothing `work` left half done is used again,
        // since nothing is drawn on that device again.
        let done = std::panic::catch_unwind(std::panic::AssertUnwindSafe(work));
        // The last opened is closed first.
        let refusals = scopes.into_iter().rev().filter_map(|scope| pollster::block_on(scope.pop()));
        let refusal = refusals.fold(None, |first: Option<wgpu::Error>, next| first.or(Some(next)));
        self.standing()?;
        match refusal {
            Some(problem) => Err(Error::new(format!("the graphics device refused what it was handed: {problem}"))),
            None => done.unwrap_or_else(|panic| std::panic::resume_unwind(panic)),
        }
    }

    /// Hands the device what `encoder` holds, and puts an empty one in its
    /// place.
    pub(crate) fn submit(&self, encoder: &mut wgpu::CommandEncoder) {
        let fresh = self.device.create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("sigil frame") });
        let _ = self.queue.submit([std::mem::replace(encoder, fresh).finish()]);
    }

    /// Says that a frame was handed to the device whole, and waits until the
    /// device is done with the frame before it, or not at all where it is.
    ///
    /// So the device has two frames at most: the one it draws and the one it
    /// goes on with when that is done. With one alone it would stand idle while
    /// the next is described, and a third would hold memory and show what is
    /// older by a frame, and none of it sooner. Whoever hands over frames
    /// calls this after each and before the next is begun: a frame that is
    /// lighter than the time between two is then never waited for, and heavier
    /// ones come as fast as the device draws them. A frame that was refused
    /// partway is ended as any other is, for what was made of it before was
    /// handed over.
    ///
    /// `wgpu` paces only frames that are shown in a window, by the textures its
    /// surface has to give, and a renderer that draws to a texture takes none
    /// of those, so nothing else holds it back.
    pub fn end_frame(&self) -> Result<()> {
        self.watched(|| {
            // Several renderers hand the device commands for one frame, and not all
            // say which, or the device may have refused the last of them. What is
            // handed over here is empty and comes after all of them.
            let before = {
                let mut ended = self.ended.lock().unwrap_or_else(PoisonError::into_inner);
                ended.replace(self.queue.submit([]))
            };
            if let Some(before) = before {
                let done = wgpu::PollType::Wait { submission_index: Some(before), timeout: None };
                let _ = self
                    .device
                    .poll(done)
                    .map_err(|problem| Error::new(format!("the device stopped answering: {problem}")))?;
            }
            Ok(())
        })
    }

    /// An error once the device is lost, which says what was said of it then.
    pub fn standing(&self) -> Result<()> {
        // A device says so when it is next asked how far it has come.
        let _ = self.device.poll(wgpu::PollType::Poll);
        self.lost.get().map_or(Ok(()), |said| {
            Err(Error::new(format!(
                "the graphics device '{}' is lost and draws nothing more ({said}): it was handed more than it takes at once, \
                 or was taken away. All that was made on it is lost with it: start the program again, and have a frame \
                 that drew very much draw less",
                self.name
            )))
        })
    }

    /// The adapter's name and the graphics API it is driven through.
    pub fn adapter(&self) -> &str {
        &self.name
    }

    /// A texture a library can render into and a composition can read.
    ///
    /// It holds sRGB-encoded colour as plain numbers, which is how a
    /// composition reads and writes it. It can also be viewed in the sRGB
    /// form of its format, through which a renderer writes light and the
    /// device does the encoding.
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
            view_formats: &[FORMAT.add_srgb_suffix()],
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
        for pixel in premultiplied.as_chunks_mut::<4>().0 {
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
    /// top. A texture of 8-bit channels is read in either order they come in,
    /// red first or blue first. Everything submitted to the device before the
    /// call is finished first.
    pub fn read(&self, texture: &wgpu::Texture) -> Result<Vec<u8>> {
        self.watched(|| self.copied(texture))
    }

    fn copied(&self, texture: &wgpu::Texture) -> Result<Vec<u8>> {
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
        if matches!(texture.format(), wgpu::TextureFormat::Bgra8Unorm | wgpu::TextureFormat::Bgra8UnormSrgb) {
            for pixel in rgba.as_chunks_mut::<4>().0 {
                pixel.swap(0, 2);
            }
        }
        for pixel in rgba.as_chunks_mut::<4>().0 {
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_device_that_is_lost_says_to_whoever_draws_that_the_program_is_started_again() {
        if std::env::var_os("SIGIL_NO_GPU").is_some() {
            eprintln!("skipped: SIGIL_NO_GPU is set");
            return;
        }
        let gpu = Gpu::headless().expect("a graphics adapter, or SIGIL_NO_GPU set to skip");
        let texture = gpu.texture(4, 4, "drawn before").unwrap();
        gpu.standing().unwrap();
        gpu.device.destroy();
        for refusal in [gpu.standing().err(), gpu.watched(|| Ok(())).err(), gpu.read(&texture).err()] {
            let said = refusal.expect("nothing is drawn on it").to_string();
            assert!(said.contains("is lost") && said.contains("start the program again"), "{said}");
        }
    }
}
