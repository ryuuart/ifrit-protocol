//! One CSS declaration judged by the parser that cascades a page's styles.

use std::sync::OnceLock;

use cssparser::Parser;
use selectors::matching::QuirksMode;
use style::parser::ParserContext;
use style::properties::{PropertyDeclaration, PropertyId, SourcePropertyDeclaration};
use style::servo_arc::Arc;
use style::stylesheets::{CssRuleType, Origin, UrlExtraData};
use style_traits::ParsingMode;

/// Checks one CSS declaration with the parser that cascades a page's
/// styles, so a property that does not exist or a value it cannot take is
/// refused where it is written, with the reason, instead of being dropped
/// later without a word.
pub(crate) fn check_declaration(property: &str, value: &str) -> Result<(), String> {
    static BASE: OnceLock<UrlExtraData> = OnceLock::new();
    let base = BASE.get_or_init(|| {
        UrlExtraData(Arc::new(
            url::Url::parse("about:blank").expect("a constant URL parses"),
        ))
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
        .map_err(|_| format!("'{property}' is not a CSS property a page styles"))?;
    let mut declarations = SourcePropertyDeclaration::default();
    let mut parser = Parser::new(value);
    PropertyDeclaration::parse_into(&mut declarations, id, &mut context, &mut parser)
        .map_err(|_| format!("'{value}' is not a value '{property}' takes"))?;
    Ok(())
}
