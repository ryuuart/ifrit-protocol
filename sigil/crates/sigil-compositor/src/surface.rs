use std::collections::HashMap;
use std::fmt;

use sigil_core::Result;

use crate::{Gpu, Node};

/// Something that draws itself into a texture of the compositor's device.
///
/// This is where a library that makes pixels meets the compositor: a
/// picture's rasteriser, a 3D renderer, a decoder, a simulation. The
/// compositor knows none of them. A frame names what it shows, and the
/// compositor asks each drawing for its texture when something reads it,
/// after everything the drawing itself reads is made. Nothing leaves the
/// device on the way.
pub trait Draw {
    /// The names of the surfaces this samples while it draws. Each is made
    /// before [`draw`](Self::draw) is called and handed to it.
    fn reads(&self) -> Vec<String> {
        Vec::new()
    }

    /// The size in pixels this is drawn at, when it has one of its own: a
    /// renderer of frames of one size. Without one it is drawn at the size
    /// of whatever reads it, once for each size it is read at; with one it
    /// is drawn once a frame and a reader of another size stretches it.
    fn size(&self) -> Option<(u32, u32)> {
        None
    }

    /// The size in units this is drawn at, when it has one of its own in
    /// units rather than in pixels: it is then drawn at the pixels a unit
    /// of whatever reads it, so as fine as its reader, once for each
    /// scale it is read at. A size in pixels wins over this one.
    fn extent(&self) -> Option<(f64, f64)> {
        None
    }

    /// A number that stays the same only while what this draws does, for
    /// the same size, the same pixels a unit and the same surfaces read;
    /// `None` when it cannot tell, or when what it draws moves with the
    /// clock. A drawing that can tell is not drawn again while the number
    /// and what it reads stand: its texture is kept from the frame before.
    fn version(&self) -> Option<u64> {
        None
    }

    /// Draws this over the whole of the pass's target, replacing whatever
    /// the texture held.
    fn draw(&mut self, pass: &mut Pass<'_>) -> Result<()>;
}

/// What a drawing is asked for: where to draw, how large that is, and
/// what it may read while it does.
#[allow(missing_debug_implementations)]
pub struct Pass<'a> {
    /// The texture to draw over, in the compositor's format. It can be
    /// viewed in the sRGB form of that format too, for a renderer that
    /// writes light and leaves the encoding to the device.
    pub target: &'a wgpu::TextureView,
    /// The target's size in pixels.
    pub width: u32,
    pub height: u32,
    /// How many pixels a unit is in whatever reads the drawing.
    pub scale: f64,
    /// The frame's clock in seconds.
    pub time: f32,
    /// The texture of every name [`Draw::reads`] gave. Each is filled by
    /// commands recorded before this pass, so it holds its pixels when the
    /// pass's own commands run.
    pub surfaces: &'a HashMap<String, wgpu::TextureView>,
    pub(crate) versions: &'a HashMap<String, u64>,
    pub(crate) gpu: &'a Gpu,
    pub(crate) encoder: &'a mut wgpu::CommandEncoder,
}

impl Pass<'_> {
    /// A number for what a surface read holds, the same only while its
    /// pixels are: what it and everything it reads last said of
    /// themselves. `None` when any of them could not tell.
    pub fn version(&self, name: &str) -> Option<u64> {
        self.versions.get(name).copied()
    }

    /// The device the frame is made on.
    pub fn gpu(&self) -> &Gpu {
        self.gpu
    }

    /// The frame's commands so far, for a drawing that records its own
    /// after them.
    pub fn encoder(&mut self) -> &mut wgpu::CommandEncoder {
        self.encoder
    }

    /// Hands the device everything the frame has recorded so far, for a
    /// renderer that submits its own commands and does not record into the
    /// frame's: what it reads is then drawn before what it submits.
    pub fn submit(&mut self) {
        let fresh = self
            .gpu
            .device
            .create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("sigil frame") });
        let recorded = std::mem::replace(self.encoder, fresh);
        let _ = self.gpu.queue.submit([recorded.finish()]);
    }
}

/// What a name stands for in a frame.
pub enum Surface<'a> {
    /// A texture made before the frame: an image uploaded once, a texture a
    /// host fills by its own means. `version` is a number that stays the
    /// same only while the texture's pixels do, when whoever supplies it
    /// can tell; without one, whatever reads the texture is made every
    /// frame.
    Texture {
        view: wgpu::TextureView,
        version: Option<u64>,
    },
    /// Something drawn for the frame, at the size [`Draw::size`] gives, at
    /// the size in units [`Draw::extent`] gives as fine as whatever reads
    /// it, or, when it gives neither, into a texture the size of whatever
    /// reads it.
    Drawn(Box<dyn Draw + 'a>),
    /// A composition made at a size of its own, in units, and read as a
    /// texture by whatever names it: another composition, or a drawing.
    /// It is made at the pixels a unit of whatever reads it, times
    /// `density`, so it is as fine as its reader, or finer.
    Composed {
        node: Node,
        width: f64,
        height: f64,
        density: f64,
    },
}

impl fmt::Debug for Surface<'_> {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Surface::Texture { version, .. } => formatter.debug_struct("Texture").field("version", version).finish(),
            Surface::Drawn(_) => formatter.write_str("Drawn"),
            Surface::Composed {
                node,
                width,
                height,
                density,
            } => formatter
                .debug_struct("Composed")
                .field("node", node)
                .field("width", width)
                .field("height", height)
                .field("density", density)
                .finish(),
        }
    }
}

/// What one frame is rendered from, beside the composition itself.
#[derive(Debug)]
pub struct Frame<'a> {
    pub width: u32,
    pub height: u32,
    /// How many pixels a unit is in the frame's own composition.
    pub scale: f64,
    /// The caller's clock in seconds, as shader passes and drawings read it.
    pub time: f32,
    /// Which run of frames this is one of. A composition that reads the
    /// frame before it reads the last one rendered in the same run.
    pub run: u64,
    /// What each name a composition or a drawing reads stands for. Only
    /// what the frame's composition reaches is made.
    pub surfaces: HashMap<String, Surface<'a>>,
}
