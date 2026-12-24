//! The forms a face has of a letter or a figure besides its own: small
//! capitals, figures that line up, ligatures, a period's Han characters.
//!
//! Each is one or two of the face's features, so a face without one is set as
//! it is.

use parley::FontFeature;
use parley::setting::Tag;

/// States `value` where nothing is stated yet, or `None` where something is: of
/// the words of one group CSS takes at most one, and each once.
pub(crate) fn once<T: Default + PartialEq>(stated: &mut T, value: T) -> Option<()> {
    (*stated == T::default()).then(|| *stated = value)
}

/// Which forms of a capital the letters are set in. The names are those of the
/// CSS `font-variant-caps` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum FontVariantCaps {
    #[default]
    Normal,
    /// Small capitals for the small letters, by the feature `smcp`.
    SmallCaps,
    /// Small capitals for the capitals as well, by `c2sc`.
    AllSmallCaps,
    /// Capitals as tall as a small letter for the small letters, by `pcap`.
    PetiteCaps,
    /// Those for the capitals as well, by `c2pc`.
    AllPetiteCaps,
    /// Small capitals for the capitals alone, by `unic`.
    Unicase,
    /// Capitals drawn for a line of nothing else, by `titl`.
    TitlingCaps,
}

/// Which figures numbers are set in, and what is made of them. The names are
/// those of the values of the CSS `font-variant-numeric` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub struct FontVariantNumeric {
    pub figure: NumericFigure,
    pub spacing: NumericSpacing,
    pub fraction: NumericFraction,
    /// Letters after a figure raised, as those of `1st`, by `ordn`.
    pub ordinal: bool,
    /// A stroke through nought, by `zero`.
    pub slashed_zero: bool,
}

impl FontVariantNumeric {
    /// The value CSS writes as `text`: `normal`, or at most one of
    /// `lining-nums` and `oldstyle-nums`, of `proportional-nums` and
    /// `tabular-nums`, and of `diagonal-fractions` and `stacked-fractions`, with
    /// `ordinal` and `slashed-zero`, in any order. `None` for anything else.
    pub fn parse(text: &str) -> Option<Self> {
        let mut stated = Self::default();
        if text.trim() == "normal" {
            return Some(stated);
        }
        for word in text.split_whitespace() {
            match word {
                "lining-nums" => once(&mut stated.figure, NumericFigure::LiningNums),
                "oldstyle-nums" => once(&mut stated.figure, NumericFigure::OldstyleNums),
                "proportional-nums" => once(&mut stated.spacing, NumericSpacing::ProportionalNums),
                "tabular-nums" => once(&mut stated.spacing, NumericSpacing::TabularNums),
                "diagonal-fractions" => once(&mut stated.fraction, NumericFraction::DiagonalFractions),
                "stacked-fractions" => once(&mut stated.fraction, NumericFraction::StackedFractions),
                "ordinal" => once(&mut stated.ordinal, true),
                "slashed-zero" => once(&mut stated.slashed_zero, true),
                _ => None,
            }?;
        }
        (stated != Self::default()).then_some(stated)
    }
}

/// How tall figures stand.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum NumericFigure {
    #[default]
    Normal,
    /// All as tall as a capital, by `lnum`.
    LiningNums,
    /// Some reaching up and some down as small letters do, by `onum`.
    OldstyleNums,
}

/// How wide figures are.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum NumericSpacing {
    #[default]
    Normal,
    /// Each by its own shape, by `pnum`.
    ProportionalNums,
    /// All alike, so that columns of them line up, by `tnum`.
    TabularNums,
}

/// What figures on both sides of a slash are made into.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum NumericFraction {
    #[default]
    Normal,
    /// A fraction with a slanted line, by `frac`.
    DiagonalFractions,
    /// One with a level line, by `afrc`.
    StackedFractions,
}

/// Which letters are joined into one, and which take a form from those beside
/// them: `Some` says whether, and `None` leaves it to the face, which sets the
/// common ones and the contextual forms. The names are those of the values of
/// the CSS `font-variant-ligatures` property, `no-` being `Some(false)`.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub struct FontVariantLigatures {
    /// By the features `liga` and `clig`. Letters given `letter_spacing` have
    /// none unless this is `Some(true)`.
    pub common: Option<bool>,
    /// By `dlig`.
    pub discretionary: Option<bool>,
    /// By `hlig`.
    pub historical: Option<bool>,
    /// Forms and not ligatures, by `calt`.
    pub contextual: Option<bool>,
}

