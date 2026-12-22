//! Pages: large textures that hold many small surfaces side by side, so
//! that a drawing which shows a thousand of them samples a few textures
//! and not a thousand.

use guillotiere::{AllocId, AtlasAllocator, size2};
use sigil_core::Result;

use super::retain::RETENTION;
use super::{Compositor, Size};
use crate::{Gpu, Region};

/// How many pixels a page is across and down. Every whole pixel of a page,
/// and every pixel's centre, is a fraction of its side that a shader's
/// numbers hold exactly.
const ACROSS: u32 = 2048;
const DOWN: u32 = 1024;

/// How many surfaces as large as the largest a page takes fill it. One
/// larger than that has a texture of its own.
const FEWEST: u32 = 8;

/// One page: its texture, and which of its rectangles are given out.
struct Page {
    /// What tells it from every other page there has been.
    number: u64,
    view: wgpu::TextureView,
    places: AtlasAllocator,
    /// The render that last gave a place on it out or took one back.
    used: u64,
}

/// A place on a page, held by the surface drawn there.
#[derive(Debug)]
pub(super) struct Placed {
    page: u64,
    place: AllocId,
    pub(super) region: Region,
}

/// The pages one compositor has.
#[derive(Default)]
pub(super) struct Pages {
    pages: Vec<Page>,
    made: u64,
}

impl std::fmt::Debug for Pages {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        formatter.debug_struct("Pages").field("pages", &self.pages.len()).finish()
    }
}

/// Whether a surface of this size is one a page takes.
pub(super) fn takes(size: Size) -> bool {
    size.0 <= ACROSS && size.1 <= DOWN && size.0 * size.1 <= ACROSS * DOWN / FEWEST
}

impl Pages {
    /// A place for a surface of this size, on the first page with room for
    /// it or on a new one. It holds whatever was drawn there last.
    fn place(&mut self, gpu: &Gpu, size: Size, renders: u64) -> Result<Placed> {
        let wanted = size2(size.0 as i32, size.1 as i32);
        let placed = |page: &mut Page| {
            let given = page.places.allocate(wanted)?;
            page.used = renders;
            Some(Placed {
                page: page.number,
                place: given.id,
                region: Region {
                    view: page.view.clone(),
                    left: given.rectangle.min.x as u32,
                    top: given.rectangle.min.y as u32,
                    width: size.0,
                    height: size.1,
                },
            })
        };
        if let Some(found) = self.pages.iter_mut().find_map(placed) {
            return Ok(found);
        }
        let texture = gpu.texture(ACROSS, DOWN, "sigil page")?;
        self.made += 1;
        let mut page = Page {
            number: self.made,
            view: texture.create_view(&wgpu::TextureViewDescriptor::default()),
            places: AtlasAllocator::new(size2(ACROSS as i32, DOWN as i32)),
            used: renders,
        };
        let given = placed(&mut page);
        self.pages.push(page);
        given.ok_or_else(|| {
            sigil_core::Error::new(format!("a surface of {} by {} pixels does not fit a page", size.0, size.1))
        })
    }

    fn give_back(&mut self, placed: &Placed, renders: u64) {
        if let Some(page) = self.pages.iter_mut().find(|page| page.number == placed.page) {
            page.places.deallocate(placed.place);
            page.used = renders;
        }
    }

    /// Lets go of the pages that have held nothing for as many renders as
    /// a surface's texture is kept.
    pub(super) fn settle(&mut self, renders: u64) {
        self.pages
            .retain(|page| !page.places.is_empty() || renders - page.used <= RETENTION);
    }
}

impl Compositor {
    /// Copies the whole of a texture to a place on a page, where it stays
    /// until the place is given back.
    pub(super) fn lay_on_a_page(
        &mut self,
        drawn: &wgpu::TextureView,
        size: Size,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<Placed> {
        let placed = self.pages.place(&self.gpu, size, self.renders)?;
        encoder.copy_texture_to_texture(
            drawn.texture().as_image_copy(),
            wgpu::TexelCopyTextureInfo {
                origin: wgpu::Origin3d {
                    x: placed.region.left,
                    y: placed.region.top,
                    z: 0,
                },
                ..placed.region.view.texture().as_image_copy()
            },
            wgpu::Extent3d {
                width: size.0,
                height: size.1,
                depth_or_array_layers: 1,
            },
        );
        Ok(placed)
    }

    pub(super) fn take_off_its_page(&mut self, placed: &Placed) {
        self.pages.give_back(placed, self.renders);
    }
}

#[cfg(test)]
mod tests {
    use super::super::testing::compositor;
    use super::*;

    #[test]
    fn a_place_given_back_is_given_out_again_and_an_empty_page_is_let_go_after_a_while() {
        let Some(compositor) = compositor() else { return };
        let gpu = compositor.gpu.clone();
        let mut pages = Pages::default();
        let largest = (ACROSS / 4, DOWN / 2);
        assert!(takes(largest) && !takes((largest.0 + 1, largest.1)) && !takes((ACROSS + 1, 1)));
        let mut placed: Vec<Placed> = (0..FEWEST).map(|_| pages.place(&gpu, largest, 1).unwrap()).collect();
        assert_eq!(pages.pages.len(), 1, "as many as fill a page are on one");
        let beyond = pages.place(&gpu, (1, 1), 1).unwrap();
        assert_eq!(pages.pages.len(), 2, "one more is on another");

        let back = placed.pop().unwrap();
        pages.give_back(&back, 2);
        let again = pages.place(&gpu, largest, 3).unwrap();
        assert_eq!((again.region.left, again.region.top), (back.region.left, back.region.top));
        assert_eq!(again.region.view, back.region.view);

        pages.give_back(&beyond, 4);
        pages.settle(4 + RETENTION);
        assert_eq!(pages.pages.len(), 2);
        pages.settle(5 + RETENTION);
        assert_eq!(pages.pages.len(), 1, "the page that held nothing is let go, and the full one stays");
    }
}
