//! Drawing a picture in pieces, when it needs more of a texture than the
//! device can make, and laying what was drawn into a texture on another.

use std::collections::HashMap;

use kurbo::{Affine, Rect};
use sigil_core::{Color, Error, Result};

use super::rasteriser::{Rasteriser, Undrawn};
use super::textures::Handed;
use crate::Picture;
use crate::cpu::CUT_STEP;

/// The smallest side of a piece, in pixels. What a filter needs beside one
/// this small always fits in the largest texture.
pub(super) const SMALLEST_PIECE: u32 = 2 * CUT_STEP;

impl Rasteriser {
    /// Draws `picture` onto `target` as [`draw`](Self::draw) does, into a
    /// texture for each piece of the target that can be drawn whole, and
    /// then the pieces beside one another. A piece that cannot be is halved
    /// across its longer side. `corner` is where the target begins, a whole
    /// number of [`CUT_STEP`]s in.
    #[allow(clippy::too_many_arguments)]
    pub(super) fn draw_in_pieces(
        &mut self,
        picture: &Picture,
        target: &wgpu::TextureView,
        scale: f64,
        corner: (u32, u32),
        background: Option<Color>,
        surfaces: &Handed<'_>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<()> {
        let texture = target.texture();
        let mut waiting = halved([0, 0, texture.width(), texture.height()])?.to_vec();
        let mut pieces = HashMap::new();
        let mut together = Picture::new();
        while let Some(piece) = waiting.pop() {
            let [left, top, width, height] = piece;
            let view = self.textures.apart(width, height, texture.format());
            let from = (f64::from(corner.0 + left), f64::from(corner.1 + top));
            match self.draw_from(picture, &view, scale, from, background, surfaces, encoder) {
                Ok(()) => {}
                Err(Undrawn::TooLarge) => {
                    waiting.extend(halved(piece)?);
                    continue;
                }
                Err(undrawn) => return Err(undrawn.into()),
            }
            let name = format!("{left} {top}");
            let corner = Affine::translate((f64::from(left), f64::from(top)));
            together.surface(&name, f64::from(width), f64::from(height), corner, 1.0);
            pieces.insert(name, (view, Rect::new(0.0, 0.0, f64::from(width), f64::from(height))));
        }
        let shown = |name: &str| pieces.get(name).map(|(view, pixels)| (view, *pixels));
        self.draw_from(&together, target, 1.0, (0.0, 0.0), None, &shown, encoder).map_err(Error::from)
    }

    /// Draws the pixels of `view` onto `target`, replacing what that holds,
    /// with the corner of the one at `at` of the other.
    pub(super) fn lay(
        &mut self,
        view: &wgpu::TextureView,
        target: &wgpu::TextureView,
        at: (f64, f64),
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<()> {
        let texture = view.texture();
        let (width, height) = (f64::from(texture.width()), f64::from(texture.height()));
        let mut laid = Picture::new();
        laid.surface("drawn", width, height, Affine::translate(at), 1.0);
        let shown = |_: &str| Some((view, Rect::new(0.0, 0.0, width, height)));
        self.draw_from(&laid, target, 1.0, (0.0, 0.0), None, &shown, encoder).map_err(Error::from)
    }
}

/// The halves of a piece, `[left, top, width, height]`, on either side of its
/// longer side's middle.
fn halved([left, top, width, height]: [u32; 4]) -> Result<[[u32; 4]; 2]> {
    if width.max(height) <= SMALLEST_PIECE {
        return Err(Undrawn::TooLarge.into());
    }
    // Filters fall on the same pixels in every piece that begins there.
    let middle = |side: u32| (side / 2).next_multiple_of(CUT_STEP);
    Ok(if width >= height {
        let first = middle(width);
        [[left, top, first, height], [left + first, top, width - first, height]]
    } else {
        let first = middle(height);
        [[left, top, width, first], [left, top + first, width, height - first]]
    })
}
