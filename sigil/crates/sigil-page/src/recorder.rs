//! What a page's paint records into: a [`Picture`].
//!
//! The engine paints through the interface's sink, whose calls arrive here
//! already read into picture values. Nothing is rasterised: what the engine
//! asked for can be read back as a transcript.

use std::collections::HashMap;
use std::sync::Arc;

use sigil_core::{Result, report_once};
use sigil_picture::kurbo::Affine;
use sigil_picture::{Font, Image, Layer, Op, Picture};

use crate::fonts::Mirror;
use crate::images::{Images, Lent};

/// One paint of a page in progress.
#[derive(Debug)]
pub(crate) struct Recorder<'a> {
    picture: Picture,
    images: &'a mut Images,
    /// The picture of each canvas, by its node.
    canvases: &'a HashMap<u64, Arc<Picture>>,
    fonts: &'a mut Mirror,
}

impl<'a> Recorder<'a> {
    pub(crate) fn new(
        images: &'a mut Images,
        canvases: &'a HashMap<u64, Arc<Picture>>,
        fonts: &'a mut Mirror,
    ) -> Self {
        images.begin();
        fonts.begin();
        Self {
            picture: Picture::new(),
            images,
            canvases,
            fonts,
        }
    }

    /// The picture recorded.
    pub(crate) fn finish(self) -> Picture {
        self.picture
    }

    /// Forgets everything recorded so far.
    pub(crate) fn reset(&mut self) {
        self.picture = Picture::new();
    }

    /// Records one fill, stroke, glyph run or blurred rectangle.
    pub(crate) fn record(&mut self, op: Op) {
        self.picture.record(op);
    }

    pub(crate) fn push_layer(&mut self, layer: Layer) {
        self.picture.push(layer);
    }

    pub(crate) fn pop_layer(&mut self) {
        self.picture.pop();
    }

    /// Draws the picture of canvas `node` under `transform`. A node with no
    /// picture draws nothing.
    pub(crate) fn canvas(&mut self, node: u64, transform: Affine) {
        if let Some(canvas) = self.canvases.get(&node) {
            self.picture.append(canvas, transform);
        }
    }

    /// Passes on, once, what the engine says it does not draw.
    pub(crate) fn report(&mut self, message: &str) {
        report_once("page", message);
    }

    /// The picture's image for one the engine lent.
    pub(crate) fn image(&mut self, lent: Lent<'_>) -> Result<Option<Image>> {
        self.images.get(lent)
    }

    /// The face a glyph run is set in.
    pub(crate) fn font(&mut self, identity: u64, file: &[u8], index: u32) -> Result<Font> {
        self.fonts.font(identity, file, index)
    }
}
