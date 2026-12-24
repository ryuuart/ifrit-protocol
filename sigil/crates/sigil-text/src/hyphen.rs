//! Words broken across lines.
//!
//! A soft hyphen in the text is a place a word may break. It shows nothing
//! where the word stays whole, and where a line ends at one Parley ends the
//! line in a hyphen of the face the soft hyphen fell to, lying on its side in
//! a column. Where that face has none, or the text stands upright, the line
//! ends in one shaped here. [`hyphenate`] writes the soft hyphens a language's own
//! rules give; an author may as well type them.

use std::collections::HashMap;
use std::sync::{Arc, Mutex, OnceLock};

use hyphenation::{Hyphenator, Language, Load, Standard};
use icu_properties::CodePointMapData;
use icu_properties::props::GeneralCategory;
use parley::{FontContext, LayoutContext};
use sigil_core::{Error, Result};
use skrifa::{FontRef, MetadataProvider};

use crate::paragraph::{Ink, units};
use crate::rewriting::Written;
use crate::{Layout, Paragraph, Partial, Run, Span, Style, unicode};

/// The character that marks where a word may break.
pub const SOFT_HYPHEN: char = '\u{ad}';

/// What a line ends in that breaks a word. The names are those of the CSS
/// `hyphenate-character` property.
#[derive(Clone, Debug, Default, PartialEq, Eq, Hash)]
pub enum HyphenateCharacter {
    /// The hyphen of the face.
    #[default]
    Auto,
    /// A text of the author's own, and nothing at all where it is empty.
    Text(String),
}

/// How many characters a word must have for a line to break it. The names are
/// those of the CSS `hyphenate-limit-chars` property, whose three values these
/// are. One that is `None`, CSS's `auto`, limits nothing: the word breaks
/// wherever the text has a soft hyphen. Marks set on letters and punctuation
/// within a word do not count.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub struct HyphenateLimitChars {
    /// In all of the word.
    pub word: Option<u32>,
    /// Before the hyphen.
    pub before: Option<u32>,
    /// And after it.
    pub after: Option<u32>,
}

impl HyphenateLimitChars {
    /// The value CSS writes as `text`: one to three of `auto` and a whole
    /// number, for the word, for what is before the hyphen and for what is
    /// after it, which is as what is before it where it is not said. `None` for
    /// anything else.
    pub fn parse(text: &str) -> Option<Self> {
        let of = |word: &str| match word {
            "auto" => Some(None),
            _ if word.bytes().all(|byte| byte.is_ascii_digit()) => word.parse().ok().map(Some),
            _ => None,
        };
        let stated: Option<Vec<Option<u32>>> = text.split_whitespace().map(of).collect();
        match stated?[..] {
            [word] => Some(Self { word, ..Self::default() }),
            [word, both] => Some(Self { word, before: both, after: both }),
            [word, before, after] => Some(Self { word, before, after }),
            _ => None,
        }
    }

    /// Whether a word with so many characters `before` a hyphen and `after` it
    /// may end a line there.
    fn allow(self, before: u32, after: u32) -> bool {
        self.word.is_none_or(|least| before + after >= least)
            && self.before.is_none_or(|least| before >= least)
            && self.after.is_none_or(|least| after >= least)
    }
}

/// How much of a line may be left empty before a word is broken to fill it. The
/// name is that of the CSS `hyphenate-limit-zone` property.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum HyphenateLimitZone {
    /// This much, in the layout's units.
    Length(f32),
    /// This many hundredths of the length of the line.
    Percentage(f32),
}

impl HyphenateLimitZone {
    /// The value CSS writes as `text`: a length, a number of the layout's units
    /// with `px` after it or without, or a percentage, neither below zero.
    /// `None` for anything else.
    pub fn parse(text: &str) -> Option<Self> {
        let text = text.trim();
        let (zone, amount) = match text.strip_suffix('%') {
            Some(share) => share.parse().ok().map(|share: f32| (Self::Percentage(share), share))?,
            None => units(text).map(|length| (Self::Length(length), length))?,
        };
        (amount >= 0.0 && amount.is_finite()).then_some(zone)
    }

