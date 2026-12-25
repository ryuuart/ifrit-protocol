use std::fmt;

use crate::{MaterialId, NodeId};

/// What a [`KeptScene`](crate::KeptScene) refuses. A call that is refused
/// has changed nothing.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Error {
    /// The thing was let go, or stands in another scene.
    Unknown(NodeId),
    /// The material was let go, or is another scene's.
    UnknownMaterial(MaterialId),
    /// Something would be held by what is no group.
    HoldsNothing { node: NodeId, is: &'static str },
    /// A thing was given what one of its kind has not.
    Unfit { node: NodeId, is: &'static str, what: &'static str },
    /// The scene would be seen through what is no camera.
    NoCamera { node: NodeId, is: &'static str },
    /// The scene has so many cameras, and none is named to see it through.
    Cameras(usize),
    /// A thing is listed twice among those that are held together.
    Twice(NodeId),
    /// A group would be held by itself or by something in it.
    Inside { node: NodeId, holds: NodeId },
    /// An order leaves out a thing that is held and was not let go.
    LeftOut(NodeId),
    /// A number of a placing is not one it can be.
    Placing { node: NodeId, what: &'static str },
    /// A light or a camera was asked for a point of its own space, and has none.
    NoSpace { node: NodeId, is: &'static str },
    /// A thing that is flattened was asked which of its points is somewhere.
    Flattened(NodeId),
    /// What is wrong with a shape, a material, a light, a camera or the
    /// scene's own setting.
    Value(String),
}

pub(crate) type Result<T> = std::result::Result<T, Error>;

impl fmt::Display for Error {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Unknown(node) => {
                write!(formatter, "node {node} does not stand in this scene: it was let go, or is another scene's")
            }
            Self::UnknownMaterial(material) => {
                write!(formatter, "material {material} is not of this scene: it was let go, or is another scene's")
            }
            Self::HoldsNothing { node, is } => {
                write!(formatter, "node {node} is {is} and holds nothing: mount a group, and what goes together in it")
            }
            Self::Unfit { node, is, what: "a placing" } => write!(
                formatter,
                "node {node} is {is}, which is placed by its own position and what it is turned to: set those"
            ),
            Self::Unfit { node, is, what } => write!(formatter, "node {node} is {is}, which cannot be given {what}"),
            Self::NoCamera { node, is } => {
                write!(formatter, "node {node} is {is}, and a scene is seen through a camera")
            }
            Self::Cameras(count) => {
                write!(formatter, "the scene has {count} cameras and is seen through none of them: name the one it is")
            }
            Self::Twice(node) => write!(formatter, "node {node} is listed twice among those that are held together"),
            Self::Inside { node, holds } => {
                write!(formatter, "node {node} cannot be held by {holds}, which is it or is in it")
            }
            Self::LeftOut(node) => {
                write!(formatter, "the order leaves out node {node}, which is held there: let go of it first")
            }
            Self::Placing { node, what } => write!(formatter, "the placing of node {node} takes {what}"),
            Self::NoSpace { node, is } => write!(
                formatter,
                "node {node} is {is}, whose points are in the space of what holds it: ask a body or a group"
            ),
            Self::Flattened(node) => write!(
                formatter,
                "node {node} is flattened by a scale of 0, its own or of a group round it, so no one point of it is there"
            ),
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