impl FontVariantLigatures {
    /// None of any kind. Those a script cannot be written without stay.
    pub const NONE: Self =
        Self { common: Some(false), discretionary: Some(false), historical: Some(false), contextual: Some(false) };

    /// The value CSS writes as `text`: `normal`, `none`, or any of
    /// `common-ligatures`, `discretionary-ligatures`, `historical-ligatures` and
    /// `contextual`, each with `no-` before it or without, in any order. `None`
    /// for anything else.
    pub fn parse(text: &str) -> Option<Self> {
        let mut stated = Self::default();
        match text.trim() {
            "normal" => return Some(stated),
            "none" => return Some(Self::NONE),
            _ => {}
        }
        for word in text.split_whitespace() {
            let (kind, whether) = word.strip_prefix("no-").map_or((word, true), |kind| (kind, false));
            let kind = match kind {
                "common-ligatures" => &mut stated.common,
                "discretionary-ligatures" => &mut stated.discretionary,
                "historical-ligatures" => &mut stated.historical,
                "contextual" => &mut stated.contextual,
                _ => return None,
            };
            once(kind, Some(whether))?;
        }
        (stated != Self::default()).then_some(stated)
    }
}

/// Which forms Han characters and what is set among them take. The names are
/// those of the values of the CSS `font-variant-east-asian` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub struct FontVariantEastAsian {
    pub form: EastAsianForm,
    pub width: EastAsianWidth,
    /// Kana drawn to be read small beside a line, by `ruby`.
    pub ruby: bool,
}

impl FontVariantEastAsian {
    /// The value CSS writes as `text`: `normal`, or at most one of `jis78`,
    /// `jis83`, `jis90`, `jis04`, `simplified` and `traditional`, and of
    /// `full-width` and `proportional-width`, with `ruby`, in any order. `None`
    /// for anything else.
    pub fn parse(text: &str) -> Option<Self> {
        let mut stated = Self::default();
        if text.trim() == "normal" {
            return Some(stated);
        }
        for word in text.split_whitespace() {
            match word {
                "jis78" => once(&mut stated.form, EastAsianForm::Jis78),
                "jis83" => once(&mut stated.form, EastAsianForm::Jis83),
                "jis90" => once(&mut stated.form, EastAsianForm::Jis90),
                "jis04" => once(&mut stated.form, EastAsianForm::Jis04),
                "simplified" => once(&mut stated.form, EastAsianForm::Simplified),
                "traditional" => once(&mut stated.form, EastAsianForm::Traditional),
                "full-width" => once(&mut stated.width, EastAsianWidth::FullWidth),
                "proportional-width" => once(&mut stated.width, EastAsianWidth::ProportionalWidth),
                "ruby" => once(&mut stated.ruby, true),
                _ => None,
            }?;
        }
        (stated != Self::default()).then_some(stated)
    }
}

/// Whose form of a Han character is set.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum EastAsianForm {
    #[default]
    Normal,
    /// That of the Japanese standard of 1978, by `jp78`.
    Jis78,
    /// By `jp83`.
    Jis83,
    /// By `jp90`.
    Jis90,
    /// By `jp04`.
    Jis04,
    /// By `smpl`.
    Simplified,
    /// By `trad`.
    Traditional,
}

/// How wide the characters among Han characters are.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum EastAsianWidth {
    #[default]
    Normal,
    /// All as wide as a Han character, by `fwid`.
    FullWidth,
    /// Each by its own shape, by `pwid`.
    ProportionalWidth,
}

/// Every one of these a stretch of text is set in.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Variants {
    pub caps: FontVariantCaps,
    pub numeric: FontVariantNumeric,
    pub ligatures: FontVariantLigatures,
    pub east_asian: FontVariantEastAsian,
}