    /// It in a line so `long`.
    pub(crate) fn of(self, long: f32) -> f32 {
        match self {
            Self::Length(length) => length,
            Self::Percentage(percentage) => long * percentage / 100.0,
        }
    }
}

impl Default for HyphenateLimitZone {
    fn default() -> Self {
        Self::Length(0.0)
    }
}

/// The hyphens a line may end in, the one a face is asked for first ahead.
const HYPHENS: [char; 2] = ['\u{2010}', '-'];

/// The glyphs of a hyphen, as they are at the start of a line that stands on
/// zero, and how long it is.
type Glyphs = (Arc<Vec<Run>>, f32);

/// A hyphen shaped apart from the text, for the lines that end at one soft
/// hyphen.
#[derive(Clone, Debug)]
pub(crate) struct Hyphen {
    /// The byte of the soft hyphen.
    pub at: usize,
    /// Its glyphs as they are at the start of a line that stands on zero.
    pub runs: Arc<Vec<Run>>,
    pub width: f32,
}

impl Paragraph {
    /// Whether a line that ends where a word breaks may have to end sooner for
    /// what is said of its lines.
    pub(crate) fn limits_hyphenated_lines(&self) -> bool {
        (self.hyphenate_limit_lines.is_some() || self.hyphenate_limit_zone.of(1.0) > 0.0) && self.text.contains(SOFT_HYPHEN)
    }

    /// Whether some of its words may not break wherever they have a soft hyphen.
    pub(crate) fn limits_hyphens(&self) -> bool {
        let limits = |stated: HyphenateLimitChars| stated != HyphenateLimitChars::default();
        (limits(self.style.hyphenate_limit_chars)
            || self.spans.iter().any(|span| span.style.hyphenate_limit_chars.is_some_and(limits)))
            && self.text.contains(SOFT_HYPHEN)
    }

    /// `written` without the soft hyphens at which the style of the text they
    /// stand for has no word break.
    pub(crate) fn with_fewer_hyphens(&self, written: &Written) -> Written {
        let limits_at = |here: usize| {
            let at = written.authored(here, self.text.len());
            let over = self.spans.iter().rev().filter(|span| span.range.contains(&at));
            over.filter_map(|span| span.style.hyphenate_limit_chars).next().unwrap_or(self.style.hyphenate_limit_chars)
        };
        let text = written.text();
        let mut left_out = Vec::new();
        for word in unicode::words(text).filter(|word| text[word.clone()].contains(SOFT_HYPHEN)) {
            let all = counted(&text[word.clone()]);
            for (at, _) in text[word.clone()].match_indices(SOFT_HYPHEN) {
                let before = counted(&text[word.start..word.start + at]);
                if !limits_at(word.start + at).allow(before, all - before) {
                    left_out.push(word.start + at..word.start + at + SOFT_HYPHEN.len_utf8());
                }
            }
        }
        written.without(left_out.into_iter())
    }

