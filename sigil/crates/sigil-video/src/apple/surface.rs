use objc2::rc::Retained;
use objc2::runtime::ProtocolObject;
use objc2_core_foundation::{CFRetained, CFString, CGAffineTransform, CGPoint, CGSize};
use objc2_core_media::{CMSampleBuffer, CMTime};
use objc2_core_video::{
    CVImageBufferGetCleanRect, CVPixelBuffer, CVPixelBufferGetHeight, CVPixelBufferGetIOSurface, CVPixelBufferGetWidth,
    kCVImageBufferAlphaChannelMode_StraightAlpha, kCVImageBufferAlphaChannelModeKey,
};
use objc2_metal::{MTLDevice, MTLPixelFormat, MTLTexture, MTLTextureDescriptor, MTLTextureType, MTLTextureUsage};
use wgpu::hal::api::Metal;

use crate::Error;
use crate::conform::{Conform, Difference, FORMAT, fits};

const NOT_METAL: &str = "it is not driven through Metal, by which it and the system's own coders share them";

/// A decoded picture as the framework hands it out.
pub(super) struct Picture {
    buffer: CFRetained<CVPixelBuffer>,
    time: CMTime,
}

impl Picture {
    /// The picture in a sample, if there is one.
    pub(super) fn of(sample: &CMSampleBuffer) -> Option<Self> {
        // SAFETY: getters of a sample that has been handed out whole.
        let (buffer, time) = unsafe { (sample.image_buffer(), sample.presentation_time_stamp()) };
        Some(Self { buffer: buffer?, time })
    }

    /// The time the framework gives it.
    pub(super) fn time(&self) -> CMTime {
        self.time
    }
}

/// Holds a buffer until whatever reads or draws its surface is done with
/// it: while it is held, the pool it is from does not hand the surface out
/// for another picture.
#[derive(Debug)]
pub(super) struct Held(pub(super) CFRetained<CVPixelBuffer>);

impl Held {
    fn let_go(self) {
        drop(self.0);
    }
}

// SAFETY: a CoreFoundation object may be let go on any thread, and a
// buffer is handed from the one that filled it to the one that codes it
// and used by one at a time.
unsafe impl Send for Held {}
// SAFETY: as above; what is reached through a reference is only read.
unsafe impl Sync for Held {}

/// Makes a frame's texture of a decoded picture.
#[derive(Debug)]
pub(super) struct Surfaces {
    device: wgpu::Device,
    queue: wgpu::Queue,
    /// What the file says is seen of its pictures, before it is turned.
    natural: CGSize,
    /// How the file says they are turned.
    transform: CGAffineTransform,
    /// The pass for pictures that are not frames as they are, made for the
    /// first of them.
    conform: Option<Conform>,
}

impl Surfaces {
    pub(super) fn new(
        device: &wgpu::Device,
        queue: &wgpu::Queue,
        natural: CGSize,
        transform: CGAffineTransform,
    ) -> Result<Self, Error> {
        // SAFETY: the Metal device is only looked for.
        if unsafe { device.as_hal::<Metal>() }.is_none() {
            return Err(Error::Device {
                reason: NOT_METAL.to_owned(),
            });
        }
        let surfaces = Self {
            device: device.clone(),
            queue: queue.clone(),
            natural,
            transform,
            conform: None,
        };
        fits(device, surfaces.size())?;
        fits(device, (natural.width as u32, natural.height as u32))?;
        Ok(surfaces)
    }

    /// The size frames are shown at.
    pub(super) fn size(&self) -> (u32, u32) {
        let (_, size) = self.turned();
        let whole = |side: f64| side.round().max(1.0) as u32;
        (whole(size.width), whole(size.height))
    }

    /// The rectangle the picture covers once it is turned: its corner
    /// nearest the origin and its size.
    fn turned(&self) -> (CGPoint, CGSize) {
        let CGAffineTransform { a, b, c, d, .. } = self.transform;
        let (width, height) = (self.natural.width, self.natural.height);
        let across = [0.0, a * width, c * height, a * width + c * height];
        let down = [0.0, b * width, d * height, b * width + d * height];
        let least = |values: [f64; 4]| values.into_iter().fold(f64::INFINITY, f64::min);
        let most = |values: [f64; 4]| values.into_iter().fold(f64::NEG_INFINITY, f64::max);
        let origin = CGPoint::new(least(across), least(down));
        (origin, CGSize::new(most(across) - origin.x, most(down) - origin.y))
    }

    /// The frame `picture` stands for: its own surface where that is
    /// already the frame, and otherwise what the pass makes of it.
    pub(super) fn texture(&mut self, picture: &Picture) -> Result<wgpu::Texture, Error> {
        let texture = over(&self.device, &picture.buffer, Use::Read)?;
        let Some(difference) = self.difference(&picture.buffer) else {
            return Ok(texture);
        };
        let conform = self.conform.get_or_insert_with(|| Conform::new(&self.device, None));
        Ok(conform.frame(&self.device, &self.queue, &[texture], difference))
    }