impl Variants {
    /// The features that set them, none for what is left as it is.
    pub(crate) fn features(self) -> impl Iterator<Item = FontFeature> {
        let Self { caps, numeric, ligatures, east_asian } = self;
        let caps: &[&[u8; 4]] = match caps {
            FontVariantCaps::Normal => &[],
            FontVariantCaps::SmallCaps => &[b"smcp"],
            FontVariantCaps::AllSmallCaps => &[b"smcp", b"c2sc"],
            FontVariantCaps::PetiteCaps => &[b"pcap"],
            FontVariantCaps::AllPetiteCaps => &[b"pcap", b"c2pc"],
            FontVariantCaps::Unicase => &[b"unic"],
            FontVariantCaps::TitlingCaps => &[b"titl"],
        };
        let numeric = [
            match numeric.figure {
                NumericFigure::Normal => None,
                NumericFigure::LiningNums => Some(b"lnum"),
                NumericFigure::OldstyleNums => Some(b"onum"),
            },
            match numeric.spacing {
                NumericSpacing::Normal => None,
                NumericSpacing::ProportionalNums => Some(b"pnum"),
                NumericSpacing::TabularNums => Some(b"tnum"),
            },
            match numeric.fraction {
                NumericFraction::Normal => None,
                NumericFraction::DiagonalFractions => Some(b"frac"),
                NumericFraction::StackedFractions => Some(b"afrc"),
            },
            numeric.ordinal.then_some(b"ordn"),
            numeric.slashed_zero.then_some(b"zero"),
        ];
        let east_asian = [
            match east_asian.form {
                EastAsianForm::Normal => None,
                EastAsianForm::Jis78 => Some(b"jp78"),
                EastAsianForm::Jis83 => Some(b"jp83"),
                EastAsianForm::Jis90 => Some(b"jp90"),
                EastAsianForm::Jis04 => Some(b"jp04"),
                EastAsianForm::Simplified => Some(b"smpl"),
                EastAsianForm::Traditional => Some(b"trad"),
            },
            match east_asian.width {
                EastAsianWidth::Normal => None,
                EastAsianWidth::FullWidth => Some(b"fwid"),
                EastAsianWidth::ProportionalWidth => Some(b"pwid"),
            },
            east_asian.ruby.then_some(b"ruby"),
        ];
        let ligatures = [
            (b"liga", ligatures.common),
            (b"clig", ligatures.common),
            (b"dlig", ligatures.discretionary),
            (b"hlig", ligatures.historical),
            (b"calt", ligatures.contextual),
        ];
        let on = caps.iter().copied().chain(numeric.into_iter().chain(east_asian).flatten()).map(|tag| (tag, true));
        let said = ligatures.into_iter().filter_map(|(tag, whether)| Some((tag, whether?)));
        on.chain(said).map(|(tag, whether)| FontFeature::new(Tag::new(tag), whether.into()))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testing::with_face;
    use crate::{Fonts, Kerning, Paragraph, Partial, Span, Style};

    /// The features of the face, each of which doubles the width of the letter
    /// it stands at here, from `a` on.
    const FEATURES: [&str; 28] = [
        "smcp", "c2sc", "pcap", "c2pc", "unic", "titl", "lnum", "onum", "pnum", "tnum", "frac", "afrc", "ordn", "zero", "liga",
        "clig", "dlig", "hlig", "calt", "jp78", "jp83", "jp90", "jp04", "smpl", "trad", "fwid", "pwid", "ruby",
    ];

    fn letters() -> String {
        ('a'..='z').chain('A'..='Z').take(FEATURES.len()).collect()
    }

    /// The features a text in `style` is set with.
    fn heeded(style: &Style, fonts: &mut Fonts) -> Vec<&'static str> {
        let family = "Sigil Instrument Features".to_owned();
        let layout = Paragraph::new(letters(), Style { family, size: 10.0, ..style.clone() }).layout(fonts);
        let glyphs = layout.glyphs();
        assert_eq!(glyphs.len(), FEATURES.len());
        glyphs.iter().zip(FEATURES).filter(|(glyph, _)| glyph.advance - style.letter_spacing > 9.0).map(|(_, tag)| tag).collect()
    }