    /// The hyphens of this text that are shaped here, in its order, each for
    /// a soft hyphen at which Parley would end a line in none, in one that lies
    /// where the text stands, or in one where the author has another. `set` is
    /// the text shaped.
    pub(crate) fn hyphens(
        &self,
        set: &mut parley::Layout<Ink>,
        context: &mut FontContext,
        scratch: &mut LayoutContext<Ink>,
    ) -> Vec<Hyphen> {
        // One that ends the text is no place a word breaks.
        let last = self.text.len().saturating_sub(SOFT_HYPHEN.len_utf8());
        if !self.text[..self.text.ceil_char_boundary(last)].contains(SOFT_HYPHEN) {
            return Vec::new();
        }
        // 1. The soft hyphens whose face has no hyphen, those among characters
        //    that all stand, and those the author has another character for.
        let stands = self.upright_in_column();
        let mut wanting = Vec::new();
        set.break_all_lines(None);
        for line in set.lines() {
            for run in line.runs() {
                let mut drawn = None;
                for cluster in run.clusters() {
                    let at = cluster.text_range().start;
                    if at >= last || !self.text[at..].starts_with(SOFT_HYPHEN) {
                        continue;
                    }
                    let drawn = *drawn.get_or_insert_with(|| {
                        FontRef::from_index(run.font().data.as_ref(), run.font().index)
                            .is_ok_and(|font| HYPHENS.iter().any(|hyphen| font.charmap().map(*hyphen).is_some()))
                    });
                    let upright = stands.iter().any(|range| range.contains(&at));
                    let stated = self.hyphenate_character(|index| self.spans[index].range.contains(&at));
                    if !drawn || upright || *stated != HyphenateCharacter::Auto {
                        wanting.push((at, upright.then(|| run.font_size())));
                    }
                }
            }
        }
        wanting.sort_by_key(|(at, _)| *at);
        // 2. A hyphen in the style of each, one for all that are in one style.
        let mut shaped: HashMap<(Vec<bool>, bool), Option<Glyphs>> = HashMap::new();
        wanting
            .into_iter()
            .filter_map(|(at, em)| {
                let over: Vec<bool> = self.spans.iter().map(|span| span.range.contains(&at)).collect();
                let (runs, width) = shaped
                    .entry((over.clone(), em.is_some()))
                    .or_insert_with(|| self.hyphen(&over, em, context, scratch))
                    .clone()?;
                Some(Hyphen { at, runs, width })
            })
            .collect()
    }

    /// What stands where a word breaks in the text with the spans it is `over`.
    fn hyphenate_character(&self, over: impl Fn(usize) -> bool) -> &HyphenateCharacter {
        let stated = self.spans.iter().enumerate().rev().filter(|(index, _)| over(*index));
        stated.filter_map(|(_, span)| span.style.hyphenate_character.as_ref()).next().unwrap_or(&self.style.hyphenate_character)
    }

    /// The hyphen in the style of the text with the spans it is `over`, and how
    /// long it is: lying along the line, or its characters standing one under
    /// another, each in the room of one of the size `em`. The face's own is of
    /// whichever face has one, and None where none has.
    fn hyphen(
        &self,
        over: &[bool],
        em: Option<f32>,
        context: &mut FontContext,
        scratch: &mut LayoutContext<Ink>,
    ) -> Option<Glyphs> {
        match self.hyphenate_character(|index| over[index]) {
            HyphenateCharacter::Auto => {
                HYPHENS.into_iter().find_map(|hyphen| self.shaped_hyphen(String::from(hyphen), over, em, (context, scratch), false))
            }
            HyphenateCharacter::Text(text) => {
                let text: String = text.chars().filter(|character| !unicode::is_hard_line_break(*character)).collect();
                if text.is_empty() {
                    return Some(Glyphs::default());
                }
                self.shaped_hyphen(text, over, em, (context, scratch), true)
            }
        }
    }

    /// `text` as a hyphen, and none where no face has all of it unless it is
    /// `stated`.
    fn shaped_hyphen(
        &self,
        text: String,
        over: &[bool],
        em: Option<f32>,
        (context, scratch): (&mut FontContext, &mut LayoutContext<Ink>),
        stated: bool,
    ) -> Option<Glyphs> {
        // Every span keeps its place among them, so a run still names the
        // one that coloured it.
        let spans = self.spans.iter().zip(over).map(|(span, over)| Span {
            range: 0..if *over { text.len() } else { 0 },
            // In a column it is raised with the text before it.
            style: Partial {
                letter_spacing: None,
                hyphenate_character: None,
                vertical_align: span.style.vertical_align.filter(|_| !self.stands()),
                ..span.style.clone()
            },
        });
        let own = Paragraph {
            spans: spans.collect(),
            ..Paragraph::new(text.as_str(), Style { letter_spacing: 0.0, hyphenate_character: HyphenateCharacter::Auto, ..self.style.clone() })
        };
        let (mut set, _) = own.shape(context, scratch);
        set.break_all_lines(None);
        let Layout { mut runs, mut lines, .. } = Layout::read(&set, &text);
        if !stated && (runs.is_empty() || runs.iter().any(|run| run.glyphs.glyphs.iter().any(|glyph| glyph.id == 0))) {
            return None;
        }
        let line = lines.pop()?;
        for run in &mut runs {
            for glyph in &mut run.glyphs.glyphs {
                glyph.y -= line.baseline;
            }
        }
        let mut length = line.width;
        if let Some(em) = em {
            length = stand(&mut runs, em, (em + line.ascent - line.descent) / 2.0);
        }
        Some((Arc::new(runs), length))
    }
}

