//! Drawing a picture onto a texture of a device someone else owns, into
//! their command encoder.

use kurbo::{Affine, Rect};
use peniko::{Extend, ImageQuality};
use sigil_core::{Color, Error, Part, Result};
use vello_common::filter_effects::{EdgeMode, Filter, FilterPrimitive};
use vello_common::geometry::SizeU16;
use vello_common::paint::PaintType;
use vello_gpu::{
    IntermediateTextureError, LayersConfig, MemorySettings, RenderError, RenderOptions, RenderSettings, RenderTarget,
    RenderTargetConfig, Renderer, ResetOptions, Resources, Scene,
};

use super::pieces::SMALLEST_PIECE;
use super::textures::{Handed, Textures};
use super::uploads;
use crate::Picture;
use crate::cpu::{LARGEST_SIDE, drawn_for};
use crate::filters::Surround;
use crate::replay::{Drawn, image_brush, impl_target, replay};

impl_target!(GpuTarget, Scene, Resources, Textures);

/// About how many bytes the heaviest picture a rasteriser draws with its
/// renderer for light ones hands the device.
const LIGHT: f64 = (1 << 20) as f64;

/// How many pixels a filtered layer's texture has across, and down, beside
/// the layer.
const FILTER_EDGE: u32 = 12;

/// How many passes are recorded, as they are counted before they are known,
/// before they are handed to the device. A picture is drawn in goes of half
/// of it or a little more, and what a layer holds is drawn apart where the
/// layer would take over half, so that one go and one layer are never more.
//
// workaround: the device takes no more than so many passes in what is handed
// to it at once. Under Metal `wgpu` puts each pass, and what makes its textures
// ready, in a command buffer of its own, and takes having 4096 of them that
// were not handed over for the loss of the device, which draws nothing from
// then on. A frame has passes of others beside these.
const HANDED_OVER: usize = 1024;

/// Why a picture was not drawn. Its target holds none of it.
pub(super) enum Undrawn {
    /// It needs a texture larger than the device can make.
    TooLarge,
    /// A layer in it takes more passes than are recorded at once.
    TooMany,
    Refused(Error),
}

impl From<Undrawn> for Error {
    fn from(undrawn: Undrawn) -> Self {
        match undrawn {
            Undrawn::TooLarge => {
                Error::new("the device could not draw the picture: a part of it needs more than the device's largest texture")
            }
            Undrawn::TooMany => {
                Error::new("the device could not draw the picture: one layer of it takes more passes than the device is handed at once")
            }
            Undrawn::Refused(problem) => problem,
        }
    }
}

/// The part of a picture that a target of `size` pixels shows with the pixel
/// `corner` of the picture on its first, in the picture's units, a pixel wider
/// on every side so that what rounds onto its edge is drawn.
pub(super) fn seen(scale: f64, corner: (f64, f64), size: (u32, u32)) -> Rect {
    let ends = (corner.0 + f64::from(size.0), corner.1 + f64::from(size.1));
    Rect::new((corner.0 - 1.0) / scale, (corner.1 - 1.0) / scale, (ends.0 + 1.0) / scale, (ends.1 + 1.0) / scale)
}

/// How far the filters of a picture may reach past its target, on a device
/// whose textures are at most `largest` a side. A target whose filtered layers
/// do not fit beside it is drawn in pieces, so it is held to the smallest piece.
pub(super) fn beside_pieces(largest: u32) -> Surround {
    let piece = SMALLEST_PIECE as u16;
    Surround::new(piece, piece, f64::from(largest - FILTER_EDGE))
}

/// A renderer with what it keeps between draws.
struct Drawer {
    renderer: Renderer,
    resources: Resources,
    /// The last drawing it was given, drawn over by the next one so that
    /// its room is not asked for again.
    scene: Scene,
}

impl Drawer {
    fn new(device: &wgpu::Device, queue: &wgpu::Queue, format: wgpu::TextureFormat) -> Self {
        // A layer may need a larger texture than its target, and is refused
        // past the largest the renderer may make: that is the device's own.
        let memory = MemorySettings {
            layers_config: LayersConfig {
                max_texture_size: SizeU16::new(u16::MAX),
                ..LayersConfig::default()
            },
            ..MemorySettings::default()
        };
        let (renderer, resources) = Renderer::new_with(
            device,
            queue,
            &RenderTargetConfig {
                format,
                width: 256,
                height: 256,
            },
            RenderSettings::default().with_memory_settings(memory),
        );
        Self {
            renderer,
            resources,
            scene: Scene::new(1, 1),
        }
    }
}

