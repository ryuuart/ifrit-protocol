//! The fonts pages are set in, and the numbers their files cross under.

use std::collections::HashMap;
use std::sync::{Arc, Mutex};

use blitz_dom::FontContext;
use parley::fontique::{Blob, Collection, CollectionOptions, GenericFamily, SourceCache};
use peniko::FontData;

/// The bit set in the number of a font file the engine found itself, so
/// that it never equals a number the taker registered a file under.
const FOUND: u64 = 1 << 63;

/// A font collection shared by every page made from it, and the taker's
/// numbers for the files registered into it.
///
/// The collection is shared: a page is set with a clone of the context,
/// and a face registered afterwards is seen by every page already made.
pub(crate) struct Fonts {
    context: FontContext,
    identities: Identities,
}

impl Fonts {
    /// An empty collection; with `system` it also finds the machine's
    /// installed fonts.
    pub(crate) fn new(system: bool) -> Self {
        Self {
            context: FontContext {
                collection: Collection::new(CollectionOptions {
                    shared: true,
                    system_fonts: system,
                }),
                source_cache: SourceCache::new_shared(),
            },
            identities: Identities::default(),
        }
    }

    /// Adds every face in `file`, to cross back under `identity`.
    pub(crate) fn register(&mut self, identity: u64, file: &[u8]) -> Result<(), String> {
        let blob = Blob::from(file.to_vec());
        let registered = self.context.collection.register_fonts(blob.clone(), None);
        let named = registered
            .iter()
            .any(|(family, _)| self.context.collection.family_name(*family).is_some());
        if !named {
            return Err("the bytes hold no font face that can be read".to_owned());
        }
        self.identities.insert(blob.id(), identity);
        Ok(())
    }

    /// Makes `family` what every generic family name resolves to: `serif`,
    /// `sans-serif`, `monospace` and the rest.
    pub(crate) fn set_default(&mut self, family: &str) -> Result<(), String> {
        let id = self
            .context
            .collection
            .family_id(family)
            .ok_or_else(|| format!("no font family named '{family}' is registered"))?;
        for generic in GENERIC_FAMILIES {
            self.context
                .collection
                .set_generic_families(generic, std::iter::once(id));
        }
        Ok(())
    }

    /// A context sharing this collection, for one page to be set with.
    pub(crate) fn context(&self) -> FontContext {
        self.context.clone()
    }

    pub(crate) fn identities(&self) -> Identities {
        self.identities.clone()
    }
}

/// The taker's number for each registered file, by the id of the blob its
/// bytes were copied into; shared by the fonts and every page made from
/// them.
#[derive(Clone, Debug, Default)]
pub(crate) struct Identities(Arc<Mutex<HashMap<u64, u64>>>);

impl Identities {
    fn insert(&self, blob: u64, identity: u64) {
        self.lock().insert(blob, identity);
    }

    /// The number `font`'s file crosses under: the taker's own for a file
    /// it registered, and the blob's id with the top bit set for any other.
    pub(crate) fn of(&self, font: &FontData) -> u64 {
        let blob = font.data.id();
        self.lock().get(&blob).copied().unwrap_or(FOUND | blob)
    }

    fn lock(&self) -> std::sync::MutexGuard<'_, HashMap<u64, u64>> {
        // A panic while the map was held leaves it whole: every change to
        // it is one insertion.
        self.0
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner)
    }
}

const GENERIC_FAMILIES: [GenericFamily; 13] = [
    GenericFamily::Serif,
    GenericFamily::SansSerif,
    GenericFamily::Monospace,
    GenericFamily::Cursive,
    GenericFamily::Fantasy,
    GenericFamily::SystemUi,
    GenericFamily::UiSerif,
    GenericFamily::UiSansSerif,
    GenericFamily::UiMonospace,
    GenericFamily::UiRounded,
    GenericFamily::Emoji,
    GenericFamily::Math,
    GenericFamily::FangSong,
];