/// Stands the characters of `runs`, which lie along a line on zero, one under
/// another in the middle of a column, each in the room of one of the size `em`
/// with its baseline so far `down` it, and says how long that is.
fn stand(runs: &mut [Run], em: f32, down: f32) -> f32 {
    let mut length = 0.0;
    for run in runs {
        let mut from = 0;
        let mut offsets = Vec::with_capacity(run.text.len());
        while from < run.text.len() {
            let to = from + run.text[from..].iter().take_while(|byte| **byte == run.text[from]).count();
            let start = run.glyphs.glyphs[from].x;
            let middle = run.advances[from..to].iter().sum::<f32>() / 2.0;
            for glyph in &mut run.glyphs.glyphs[from..to] {
                offsets.push((glyph.x - start - middle, down + glyph.y));
                (glyph.x, glyph.y) = (length, 0.0);
            }
            run.advances[from..to].fill(0.0);
            run.advances[to - 1] = em;
            length += em;
            from = to;
        }
        run.upright = Some(offsets);
        run.starts = None;
    }
    length
}

/// How many characters of part of a word count towards its length.
fn counted(part: &str) -> u32 {
    let counts = |character: &char| {
        let category = CodePointMapData::<GeneralCategory>::new().get(*character);
        category != GeneralCategory::NonspacingMark && !unicode::is_punctuation(*character) && *character != SOFT_HYPHEN
    };
    part.chars().filter(counts).count() as u32
}

/// The dictionaries read so far: reading one out of the binary costs far
/// more than hyphenating a paragraph with it.
fn dictionaries() -> &'static Mutex<HashMap<Language, Arc<Standard>>> {
    static READ: OnceLock<Mutex<HashMap<Language, Arc<Standard>>>> = OnceLock::new();
    READ.get_or_init(Mutex::default)
}

fn dictionary(language: &str) -> Result<Arc<Standard>> {
    let named = Language::try_from_code(language.to_lowercase()).ok_or_else(|| {
        Error::new(format!(
            "'{language}' is not a language there are hyphenation rules for: name one by its \
             tag, as en-us, en-gb, de-1996, fr or es"
        ))
    })?;
    let mut read = dictionaries().lock().unwrap_or_else(|poisoned| poisoned.into_inner());
    if let Some(dictionary) = read.get(&named) {
        return Ok(dictionary.clone());
    }
    let dictionary = Arc::new(Standard::from_embedded(named).map_err(|problem| {
        Error::new(format!("the hyphenation rules for '{language}' could not be read: {problem}"))
    })?);
    read.insert(named, dictionary.clone());
    Ok(dictionary)
}

