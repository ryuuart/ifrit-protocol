//! Drawing a picture onto a texture of a device someone else owns, into
//! their command encoder.

use std::collections::HashMap;

use sigil_core::{Color, Error, Result};
use vello_gpu::{RenderOptions, RenderTarget, RenderTargetConfig, Renderer, Resources, Scene};

use super::textures::Textures;
use crate::Picture;
use crate::replay::{impl_target, replay};

impl_target!(GpuTarget, Scene, Resources, Textures);

/// Draws pictures onto textures of one device.
pub struct Rasteriser {
    renderer: Renderer,
    resources: Resources,
    textures: Textures,
    /// Whether what can leave no ink on the target is left out. Only the
    /// tests turn it off, to draw what it is held to.
    pub(super) leaves_out: bool,
    /// How many operations the last draw drew.
    pub(super) drawn: usize,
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
        let (renderer, resources) = Renderer::new(
            device,
            queue,
            &RenderTargetConfig {
                format,
                width: 256,
                height: 256,
            },
        );
        Self {
            renderer,
            resources,
            textures: Textures::new(device, queue),
            leaves_out: true,
            drawn: 0,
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
    /// coordinate of the picture is multiplied by `scale`. Nothing reaches
    /// the texture until the caller submits the encoder to the device's
    /// queue; the caller owns that so the draw can be ordered among its own
    /// passes.
    ///
    /// `surfaces` holds a texture of this device for every surface the
    /// picture shows, by the surface's name, each holding premultiplied
    /// colour in the rasteriser's format. Whatever fills one is recorded
    /// into `encoder` before this call, since the picture samples it as it
    /// is when the draw runs. A surface the picture shows and `surfaces`
    /// lacks is an error and leaves `target` as it was, and the target
    /// cannot be one of its own surfaces.
    ///
    /// An operation whose ink bounds miss the target is not drawn, nor a
    /// layer whose ink bounds miss it, with everything in it: the pixels
    /// are those of drawing everything.
    pub fn draw(
        &mut self,
        picture: &Picture,
        target: &wgpu::TextureView,
        scale: f64,
        background: Option<Color>,
        surfaces: &HashMap<String, wgpu::TextureView>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<()> {
        let texture = target.texture();
        let width = u16::try_from(texture.width());
        let height = u16::try_from(texture.height());
        let (Ok(width), Ok(height)) = (width, height) else {
            return Err(Error::new("a target texture is larger than 65535 on a side"));
        };

        self.textures.draw += 1;
        self.textures.bind_surfaces(picture, surfaces)?;
        let mut scene = Scene::new(width, height);
        if let Some(background) = background {
            scene.set_paint(vello_gpu::peniko::Color::from(background));
            scene.fill_rect(&kurbo::Rect::new(0.0, 0.0, f64::from(width), f64::from(height)));
        }
        // The target in the picture's units, a pixel wider on every side
        // so that what rounds onto its edge is drawn.
        let pixel = 1.0 / scale;
        let within = kurbo::Rect::new(
            -pixel,
            -pixel,
            f64::from(width) / scale + pixel,
            f64::from(height) / scale + pixel,
        );
        self.drawn = replay(
            picture,
            &mut GpuTarget {
                context: &mut scene,
                resources: &mut self.resources,
                images: &mut self.textures,
            },
            scale,
            self.leaves_out.then_some(within),
        );
        let drawn = self.renderer.render(
            &scene,
            &mut self.resources,
            encoder,
            RenderTarget {
                view: target,
                depth_view: None,
            },
            &self.textures.bindings,
            RenderOptions::default(),
        );
        self.textures.unbind_surfaces();
        self.textures.release_unused();
        drawn.map_err(|problem| Error::new(format!("the device could not draw the picture: {problem}")))
    }
}
