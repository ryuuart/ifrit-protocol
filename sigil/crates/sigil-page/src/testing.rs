//! What the tests that need the page engine share.

use sigil_text::Fonts;

/// The variable that skips every test needing the page engine.
const SKIP: &str = "SIGIL_NO_PAGE_ENGINE";

/// A collection holding one face whose letters advance 0.6 em and whose
/// space advances 0.3 em, once the page engine is known to load; `None`,
/// after saying the test is skipped, when `SIGIL_NO_PAGE_ENGINE` is set.
pub(crate) fn fonts() -> Option<Fonts> {
    if std::env::var_os(SKIP).is_some() {
        eprintln!("skipped: {SKIP} is set, so the page engine is not loaded");
        return None;
    }
    if let Err(error) = crate::loader::engine() {
        panic!("{error} ({SKIP} skips the tests that need the engine)");
    }
    let mut fonts = Fonts::new();
    let names = fonts
        .register(include_bytes!("../../../assets/fonts/Sans.ttf").to_vec())
        .unwrap();
    fonts.set_default(&names[0]).unwrap();
    Some(fonts)
}