    #[test]
    fn each_word_sets_the_features_it_names_and_no_other() {
        let mut fonts = with_face("Features.ttf");
        let plain = Style::default();
        // What a face sets unasked.
        let unasked = ["liga", "clig", "calt"];
        assert_eq!(heeded(&plain, &mut fonts), unasked);
        let caps = |font_variant_caps| Style { font_variant_caps, ..plain.clone() };
        let numeric = |font_variant_numeric| Style { font_variant_numeric, ..plain.clone() };
        let east_asian = |font_variant_east_asian| Style { font_variant_east_asian, ..plain.clone() };
        let figure = |figure| numeric(FontVariantNumeric { figure, ..FontVariantNumeric::default() });
        let spacing = |spacing| numeric(FontVariantNumeric { spacing, ..FontVariantNumeric::default() });
        let fraction = |fraction| numeric(FontVariantNumeric { fraction, ..FontVariantNumeric::default() });
        let form = |form| east_asian(FontVariantEastAsian { form, ..FontVariantEastAsian::default() });
        let width = |width| east_asian(FontVariantEastAsian { width, ..FontVariantEastAsian::default() });
        let table: [(Style, &[&str]); 24] = [
            (caps(FontVariantCaps::SmallCaps), &["smcp"]),
            (caps(FontVariantCaps::AllSmallCaps), &["smcp", "c2sc"]),
            (caps(FontVariantCaps::PetiteCaps), &["pcap"]),
            (caps(FontVariantCaps::AllPetiteCaps), &["pcap", "c2pc"]),
            (caps(FontVariantCaps::Unicase), &["unic"]),
            (caps(FontVariantCaps::TitlingCaps), &["titl"]),
            (figure(NumericFigure::LiningNums), &["lnum"]),
            (figure(NumericFigure::OldstyleNums), &["onum"]),
            (spacing(NumericSpacing::ProportionalNums), &["pnum"]),
            (spacing(NumericSpacing::TabularNums), &["tnum"]),
            (fraction(NumericFraction::DiagonalFractions), &["frac"]),
            (fraction(NumericFraction::StackedFractions), &["afrc"]),
            (numeric(FontVariantNumeric { ordinal: true, ..FontVariantNumeric::default() }), &["ordn"]),
            (numeric(FontVariantNumeric { slashed_zero: true, ..FontVariantNumeric::default() }), &["zero"]),
            (form(EastAsianForm::Jis78), &["jp78"]),
            (form(EastAsianForm::Jis83), &["jp83"]),
            (form(EastAsianForm::Jis90), &["jp90"]),
            (form(EastAsianForm::Jis04), &["jp04"]),
            (form(EastAsianForm::Simplified), &["smpl"]),
            (form(EastAsianForm::Traditional), &["trad"]),
            (width(EastAsianWidth::FullWidth), &["fwid"]),
            (width(EastAsianWidth::ProportionalWidth), &["pwid"]),
            (east_asian(FontVariantEastAsian { ruby: true, ..FontVariantEastAsian::default() }), &["ruby"]),
            (
                Style {
                    font_variant_numeric: FontVariantNumeric {
                        figure: NumericFigure::OldstyleNums,
                        spacing: NumericSpacing::TabularNums,
                        slashed_zero: true,
                        ..FontVariantNumeric::default()
                    },
                    ..caps(FontVariantCaps::SmallCaps)
                },
                &["smcp", "onum", "tnum", "zero"],
            ),
        ];
        for (style, named) in table {
            let set: Vec<&str> = heeded(&style, &mut fonts).into_iter().filter(|tag| !unasked.contains(tag)).collect();
            assert_eq!(set, named);
        }
    }

    #[test]
    fn ligatures_are_set_or_not_kind_by_kind() {
        let mut fonts = with_face("Features.ttf");
        let mut set = |font_variant_ligatures, letter_spacing| {
            heeded(&Style { font_variant_ligatures, letter_spacing, ..Style::default() }, &mut fonts)
        };
        let normal = FontVariantLigatures::default();
        let common = |whether| FontVariantLigatures { common: Some(whether), ..normal };
        assert!(set(FontVariantLigatures::NONE, 0.0).is_empty());
        assert_eq!(set(common(false), 0.0), ["calt"]);
        assert_eq!(set(FontVariantLigatures { contextual: Some(false), ..normal }, 0.0), ["liga", "clig"]);
        let every = FontVariantLigatures { discretionary: Some(true), historical: Some(true), ..normal };
        assert_eq!(set(every, 0.0), ["liga", "clig", "dlig", "hlig", "calt"]);
        // Spaced letters have the common ones only where they are asked for.
        assert_eq!(set(normal, 1.0), ["calt"]);
        assert_eq!(set(common(true), 1.0), ["liga", "clig", "calt"]);
    }

