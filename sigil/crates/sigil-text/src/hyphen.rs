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
use parley::{FontContext, LayoutContext};
use sigil_core::{Error, Result};
use skrifa::{FontRef, MetadataProvider};

use crate::paragraph::Ink;
use crate::{Layout, Paragraph, Partial, Run, Span, Style};

/// The character that marks where a word may break.
pub const SOFT_HYPHEN: char = '\u{ad}';

/// The hyphens a line may end in, the one a face is asked for first ahead.
const HYPHENS: [char; 2] = ['\u{2010}', '-'];

/// The glyphs of a hyphen, as they are at the start of a line that stands on
/// zero, and how wide it is.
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
    /// The hyphens of this text that are shaped here, in its order, each for
    /// a soft hyphen at which Parley would end a line in none, or in one that
    /// lies where the text stands. `set` is the text shaped.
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
        // 1. The soft hyphens whose face has no hyphen, and those among
        //    characters that all stand.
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
                    if !drawn || upright {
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

    /// A hyphen in the style of the text with the spans it is `over`, from
    /// whichever face has one, and how wide it is: lying along the line, or
    /// standing in the room of a character of the size `em`. None where no
    /// face has one.
    fn hyphen(
        &self,
        over: &[bool],
        em: Option<f32>,
        context: &mut FontContext,
        scratch: &mut LayoutContext<Ink>,
    ) -> Option<Glyphs> {
        HYPHENS.into_iter().find_map(|hyphen| {
            let text = String::from(hyphen);
            // Every span keeps its place among them, so a run still names the
            // one that coloured it.
            let spans = self.spans.iter().zip(over).map(|(span, over)| Span {
                range: 0..if *over { text.len() } else { 0 },
                // In a column it is raised with the text before it.
                style: Partial {
                    letter_spacing: None,
                    vertical_align: span.style.vertical_align.filter(|_| !self.stands()),
                    ..span.style.clone()
                },
            });
            let own = Paragraph {
                spans: spans.collect(),
                ..Paragraph::new(text.as_str(), Style { letter_spacing: 0.0, ..self.style.clone() })
            };
            let (mut set, _) = own.shape(context, scratch);
            set.break_all_lines(None);
            let Layout { mut runs, mut lines, .. } = Layout::read(&set, &text);
            if runs.is_empty() || runs.iter().any(|run| run.glyphs.glyphs.iter().any(|glyph| glyph.id == 0)) {
                return None;
            }
            let line = lines.pop()?;
            for run in &mut runs {
                for glyph in &mut run.glyphs.glyphs {
                    glyph.y -= line.baseline;
                }
                if let Some(em) = em {
                    // In the middle of the column, with the face's reach above
                    // and below the baseline centred down the room.
                    let down = (em + line.ascent - line.descent) / 2.0;
                    run.upright =
                        Some(run.glyphs.glyphs.iter().map(|glyph| (glyph.x - line.width / 2.0, down + glyph.y)).collect());
                    run.starts = None;
                    run.advances.fill(0.0);
                    for glyph in &mut run.glyphs.glyphs {
                        (glyph.x, glyph.y) = (0.0, 0.0);
                    }
                }
            }
            if let Some(em) = em
                && let Some(advance) = runs.last_mut().and_then(|run| run.advances.last_mut())
            {
                *advance = em;
            }
            Some((Arc::new(runs), em.unwrap_or(line.width)))
        })
    }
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