    /// How the picture in `buffer` differs from its frame, if it does.
    fn difference(&self, buffer: &CVPixelBuffer) -> Option<Difference> {
        // SAFETY: constants of the framework's, and an attachment read off
        // a buffer that is held, its mode not asked for.
        let straight = unsafe {
            buffer
                .attachment(kCVImageBufferAlphaChannelModeKey, std::ptr::null_mut())
                .and_then(|mode| Some(*mode.downcast_ref::<CFString>()? == *kCVImageBufferAlphaChannelMode_StraightAlpha))
                .unwrap_or(false)
        };
        let (wide, high) = (CVPixelBufferGetWidth(buffer) as f64, CVPixelBufferGetHeight(buffer) as f64);
        let clean = CVImageBufferGetCleanRect(buffer);
        let CGAffineTransform { a, b, c, d, .. } = self.transform;
        let (width, height) = self.size();
        let as_it_is = (a, b, c, d) == (1.0, 0.0, 0.0, 1.0)
            && (f64::from(width), f64::from(height)) == (wide, high)
            && (clean.size.width, clean.size.height) == (wide, high);
        if as_it_is && !straight {
            return None;
        }
        // Where on the picture a corner of the frame is: turned back, then
        // taken from the part of the picture that is meant to be seen,
        // which is measured from the picture's bottom left.
        let (origin, turned) = self.turned();
        let scale = a * d - b * c;
        let top = high - clean.origin.y - clean.size.height;
        let corner = |across: f64, down: f64| {
            let (x, y) = (origin.x + across * turned.width, origin.y + down * turned.height);
            let (x, y) = ((d * x - c * y) / scale, (a * y - b * x) / scale);
            [
                ((clean.origin.x + x / self.natural.width * clean.size.width) / wide) as f32,
                ((top + y / self.natural.height * clean.size.height) / high) as f32,
            ]
        };
        Some(Difference {
            width,
            height,
            corners: [corner(0.0, 0.0), corner(1.0, 0.0), corner(0.0, 1.0)],
            straight,
        })
    }
}

/// What the device does with a buffer's surface.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(super) enum Use {
    /// It reads the picture a decoder left there.
    Read,
    /// It draws a picture there, over all of it.
    Draw,
}

/// A texture over the surface of a buffer, which is held until the texture
/// is let go and the device is done with it.
pub(super) fn over(device: &wgpu::Device, buffer: &CFRetained<CVPixelBuffer>, used: Use) -> Result<wgpu::Texture, Error> {
    let refused = |reason: &str| Error::Device { reason: reason.to_owned() };
    let surface = CVPixelBufferGetIOSurface(Some(buffer))
        .ok_or_else(|| refused("a picture lies where the device cannot reach it"))?;
    let (width, height) = (CVPixelBufferGetWidth(buffer), CVPixelBufferGetHeight(buffer));
    // SAFETY: a new description of a plain 2D texture.
    let descriptor = unsafe {
        MTLTextureDescriptor::texture2DDescriptorWithPixelFormat_width_height_mipmapped(
            MTLPixelFormat::BGRA8Unorm,
            width,
            height,
            false,
        )
    };
    let (metal_usage, usage, state) = match used {
        Use::Read => (
            MTLTextureUsage::ShaderRead,
            wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_SRC,
            wgpu::TextureUses::RESOURCE,
        ),
        Use::Draw => (
            MTLTextureUsage::RenderTarget,
            wgpu::TextureUsages::RENDER_ATTACHMENT,
            wgpu::TextureUses::COLOR_TARGET,
        ),
    };
    descriptor.setUsage(metal_usage | MTLTextureUsage::PixelFormatView);
    // SAFETY: the Metal device is only borrowed for the call.
    let metal = unsafe { device.as_hal::<Metal>() }.ok_or_else(|| refused(NOT_METAL))?;
    let raw: Option<Retained<ProtocolObject<dyn MTLTexture>>> =
        metal.raw_device().newTextureWithDescriptor_iosurface_plane(&descriptor, &surface, 0);
    let raw = raw.ok_or_else(|| refused("it made no texture over a picture"))?;
    drop(metal);
    let held = Held(buffer.clone());
    let size = wgpu::Extent3d {
        width: width as u32,
        height: height as u32,
        depth_or_array_layers: 1,
    };
    // SAFETY: the texture was just made on this device's Metal device; it is
    // a plain 2D texture of one level in the format and size described; and
    // a decoder has filled it, or a pass that covers it does before anything
    // reads it. The callback holds its buffer, and while that is held no
    // other picture is put there.
    Ok(unsafe {
        let texture = wgpu::hal::metal::Device::texture_from_raw(
            raw,
            FORMAT,
            MTLTextureType::Type2D,
            1,
            1,
            wgpu::hal::CopyExtent {
                width: size.width,
                height: size.height,
                depth: 1,
            },
            Some(Box::new(move || held.let_go())),
        );
        device.create_texture_from_hal::<Metal>(
            texture,
            &wgpu::TextureDescriptor {
                label: Some("video frame"),
                size,
                mip_level_count: 1,
                sample_count: 1,
                dimension: wgpu::TextureDimension::D2,
                format: FORMAT,
                usage,
                view_formats: &[FORMAT.add_srgb_suffix()],
            },
            state,
        )
    })
}
