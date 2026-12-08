use sigil_core::Result;

use crate::engine::Engine;

/// Checks one CSS declaration with the parser that cascades a page's
/// styles, so a property that does not exist or a value it cannot take is
/// refused where it is written, with the reason, instead of being dropped
/// later without a word. Fails too when the page engine cannot be loaded.
pub fn check_declaration(property: &str, value: &str) -> Result<()> {
    Engine::get()?.check_declaration(property, value)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testing::fonts;

    #[test]
    fn a_declaration_is_judged_by_the_parser_that_will_cascade_it() {
        if fonts().is_none() {
            return;
        }
        for (property, value) in [
            ("color", "#f5d66e"),
            ("width", "calc(50% - 12px)"),
            ("grid-template-columns", "repeat(3, 1fr)"),
            ("transition", "opacity 300ms ease-out"),
            ("--accent", "anything at all"),
        ] {
            assert!(check_declaration(property, value).is_ok(), "{property}: {value}");
        }

        let unknown = check_declaration("colour", "red").unwrap_err();
        assert_eq!(unknown.message(), "'colour' is not a CSS property a page styles");
        let refused = check_declaration("width", "wide").unwrap_err();
        assert_eq!(refused.message(), "'wide' is not a value 'width' takes");
    }
}
