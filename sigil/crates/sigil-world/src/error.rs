use std::fmt;

use crate::NodeId;

/// What a [`KeptScene`](crate::KeptScene) refuses. A call that is refused
/// has changed nothing.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Error {
    /// The thing was let go, or stands in another scene.
    Unknown(NodeId),
    /// Something would be held by a body, which holds nothing.
    Body(NodeId),
    /// A group was given what only a body has.
    Group(NodeId),
    /// A thing is listed twice among those that are held together.
    Twice(NodeId),
    /// A group would be held by itself or by something in it.
    Inside { node: NodeId, holds: NodeId },
    /// An order leaves out a thing that is held and was not let go.
    LeftOut(NodeId),
    /// A number of a placing is not one it can be.
    Placing { node: NodeId, what: &'static str },
    /// What is wrong with a shape, a material or the scene's own setting.
    Value(String),
}

pub(crate) type Result<T> = std::result::Result<T, Error>;

impl fmt::Display for Error {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Unknown(node) => {
                write!(formatter, "node {node} does not stand in this scene: it was let go, or is another scene's")
            }
            Self::Body(node) => {
                write!(formatter, "node {node} is a body and holds nothing: mount a group, and what goes together in it")
            }
            Self::Group(node) => {
                write!(formatter, "node {node} is a group, which has no shape and no material: write to a body it holds")
            }
            Self::Twice(node) => write!(formatter, "node {node} is listed twice among those that are held together"),
            Self::Inside { node, holds } => {
                write!(formatter, "node {node} cannot be held by {holds}, which is it or is in it")
            }
            Self::LeftOut(node) => {
                write!(formatter, "the order leaves out node {node}, which is held there: let go of it first")
            }
            Self::Placing { node, what } => write!(formatter, "the placing of node {node} takes {what}"),
            Self::Value(what) => formatter.write_str(what),
        }
    }
}

impl std::error::Error for Error {}

/// The sentence alone, for whoever renders the scene.
impl From<Error> for sigil_core::Error {
    fn from(error: Error) -> Self {
        Self::new(error.to_string())
    }
}
