//! The face each character is set in when the face a style asked for does
//! not map it, and the seam through which a caller chooses that face.

use std::ops::Range;

use fontique::{FallbackKey, Language};
use hashbrown::HashMap;
use icu_locale_core::LanguageIdentifier;
use icu_properties::props::{GeneralCategory, Script, WhiteSpace};
use icu_properties::{CodePointMapData, CodePointSetData};

use crate::fonts::script::iso15924;
use crate::fonts::{Face, FaceId, Fonts};

impl Fonts {
    /// The face to set `character` in, when `primary` is the face asked for
    /// and the text is in `script` and `language`.
    ///
    /// The primary when it maps the character; otherwise the face the
    /// [resolver](Fonts::set_fallback_resolver) chooses, when one is set
    /// and it chooses one; otherwise the first face that maps it, asked of
    /// in order: the machine's fallback families for
    /// the script and language, when this collection finds the machine's
    /// fonts, then every registered family in the order first registered,
    /// each at its face nearest the primary's own weight, width and slant.
    /// When none maps it, the primary, which then draws the face's own
    /// missing glyph.
    ///
    /// The answer is kept for the primary, the character and the
    /// language's language, script and region (fallback has no use for a
    /// variant), and an ASCII character the primary maps is kept in a table
    /// of the primary's own, so a warm pass over Latin text asks nothing.
    pub fn resolve(
        &mut self,
        primary: &Face,
        character: char,
        script: Script,
        language: Option<&LanguageIdentifier>,
    ) -> Face {
        let ascii = u32::from(character) < 128;
        let bit = 1u128 << (u32::from(character) & 127);
        if ascii
            && self
                .fallback
                .ascii
                .get(&primary.id())
                .is_some_and(|mapped| mapped & bit != 0)
        {
            return primary.clone();
        }
        let identifier = language;
        let language = language.and_then(|language| self.languages.tags(language).fallback);
        let key = (primary.id(), character, language);
        if let Some(face) = self.fallback.resolved.get(&key) {
            return face.clone();
        }
        let face = if primary.glyph(character).is_some() {
            primary.clone()
        } else {
            let chosen = self
                .fallback
                .resolver
                .as_mut()
                .and_then(|resolver| resolver.resolve(primary, character, script, identifier));
            chosen
                .or_else(|| self.search_fallback(primary, character, script, language))
                .unwrap_or_else(|| primary.clone())
        };
        // A character the primary does not map may fall back differently
        // by language, so only the primary's own answers go in the table
        // that does not key on language.
        if ascii && face == *primary {
            *self.fallback.ascii.entry(primary.id()).or_default() |= bit;
        }
        self.fallback.resolved.insert(key, face.clone());
        face
    }

    /// `text` cut where the face its characters resolve to changes, each
    /// piece with its face, in text order.
    ///
    /// A character that [inherits its face](inherits_face) takes the face of
    /// the character before it, so a mark stays with its base and a space
    /// with the word it follows; one at the start takes the face of the
    /// first character after it. Text of nothing but such characters is
    /// set in the primary.
    pub fn face_runs(
        &mut self,
        text: &str,
        primary: &Face,
        script: Script,
        language: Option<&LanguageIdentifier>,
    ) -> Vec<(Range<usize>, Face)> {
        let mut runs = Vec::new();
        let mut start = 0;
        let mut current: Option<Face> = None;
        for (at, character) in text.char_indices() {
            if inherits_face(character) {
                continue;
            }
            let face = self.resolve(primary, character, script, language);
            match current.take() {
                Some(previous) if previous != face => {
                    runs.push((start..at, previous));
                    start = at;
                }
                _ => {}
            }
            current = Some(face);
        }
        if !text.is_empty() {
            runs.push((start..text.len(), current.unwrap_or_else(|| primary.clone())));
        }
        runs
    }

