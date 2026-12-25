//! One body at many places.

use std::sync::Arc;

use bevy::math::{Quat, Vec3};
use bevy::transform::components::Transform;
use sigil_core::{Color, Error, Result};

/// Where one of many bodies stands, in the coordinates of the object they
/// are drawn for.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Place {
    pub translation: [f32; 3],
    /// A rotation as a quaternion: x, y, z, w.
    pub rotation: [f32; 4],
    pub scale: [f32; 3],
}

impl Place {
    pub(crate) fn transform(&self) -> Transform {
        Transform {
            translation: Vec3::from(self.translation),
            rotation: Quat::from_array(self.rotation).normalize(),
            scale: Vec3::from(self.scale),
        }
    }
}

/// The places an object's body is drawn at, and what colours it there.
///
/// The lists are shared, so a scene described again with the same ones is
/// copied and compared without reading them.
#[derive(Clone, Debug)]
pub struct Instances {
    places: Arc<[Place]>,
    colors: Option<Arc<[Color]>>,
}

impl Instances {
    /// A body at each of `places`. `colors` are one for each, in place of
    /// the material's own.
    pub fn new(places: Vec<Place>, colors: Option<Vec<Color>>) -> Result<Self> {
        if let Some(colors) = &colors
            && colors.len() != places.len()
        {
            return Err(Error::new(format!(
                "'color' holds {} colours for {} places: there is one for each",
                colors.len(),
                places.len()
            )));
        }
        Ok(Self {
            places: Arc::from(places),
            colors: colors.map(Arc::from),
        })
    }

    pub fn places(&self) -> &[Place] {
        &self.places
    }

    pub fn colors(&self) -> Option<&[Color]> {
        self.colors.as_deref()
    }

    /// Whether these are the very lists of `other`, which says they are
    /// equal without reading them.
    fn shares(&self, other: &Self) -> bool {
        let colors = match (&self.colors, &other.colors) {
            (Some(one), Some(other)) => Arc::ptr_eq(one, other),
            (None, None) => true,
            _ => false,
        };
        colors && Arc::ptr_eq(&self.places, &other.places)
    }
}

impl PartialEq for Instances {
    fn eq(&self, other: &Self) -> bool {
        self.shares(other) || (self.places == other.places && self.colors == other.colors)
    }
}
