//! Which family a style asks for.

use std::sync::Arc;

use fontique::GenericFamily;

/// The family text is set in.
///
/// A family the collection does not hold is not an error: the default
/// family stands in for it, as CSS lets the next family in a list stand in.
#[derive(Clone, Debug, Default, PartialEq, Eq, Hash)]
pub enum Family {
    /// Whatever family [`Fonts::set_default`](crate::fonts::Fonts::set_default)
    /// named.
    #[default]
    Default,
    /// A family by its name, compared without regard to letter case.
    Named(Arc<str>),
    /// A generic family: `serif`, `monospace` and the rest.
    Generic(GenericFamily),
}

impl Family {
    /// A family by its name.
    pub fn named(name: &str) -> Self {
        Self::Named(Arc::from(name))
    }
}

impl From<GenericFamily> for Family {
    fn from(generic: GenericFamily) -> Self {
        Self::Generic(generic)
    }
}
