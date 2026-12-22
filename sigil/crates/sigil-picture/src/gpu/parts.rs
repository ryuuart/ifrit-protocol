//! Drawing a picture in parts, when it needs more of a texture than the
//! device can make.

use std::collections::HashMap;

use kurbo::{Affine, Rect};
use sigil_core::{Color, Error, Result};

use super::rasteriser::{Rasteriser, Undrawn};
use super::textures::Handed;
use crate::Picture;

/// The smallest side of a part, in pixels. What a filter needs beside a part
/// this small always fits in the largest texture.
pub(super) const SMALLEST_PART: u32 = 256;

impl Rasteriser {
    /// Draws `picture` onto `target` as [`draw`](Self::draw) does, into a
    /// texture for each part of the target that can be drawn whole, and
    /// then the parts beside one another. A part that cannot be is halved
    /// across its longer side.
    pub(super) fn draw_in_parts(
        &mut self,
        picture: &Picture,
        target: &wgpu::TextureView,
        scale: f64,
        background: Option<Color>,
        surfaces: &Handed<'_>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<()> {
        let texture = target.texture();
        let mut waiting = halved([0, 0, texture.width(), texture.height()])?.to_vec();
        let mut parts = HashMap::new();
        let mut together = Picture::new();
        while let Some(part) = waiting.pop() {
            let [left, top, width, height] = part;
            let view = self.part(width, height, texture.format());
            match self.draw_from(picture, &view, scale, (left, top), background, surfaces, encoder) {
                Ok(()) => {}
                Err(Undrawn::TooLarge) => {
                    waiting.extend(halved(part)?);
                    continue;
                }
                Err(Undrawn::Refused(problem)) => return Err(problem),
            }
            let name = format!("{left} {top}");
            let corner = Affine::translate((f64::from(left), f64::from(top)));
            together.surface(&name, f64::from(width), f64::from(height), corner, 1.0);
            parts.insert(name, (view, Rect::new(0.0, 0.0, f64::from(width), f64::from(height))));
        }
        let shown = |name: &str| parts.get(name).map(|(view, pixels)| (view, *pixels));
        self.draw_from(&together, target, 1.0, (0, 0), None, &shown, encoder)
            .map_err(|problem| match problem {
                Undrawn::TooLarge => too_large(),
                Undrawn::Refused(problem) => problem,
            })
    }

    fn part(&self, width: u32, height: u32, format: wgpu::TextureFormat) -> wgpu::TextureView {
        self.device()
            .create_texture(&wgpu::TextureDescriptor {
                label: Some("sigil part of a picture"),
                size: wgpu::Extent3d {
                    width,
                    height,
                    depth_or_array_layers: 1,
                },
                mip_level_count: 1,
                sample_count: 1,
                dimension: wgpu::TextureDimension::D2,
                format,
                usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::TEXTURE_BINDING,
                view_formats: &[],
            })
            .create_view(&wgpu::TextureViewDescriptor::default())
    }
}

fn too_large() -> Error {
    Error::new("the device could not draw the picture: a part of it needs more than the device's largest texture")
}

/// The halves of a part, `[left, top, width, height]`, on either side of its
/// longer side's middle.
fn halved([left, top, width, height]: [u32; 4]) -> Result<[[u32; 4]; 2]> {
    if width.max(height) <= SMALLEST_PART {
        return Err(too_large());
    }
    // A filter works on tiles of four pixels and halves of them, which fall
    // on the same pixels in every part that starts a whole number of them in.
    let middle = |side: u32| (side / 2).next_multiple_of(SMALLEST_PART / 2);
    Ok(if width >= height {
        let first = middle(width);
        [[left, top, first, height], [left + first, top, width - first, height]]
    } else {
        let first = middle(height);
        [[left, top, width, first], [left, top + first, width, height - first]]
    })
}
