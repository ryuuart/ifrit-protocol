use std::collections::{HashMap, HashSet};
use std::fmt;

use sigil_core::{Part, Result};

use crate::{Gpu, Node};

/// What a surface holds, by the word of whatever made it: the same only
/// while its pixels are.
///
/// Each kind of maker numbers what it makes by a count of its own, so a
/// number alone would say that an image and a finished frame that have the
/// same one are the same pixels. A version is the number with the kind of
/// maker that gave it, and two are equal only when both are.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct Version {
    maker: &'static str,
    number: u64,
}

impl Version {
    /// What `maker` made under `number`. Within one kind of maker a number
    /// stands for one thing made and is never given to another; `maker`
    /// names the kind and is one no other kind goes by.
    pub fn of(maker: &'static str, number: u64) -> Self {
        Self { maker, number }
    }
}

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

    /// A version that stays the same only while what this draws does, for
    /// the same size, the same pixels a unit and the same surfaces read;
    /// `None` when it cannot tell, or when what it draws moves with the
    /// clock. A drawing that can tell is not drawn again while the version
    /// and what it reads stand: its texture is kept from the frame before.
    fn version(&self) -> Option<Version> {
        None
    }

    /// The names of those it reads of which, drawn at `scale` pixels a
    /// unit, it samples only the [`Region`] it is handed. Such surfaces,
    /// small and standing from frame to frame, are kept side by side in a
    /// few textures, which costs a drawing that shows many of them far less
    /// than a texture for each. Any other is handed as the whole of a
    /// texture.
    fn reads_regions(&self, _scale: f64) -> HashSet<String> {
        HashSet::new()
    }

    /// The surfaces of which this has a copy of its own from a frame before,
    /// each with the number [`Pass::version`] gave for what the copy was made
    /// from. One that still goes by that number is neither made nor handed to
    /// it, only named in what [`Pass::version`] answers, so its texture, and
    /// those of all that is read in making it, are let go unless something else
    /// reads them.
    fn copies(&self) -> HashMap<String, u64> {
        HashMap::new()
    }

    /// Whether this can draw a part of itself, by [`Pass::part`], with the
    /// pixels the whole of it has there. Where a part of a frame that shows
    /// nothing else is rendered, one that can is asked for no more than that;
    /// any other is drawn whole and the part cut from it.
    fn draws_parts(&self) -> bool {
        false
    }

    /// Draws this over the whole of the pass's target, replacing whatever
    /// the texture held.
    fn draw(&mut self, pass: &mut Pass<'_>) -> Result<()>;
}

/// Where a surface is: the pixels of a texture that are its own, which are
/// all of it unless it is kept beside others.
#[derive(Clone, Debug)]
pub struct Region {
    pub view: wgpu::TextureView,
    /// How many of the texture's pixels lie to the left of the surface.
    pub left: u32,
    /// How many of the texture's pixels lie above the surface.
    pub top: u32,
    /// The surface's own size in pixels.
    pub width: u32,
    pub height: u32,
}

impl Region {
    /// The whole of a texture.
    pub(crate) fn whole(view: &wgpu::TextureView) -> Self {
        let texture = view.texture();
        Self {
            view: view.clone(),
            left: 0,
            top: 0,
            width: texture.width(),
            height: texture.height(),
        }
    }

    pub(crate) fn is_whole(&self) -> bool {
        let texture = self.view.texture();
        (self.left, self.top, self.width, self.height) == (0, 0, texture.width(), texture.height())
    }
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
    /// The part of the drawing the target is to hold, for one that [draws
    /// parts](Draw::draws_parts), or `None` for all of it.
    pub part: Option<Part>,
    /// How many pixels a unit is in whatever reads the drawing.
    pub scale: f64,
    /// The frame's clock in seconds.
    pub time: f32,
    /// Where the surface of every name [`Draw::reads`] gave is: a whole
    /// texture, or, for a drawing that [reads
    /// regions](Draw::reads_regions), a part of one. Each is filled by
    /// commands recorded before this pass, so it holds its pixels when the
    /// pass's own commands run. One the drawing has a [copy](Draw::copies) of
    /// that stands is not among them.
    pub surfaces: &'a HashMap<String, Region>,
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
        self.gpu.submit(self.encoder);
    }
}

/// What a name stands for in a frame.
pub enum Surface<'a> {
    /// A texture made before the frame: an image uploaded once, a texture a
    /// host fills by its own means. `version` is one that stays the
    /// same only while the texture's pixels do, when whoever supplies it
    /// can tell; without one, whatever reads the texture is made every
    /// frame.
    Texture {
        view: wgpu::TextureView,
        version: Option<Version>,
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
    /// The part of the frame to render, or `None` for all of it.
    pub part: Option<Part>,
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
