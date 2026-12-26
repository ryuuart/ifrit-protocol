//! What a compositor keeps from one frame to the next: the finished
//! composition a later frame reads as the one before it, and the texture of
//! every surface that can tell it has not changed.

use std::collections::HashMap;
use std::collections::hash_map::DefaultHasher;
use std::hash::{Hash, Hasher};

use super::pages::Placed;
use super::pipeline::Mode;
use super::pool::Target;
use super::{Compositor, Made, Room, Size, composed_in, drawn_in};
use crate::{FORMAT, Frame, Region, Shader, Surface, Version};

/// A finished composition kept for the next frame of its run to read.
#[derive(Debug)]
pub(super) struct Kept {
    pub(super) target: Target,
    /// The render that kept it.
    pub(super) kept: u64,
}

/// How many renders a texture is kept for after the last one that used
/// it, a surface's or a pooled one, so that frames drawn in turn do not
/// each lose the other's.
pub(super) const RETENTION: u64 = 8;

/// Where a surface kept between frames is.
#[derive(Debug)]
pub(super) enum Home {
    /// A texture of its own.
    Own(Target),
    /// A place on a page.
    Page(Placed),
}

/// A surface kept between frames, with what it was made from.
#[derive(Debug)]
pub(super) struct Retained {
    version: u64,
    pub(super) home: Home,
    /// The render that last read it.
    pub(super) read: u64,
}

/// Which kept surface is which: the run of frames, the surface's name
/// (the frame's own composition has none), and, for a surface made for
/// whatever reads it, the room it was made in and whether it was made for
/// a page.
pub(super) type Place = (u64, String, Option<(Size, u64, bool)>);

impl Compositor {
    /// Whether a shader's program reads the frame's time, by the device's
    /// own reading of it, which the pipeline that runs it keeps. A program
    /// the device refuses is taken to read it, since nothing says it does
    /// not.
    pub(super) fn reads_clock(&mut self, shader: &Shader) -> bool {
        self.pipeline(&shader.wgsl, shader.inputs.len(), &shader.uniforms, Mode::Replace, FORMAT)
            .map_or(true, |pipeline| pipeline.clocked)
    }

    /// The number a surface goes by where it is made for a reader, told
    /// without making it or anything it reads: `None` when it cannot tell, and
    /// when it cannot be made, which whoever then has it made hears of.
    pub(super) fn tell(&mut self, name: &str, reader: Room, frame: &mut Frame<'_>, made: &mut Made) -> Option<u64> {
        let asked = (name.to_owned(), reader.size, reader.scale.to_bits());
        if let Some(told) = made.told.get(&asked) {
            return *told;
        }
        // It is out of the frame meanwhile, so that one read in making itself
        // is not asked again without end.
        let surface = frame.surfaces.remove(name)?;
        let number = match &surface {
            Surface::Texture { version, .. } => version.map(held),
            Surface::Drawn(drawing) => drawing.version().and_then(|own| {
                let (_, room) = drawn_in(name, &**drawing, reader).ok()?;
                let reads = drawing.reads();
                told(own, room, &reads, &self.tell_each(&reads, room, frame, made))
            }),
            Surface::Composed { node, width, height, density } => {
                node.version(frame.time, &mut |shader| self.reads_clock(shader)).and_then(|own| {
                    let (_, room) = composed_in(name, *width, *height, *density, reader).ok()?;
                    let reads = node.sources();
                    told(own, room, &reads, &self.tell_each(&reads, room, frame, made))
                })
            }
        };
        let _ = frame.surfaces.insert(name.to_owned(), surface);
        let _ = made.told.insert(asked, number);
        number
    }

    /// The numbers of those surfaces of `names` that can tell theirs.
    fn tell_each(&mut self, names: &[String], reader: Room, frame: &mut Frame<'_>, made: &mut Made) -> HashMap<String, u64> {
        names.iter().filter_map(|name| Some((name.clone(), self.tell(name, reader, frame, made)?))).collect()
    }

    /// The surface kept at a place, when it was made from `version` at
    /// `size`. Where one was that was made from anything else goes back to
    /// be drawn into again.
    pub(super) fn kept(&mut self, place: &Place, version: Option<u64>, size: Size) -> Option<Region> {
        let kept = self.retained.get_mut(place)?;
        let region = match &kept.home {
            Home::Own(target) => Region::whole(&target.view),
            Home::Page(placed) => placed.region.clone(),
        };
        if version == Some(kept.version) && (region.width, region.height) == size {
            kept.read = self.renders;
            return Some(region);
        }
        let stale = self.retained.remove(place)?;
        self.leave(stale.home);
        None
    }

    /// Lets go of where a kept surface was.
    pub(super) fn leave(&mut self, home: Home) {
        match home {
            Home::Own(target) => self.give_back(target),
            Home::Page(placed) => self.take_off_its_page(&placed),
        }
    }

    /// Keeps a surface made from `version` at its place for the frames
    /// after.
    pub(super) fn retain(&mut self, place: Place, version: u64, home: Home) {
        let kept = Retained {
            version,
            home,
            read: self.renders,
        };
        if let Some(before) = self.retained.insert(place, kept) {
            self.leave(before.home);
        }
    }

    /// Settles where a texture just drawn into goes: kept at its place for
    /// the frames after when what it was made from can be told, and
    /// otherwise held until this frame is recorded.
    pub(super) fn keep(&mut self, place: Place, version: Option<u64>, target: Target, made: &mut Made) {
        match version {
            Some(version) => self.retain(place, version, Home::Own(target)),
            None => made.held.push(target),
        }
    }
}

/// A number for what a texture made before the frame holds. The kind of
/// maker its version names is part of it, so the numbers two kinds of
/// maker give are never taken for one another.
pub(super) fn held(version: Version) -> u64 {
    let mut hasher = DefaultHasher::new();
    version.hash(&mut hasher);
    hasher.finish()
}

/// A number for a surface made from `own`, in a room, of the surfaces it
/// reads; `None` when one of those could not tell what it was made from.
pub(super) fn told(own: impl Hash, room: Room, reads: &[String], versions: &HashMap<String, u64>) -> Option<u64> {
    let mut hasher = DefaultHasher::new();
    (own, room.size, room.scale.to_bits()).hash(&mut hasher);
    for name in reads {
        (name, versions.get(name)?).hash(&mut hasher);
    }
    Some(hasher.finish())
}
