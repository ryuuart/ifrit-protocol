//! A page engine built on Blitz, loaded as a dynamic library.
//!
//! Stylo parses and cascades the CSS, Taffy lays out blocks, flex and grid,
//! and Parley sets the text. The library exports one symbol, the
//! interface's `ENTRY`, which returns the table of functions a taker drives
//! pages through; what a page paints reaches the taker as calls on its
//! `Sink`. Nothing of Blitz's crosses: only the interface's values do.

mod boundary;
mod canvas;
mod convert;
mod declaration;
mod document;
mod fonts;
mod guard;
/// The machine's fonts as `sigil-text` finds them: its own source, compiled
/// against the Parley of this build.
#[path = "../../../crates/sigil-text/src/over_parley/installed.rs"]
mod installed;
mod recorder;
mod table;

#[cfg(test)]
mod tests;

use sigil_page_interface::{Engine, Entry};

/// The engine's table, which lives as long as the library stays loaded.
#[allow(unsafe_code)]
// SAFETY: the interface names this symbol as the one an engine exports, and
// nothing else in the library or what it links is exported under it.
#[unsafe(no_mangle)]
pub extern "C" fn sigil_page_engine() -> *const Engine {
    &table::ENGINE
}

/// The export has the type the interface gives its entry.
const _: Entry = sigil_page_engine;
