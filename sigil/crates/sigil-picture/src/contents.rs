//! What a recording's operations are and name, added up once for whoever
//! asks it of the whole.

use std::collections::HashSet;

use peniko::Mix;

use crate::recording::Item;
use crate::{Op, Paint};

/// What a recording holds, that of the recordings it holds among it. Where
/// it is drawn changes none of this.
#[derive(Default)]
pub(crate) struct Contents {
    /// The surfaces shown or painted with, each once, as they are first met.
    pub(crate) surfaces: Vec<String>,
    /// How many glyphs are drawn, at every place of a mark together.
    pub(crate) glyphs: usize,
    /// How many operations are drawn, a mark at every place among them.
    pub(crate) operations: usize,
    /// Whether a layer has a filter.
    pub(crate) filtered: bool,
    /// Whether a layer or a mark mixes its colours with those beneath.
    pub(crate) mixed: bool,
    /// Whether a layer or a mark outside every layer is laid over what is
    /// beneath it otherwise than normally.
    pub(crate) blends_beneath: bool,
    /// Whether anything is painted with a paint that lies somewhere, as one
    /// colour does not.
    pub(crate) laid: bool,
}

impl Contents {
    /// What `items` hold. The recordings among them answer for themselves.
    pub(crate) fn of(items: &[Item]) -> Self {
        let mut contents = Self::default();
        let mut met = HashSet::new();
        let mut depth = 0_usize;
        for item in items {
            let op = match item {
                Item::Op(op) => op,
                Item::Held(held) => {
                    let inner = held.recording.contents();
                    contents.name(&inner.surfaces, &mut met);
                    contents.glyphs = contents.glyphs.saturating_add(inner.glyphs);
                    contents.operations =
                        contents.operations.saturating_add(inner.operations).saturating_add(held.recording.open_layers());
                    contents.filtered |= inner.filtered;
                    contents.mixed |= inner.mixed;
                    contents.blends_beneath |= inner.blends_beneath && depth == 0;
                    contents.laid |= inner.laid;
                    continue;
                }
            };
            contents.operations = contents.operations.saturating_add(op.operations());
            contents.name(op.surfaces(), &mut met);
            match op {
                Op::Push(layer) => {
                    contents.blends_beneath |= layer.blend != Default::default() && depth == 0;
                    contents.mixed |= layer.blend.mix != Mix::Normal;
                    contents.filtered |= layer.filter.is_some();
                    depth += 1;
                }
                Op::Pop => depth = depth.saturating_sub(1),
                Op::Fill { paint, .. } | Op::Stroke { paint, .. } => contents.laid |= !matches!(paint, Paint::Solid(_)),
                Op::Glyphs(run) => {
                    contents.glyphs += run.glyphs.len();
                    contents.laid |= !matches!(run.paint, Paint::Solid(_));
                }
                Op::Instances(instances) => {
                    if let Some(blend) = instances.blend() {
                        contents.blends_beneath |= depth == 0;
                        contents.mixed |= blend.mix != Mix::Normal;
                    }
                    let of_one = instances.marks().iter().map(|op| if let Op::Glyphs(run) = op { run.glyphs.len() } else { 0 });
                    contents.glyphs += of_one.sum::<usize>() * instances.len();
                }
                Op::BlurredRect { .. } | Op::Image { .. } | Op::Surface { .. } => {}
            }
        }
        contents
    }

    fn name<'a>(&mut self, surfaces: impl IntoIterator<Item = &'a String>, met: &mut HashSet<&'a str>) {
        for name in surfaces {
            if met.insert(name) {
                self.surfaces.push(name.clone());
            }
        }
    }
}
