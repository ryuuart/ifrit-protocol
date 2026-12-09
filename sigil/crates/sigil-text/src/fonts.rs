use std::fmt;

use parley::fontique::{Collection, CollectionOptions, SourceCache};
use parley::{FontContext, LayoutContext};
use sigil_core::Color;

/// The fonts installed on this machine, and the scratch space setting
/// reuses.
///
/// Text names a family and the machine's own search finds it. Nothing is
/// registered from bytes: a face that text must be set in is installed on
/// the machine that sets it.
pub struct Fonts {
    pub(crate) context: FontContext,
    pub(crate) scratch: LayoutContext<Color>,
}

impl Fonts {
    /// A search of the fonts installed on this machine.
    pub fn new() -> Self {
        Self {
            context: FontContext {
                collection: Collection::new(CollectionOptions {
                    shared: true,
                    system_fonts: true,
                }),
                source_cache: SourceCache::default(),
            },
            scratch: LayoutContext::new(),
        }
    }

    /// Every family name the machine has, sorted.
    pub fn families(&mut self) -> Vec<String> {
        let mut names: Vec<String> =
            self.context.collection.family_names().map(str::to_owned).collect();
        names.sort();
        names
    }

    /// Whether a family of exactly this name is installed.
    pub fn has(&mut self, family: &str) -> bool {
        self.context.collection.family_id(family).is_some()
    }
}

impl Default for Fonts {
    fn default() -> Self {
        Self::new()
    }
}

impl fmt::Debug for Fonts {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Fonts").finish_non_exhaustive()
    }
}
