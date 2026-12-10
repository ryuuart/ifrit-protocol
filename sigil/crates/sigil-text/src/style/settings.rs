//! OpenType feature and variation settings, and the CSS text they are
//! written in.
//!
//! A feature is harfrust's [`Feature`], set over the whole of whatever is
//! shaped, and a variation is the [`Variation`] a font instance is built
//! from, so a style hands both to the shaper and the face as they are.
//! The text forms are those of CSS's `font-feature-settings`
//! (`"liga" 0, "tnum"`) and `font-variation-settings` (`"wght" 650`).

use harfrust::font::Variation;
use harfrust::{Feature, Tag};
use sigil_core::{Error, Result};

/// The feature `tag` at `value`, over the whole of a shaped segment: 0
/// turns it off, 1 on, and a larger value picks an alternate.
pub fn feature(tag: &[u8; 4], value: u32) -> Feature {
    Feature::new(Tag::new(tag), value, ..)
}

/// The axis `tag` at `value`, in the axis's own design units.
pub fn variation(tag: &[u8; 4], value: f32) -> Variation {
    Variation::new(Tag::new(tag), value)
}

/// Reads feature settings as CSS writes them: `normal`, or a comma
/// separated list of a quoted four-letter tag, each followed by nothing
/// (on), `on`, `off` or a whole number.
pub fn parse_features(text: &str) -> Result<Vec<Feature>> {
    settings(text, "feature", |tag, value| {
        let value = match value {
            "" | "on" => 1,
            "off" => 0,
            number => number
                .parse::<u32>()
                .map_err(|_| format!("'{number}' is not on, off or a whole number"))?,
        };
        Ok(Feature::new(tag, value, ..))
    })
}

/// Reads variation settings as CSS writes them: `normal`, or a comma
/// separated list of a quoted four-letter axis tag, each followed by a
/// number.
pub fn parse_variations(text: &str) -> Result<Vec<Variation>> {
    settings(text, "variation", |tag, value| {
        if value.is_empty() {
            return Err("an axis needs a value".to_owned());
        }
        let value =
            value.parse::<f32>().ok().filter(|value| value.is_finite()).ok_or_else(|| format!("'{value}' is not a number"))?;
        Ok(Variation::new(tag, value))
    })
}

/// The list in `text`, each item a quoted tag and the text of its value
/// handed to `item`; `what` names an item in an error.
fn settings<T>(text: &str, what: &str, item: impl Fn(Tag, &str) -> std::result::Result<T, String>) -> Result<Vec<T>> {
    let refuse = |problem: String| Error::new(format!("'{text}' is not a list of {what} settings: {problem}"));
    let trimmed = text.trim();
    if trimmed == "normal" {
        return Ok(Vec::new());
    }
    let mut items = Vec::new();
    let mut rest = trimmed;
    while !rest.is_empty() {
        // 1. The quoted tag: four characters between matching quotes, each
        //    one printable ASCII, as OpenType allows in a tag.
        let quote = rest.chars().next().filter(|first| *first == '"' || *first == '\'');
        let Some(quote) = quote else {
            return Err(refuse("each setting begins with a quoted tag".to_owned()));
        };
        let Some(close) = rest[1..].find(quote) else {
            return Err(refuse("a quote is not closed".to_owned()));
        };
        let tag_text = &rest[1..1 + close];
        let tag: [u8; 4] = tag_text
            .as_bytes()
            .try_into()
            .ok()
            .filter(|bytes: &[u8; 4]| bytes.iter().all(|byte| (0x20..=0x7E).contains(byte)))
            .ok_or_else(|| refuse(format!("'{tag_text}' is not four printable ASCII characters")))?;
        rest = &rest[2 + close..];
        // 2. The value: whatever stands before the next comma.
        let (value, after) = rest.split_once(',').map_or((rest, None), |(value, after)| (value, Some(after)));
        items.push(item(Tag::new(&tag), value.trim()).map_err(refuse)?);
        // 3. A comma promises another setting.
        match after {
            Some(after) if after.trim().is_empty() => return Err(refuse("a comma ends the list".to_owned())),
            Some(after) => rest = after.trim_start(),
            None => break,
        }
    }
    if items.is_empty() {
        return Err(refuse("it is empty".to_owned()));
    }
    Ok(items)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn feature_text_reads_as_css_writes_it() {
        let read = parse_features(r#""liga" 0, 'tnum', "ss01" 2 , "kern" on, "calt" off"#).unwrap();
        let expected =
            [feature(b"liga", 0), feature(b"tnum", 1), feature(b"ss01", 2), feature(b"kern", 1), feature(b"calt", 0)];
        assert_eq!(read, expected);
        assert_eq!(parse_features(" normal ").unwrap(), []);
    }

    #[test]
    fn variation_text_reads_as_css_writes_it() {
        let read = parse_variations(r#""wght" 650, 'wdth' 87.5,"GRAD" -50"#).unwrap();
        assert_eq!(read, [variation(b"wght", 650.0), variation(b"wdth", 87.5), variation(b"GRAD", -50.0)]);
        assert_eq!(parse_variations("normal").unwrap(), []);
    }

    #[test]
    fn text_that_is_not_a_setting_list_is_refused() {
        for text in [r#""lig" 1"#, "liga 1", r#""liga" maybe"#, r#""liga" -1"#, r#""liga" 1,"#, r#""liga"#, ""] {
            assert!(parse_features(text).is_err(), "{text}");
        }
        for text in [r#""wght""#, r#""wght" heavy"#, r#""wght" NaN"#, r#""wghts" 1"#] {
            assert!(parse_variations(text).is_err(), "{text}");
        }
    }
}
