//! A face: one font file's face at one place in its design space, with
//! whatever a match drew onto it.

use std::fmt;
use std::sync::Arc;
use std::sync::atomic::{AtomicU64, Ordering};

use fontique::{Attributes, Blob};
use harfrust::font::Variation;
use hashbrown::HashMap;
use sigil_picture::Font;
use skrifa::instance::NormalizedCoord;

/// A number naming one face, and no other face in this process.
///
/// Every cache that keys on a face keys on this, so a face's identity is
/// one integer to hash however much the face holds.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct FaceId(u64);

/// A font file's face at one instance, as text is shaped and drawn in it.
///
/// It stands beside [`Font`], which names the file and the face within it,
/// because shaping needs more than that: the position on each variation
/// axis, the slant or weight a match drew onto a face that has none of its
/// own, and an identity that caches key on. Two faces with all of these
/// equal are one face with one id, however they were asked for.
///
/// A clone shares the face. Equality and hashing are by id.
#[derive(Clone)]
pub struct Face(Arc<FaceData>);

struct FaceData {
    id: FaceId,
    font: Font,
    /// The face as harfrust reads it, at the face's instance: built once,
    /// because parsing a face's tables is the costly part of shaping in it.
    instance: harfrust::Font,
    attributes: Attributes,
    skew: Option<f32>,
    embolden: bool,
}

impl Face {
    /// The number naming this face, which every cache keyed on a face keys
    /// on.
    pub fn id(&self) -> FaceId {
        self.0.id
    }

    /// The file and the face within it, as a glyph run names them.
    pub fn font(&self) -> &Font {
        &self.0.font
    }

    /// The position on each variation axis, normalised, in the face's axis
    /// order; empty at the default instance. A glyph run takes their bits.
    pub fn coords(&self) -> &[NormalizedCoord] {
        self.0.instance.normalized_coords()
    }

    /// The weight, width and slant the face states for itself, which is
    /// what a fallback face is matched against.
    pub fn attributes(&self) -> Attributes {
        self.0.attributes
    }

    /// The angle in degrees, clockwise from upright, that glyphs are to be
    /// sheared by when drawn, for a slant the face has no form for.
    pub fn skew(&self) -> Option<f32> {
        self.0.skew
    }

    /// Whether glyphs are to be drawn bolder than the face draws them, for
    /// a weight the face has no form for.
    pub fn embolden(&self) -> bool {
        self.0.embolden
    }

    /// The face's design units to the em.
    pub fn units_per_em(&self) -> u16 {
        self.0.instance.units_per_em()
    }

    /// The glyph the face maps `character` to, if it maps it.
    pub fn glyph(&self, character: char) -> Option<u32> {
        self.0
            .instance
            .charmap()
            .map_unicode(character)
            .map(|glyph| glyph.to_u32())
    }

    pub(crate) fn instance(&self) -> &harfrust::Font {
        &self.0.instance
    }
}

impl PartialEq for Face {
    fn eq(&self, other: &Self) -> bool {
        self.id() == other.id()
    }
}

impl Eq for Face {}

impl std::hash::Hash for Face {
    fn hash<H: std::hash::Hasher>(&self, state: &mut H) {
        self.id().hash(state);
    }
}

impl fmt::Debug for Face {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Face")
            .field("id", &self.0.id)
            .field("file", &self.0.font.data.id())
            .field("index", &self.0.font.index)
            .field("coords", &self.coords())
            .field("skew", &self.0.skew)
            .field("embolden", &self.0.embolden)
            .finish()
    }
}

/// What makes two faces one: the file, the face in it, the instance and
/// what is drawn onto it.
#[derive(Clone, PartialEq, Eq, Hash)]
struct FaceKey {
    file: u64,
    index: u32,
    coords: Box<[i16]>,
    skew: Option<u32>,
    embolden: bool,
}

/// Every face made so far, so that a face asked for twice is one face.
#[derive(Default)]
pub(crate) struct FaceTable {
    /// Each file's face at its default instance, which every instance of it
    /// shares its parsed tables with.
    files: HashMap<(u64, u32), harfrust::Font>,
    faces: HashMap<FaceKey, Face>,
}

impl FaceTable {
    /// The face of `file` at `index`, at the instance `variations` name (a
    /// later setting of an axis winning), with a slant or weight drawn on.
    /// `None` when the bytes hold no such face.
    pub(crate) fn face(
        &mut self,
        file: &Blob<u8>,
        index: u32,
        attributes: Attributes,
        variations: impl IntoIterator<Item = Variation>,
        skew: Option<f32>,
        embolden: bool,
    ) -> Option<Face> {
        let base = match self.files.get(&(file.id(), index)) {
            Some(base) => base.clone(),
            None => {
                let bytes: Arc<dyn AsRef<[u8]> + Send + Sync> = Arc::new(file.clone());
                let base = harfrust::Font::new(bytes, index)?;
                self.files.insert((file.id(), index), base.clone());
                base
            }
        };
        let instance = base.instance_builder().variations(variations).build();
        let key = FaceKey {
            file: file.id(),
            index,
            coords: instance
                .normalized_coords()
                .iter()
                .map(|coord| coord.to_bits())
                .collect(),
            skew: skew.map(f32::to_bits),
            embolden,
        };
        let face = self.faces.entry(key).or_insert_with(|| {
            static NEXT: AtomicU64 = AtomicU64::new(1);
            Face(Arc::new(FaceData {
                id: FaceId(NEXT.fetch_add(1, Ordering::Relaxed)),
                font: Font::new(file.clone(), index),
                instance,
                attributes,
                skew,
                embolden,
            }))
        });
        Some(face.clone())
    }

    pub(crate) fn clear(&mut self) {
        self.files.clear();
        self.faces.clear();
    }
}