    #[test]
    fn a_value_is_read_as_css_writes_it_with_one_word_of_a_group_and_each_once() {
        let numeric = FontVariantNumeric {
            figure: NumericFigure::OldstyleNums,
            fraction: NumericFraction::DiagonalFractions,
            ordinal: true,
            ..FontVariantNumeric::default()
        };
        assert_eq!(FontVariantNumeric::parse(" ordinal  oldstyle-nums diagonal-fractions "), Some(numeric));
        assert_eq!(FontVariantNumeric::parse("normal"), Some(FontVariantNumeric::default()));
        let ligatures = FontVariantLigatures { common: Some(false), historical: Some(true), ..FontVariantLigatures::default() };
        assert_eq!(FontVariantLigatures::parse("historical-ligatures no-common-ligatures"), Some(ligatures));
        assert_eq!(FontVariantLigatures::parse("none"), Some(FontVariantLigatures::NONE));
        assert_eq!(FontVariantLigatures::parse("normal"), Some(FontVariantLigatures::default()));
        let east_asian = FontVariantEastAsian { form: EastAsianForm::Jis78, width: EastAsianWidth::FullWidth, ruby: true };
        assert_eq!(FontVariantEastAsian::parse("ruby full-width jis78"), Some(east_asian));
        for wrong in ["", "none", "normal ordinal", "lining-nums oldstyle-nums", "ordinal ordinal", "tall"] {
            assert_eq!(FontVariantNumeric::parse(wrong), None, "{wrong}");
        }
        for wrong in ["", "none contextual", "contextual no-contextual", "no-normal"] {
            assert_eq!(FontVariantLigatures::parse(wrong), None, "{wrong}");
        }
        for wrong in ["", "jis78 jis83", "full-width proportional-width", "ruby ruby"] {
            assert_eq!(FontVariantEastAsian::parse(wrong), None, "{wrong}");
        }
    }

    #[test]
    fn a_feature_the_author_writes_is_heeded_over_any_word() {
        let mut fonts = with_face("Features.ttf");
        let style = Style {
            font_variant_caps: FontVariantCaps::AllSmallCaps,
            font_variant_ligatures: FontVariantLigatures::NONE,
            features: "\"c2sc\" 0, \"liga\", \"zero\"".into(),
            ..Style::default()
        };
        assert_eq!(heeded(&style, &mut fonts), ["smcp", "zero", "liga"]);
    }

    #[test]
    fn a_span_states_one_and_keeps_the_rest_of_the_text() {
        // The figures of the face are each of a width, and alike when tabular.
        let tabular = FontVariantNumeric { spacing: NumericSpacing::TabularNums, ..FontVariantNumeric::default() };
        let style = Style { family: crate::testing::SANS.into(), size: 10.0, font_kerning: Kerning::None, ..Style::default() };
        let span = Span {
            range: 2..4,
            style: Partial { font_variant_numeric: Some(tabular), ..Partial::default() },
        };
        let own = Paragraph { spans: vec![span], ..Paragraph::new("1919", style) };
        let layout = own.layout(&mut crate::testing::fonts());
        let advances: Vec<f32> = layout.glyphs().iter().map(|glyph| (glyph.advance * 10.0).round() / 10.0).collect();
        assert_eq!(advances, [4.8, 6.4, 6.0, 6.0]);
        // A span within it that states another word does not undo it.
        let caps = Partial { font_variant_caps: Some(FontVariantCaps::SmallCaps), ..Partial::default() };
        let both = Paragraph { spans: vec![own.spans[0].clone(), Span { range: 3..4, style: caps }], ..own };
        assert_eq!(both.layout(&mut crate::testing::fonts()).width, layout.width);
    }
}
