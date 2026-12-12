//! What a compositor keeps from one frame to the next: the finished
//! composition a later frame reads as the one before it, and the texture of
//! every surface that can tell it has not changed.

use std::collections::HashMap;

use super::pool::Target;
use super::{Compositor, Made, Room, Size};
use crate::Shader;
use crate::shader::assemble;

/// A finished composition kept for the next frame of its run to read.
#[derive(Debug)]
pub(super) struct Kept {
    pub(super) target: Target,
    /// The render that kept it.
    pub(super) kept: u64,
}

/// How many renders a surface's texture is kept for after the last one
/// that read it, so that frames drawn in turn do not each lose the
/// other's.
pub(super) const RETENTION: u64 = 8;

/// A surface's texture kept between frames, with what it was made from.
#[derive(Debug)]
pub(super) struct Retained {
    version: u64,
    target: Target,
    /// The render that last read it.
    pub(super) read: u64,
}

/// Which kept texture is which: the run of frames, the surface's name
/// (the frame's own composition has none), and, for a surface made for
/// whatever reads it, the room it was made in.
pub(super) type Place = (u64, String, Option<(Size, u64)>);

impl Compositor {
    /// Whether a shader's program reads the frame's time, asked of the
    /// device's own reading of it once for each program.
    pub(super) fn reads_clock(&mut self, shader: &Shader) -> bool {
        let Ok(source) = assemble(&shader.wgsl, shader.inputs.len(), &shader.uniforms) else {
            return true;
        };
        if let Some(known) = self.clocked.get(&source) {
            return *known;
        }
        let reads = crate::shader::reads_clock(&source);
        self.clocked.insert(source, reads);
        reads
    }

    /// The texture kept at a place, when it was made from `version` at
    /// `size`. One that was made from anything else goes back to be drawn
    /// into again.
    pub(super) fn kept(&mut self, place: &Place, version: Option<u64>, size: Size) -> Option<wgpu::TextureView> {
        let kept = self.retained.get_mut(place)?;
        if version == Some(kept.version) && kept.target.size == size {
            kept.read = self.renders;
            return Some(kept.target.view.clone());
        }
        let stale = self.retained.remove(place)?;
        self.give_back(stale.target);
        None
    }

    /// Settles where a texture just drawn into goes: kept at its place for
    /// the frames after when what it was made from can be told, and
    /// otherwise held until this frame is recorded.
    pub(super) fn keep(&mut self, place: Place, version: Option<u64>, target: Target, made: &mut Made) {
        match version {
            Some(version) => {
                let kept = Retained {
                    version,
                    target,
                    read: self.renders,
                };
                if let Some(before) = self.retained.insert(place, kept) {
                    self.give_back(before.target);
                }
            }
            None => made.held.push(target),
        }
    }
}

/// A number for a surface made from `own`, in a room, of the surfaces it
/// reads; `None` when one of those could not tell what it was made from.
pub(super) fn told(own: u64, room: Room, reads: &[String], versions: &HashMap<String, u64>) -> Option<u64> {
    use std::hash::{Hash, Hasher};

    let mut hasher = std::collections::hash_map::DefaultHasher::new();
    (own, room.size, room.scale.to_bits()).hash(&mut hasher);
    for name in reads {
        (name, versions.get(name)?).hash(&mut hasher);
    }
    Some(hasher.finish())
}