    /// The first face after the primary that maps `character`, by the
    /// stock search.
    fn search_fallback(
        &mut self,
        primary: &Face,
        character: char,
        script: Script,
        language: Option<Language>,
    ) -> Option<Face> {
        self.fallback.searches += 1;
        let mut families = Vec::new();
        if self.sources().system() {
            let script = fontique::Script::from_bytes(iso15924(script));
            families.extend(
                self.collection
                    .fallback_families(FallbackKey::new(script, language.as_ref())),
            );
        }
        families.extend(self.registered.iter().copied());
        let wanted = primary.attributes();
        for id in families {
            let Some(family) = self.collection.family(id) else {
                continue;
            };
            let Some(info) = family.match_font(wanted.width, wanted.style, wanted.weight, true) else {
                continue;
            };
            let Some(file) = info.load(Some(&mut self.source_cache)) else {
                continue;
            };
            let maps = info
                .charmap_index()
                .charmap(file.as_ref())
                .and_then(|map| map.map(character))
                .is_some();
            if !maps {
                continue;
            }
            let attributes = fontique::Attributes::new(info.width(), info.style(), info.weight());
            if let Some(face) = self.faces.face(&file, info.index(), attributes, [], None, false) {
                return Some(face);
            }
        }
        None
    }

    /// How many times a character was looked for beyond its primary: each
    /// is a walk of the fallback families, which the memo exists to spare.
    pub fn fallback_searches(&self) -> u64 {
        self.fallback.searches
    }

    /// Hands the choice of a fallback face to `resolver`: asked first, each
    /// time a character the primary does not map is resolved and no answer
    /// is kept for it, and its answer kept as any other is. A resolver that
    /// answers `None` leaves the character to the stock search.
    ///
    /// Every answer kept so far is dropped, and the [revision](Fonts::revision)
    /// moves, so text shaped under the answers before is shaped again.
    pub fn set_fallback_resolver(&mut self, resolver: impl FallbackResolver + 'static) {
        self.fallback.resolver = Some(Box::new(resolver));
        self.fallback.clear();
        self.fallback.resolver_changes += 1;
    }

    /// Returns the choice of every fallback face to the stock search,
    /// dropping the answers kept and moving the revision as setting a
    /// resolver does.
    pub fn clear_fallback_resolver(&mut self) {
        if self.fallback.resolver.take().is_some() {
            self.fallback.clear();
            self.fallback.resolver_changes += 1;
        }
    }
}

/// A caller's choice of the face a character is set in when the face its
/// style asked for does not map it: a family list of the caller's own, a
/// preference by script or by language.
///
/// It is asked only when no answer is kept for the primary, the character
/// and the language, and what it answers is kept. A closure with the same
/// arguments is one. It must answer the same question the same way each
/// time it is asked, or text shaped before and after a purge would differ.
pub trait FallbackResolver: Send {
    /// The face to set `character` in, when `primary` does not map it and
    /// the text is in `script` and `language`; `None` leaves the choice to
    /// the stock search.
    fn resolve(
        &mut self,
        primary: &Face,
        character: char,
        script: Script,
        language: Option<&LanguageIdentifier>,
    ) -> Option<Face>;
}

impl<F> FallbackResolver for F
where
    F: FnMut(&Face, char, Script, Option<&LanguageIdentifier>) -> Option<Face> + Send,
{
    fn resolve(
        &mut self,
        primary: &Face,
        character: char,
        script: Script,
        language: Option<&LanguageIdentifier>,
    ) -> Option<Face> {
        self(primary, character, script, language)
    }
}

/// Whether `character` is set in the face of the character before it
/// rather than choosing a face of its own: a mark, a joiner, a variation
/// selector, white space, a control or a format character.
pub fn inherits_face(character: char) -> bool {
    if matches!(character, '\u{200C}' | '\u{200D}' | '\u{FE00}'..='\u{FE0F}') {
        return true;
    }
    if CodePointSetData::new::<WhiteSpace>().contains(character) {
        return true;
    }
    matches!(
        CodePointMapData::<GeneralCategory>::new().get(character),
        GeneralCategory::NonspacingMark
            | GeneralCategory::EnclosingMark
            | GeneralCategory::SpacingMark
            | GeneralCategory::Control
            | GeneralCategory::Format
    )
}

/// The faces characters fell back to, by primary, character and language,
/// and the caller's resolver that chooses them first.
#[derive(Default)]
pub(crate) struct FallbackMemo {
    resolved: HashMap<(FaceId, char, Option<Language>), Face>,
    /// For each primary, the ASCII characters it maps, one bit each.
    ascii: HashMap<FaceId, u128>,
    searches: u64,
    resolver: Option<Box<dyn FallbackResolver>>,
    /// How many times a resolver was set or cleared, which moves the
    /// collection's revision.
    pub(crate) resolver_changes: u64,
}

impl FallbackMemo {
    pub(crate) fn clear(&mut self) {
        self.resolved.clear();
        self.ascii.clear();
    }
}
