//! An inline slot: a box of blank space woven into a paragraph's text,
//! where a caller draws a pill, an icon or an image.

/// The size of an inline slot. In the text it is one object replacement
/// character (U+FFFC), matched to its record by order of occurrence: the
/// first such character is the first placeholder, and so on. A line never
/// breaks inside it.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Placeholder {
    /// The advance it takes along the line.
    pub width: f32,
    /// The room it takes across the line.
    pub height: f32,
    /// How far below the baseline its bottom edge sits: zero stands it on
    /// the baseline as an inline image stands; about the face's descent
    /// centres it on the x-height. A vertical paragraph centres the box
    /// across its column instead.
    pub baseline_drop: f32,
}
