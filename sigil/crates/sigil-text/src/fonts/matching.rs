//! A style's family, weight, width, slant and axes, matched to a face.

use std::hash::{Hash, Hasher};

use fontique::FamilyId;
use harfrust::Tag;
use harfrust::font::Variation;
use hashbrown::{Equivalent, HashMap};

use crate::fonts::{Face, Fonts};
use crate::style::bits::{Bitwise, BitwiseSlice};
use crate::style::{Family, ShapingStyle};

impl Fonts {
    /// The face `style` is set in: the family's nearest face to the weight,
    /// width and slant, at the instance its axes and the style's variations
    /// name, with a slant or weight drawn on where the family has no form
    /// for it. A family the collection does not hold gives way to the
    /// default family. `None` only when the collection holds no face.
    ///
    /// One style asks once: the answer is kept, so the same style is the
    /// same face, and every segment shaped in it shares one cache identity.
    pub fn face(&mut self, style: &ShapingStyle) -> Option<Face> {
        let probe = MatchKeyRef::of(style);
        if let Some(face) = self.matched.faces.get(&probe) {
            return face.clone();
        }
        let face = self.match_face(style);
        self.matched.faces.insert(probe.to_owned(), face.clone());
        face
    }

    fn match_face(&mut self, style: &ShapingStyle) -> Option<Face> {
        let family = self.family_id(&style.family)?;
        let info = self
            .collection
            .family(family)?
            .match_font(style.width, style.slant, style.weight, true)?
            .clone();
        let file = info.load(Some(&mut self.source_cache))?;
        let synthesis = info.synthesis(style.width, style.slant, style.weight);
        // The axes the match set come first, so an axis the style names
        // itself is the later setting and wins.
        let matched = synthesis
            .variation_settings()
            .map(|(tag, value)| Variation::new(Tag::new(&tag.to_bytes()), value));
        let attributes = fontique::Attributes::new(info.width(), info.style(), info.weight());
        self.faces.face(
            &file,
            info.index(),
            attributes,
            matched.chain(style.variations.iter().copied()),
            synthesis.skew(),
            synthesis.embolden(),
        )
    }

    /// The family `family` names in this collection, the default standing
    /// in for one it does not hold.
    fn family_id(&mut self, family: &Family) -> Option<FamilyId> {
        let found = match family {
            Family::Default => None,
            Family::Named(name) => self.collection.family_id(name),
            Family::Generic(generic) => self.collection.generic_families(*generic).next(),
        };
        found.or_else(|| self.default_family())
    }
}

/// The faces styles matched, by what of a style the match reads.
#[derive(Default)]
pub(crate) struct MatchMemo {
    faces: HashMap<MatchKey, Option<Face>>,
}

impl MatchMemo {
    pub(crate) fn clear(&mut self) {
        self.faces.clear();
    }
}

/// What a match reads of a style, each float as its bits.
struct MatchKey {
    family: Family,
    weight: u32,
    width: u32,
    slant: (u8, Option<u32>),
    variations: Box<[Variation]>,
}

/// The same, borrowed from a style, so a match already made is found
/// without allocating.
#[derive(PartialEq, Eq, Hash)]
struct MatchKeyRef<'a> {
    family: &'a Family,
    weight: u32,
    width: u32,
    slant: (u8, Option<u32>),
    variations: BitwiseSlice<'a, Variation>,
}

impl<'a> MatchKeyRef<'a> {
    fn of(style: &'a ShapingStyle) -> Self {
        Self {
            family: &style.family,
            weight: style.weight.bits(),
            width: style.width.bits(),
            slant: style.slant.bits(),
            variations: BitwiseSlice(&style.variations),
        }
    }

    fn to_owned(&self) -> MatchKey {
        MatchKey {
            family: self.family.clone(),
            weight: self.weight,
            width: self.width,
            slant: self.slant,
            variations: self.variations.0.into(),
        }
    }
}

impl MatchKey {
    fn borrow(&self) -> MatchKeyRef<'_> {
        MatchKeyRef {
            family: &self.family,
            weight: self.weight,
            width: self.width,
            slant: self.slant,
            variations: BitwiseSlice(&self.variations),
        }
    }
}

impl PartialEq for MatchKey {
    fn eq(&self, other: &Self) -> bool {
        self.borrow() == other.borrow()
    }
}

impl Eq for MatchKey {}

impl Hash for MatchKey {
    fn hash<H: Hasher>(&self, state: &mut H) {
        self.borrow().hash(state);
    }
}

impl Equivalent<MatchKey> for MatchKeyRef<'_> {
    fn equivalent(&self, key: &MatchKey) -> bool {
        *self == key.borrow()
    }
}
