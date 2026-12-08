use std::sync::OnceLock;

use cssparser::Parser;
use selectors::matching::QuirksMode;
use sigil_core::{Error, Result};
use style::parser::ParserContext;
use style::properties::{PropertyDeclaration, PropertyId, SourcePropertyDeclaration};
use style::servo_arc::Arc;
use style::stylesheets::{CssRuleType, Origin, UrlExtraData};
use style_traits::ParsingMode;

/// Checks one CSS declaration with the parser that cascades a page's
/// styles, so a property that does not exist or a value it cannot take is
/// refused where it is written, with the reason, instead of being dropped
/// later without a word.
pub fn check_declaration(property: &str, value: &str) -> Result<()> {
    static BASE: OnceLock<UrlExtraData> = OnceLock::new();
    let base = BASE.get_or_init(|| {
        UrlExtraData(Arc::new(url::Url::parse("about:blank").expect("a constant URL parses")))
    });
    let mut context = ParserContext::new(
        Origin::Author,
        base,
        Some(CssRuleType::Style),
        ParsingMode::DEFAULT,
        QuirksMode::NoQuirks,
        Default::default(),
        None,
        None,
        Default::default(),
    );
    let id = PropertyId::parse(property, &context)
        .map_err(|_| Error::new(format!("'{property}' is not a CSS property a page styles")))?;
    let mut declarations = SourcePropertyDeclaration::default();
    let mut parser = Parser::new(value);
    PropertyDeclaration::parse_into(&mut declarations, id, &mut context, &mut parser)
        .map_err(|_| Error::new(format!("'{value}' is not a value '{property}' takes")))?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_declaration_is_judged_by_the_parser_that_will_cascade_it() {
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
