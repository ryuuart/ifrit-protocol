use std::fmt;

use crate::{NodeId, Part};

/// What a [`Tree`](crate::Tree) refuses. A call that is refused has changed
/// nothing, but for a composing one, which keeps what it wrote before it
/// came to what stopped it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    /// The element was let go, or is of another tree.
    Unknown(NodeId),
    /// A tree has one element that nothing holds.
    Rooted,
    /// An element is listed twice among those another holds.
    Twice(NodeId),
    /// An element would be held by itself or by something in it.
    Inside { node: NodeId, holds: NodeId },
    /// An order leaves out an element that is held and was not let go.
    LeftOut { node: NodeId, child: NodeId },
    /// The element draws no such part.
    NoPart { node: NodeId, part: Part },
    /// The part was asked for, or never drawn, and has not been handed over.
    Undrawn { node: NodeId, part: Part },
    /// An element paints what it holds in its steps, and draws no steps.
    NoSteps(NodeId),
    /// What lies beneath an element is drawn by the steps of one it is in.
    InSteps { node: NodeId, steps: NodeId },
    /// The one is not in the other.
    Apart { node: NodeId, within: NodeId },
    /// A number of a placing is not one it can be.
    Placing { node: NodeId, what: &'static str },
}

pub(crate) type Result<T> = std::result::Result<T, Error>;

impl fmt::Display for Error {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Unknown(node) => write!(formatter, "element {node} is not in this tree: it was let go, or is another tree's"),
            Self::Rooted => write!(formatter, "a tree has one root, and this one has it"),
            Self::Twice(node) => write!(formatter, "element {node} is listed twice among those one element holds"),
            Self::Inside { node, holds } => write!(formatter, "element {node} cannot be held by {holds}, which is it or is in it"),
            Self::LeftOut { node, child } => {
                write!(formatter, "the order of what element {node} holds leaves out {child}: let go of it first")
            }
            Self::NoPart { node, part } => write!(formatter, "element {node} draws no {part}: say that it does first"),
            Self::Undrawn { node, part } => write!(formatter, "the {part} of element {node} was not handed over once drawn"),
            Self::NoSteps(node) => {
                write!(formatter, "element {node} paints what it holds in its steps, and draws no steps")
            }
            Self::InSteps { node, steps } => write!(
                formatter,
                "what lies beneath element {node} is drawn by the steps of {steps}: ask for what lies beneath it within {steps}"
            ),
            Self::Apart { node, within } => write!(formatter, "element {node} is not in {within}"),
            Self::Placing { node, what } => write!(formatter, "the placing of element {node} takes {what}"),
        }
    }
}

impl std::error::Error for Error {}
