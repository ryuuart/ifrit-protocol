//! Every segment shaped so far, so that a segment asked for again is
//! handed back rather than shaped again.

use std::hash::{Hash, Hasher};
use std::sync::Arc;

use harfrust::Feature;
use hashbrown::{Equivalent, HashMap};
use icu_locale_core::LanguageIdentifier;
use icu_properties::props::Script;

use crate::fonts::{FaceId, Fonts};
use crate::shape::{Direction, ShapeRequest, Shaped};
use crate::style::FeatureList;
use crate::style::bits::Bitwise;

/// How many shaped segments the cache holds before it empties: enough for
/// every distinct word of a long document, little enough that a page that
/// keeps changing its text cannot grow it without end.
const MAX_ENTRIES: usize = 1 << 17;

/// How the shape cache has been used since it was made or last purged.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct ShapeCounts {
    /// Requests answered from the cache.
    pub hits: u64,
    /// Requests that were shaped.
    pub misses: u64,
    /// Segments the cache holds now.
    pub entries: usize,
}

/// The shaped segments, by everything their shaping read.
#[derive(Default)]
pub(crate) struct ShapeCache {
    map: HashMap<ShapeKey, Arc<Shaped>>,
    hits: u64,
    misses: u64,
}

impl ShapeCache {
    pub(crate) fn clear(&mut self) {
        self.map.clear();
        self.hits = 0;
        self.misses = 0;
    }
}

impl Fonts {
    /// The request's text as glyphs, shaped once for every request that
    /// reads alike.
    ///
    /// Two requests read alike when their text, face, size, script,
    /// direction, language, features, letter spacing and condensation are
    /// all equal, each float by its bits; they are then handed the same
    /// shaped segment. A request that is answered from the cache allocates
    /// nothing. The cache empties whole once it holds a fixed number of
    /// segments, which is cheaper to keep than an order of use and costs
    /// only the reshaping of what is still on screen.
    pub fn shape(&mut self, request: &ShapeRequest<'_>) -> Arc<Shaped> {
        let probe = ShapeKeyRef::of(request);
        if let Some(shaped) = self.shapes.map.get(&probe) {
            self.shapes.hits += 1;
            return Arc::clone(shaped);
        }
        self.shapes.misses += 1;
        let language = request
            .language
            .and_then(|language| self.languages.tags(language).shaping.as_ref());
        let shaped = Arc::new(self.shaper.shape(request, language));
        if self.shapes.map.len() >= MAX_ENTRIES {
            self.shapes.map.clear();
        }
        self.shapes.map.insert(probe.to_owned(), Arc::clone(&shaped));
        shaped
    }

    /// How the shape cache has been used since it was made or last purged.
    pub fn shape_counts(&self) -> ShapeCounts {
        ShapeCounts {
            hits: self.shapes.hits,
            misses: self.shapes.misses,
            entries: self.shapes.map.len(),
        }
    }

    /// Forgets every shaped segment and the counts of the cache's use;
    /// faces, matches and fallbacks are kept.
    pub fn purge_shapes(&mut self) {
        self.shapes.clear();
    }
}

/// Everything a segment's shaping read.
struct ShapeKey {
    face: FaceId,
    /// The size, letter spacing and condensation, by their bits.
    lengths: [u32; 3],
    script: Script,
    direction: Direction,
    language: Option<LanguageIdentifier>,
    features: Box<[Feature]>,
    text: Box<str>,
}

/// A segment's key over the request's own text and features, to look one
/// up without copying them.
#[derive(Clone, Copy, PartialEq, Eq, Hash)]
struct ShapeKeyRef<'a> {
    face: FaceId,
    lengths: [u32; 3],
    script: Script,
    direction: Direction,
    language: Option<&'a LanguageIdentifier>,
    features: FeatureList<'a>,
    text: &'a str,
}

impl<'a> ShapeKeyRef<'a> {
    fn of(request: &ShapeRequest<'a>) -> Self {
        Self {
            face: request.face.id(),
            lengths: [
                request.size.bits(),
                request.letter_spacing.bits(),
                request.scale_x.bits(),
            ],
            script: request.script,
            direction: request.direction,
            language: request.language,
            features: FeatureList(request.features),
            text: request.text,
        }
    }

    fn to_owned(self) -> ShapeKey {
        ShapeKey {
            face: self.face,
            lengths: self.lengths,
            script: self.script,
            direction: self.direction,
            language: self.language.cloned(),
            features: self.features.0.into(),
            text: self.text.into(),
        }
    }
}

impl ShapeKey {
    fn borrow(&self) -> ShapeKeyRef<'_> {
        ShapeKeyRef {
            face: self.face,
            lengths: self.lengths,
            script: self.script,
            direction: self.direction,
            language: self.language.as_ref(),
            features: FeatureList(&self.features),
            text: &self.text,
        }
    }
}

impl PartialEq for ShapeKey {
    fn eq(&self, other: &Self) -> bool {
        self.borrow() == other.borrow()
    }
}

impl Eq for ShapeKey {}

impl Hash for ShapeKey {
    fn hash<H: Hasher>(&self, state: &mut H) {
        self.borrow().hash(state);
    }
}

impl Equivalent<ShapeKey> for ShapeKeyRef<'_> {
    fn equivalent(&self, key: &ShapeKey) -> bool {
        *self == key.borrow()
    }
}
