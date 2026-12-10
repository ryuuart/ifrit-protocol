//! What the tests that need the page engine share.

use crate::Page;

/// The variable that skips every test needing the page engine.
const SKIP: &str = "SIGIL_NO_PAGE_ENGINE";

/// The instrument family: its letters advance 0.6 em and its space
/// advances 0.3 em.
const INSTRUMENT: &str = "Sigil Instrument Sans";

/// Whether a test that needs the page engine goes on: true once the
/// engine is known to load and the instrument family is installed; false,
/// after saying the test is skipped, when `SIGIL_NO_PAGE_ENGINE` is set.
pub(crate) fn ready() -> bool {
    if std::env::var_os(SKIP).is_some() {
        eprintln!("skipped: {SKIP} is set, so the page engine is not loaded");
        return false;
    }
    if let Err(error) = crate::loader::engine() {
        panic!("{error} ({SKIP} skips the tests that need the engine)");
    }
    assert!(
        sigil_text::Fonts::new().has(INSTRUMENT),
        "the font '{INSTRUMENT}' is not installed: run `python assets/fonts/install.py`"
    );
    true
}

/// A page of this markup set in the instrument family.
pub(crate) fn marked_up(html: &str, width: u32, height: u32) -> Page {
    instrumented(Page::from_html(html, width, height).expect("the engine is loaded"))
}

/// An empty page set in the instrument family.
pub(crate) fn empty(width: u32, height: u32) -> Page {
    instrumented(Page::new(width, height).expect("the engine is loaded"))
}

fn instrumented(mut page: Page) -> Page {
    page.add_stylesheet(&format!("body {{ font-family: '{INSTRUMENT}'; }}"))
        .expect("a style sheet is added");
    page
}
