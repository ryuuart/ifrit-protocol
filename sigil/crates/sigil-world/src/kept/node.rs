use std::fmt;

use bitflags::bitflags;
use slotmap::{Key, KeyData, new_key_type};

use crate::scene::{Material, Mesh};
use crate::{Instances, Placing};

new_key_type! {
    /// Names a thing that stands in a [`KeptScene`](crate::KeptScene). It
    /// converts to a number and back. The name of a thing that was let go
    /// never means another one.
    pub struct NodeId;
}

impl From<NodeId> for u64 {
    fn from(node: NodeId) -> Self {
        node.data().as_ffi()
    }
}

impl From<u64> for NodeId {
    fn from(number: u64) -> Self {
        KeyData::from_ffi(number).into()
    }
}

impl fmt::Display for NodeId {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(formatter, "{}", u64::from(*self))
    }
}

/// What is mounted in a scene.
#[derive(Clone, Debug, PartialEq)]
pub enum Thing {
    /// Things placed as one: each stands in the group's own space.
    Group(Vec<Thing>),
    Body(Box<Body>),
}

/// A shape and what it is made of.
#[derive(Clone, Debug, PartialEq)]
pub struct Body {
    pub mesh: Mesh,
    pub material: Material,
    /// With these the body is drawn once at each of their places, every one
    /// in the body's own space, and not where the body itself is.
    pub instances: Option<Instances>,
}

/// One property of a body, as it is from now on.
#[derive(Clone, Debug, PartialEq)]
pub enum Property {
    Mesh(Mesh),
    Material(Material),
    Instances(Option<Instances>),
}

bitflags! {
    /// What became another of a thing since a world last showed it.
    #[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
    pub(crate) struct Changed: u8 {
        /// All of it: no world has shown it.
        const NEW = 1;
        const PLACED = 1 << 1;
        /// What holds it.
        const HELD = 1 << 2;
        const MESH = 1 << 3;
        const MATERIAL = 1 << 4;
        const INSTANCES = 1 << 5;
    }
}

/// A thing as a scene holds it.
#[derive(Debug)]
pub(crate) struct Node {
    /// The group it is in, or `None` where the scene itself holds it.
    pub(crate) parent: Option<NodeId>,
    /// Where it stands among those held with it. The numbers go up in their
    /// order, and may leave some out.
    pub(super) position: u32,
    pub(crate) placing: Placing,
    pub(crate) kind: Kind,
    /// While there is anything here, the thing is in the scene's list of
    /// those that changed.
    pub(super) changed: Changed,
}

#[derive(Debug)]
pub(crate) enum Kind {
    /// What it holds, in order.
    Group(Vec<NodeId>),
    Body(Box<Body>),
}

impl Node {
    pub(crate) fn body(&self) -> Option<&Body> {
        match &self.kind {
            Kind::Body(body) => Some(body),
            Kind::Group(_) => None,
        }
    }
}
