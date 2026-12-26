//! The textures a compositor draws into, kept by size and handed out again
//! once nothing holds them.

use sigil_core::{Error, Result};

use super::{Compositor, Room, Size};

/// A texture the compositor owns.
#[derive(Debug)]
pub(super) struct Target {
    pub(super) view: wgpu::TextureView,
    pub(super) size: Size,
}

/// The textures of one size that nothing holds at the moment.
#[derive(Debug, Default)]
pub(super) struct Bucket {
    free: Vec<Target>,
    /// The render that last took a texture of this size or gave one back.
    pub(super) used: u64,
}

impl Bucket {
    /// Puts the free textures in the order they are always handed out in.
    pub(super) fn settle(&mut self) {
        self.free.sort_unstable_by(|one, other| one.view.cmp(&other.view));
    }
}

/// What a node evaluated to: a view to read, and the pooled texture behind
/// it when the compositor made one for the purpose.
pub(super) struct Value {
    pub(super) view: wgpu::TextureView,
    pub(super) owned: Option<Target>,
}

impl Compositor {
    /// A texture of a size, holding whatever it last held.
    pub(super) fn take(&mut self, size: Size) -> Result<Target> {
        let bucket = self.pool.entry(size).or_default();
        bucket.used = self.renders;
        if let Some(target) = bucket.free.pop() {
            return Ok(target);
        }
        let texture = self.gpu.texture(size.0, size.1, "sigil compositor")?;
        let view = texture.create_view(&wgpu::TextureViewDescriptor::default());
        Ok(Target { view, size })
    }

    /// A texture as large as a room, for `what` is made in it, which a refusal
    /// names together with the scale that made the room too large.
    pub(super) fn take_room(&mut self, room: Room, what: impl FnOnce() -> String) -> Result<Target> {
        self.take(room.size).map_err(|problem| {
            let scale = (room.scale * 1000.0).round() / 1000.0;
            Error::new(format!("{} at {scale} pixels a unit: {problem}", what()))
        })
    }

    pub(super) fn give_back(&mut self, target: Target) {
        let bucket = self.pool.entry(target.size).or_default();
        bucket.used = self.renders;
        bucket.free.push(target);
    }

    pub(super) fn release(&mut self, value: Value) {
        if let Some(target) = value.owned {
            self.give_back(target);
        }
    }
}

pub(super) fn owned(target: Target) -> Value {
    Value {
        view: target.view.clone(),
        owned: Some(target),
    }
}

#[cfg(test)]
mod tests {
    use sigil_core::Color;

    use super::super::testing::{compositor, render};
    use super::super::retain::RETENTION;
    use crate::{Layer, Node};

    #[test]
    fn frames_of_two_sizes_in_turn_each_take_the_textures_kept_for_them() {
        let Some(mut compositor) = compositor() else { return };
        let node = Node::Stack(vec![
            Layer::new(Node::Solid(Color::rgb(1.0, 0.0, 0.0))),
            Layer::new(Node::Solid(Color::rgb(0.0, 0.0, 1.0)).blurred(2.0)),
        ]);
        let (small, large) = ((8, 8), (16, 4));
        let kept = |compositor: &super::Compositor| {
            let mut views: Vec<_> = compositor
                .pool
                .values()
                .flat_map(|bucket| bucket.free.iter().map(|target| target.view.clone()))
                .collect();
            views.sort();
            views
        };
        render(&mut compositor, &node, small, 0.0);
        render(&mut compositor, &node, large, 0.0);
        let first = kept(&compositor);
        for _ in 0..3 {
            render(&mut compositor, &node, small, 0.0);
            render(&mut compositor, &node, large, 0.0);
        }
        assert_eq!(kept(&compositor), first, "each size found the textures kept for it");
        // A size is let go once no render has asked for it for a while.
        for _ in 0..=RETENTION {
            render(&mut compositor, &node, small, 0.0);
        }
        assert!(compositor.pool.contains_key(&small) && !compositor.pool.contains_key(&large));
    }
}
