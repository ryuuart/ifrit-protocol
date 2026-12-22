//! The fonts pages are set in.

use std::sync::Arc;

use blitz_dom::FontContext;
use parley::fontique::{Blob, SourceCache};

use crate::installed::installed;

/// Whether this engine's Parley tries the file registered last in a family
/// before the others.
pub(crate) const LATEST_FIRST: bool = false;

/// The fonts installed on this machine, shared by every page made from
/// them.
///
/// A page is set with a clone of the context, so every page finds the same
/// faces and loads a font file once while any page holds it. Nothing is
/// registered from a taker's bytes.
pub(crate) struct Fonts {
    context: FontContext,
}

impl Fonts {
    /// A search of the fonts installed on this machine.
    pub(crate) fn new() -> Self {
        let mut context = FontContext {
            collection: installed(),
            source_cache: SourceCache::new_shared(),
        };
        // The face list markers are drawn in, which a document adds only to
        // a collection it opens for itself.
        context
            .collection
            .register_fonts(Blob::new(Arc::new(blitz_dom::BULLET_FONT) as _), None);
        Self { context }
    }

    /// A context sharing this collection, for one page to be set with.
    pub(crate) fn context(&self) -> FontContext {
        self.context.clone()
    }
}
