//! A Unicode script as the four-letter ISO 15924 code fonts and shapers
//! name scripts by.

use icu_properties::PropertyNamesShort;
use icu_properties::props::Script;

/// The four letters of `script`'s ISO 15924 code: `Latn`, `Arab`, `Zyyy`
/// for the common script. `Zzzz`, the code for an unknown script, where
/// Unicode gives none.
pub(crate) fn iso15924(script: Script) -> [u8; 4] {
    PropertyNamesShort::<Script>::new()
        .get_locale_script(script)
        .and_then(|code| code.as_str().as_bytes().try_into().ok())
        .unwrap_or(*b"Zzzz")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_script_is_named_by_its_four_letters() {
        let named = [
            Script::Latin,
            Script::Arabic,
            Script::Han,
            Script::Common,
            Script::Inherited,
            Script::Cuneiform,
        ];
        let codes: Vec<[u8; 4]> = named.into_iter().map(iso15924).collect();
        assert_eq!(codes, [*b"Latn", *b"Arab", *b"Hani", *b"Zyyy", *b"Zinh", *b"Xsux"]);
    }
}
