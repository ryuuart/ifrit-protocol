use std::collections::HashMap;
use std::fmt;

use sigil_core::Result;

use crate::Node;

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

    /// Records into `encoder` what draws this over the whole of `target`,
    /// replacing whatever the texture held. `surfaces` holds the texture of
    /// every name [`reads`](Self::reads) gave, each already filled by
    /// commands recorded earlier in the same encoder.
    fn draw(
        &mut self,
        target: &wgpu::TextureView,
        surfaces: &HashMap<String, wgpu::TextureView>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<()>;
}

/// What a name stands for in a frame.
pub enum Surface<'a> {
    /// A texture made before the frame: an image uploaded once, a texture a
    /// host fills by its own means.
    Texture(wgpu::TextureView),
    /// Something drawn for the frame. It has no size of its own: it is
    /// drawn into a texture the size of the composition that reads it, once
    /// for each size it is read at.
    Drawn(Box<dyn Draw + 'a>),
    /// A composition made at a size of its own, in pixels, and read as a
    /// texture by whatever names it: another composition, or a drawing.
    Composed { node: Node, width: u32, height: u32 },
}

impl fmt::Debug for Surface<'_> {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Surface::Texture(_) => formatter.write_str("Texture"),
            Surface::Drawn(_) => formatter.write_str("Drawn"),
            Surface::Composed { node, width, height } => formatter
                .debug_struct("Composed")
                .field("node", node)
                .field("width", width)
                .field("height", height)
                .finish(),
        }
    }
}

/// What one frame is rendered from, beside the composition itself.
#[derive(Debug)]
pub struct Frame<'a> {
    pub width: u32,
    pub height: u32,
    /// The caller's clock in seconds, as shader passes read it.
    pub time: f32,
    /// Which run of frames this is one of. A composition that reads the
    /// frame before it reads the last one rendered in the same run.
    pub run: u64,
    /// What each name a composition or a drawing reads stands for. Only
    /// what the frame's composition reaches is made.
    pub surfaces: HashMap<String, Surface<'a>>,
}
