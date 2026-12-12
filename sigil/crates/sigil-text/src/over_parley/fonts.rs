use std::fmt;

use parley::fontique::{Collection, CollectionOptions, SourceCache};
use parley::{FontContext, LayoutContext};

use crate::over_parley::paragraph::Ink;
use crate::over_parley::shaped::Store;

/// The fonts installed on this machine, the scratch space setting reuses,
/// and the texts already shaped in them.
///
/// Text names a family and the machine's own search finds it. Nothing is
/// registered from bytes: a face that text must be set in is installed on
/// the machine that sets it.
///
/// A text set in these faces is shaped once and kept, so setting it again,
/// at another width, in another flow or with another alignment, shapes
/// nothing; only its lines are broken and read again. What names a kept
/// text is what shaping reads: its text, style and spans, and whether it is
/// set in columns. The texts kept are those set most recently, up to a
/// budget each weighs against by its text's length. Two collections share
/// nothing.
pub struct Fonts {
    pub(crate) context: FontContext,
    pub(crate) scratch: LayoutContext<Ink>,
    pub(crate) kept: Store,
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
            kept: Store::default(),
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_collection_goes_to_another_thread() {
        fn sendable<T: Send>() {}
        sendable::<Fonts>();
    }
}
