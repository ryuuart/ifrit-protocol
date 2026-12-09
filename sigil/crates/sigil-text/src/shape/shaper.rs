//! One segment through harfrust, and the plans harfrust shapes it by.

use std::hash::{Hash, Hasher};

use harfrust::{Buffer, ClusterLevel, Feature, GlyphId, Language, ShapeOptions, ShapePlan, ShaperFont, Tag};
use hashbrown::hash_map::EntryRef;
use hashbrown::{Equivalent, HashMap};
use icu_locale_core::LanguageIdentifier;
use icu_properties::props::Script;
use sigil_picture::Glyph;

use crate::fonts::FaceId;
use crate::fonts::script::iso15924;
use crate::shape::{Direction, ShapeRequest, Shaped};
use crate::style::FeatureList;

/// The shaper's own state: a plan for each way a face has been shaped,
/// and one buffer every segment is shaped in.
pub(crate) struct Shaper {
    plans: HashMap<PlanKey, ShapePlan>,
    buffer: Buffer,
}

impl Default for Shaper {
    fn default() -> Self {
        Self {
            plans: HashMap::new(),
            buffer: Buffer::new(),
        }
    }
}

impl Shaper {
    /// The request's text as glyphs, with `language` the request's
    /// language as harfrust names it.
    ///
    /// The shaper's positions come back in the face's design units with y
    /// pointing up, and are turned into the request's units with y pointing
    /// down:
    ///
    /// 1. Lengths scale by the size over the face's units to the em, and
    ///    lengths across a line by the condensation too; a column's advance
    ///    is never condensed, only where a glyph sits across it.
    /// 2. The letter spacing joins the advance of each cluster's last glyph,
    ///    unscaled, so a cluster of several glyphs is spaced once.
    /// 3. The pen starts at zero and moves forward by each advance: across
    ///    a line the glyphs already come in the order they sit, so right to
    ///    left text needs no reversal; down a column the pen is y.
    pub(crate) fn shape(&mut self, request: &ShapeRequest<'_>, language: Option<&Language>) -> Shaped {
        let face = request.face;
        let vertical = request.direction.is_vertical();
        let mut shaped = Shaped::empty(face.clone(), request.size, request.scale_x, vertical);
        if request.text.is_empty() {
            return shaped;
        }
        let script = harfrust::Script::from_iso15924_tag(Tag::new(&iso15924(request.script)));
        let direction = match request.direction {
            Direction::LeftToRight => harfrust::Direction::LeftToRight,
            Direction::RightToLeft => harfrust::Direction::RightToLeft,
            Direction::TopToBottom => harfrust::Direction::TopToBottom,
        };

        let probe = PlanKeyRef {
            face: face.id(),
            direction: request.direction,
            script: request.script,
            language: request.language,
            features: FeatureList(request.features),
        };
        let plan: &ShapePlan = match self.plans.entry_ref(&probe) {
            EntryRef::Occupied(plan) => plan.into_mut(),
            EntryRef::Vacant(vacant) => {
                let plan = ShapePlan::new(face.instance(), direction, script, language, request.features);
                vacant.insert_with_key(probe.to_owned(), plan)
            }
        };

        let buffer = &mut self.buffer;
        buffer.clear();
        buffer.push_str(request.text);
        buffer.set_direction(direction);
        buffer.set_script(script);
        buffer.set_language(language.cloned());
        buffer.set_cluster_level(ClusterLevel::MonotoneGraphemes);
        let font = ShaperFont::new(face.instance());
        let options = ShapeOptions::new().plan(Some(plan)).features(request.features);
        if harfrust::shape(&font, buffer, options).is_err() {
            return shaped;
        }

        let scale = request.size / f32::from(face.units_per_em());
        let across = scale * request.scale_x;
        let infos = buffer.glyph_infos();
        let positions = buffer.glyph_positions();
        shaped.glyphs.reserve(infos.len());
        shaped.advances.reserve(infos.len());
        shaped.clusters.reserve(infos.len());
        let mut pen = 0.0;
        for (index, (info, position)) in infos.iter().zip(positions).enumerate() {
            let mut advance = if vertical {
                -position.y_advance as f32 * scale
            } else {
                position.x_advance as f32 * across
            };
            let cluster_ends = infos.get(index + 1).is_none_or(|next| next.cluster != info.cluster);
            if cluster_ends {
                advance += request.letter_spacing;
            }
            let x_offset = position.x_offset as f32 * across;
            let y_offset = -position.y_offset as f32 * scale;
            let (x, y) = if vertical {
                (x_offset, pen + y_offset)
            } else {
                (pen + x_offset, y_offset)
            };
            shaped.glyphs.push(Glyph {
                id: GlyphId::new(info.glyph_id).to_u32(),
                x,
                y,
            });
            shaped.advances.push(advance);
            shaped.clusters.push(info.cluster as usize);
            pen += advance;
        }
        shaped.advance = pen;
        shaped
    }

    pub(crate) fn clear(&mut self) {
        self.plans.clear();
    }
}

/// What a plan is built from, besides the face's own tables.
struct PlanKey {
    face: FaceId,
    direction: Direction,
    script: Script,
    language: Option<LanguageIdentifier>,
    features: Box<[Feature]>,
}

/// A plan's key over borrowed features, to look one up without copying
/// them.
#[derive(Clone, Copy, PartialEq, Eq, Hash)]
struct PlanKeyRef<'a> {
    face: FaceId,
    direction: Direction,
    script: Script,
    language: Option<&'a LanguageIdentifier>,
    features: FeatureList<'a>,
}

impl PlanKey {
    fn borrow(&self) -> PlanKeyRef<'_> {
        PlanKeyRef {
            face: self.face,
            direction: self.direction,
            script: self.script,
            language: self.language.as_ref(),
            features: FeatureList(&self.features),
        }
    }
}

impl PlanKeyRef<'_> {
    fn to_owned(self) -> PlanKey {
        PlanKey {
            face: self.face,
            direction: self.direction,
            script: self.script,
            language: self.language.cloned(),
            features: self.features.0.into(),
        }
    }
}

impl PartialEq for PlanKey {
    fn eq(&self, other: &Self) -> bool {
        self.borrow() == other.borrow()
    }
}

impl Eq for PlanKey {}

impl Hash for PlanKey {
    fn hash<H: Hasher>(&self, state: &mut H) {
        self.borrow().hash(state);
    }
}

impl Equivalent<PlanKey> for PlanKeyRef<'_> {
    fn equivalent(&self, key: &PlanKey) -> bool {
        *self == key.borrow()
    }
}
