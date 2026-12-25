use std::fmt;

use bitflags::bitflags;
use slotmap::{Key, KeyData, new_key_type};

use crate::scene::{Camera, Light, Mesh};
use crate::{Instances, Placing};

new_key_type! {
    /// Names a thing that stands in a [`KeptScene`](crate::KeptScene). It
    /// converts to a number and back. The name of a thing that was let go
    /// never means another one.
    pub struct NodeId;
}

new_key_type! {
    /// Names a material of a [`KeptScene`](crate::KeptScene). It converts to a
    /// number and back, one apart from those of the things that stand in the
    /// scene. The name of a material that was let go never means another one.
    pub struct MaterialId;
}

/// Has a name be a number to whoever cannot hold it.
macro_rules! numbered {
    ($name:ident) => {
        impl From<$name> for u64 {
            fn from(name: $name) -> Self {
                name.data().as_ffi()
            }
        }

        impl From<u64> for $name {
            fn from(number: u64) -> Self {
                KeyData::from_ffi(number).into()
            }
        }

        impl fmt::Display for $name {
            fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
                write!(formatter, "{}", u64::from(*self))
            }
        }
    };
}

numbered!(NodeId);
numbered!(MaterialId);

/// What is mounted in a scene.
#[derive(Clone, Debug, PartialEq)]
pub enum Thing {
    /// Things placed as one: each stands in the group's own space.
    Group(Vec<Thing>),
    Body(Body),
    /// A light says itself where it is and what it is turned to, in the space
    /// of what holds it. How large it is, how far it reaches and how wide it
    /// spreads are in the scene's own units, whatever scale it is held at.
    Light(Light),
    /// A camera says itself where it is, what it looks at and which way is up,
    /// in the space of what holds it, and the rest in the scene's own units.
    Camera(Camera),
}

/// A shape and what it is made of.
#[derive(Clone, Debug, PartialEq)]
pub struct Body {
    pub mesh: Mesh,
    /// What it wears, which other bodies may wear too.
    pub material: MaterialId,
    /// With these the body is drawn once at each of their places, every one
    /// in the body's own space, and not where the body itself is.
    pub instances: Option<Instances>,
}

/// One property of a thing, or all of a light or a camera, as it is from now
/// on.
#[derive(Clone, Debug, PartialEq)]
pub enum Property {
    Mesh(Mesh),
    /// Another of the scene's materials to wear.
    Material(MaterialId),
    Instances(Option<Instances>),
    Light(Light),
    Camera(Camera),
    /// Whether a body, a group or a light is there to see. One that is not
    /// stays all it is and draws, shades and lights nothing, no ray meets it,
    /// and neither does any of it come of what it holds.
    Visible(bool),
    /// Whether a body casts shadows, for whatever light. What a group says of
    /// it is so for each it holds that says `None`, and what no group says of
    /// either is so: a body casts them.
    CastShadow(Option<bool>),
    /// Whether the shadows of others, and its own, fall on a body, which is
    /// said and left to a group in the same way.
    ReceiveShadow(Option<bool>),
}

impl Property {
    /// What is given, in words.
    pub(super) fn what(&self) -> &'static str {
        match self {
            Self::Mesh(_) => "a mesh",
            Self::Material(_) => "a material",
            Self::Instances(_) => "instances",
            Self::Light(_) => "a light",
            Self::Camera(_) => "a camera",
            Self::Visible(_) => "whether it is visible",
            Self::CastShadow(_) => "whether it casts shadows",
            Self::ReceiveShadow(_) => "whether shadows fall on it",
        }
    }
}

bitflags! {
    /// What became another of a thing since a world last showed it.
    #[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
    pub(crate) struct Changed: u16 {
        /// All of it: no world has shown it.
        const NEW = 1;
        const PLACED = 1 << 1;
        /// What holds it.
        const HELD = 1 << 2;
        const MESH = 1 << 3;
        /// Which material it wears, or what that asks of it.
        const MATERIAL = 1 << 4;
        const INSTANCES = 1 << 5;
        const LIGHT = 1 << 6;
        const CAMERA = 1 << 7;
        const VISIBLE = 1 << 8;
        /// What part it has in the shadows, or what it is in says of that.
        const SHADED = 1 << 9;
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
    /// Whether it is there to see, for as long as all it is in is.
    pub(crate) visible: bool,
    pub(super) casts: Option<bool>,
    pub(super) receives: Option<bool>,
    pub(crate) kind: Kind,
    /// While there is anything here, the thing is in the scene's list of
    /// those that changed.
    pub(super) changed: Changed,
}

#[derive(Debug)]
pub(crate) enum Kind {
    /// What it holds, in order.
    Group(Vec<NodeId>),
    Body(Body),
    Light(Light),
    Camera(Camera),
}

impl Kind {
    /// What it is, in words.
    pub(super) fn is(&self) -> &'static str {
        match self {
            Self::Group(_) => "a group",
            Self::Body(_) => "a body",
            Self::Light(_) => "a light",
            Self::Camera(_) => "a camera",
        }
    }
}

impl Node {
    pub(crate) fn body(&self) -> Option<&Body> {
        match &self.kind {
            Kind::Body(body) => Some(body),
            _ => None,
        }
    }
}