/// What draws what a picture comes to, in one go or, for a picture whose layers
/// take more passes than the device is handed at once, in several, each over
/// the pixels of the one before.
struct Stage<'a> {
    renderer: &'a mut Renderer,
    encoder: &'a mut wgpu::CommandEncoder,
    /// About how many passes were recorded since the device was last handed any.
    recorded: &'a mut usize,
    /// How many are recorded before the device is handed them.
    at_once: usize,
    whole: Rect,
}

impl Stage<'_> {
    /// Records the drawing of what `target` was given onto `view`.
    fn draw(&mut self, target: &mut GpuTarget<'_>, drawn: &Drawn, view: &wgpu::TextureView) -> std::result::Result<(), Undrawn> {
        if drawn.passes > self.at_once {
            return Err(Undrawn::TooMany);
        }
        if *self.recorded + drawn.passes > self.at_once {
            // What is recorded already comes first, whoever recorded it.
            let fresh = target.images.device.create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("sigil draw") });
            let _ = target.images.queue.submit([std::mem::replace(self.encoder, fresh).finish()]);
            *self.recorded = 0;
        }
        *self.recorded += drawn.passes;
        if drawn.filtered_replacing {
            // workaround: a filtered layer that replaces what lies beneath
            // it and holds nothing is given the size of what it stands in,
            // which the renderer does not count when it decides how large a
            // texture its layers need, and then finds its own too small. A
            // filtered layer as large as the target, which shows nothing,
            // is counted.
            let scene = &mut *target.context;
            scene.set_transform(Affine::IDENTITY);
            scene.set_paint(vello_gpu::peniko::Color::BLACK);
            let unmoved = Filter::from_primitive(FilterPrimitive::GaussianBlur {
                std_deviation_x: 0.0,
                std_deviation_y: 0.0,
                edge_mode: EdgeMode::default(),
            });
            scene.push_layer(None, None, Some(0.0), None, Some(unmoved));
            scene.fill_rect(&self.whole);
            scene.pop_layer();
        }
        self.renderer
            .render(
                target.context,
                target.resources,
                self.encoder,
                RenderTarget { view, depth_view: None },
                &target.images.bindings,
                RenderOptions::default(),
            )
            .map_err(|problem| match problem {
                RenderError::IntermediateTexture(IntermediateTextureError::TooLarge { .. })
                | RenderError::ResourceTextureTooLarge { .. } => Undrawn::TooLarge,
                other => Undrawn::Refused(Error::new(format!("the device could not draw the picture: {other}"))),
            })
    }

    /// Starts what is drawn next over the pixels of `beneath`.
    fn over(&self, target: &mut GpuTarget<'_>, beneath: &wgpu::TextureView) {
        let source = target.images.bind_own(beneath);
        let scene = &mut *target.context;
        scene.reset_with(ResetOptions { size: None, shrink: false });
        scene.set_paint(PaintType::Image(image_brush(source, Extend::Pad, ImageQuality::Low, 1.0)));
        scene.fill_rect(&self.whole);
    }
}

/// Draws pictures onto textures of one device.
pub struct Rasteriser {
    heavy: Drawer,
    // workaround: a Vello renderer stages what a draw uploads in a buffer
    // twice as large as the largest upload it ever made. Every draw
    // recorded before the commands are submitted takes one of its own,
    // zeroed as it is made, and the renderer keeps them all. Drawn by one
    // renderer, a light picture would take as long and hold as much memory
    // as the heaviest frame ever drawn, so light pictures have a renderer
    // that never sees a heavy one.
    light: Drawer,
    pub(super) textures: Textures,
    /// About how many passes it recorded since it last handed the device any.
    recorded: usize,
    /// Whether what can leave no ink on the target is left out. Only the
    /// tests turn it off, to draw what it is held to.
    pub(super) leaves_out: bool,
    /// How many passes are recorded before the device is handed them. Only the
    /// tests make it another number, to draw in many goes what one takes.
    pub(super) at_once: usize,
    /// How many operations the last draw drew.
    pub(super) drawn: usize,
    /// Whether the renderer for light pictures drew them.
    pub(super) drew_light: bool,
}