/// `text` with a soft hyphen at every place the rules of `language` let a
/// word break. `language` is a tag such as `en-us`.
///
/// A word is a stretch of letters. One that already holds a soft hyphen is
/// left as its author broke it.
pub fn hyphenate(text: &str, language: &str) -> Result<String> {
    let dictionary = dictionary(language)?;
    let mut hyphenated = String::with_capacity(text.len() + text.len() / 4);
    let mut rest = text;
    while !rest.is_empty() {
        let word = rest
            .find(|character: char| !(character.is_alphabetic() || character == SOFT_HYPHEN))
            .unwrap_or(rest.len());
        if word == 0 {
            let other = rest.find(char::is_alphabetic).unwrap_or(rest.len());
            hyphenated.push_str(&rest[..other]);
            rest = &rest[other..];
            continue;
        }
        let (letters, after) = rest.split_at(word);
        if letters.contains(SOFT_HYPHEN) {
            hyphenated.push_str(letters);
        } else {
            let mut from = 0;
            for at in dictionary.hyphenate(letters).breaks {
                hyphenated.push_str(&letters[from..at]);
                hyphenated.push(SOFT_HYPHEN);
                from = at;
            }
            hyphenated.push_str(&letters[from..]);
        }
        rest = after;
    }
    Ok(hyphenated)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_language_breaks_its_words_and_leaves_the_rest_alone() {
        let soft = |text: &str| text.replace('|', "\u{ad}");
        let table = [
            ("hyphenation", "hy|phen|a|tion"),
            ("Anfractuous, extensive.", "An|frac|tu|ous, ex|ten|sive."),
            ("a 12 the", "a 12 the"),
            ("", ""),
        ];
        for (text, broken) in table {
            assert_eq!(hyphenate(text, "en-us").unwrap(), soft(broken), "{text:?}");
        }
        // A word its author broke is left as it was broken.
        assert_eq!(hyphenate(&soft("hyphen|ation"), "en-us").unwrap(), soft("hyphen|ation"));
        assert!(hyphenate("a", "tlh").unwrap_err().to_string().contains("'tlh' is not a language"));
    }

    /// One face whose letters advance 0.6 em and whose hyphen 0.4 em.
    fn fonts() -> crate::Fonts {
        crate::testing::fonts()
    }

    fn set(text: &str, width: f32, align: crate::Align) -> crate::Layout {
        let style = crate::Style {
            family: crate::testing::SANS.into(),
            size: 10.0,
            line_height: crate::LineHeight::Multiple(1.0),
            ..crate::Style::default()
        };
        crate::Paragraph {
            width: Some(width),
            align,
            ..crate::Paragraph::new(text.replace('|', "\u{ad}"), style)
        }
        .layout(&mut fonts())
    }

    #[test]
    fn a_line_that_ends_where_a_word_broke_ends_in_a_hyphen_inside_its_width() {
        // Letters advance six and the hyphen four: six letters and the
        // hyphen are forty wide.
        let roomy = set("aaa|aaa|aaa", 50.0, crate::Align::Start);
        let ends: Vec<usize> = roomy.lines.iter().map(|line| line.text.end).collect();
        assert_eq!(ends, [10, 13]);
        // The hyphen ends the line's one run, in the cluster of its soft
        // hyphen.
        let broken: Vec<&crate::Run> = roomy.runs.iter().filter(|run| run.line == 0).collect();
        assert_eq!(broken.len(), 1);
        assert_eq!(broken[0].glyphs.glyphs.last().unwrap().x, 36.0);
        assert_eq!(broken[0].text.last(), Some(&8));
        assert_eq!(roomy.lines[0].width, 40.0);
        // The same word in one line shows no hyphen at all.
        let whole = set("aaa|aaa", 100.0, crate::Align::Start);
        assert_eq!((whole.lines.len(), whole.lines[0].width), (1, 36.0));

        // Six letters fit in thirty-nine and their hyphen does not, so
        // the word breaks one place sooner.
        let tight = set("aaa|aaa|aaa", 39.0, crate::Align::Start);
        assert_eq!((tight.lines[0].text.end, tight.lines[0].width), (5, 22.0));

        // A line aligned to the end carries its hyphen to the edge and no
        // further.
        let ended = set("aaa|aaa|aaa", 50.0, crate::Align::End);
        let line = &ended.lines[0];
        assert_eq!((line.left, line.width), (10.0, 40.0));
    }

    /// The Han face has no hyphen, and the soft hyphen falls to it.
    #[test]
    fn a_face_with_no_hyphen_ends_a_line_in_the_hyphen_of_another() {
        let mut own = crate::Paragraph {
            width: Some(29.0),
            ..crate::Paragraph::new("中中\u{ad}中中", Style { family: crate::testing::HAN.into(), size: 10.0, ..Style::default() })
        };
        let layout = own.layout(&mut fonts());
        assert_eq!(layout.lines.len(), 2);
        let hyphen = layout.glyphs().into_iter().find(|glyph| glyph.text == 6).unwrap();
        assert_eq!(hyphen.x, 20.0);
        assert!(hyphen.advance > 1.0 && layout.runs[hyphen.run].glyphs.glyphs[hyphen.index].id != 0);
        assert_eq!(layout.lines[0].width, 20.0 + hyphen.advance);
        assert_eq!(layout.runs[hyphen.run].glyphs.glyphs[hyphen.index].y, layout.lines[0].baseline);
        // It is drawn: there is ink in its room.
        let inked = |layout: &Layout| sigil_picture::kurbo::Shape::bounding_box(&layout.outline()).x1;
        assert!(inked(&layout) > 20.5);
        // A line aligned to its end has it inside the edge, and a line with
        // no room for it does not break there.
        own.align = crate::Align::End;
        let ended = own.layout(&mut fonts());
        assert!((ended.lines[0].left + ended.lines[0].width - 29.0).abs() < 0.01);
        own.align = crate::Align::Justify;
        let justified = own.layout(&mut fonts());
        assert!((justified.lines[0].width - 29.0).abs() < 0.01);
        let last = justified.glyphs().into_iter().find(|glyph| glyph.text == 6).unwrap();
        assert!((last.x + last.advance - 29.0).abs() < 0.01, "{last:?}");
        let mut narrow = own.clone();
        narrow.text = "中中中\u{ad}中".into();
        narrow.width = Some(31.0);
        let narrow = narrow.layout(&mut fonts());
        assert!(narrow.lines[0].text.end < 9 && narrow.lines[0].width <= 31.0);
        // Text no line of which ends there shows none.
        let whole = crate::Paragraph { width: None, ..own }.layout(&mut fonts());
        assert_eq!((whole.lines.len(), whole.width), (1, 40.0));
    }

    #[test]
    fn a_hyphen_is_in_the_colour_of_the_word_it_breaks_and_flows_as_it_is_set() {
        let style = Style { family: crate::testing::HAN.into(), size: 10.0, ..Style::default() };
        let red = Partial { color: Some(sigil_core::Color::rgb(1.0, 0.0, 0.0)), ..Partial::default() };
        let own = crate::Paragraph {
            width: Some(29.0),
            spans: vec![Span { range: 0..0, style: Partial::default() }, Span { range: 3..8, style: red }],
            ..crate::Paragraph::new("中中\u{ad}中中", style)
        };
        let layout = own.layout(&mut fonts());
        let hyphen = layout.glyphs().into_iter().find(|glyph| glyph.text == 6).unwrap();
        assert_eq!(layout.runs[hyphen.run].colored_by, Some(1));
        let flowed = own.layout_in(&mut fonts(), &mut crate::Block { width: 29.0, height: None });
        assert_eq!((&flowed.lines, flowed.glyphs()), (&layout.lines, layout.glyphs()));
    }

    #[test]
    fn a_hyphen_stands_where_the_letters_do_and_lies_where_they_lie() {
        let column = |orientation, length| {
            let style = Style {
                family: crate::testing::SANS.into(),
                size: 10.0,
                line_height: crate::LineHeight::Multiple(1.0),
                text_orientation: orientation,
                ..Style::default()
            };
            crate::Paragraph {
                width: Some(length),
                writing_mode: crate::WritingMode::VerticalRl,
                ..crate::Paragraph::new("aa\u{ad}aaa", style)
            }
            .layout(&mut fonts())
        };
        let turned = |layout: &Layout| {
            let hyphen = layout.glyphs().into_iter().find(|glyph| glyph.text == 2).unwrap();
            (layout.runs[hyphen.run].glyphs.glyph_transform.is_some(), hyphen.advance)
        };
        // Upright it takes the room of a letter, and its ink is in the middle.
        let upright = column(crate::TextOrientation::Upright, 34.0);
        assert_eq!(turned(&upright), (false, 10.0));
        assert_eq!((upright.lines[0].top, upright.lines[0].bottom), (0.0, 30.0));
        let hyphen = upright.glyphs().into_iter().find(|glyph| glyph.text == 2).unwrap();
        let letter = upright.glyphs()[1];
        assert_eq!(hyphen.y - letter.y, 10.0);
        // It is 0.4 em wide, across a column that is one em thick.
        assert_eq!(hyphen.x, upright.lines[0].left + 3.0);
        // Unicode has a hyphen lie among letters that lie, and beside
        // characters that stand.
        assert_eq!(turned(&column(crate::TextOrientation::Mixed, 25.0)), (true, 4.0));
        assert_eq!(crate::unicode::orientation('\u{2010}'), crate::unicode::Orientation::Sideways);
    }

    #[test]
    fn a_word_breaks_in_what_its_style_says_and_the_line_is_fitted_with_it() {
        use crate::HyphenateCharacter::{Auto, Text};
        let own = |width, stated: HyphenateCharacter, spans| crate::Paragraph {
            width: Some(width),
            spans,
            ..crate::Paragraph::new(
                "aaa\u{ad}aaa\u{ad}aaa",
                Style { family: crate::testing::SANS.into(), size: 10.0, letter_spacing: 1.0, hyphenate_character: stated, ..Style::default() },
            )
        };
        let set = |width, stated| own(width, stated, vec![]).layout(&mut fonts());
        // The glyphs of the soft hyphens, and how wide the first line is.
        let shown = |layout: &Layout| {
            let glyphs = layout.glyphs().into_iter().filter(|glyph| [3, 8].contains(&glyph.text) && glyph.advance > 0.0);
            (glyphs.map(|glyph| (glyph.text, glyph.x)).collect::<Vec<_>>(), layout.lines[0].width)
        };
        // Letters are seven apart, and what breaks a word has no room between.
        assert_eq!(shown(&set(56.0, Text("bb".into()))), (vec![(8, 42.0), (8, 48.0)], 54.0));
        assert_eq!(shown(&set(53.0, Text("bb".into()))).0, [(3, 21.0), (3, 27.0)]);
        // With nothing to show, the letters alone must fit.
        let none = set(42.0, Text(String::new()));
        assert_eq!((none.lines[0].text.end, none.lines.len()), (10, 2));
        assert_eq!(shown(&none), (vec![], 42.0));
        assert!(set(42.0, Auto).lines[0].text.end < 10);
        // A span says it of the soft hyphens in it.
        let span = Span { range: 6..13, style: Partial { hyphenate_character: Some(Text("b".into())), ..Partial::default() } };
        let layout = own(28.0, Auto, vec![span]).layout(&mut fonts());
        assert_eq!(layout.lines.iter().map(|line| line.width).collect::<Vec<_>>(), [25.0, 27.0, 21.0]);
        // One that holds a soft hyphen of its own is set as it is written.
        assert_eq!(set(42.0, Text("b\u{ad}".into())).lines[0].width, 27.0);
    }

    #[test]
    fn a_word_breaks_only_with_enough_of_it_on_either_line() {
        let limits = |word, before, after| Some(HyphenateLimitChars { word, before, after });
        for (text, parsed) in [
            ("auto", limits(None, None, None)),
            ("6", limits(Some(6), None, None)),
            ("auto 3", limits(None, Some(3), Some(3))),
            ("5 2  auto", limits(Some(5), Some(2), None)),
            ("", None),
            ("-1", None),
            ("1.5", None),
            ("1 2 3 4", None),
        ] {
            assert_eq!(HyphenateLimitChars::parse(text), parsed, "{text:?}");
        }
        let left = |text: &str, stated: &str, spans: Vec<Span>| {
            let style = Style { hyphenate_limit_chars: HyphenateLimitChars::parse(stated).unwrap(), ..Style::default() };
            let own = crate::Paragraph { spans, ..crate::Paragraph::new(text.replace('|', "\u{ad}"), style) };
            own.rewritten().map_or(own.text, |own| own.paragraph.text).replace('\u{ad}', "|")
        };
        assert_eq!(left("aa|bb cc|ddd", "5", vec![]), "aabb cc|ddd");
        assert_eq!(left("a|bb|cc|d", "auto 3", vec![]), "abb|ccd");
        assert_eq!(left("a|bb|cc|d", "auto 1 3", vec![]), "a|bb|ccd");
        // A mark on a letter and what stands within a word are none of it.
        assert_eq!(left("ae\u{301}'|cc", "auto 3", vec![]), "ae\u{301}'cc");
        assert_eq!(left("aa|bb cc|dd", "auto", vec![]), "aa|bb cc|dd");
        let span = Span { range: 0..4, style: Partial { hyphenate_limit_chars: HyphenateLimitChars::parse("9"), ..Partial::default() } };
        assert_eq!(left("aa|bb cc|dd", "auto", vec![span]), "aabb cc|dd");
    }

    #[test]
    fn a_zone_is_read_as_css_writes_one() {
        assert_eq!(HyphenateLimitZone::parse("24px"), Some(HyphenateLimitZone::Length(24.0)));
        assert_eq!(HyphenateLimitZone::parse("0"), Some(HyphenateLimitZone::default()));
        assert_eq!(HyphenateLimitZone::parse(" 8.5% "), Some(HyphenateLimitZone::Percentage(8.5)));
        for wrong in ["", "%", "-1", "-1%", "inf", "inf%", "NaN%", "2em", "8 %px", "wide"] {
            assert_eq!(HyphenateLimitZone::parse(wrong), None, "{wrong}");
        }
    }

    #[test]
    fn a_line_breaks_where_a_word_may_and_is_said_of_the_text_as_written() {
        let style = |stated| Style {
            family: crate::testing::SANS.into(),
            size: 10.0,
            hyphenate_limit_chars: HyphenateLimitChars::parse(stated).unwrap(),
            ..Style::default()
        };
        let ends = |stated| {
            let own = crate::Paragraph { width: Some(41.0), ..crate::Paragraph::new("aa\u{ad}aaa\u{ad}aaaaa", style(stated)) };
            own.layout(&mut fonts()).lines.iter().map(|line| line.text.end).collect::<Vec<_>>()
        };
        assert_eq!(ends("auto"), [9, 14]);
        assert_eq!(ends("auto 2 6"), [4, 14]);
    }

    #[test]
    fn what_breaks_a_word_stands_one_under_another_where_the_letters_stand() {
        let style = Style {
            family: crate::testing::SANS.into(),
            size: 10.0,
            text_orientation: crate::TextOrientation::Upright,
            hyphenate_character: HyphenateCharacter::Text("bb".into()),
            ..Style::default()
        };
        let own = crate::Paragraph { width: Some(44.0), writing_mode: crate::WritingMode::VerticalRl, ..crate::Paragraph::new("aa\u{ad}aaa", style) };
        let layout = own.layout(&mut fonts());
        let glyphs = layout.glyphs();
        assert_eq!(glyphs[..4].iter().map(|glyph| glyph.text).collect::<Vec<_>>(), [0, 1, 2, 2]);
        let down: Vec<f32> = glyphs[..4].windows(2).map(|pair| pair[1].y - pair[0].y).collect();
        assert_eq!(down, [10.0; 3]);
        assert!(glyphs[..4].iter().all(|glyph| glyph.x == glyphs[0].x));
        assert_eq!(layout.lines[0].bottom, 40.0);
    }

    #[test]
    fn a_hyphen_is_at_the_end_the_paragraph_reads_to() {
        // In a paragraph that reads from the right a line ends at its left,
        // where a hyphen typed after the word would stand.
        let set = set("\u{200f}aaa|aaa", 25.0, crate::Align::Start);
        let places = |byte: usize| set.glyphs().into_iter().find(|glyph| glyph.text == byte).unwrap().x;
        assert_eq!((places(6), places(3), set.lines[0].left), (3.0, 7.0, 3.0));
        // So does one from another face.
        let han = crate::Paragraph {
            width: Some(29.0),
            ..crate::Paragraph::new("\u{200f}中中\u{ad}中", Style { family: crate::testing::HAN.into(), size: 10.0, ..Style::default() })
        }
        .layout(&mut fonts());
        let hyphen = han.glyphs().into_iter().find(|glyph| glyph.text == 9).unwrap();
        assert!((hyphen.x - han.lines[0].left).abs() < 0.01 && hyphen.advance > 1.0);
        assert!((han.lines[0].left + han.lines[0].width - 29.0).abs() < 0.01);
        let first = han.glyphs().into_iter().find(|glyph| glyph.text == 3).unwrap();
        assert!((first.x - hyphen.x - hyphen.advance).abs() < 0.01);
    }
}
