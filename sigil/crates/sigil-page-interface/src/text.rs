//! Glyphs set by the engine, for the taker to draw.

use crate::bytes::{Bytes, Transform};
use crate::paint::Paint;
use crate::stroke::Stroke;

/// One glyph placed in a run.
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct Glyph {
    /// The glyph's index in the face.
    pub id: u32,
    /// Where its origin sits, x.
    pub x: f32,
    /// Where its origin sits, y.
    pub y: f32,
}

/// A face: the bytes of the font file and which face within it.
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct Font {
    /// The same number on every call for the same bytes, and a different
    /// number for different bytes, so a taker loads a font once and keys
    /// what it made by this number. For a file the taker registered it is
    /// the number the taker registered it under, whose top bit is clear;
    /// for a file the engine found itself, such as an installed font, it
    /// is a number of the engine's own with the top bit set.
    pub identity: u64,
    /// The whole font file, borrowed for the length of the call.
    pub file: Bytes,
    /// The face within a collection; zero for a file holding one face.
    pub index: u32,
}

/// Glyphs of one face at one size, painted one way.
///
/// Every pointer is borrowed for the length of the call.
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct GlyphRun {
    /// The face.
    pub font: Font,
    /// The size in pixels per em.
    pub size: f32,
    /// Normalised variation coordinates, in the face's axis order, as
    /// signed 2.14 fixed point; empty, and never null, for the default
    /// instance.
    pub coordinates: *const i16,
    /// How many coordinates.
    pub coordinates_length: usize,
    /// The first glyph; never null.
    pub glyphs: *const Glyph,
    /// How many glyphs.
    pub glyphs_length: usize,
    /// What the glyphs are filled or stroked with.
    pub paint: Paint,
    /// Maps the run's coordinates to the page.
    pub transform: Transform,
    /// Applied to each glyph's outline about its own origin, for synthetic
    /// slant; read only when `has_glyph_transform` is true.
    pub glyph_transform: Transform,
    /// Whether `glyph_transform` applies.
    pub has_glyph_transform: bool,
    /// The pen the outlines are stroked with; null means they are filled.
    pub stroke: *const Stroke,
}
