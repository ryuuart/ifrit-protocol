use std::fmt;

use bitflags::bitflags;

/// One of the things that are drawn for an element, each by itself.
///
/// They are listed in the order they are drawn in, what the element holds
/// being painted after its steps and before what lies over it.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Part {
    /// The edge what the element holds is cut to. It is a path and no
    /// drawing, handed over by [`Tree::cut`](crate::Tree::cut).
    Cut,
    /// The box as the element declares it.
    Box,
    /// What the element shows.
    Content,
    /// Steps of an author's own, in place of the box and the content.
    Steps,
    /// What lies over all the element holds: its strokes and its outline.
    Over,
    /// The element and all it holds as an effect makes it, which stands for
    /// the whole of it.
    Effect,
}

impl Part {
    /// Every part, in order.
    pub const ALL: [Self; 6] = [Self::Cut, Self::Box, Self::Content, Self::Steps, Self::Over, Self::Effect];
}

impl fmt::Display for Part {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(match self {
            Self::Cut => "cut",
            Self::Box => "box",
            Self::Content => "content",
            Self::Steps => "steps",
            Self::Over => "strokes and outline",
            Self::Effect => "effect",
        })
    }
}

bitflags! {
    /// Any of an element's parts.
    #[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
    pub struct Parts: u8 {
        const CUT = 1;
        const BOX = 1 << 1;
        const CONTENT = 1 << 2;
        const STEPS = 1 << 3;
        const OVER = 1 << 4;
        const EFFECT = 1 << 5;
    }

    /// What a part read when it was drawn that a tree is not told the
    /// changes of. A part that read any of these is asked for at every
    /// paint.
    #[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
    pub struct Reads: u8 {
        /// Where on the surface the element stands, and how large and how
        /// turned it is drawn there.
        const PLACEMENT = 1;
        /// What is painted before the element.
        const BENEATH = 1 << 1;
        /// Anything else, such as what another drawing holds in this frame.
        const OTHER = 1 << 2;
    }
}

impl From<Part> for Parts {
    fn from(part: Part) -> Self {
        Self::from_bits_retain(1 << part as u8)
    }
}

impl Parts {
    /// The parts that are drawn before what the element holds.
    pub(crate) const UNDER: Self = Self::BOX.union(Self::CONTENT).union(Self::STEPS);

    /// Each of them, in order.
    pub fn each(self) -> impl Iterator<Item = Part> {
        Part::ALL.into_iter().filter(move |part| self.contains((*part).into()))
    }
}