impl std::fmt::Debug for Rasteriser {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        formatter.debug_struct("Rasteriser").finish_non_exhaustive()
    }
}

impl Rasteriser {
    /// Prepares to draw onto textures of `format` on this device. The
    /// format is fixed for the rasteriser's life because the device compiles
    /// its drawing programs for it.
    pub fn new(device: &wgpu::Device, queue: &wgpu::Queue, format: wgpu::TextureFormat) -> Self {
        Self {
            heavy: Drawer::new(device, queue, format),
            light: Drawer::new(device, queue, format),
            textures: Textures::new(device, queue),
            recorded: 0,
            leaves_out: true,
            at_once: HANDED_OVER,
            drawn: 0,
            drew_light: false,
        }
    }

    /// How many images the rasteriser holds uploaded: those shown in the
    /// last few draws whose image some copy still holds.
    pub fn images(&self) -> usize {
        self.textures.images()
    }

    /// Records the drawing of `picture` onto `target` into `encoder`.
    ///
    /// The target is cleared to `background`, or to transparent, and every
    /// coordinate of the picture is multiplied by `scale`. The target is
    /// all of what the picture is drawn on, or the `part` of it that is
    /// given, and then has the pixels the whole has there. The drawing is
    /// done once the caller submits the encoder to the device's queue, which
    /// it owns so that the draw can be ordered among its own passes. A
    /// device takes only so many passes at once: a picture whose layers come to
    /// more has what `encoder` holds submitted, in its order, and another
    /// encoder in its place, and a layer that comes to more by itself shows a
    /// texture that what it holds was drawn into.
    ///
    /// `surfaces` answers where the surface of a name is: a texture of this
    /// device holding premultiplied colour in the rasteriser's format, and
    /// the rectangle of its pixels, whole numbers, that are the surface.
    /// One that is not the whole of its texture never shows what lies
    /// beside it, and surfaces in one texture shown on whole pixels are
    /// drawn together. Whatever fills one is recorded into `encoder` before
    /// this call, since the picture samples it as it is when the draw runs.
    /// A surface the picture shows and `surfaces` has no answer for is an
    /// error and leaves `target` as it was, and the target cannot be one of
    /// its own surfaces. The encoder is to be submitted after an error as
    /// after a drawing, since what the rasteriser keeps between draws may
    /// be filled by commands recorded in it.
    ///
    /// An operation whose ink bounds miss the target is not drawn, nor a
    /// layer whose ink bounds miss it, with everything in it: the pixels
    /// are those of drawing everything.
    #[allow(clippy::too_many_arguments)]
    pub fn draw<'a>(
        &mut self,
        picture: &Picture,
        target: &wgpu::TextureView,
        scale: f64,
        part: Option<Part>,
        background: Option<Color>,
        surfaces: &(dyn Fn(&str) -> Option<(&'a wgpu::TextureView, Rect)> + 'a),
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<()> {
        self.textures.draw += 1;
        let Some(part) = part else {
            return self.draw_whole(picture, target, scale, (0, 0), background, surfaces, encoder);
        };
        let drawn = drawn_for(picture, part, self.device().limits().max_texture_dimension_2d);
        let corner = (drawn.left, drawn.top);
        if drawn == part {
            return self.draw_whole(picture, target, scale, corner, background, surfaces, encoder);
        }
        let view = self.textures.apart(drawn.width, drawn.height, target.texture().format());
        self.draw_whole(picture, &view, scale, corner, background, surfaces, encoder)?;
        let at = (f64::from(drawn.left) - f64::from(part.left), f64::from(drawn.top) - f64::from(part.top));
        self.lay(&view, target, at, encoder)
    }

    /// Draws `picture` with the pixel `corner` of it at the target's own.
    #[allow(clippy::too_many_arguments)]
    fn draw_whole(
        &mut self,
        picture: &Picture,
        target: &wgpu::TextureView,
        scale: f64,
        corner: (u32, u32),
        background: Option<Color>,
        surfaces: &Handed<'_>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<()> {
        let from = (f64::from(corner.0), f64::from(corner.1));
        match self.draw_from(picture, target, scale, from, background, surfaces, encoder) {
            Err(Undrawn::TooLarge) => self.draw_in_pieces(picture, target, scale, corner, background, surfaces, encoder),
            drawn => drawn.map_err(Error::from),
        }
    }

    /// The device this draws on.
    pub(super) fn device(&self) -> &wgpu::Device {
        &self.textures.device
    }

    /// The longest side a target may have.
    pub(super) fn largest(&self) -> u32 {
        self.device().limits().max_texture_dimension_2d.min(u32::from(LARGEST_SIDE))
    }

    /// [`draw`](Self::draw), with the pixel `corner` of the picture on the
    /// target's first, in a target large enough for its filters.
    #[allow(clippy::too_many_arguments)]
    pub(super) fn draw_from(
        &mut self,
        picture: &Picture,
        target: &wgpu::TextureView,
        scale: f64,
        corner: (f64, f64),
        background: Option<Color>,
        surfaces: &Handed<'_>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> std::result::Result<(), Undrawn> {
        match self.draw_once(picture, target, scale, corner, background, surfaces, encoder) {
            Err(Undrawn::TooMany) => self.draw_in_layers(picture, target, scale, corner, background, surfaces, encoder),
            drawn => drawn,
        }
    }

    /// [`draw_from`](Self::draw_from), of a picture no layer of which takes
    /// more passes than are recorded at once.
    #[allow(clippy::too_many_arguments)]
    pub(super) fn draw_once(
        &mut self,
        picture: &Picture,
        target: &wgpu::TextureView,
        scale: f64,
        corner: (f64, f64),
        background: Option<Color>,
        surfaces: &Handed<'_>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> std::result::Result<(), Undrawn> {
        let texture = target.texture();
        let largest = self.largest();
        if texture.width().max(texture.height()) > largest {
            return Err(Undrawn::Refused(Error::new(format!(
                "a target texture is larger than {largest} on a side"
            ))));
        }
        let (width, height) = (texture.width() as u16, texture.height() as u16);

        self.textures.bind_surfaces(picture, surfaces).map_err(Undrawn::Refused)?;
        let surface = Affine::translate((-corner.0, -corner.1)) * Affine::scale(scale);
        self.drew_light = uploads::at_most(picture, surface, (f64::from(width), f64::from(height)), LIGHT);
        let Drawer {
            renderer,
            resources,
            scene,
        } = if self.drew_light { &mut self.light } else { &mut self.heavy };
        scene.reset_with(ResetOptions {
            size: Some((width, height)),
            shrink: false,
        });
        let whole = Rect::new(0.0, 0.0, f64::from(width), f64::from(height));
        if let Some(background) = background {
            scene.set_paint(vello_gpu::peniko::Color::from(background));
            scene.fill_rect(&whole);
        }
        let within = seen(scale, corner, (u32::from(width), u32::from(height)));
        let mut stage = Stage { renderer, encoder, recorded: &mut self.recorded, at_once: self.at_once, whole };
        let mut onto = GpuTarget { context: scene, resources, images: &mut self.textures };
        // Where the picture is drawn in several goes, the pixels of what was
        // drawn so far, and the ones before those, which are drawn over next.
        let mut pixels: Vec<wgpu::TextureView> = Vec::new();
        let mut failed = None;
        let at_once = self.at_once;
        let mut between = |onto: &mut GpuTarget<'_>, drawn: &Drawn| {
            if drawn.passes < at_once / 2 || failed.is_some() {
                return false;
            }
            let into = match pixels.len() {
                2 => pixels.remove(0),
                _ => onto.images.apart(u32::from(width), u32::from(height), texture.format()),
            };
            if let Err(problem) = stage.draw(onto, drawn, &into) {
                failed = Some(problem);
                return false;
            }
            stage.over(onto, &into);
            pixels.push(into);
            true
        };
        let drawn = replay(
            picture,
            &mut onto,
            surface,
            self.leaves_out.then_some(within),
            beside_pieces(largest),
            &mut between,
        );
        let outcome = failed.map_or_else(|| stage.draw(&mut onto, &drawn, target), Err);
        self.drawn = drawn.operations;
        self.textures.unbind_surfaces();
        self.textures.release_unused();
        outcome
    }
}
