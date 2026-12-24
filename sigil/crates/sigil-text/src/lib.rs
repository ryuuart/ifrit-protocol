//! Fonts, and text set into lines of positioned glyphs.
//!
//! Text is shaped, broken into lines and placed by Parley, behind an
//! adapter of this crate's own.

mod kinsoku;
mod over_parley;
mod unicode;

pub use kinsoku::Kinsoku;
pub use over_parley::{
    Align, Along, Block, Distance, Exclusions, Flow, FontSmooth, Fonts, Frames, Glyph, HangingEnd, HangingPunctuation,
    InlineBox, Interval, Kerning, Layout, LengthAdjust, Line, LineBreak, LineHeight, OpticalSizing, OBJECT,
    OverEdge, Paragraph, Partial, PlacedBox, Placed, Run, SOFT_HYPHEN, ShapedParagraph, Side, Span, SpacingTrim, Style, TextAnchor,
    TextBoxEdge, TextBoxTrim, TextCombineUpright, TextJustify, TextOrientation, UnderEdge, VerticalAlign, Wrap, WritingMode, hyphenate,
};
