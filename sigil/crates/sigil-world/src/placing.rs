use bevy::math::{DQuat, Quat, Vec3};
use bevy::transform::components::Transform;

/// How a thing is turned, kept as it was written: turns that are added to
/// again and again go on past a whole one, where those read back out of a
/// quaternion would begin again.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Rotation {
    /// Three turns in radians: about the x axis, then the y and then the z
    /// axis of what holds the thing, each anticlockwise seen from the end of
    /// its axis.
    Turns([f64; 3]),
    /// A quaternion: x, y, z, w. Its length says nothing.
    Quaternion([f32; 4]),
}

/// Where a thing stands in what holds it. It is scaled, then turned about
/// its own origin, then moved.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Placing {
    pub position: [f32; 3],
    pub rotation: Rotation,
    pub scale: [f32; 3],
}

impl Default for Placing {
    /// On the origin of what holds it, not turned, as large as it is.
    fn default() -> Self {
        Self {
            position: [0.0; 3],
            rotation: Rotation::Turns([0.0; 3]),
            scale: [1.0; 3],
        }
    }
}

impl Placing {
    /// What the placing has that places nothing, by what it takes in its
    /// stead.
    pub(crate) fn wrong(&self) -> Option<&'static str> {
        let finite = |numbers: &[f32]| numbers.iter().all(|number| number.is_finite());
        if !finite(&self.position) {
            return Some("a position of three finite numbers");
        }
        if !finite(&self.scale) {
            return Some("a scale of three finite numbers");
        }
        match self.rotation {
            Rotation::Turns(turns) if !turns.iter().all(|turn| turn.is_finite()) => {
                Some("a rotation of three finite numbers of radians")
            }
            Rotation::Quaternion(parts) if !Quat::from_array(parts).normalize().is_finite() => {
                Some("a quaternion of four finite numbers that are not all 0")
            }
            _ => None,
        }
    }

    pub(crate) fn transform(&self) -> Transform {
        let rotation = match self.rotation {
            Rotation::Turns([x, y, z]) => {
                (DQuat::from_rotation_z(z) * DQuat::from_rotation_y(y) * DQuat::from_rotation_x(x)).as_quat()
            }
            Rotation::Quaternion(parts) => Quat::from_array(parts),
        };
        Transform {
            translation: Vec3::from(self.position),
            rotation: rotation.normalize(),
            scale: Vec3::from(self.scale),
        }
    }
}
