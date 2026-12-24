//! The room between a Han character or a kana and a letter or a digit that
//! stands beside it, which Chinese and Japanese are set with where no space is
//! typed.
//!
//! It is worked out once the text is shaped, for two that come to stand side by
//! side on a line, and is given to the lines that hold both: a line that ends
//! between them has none.

use icu_properties::props::{EastAsianWidth, GeneralCategory, GeneralCategoryGroup, Script};
use icu_properties::script::ScriptWithExtensions;
use icu_properties::CodePointMapData;
use skrifa::instance::{LocationRef, NormalizedCoord, Size};
use skrifa::{FontRef, MetadataProvider};

use crate::adjust::Opening;
use crate::paragraph::Ink;
use crate::{Paragraph, Partial, Span, unicode};

/// Beside which characters a Han character or a kana is given room. The names
/// are those of the values of the CSS `text-autospace` property. The default is
/// its `normal`: beside both.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct TextAutospace {
    /// Beside a letter of another script.
    pub ideograph_alpha: bool,
    /// Beside a digit.
    pub ideograph_numeric: bool,
}

impl TextAutospace {
    pub const NORMAL: Self = Self { ideograph_alpha: true, ideograph_numeric: true };
    /// Beside neither, which CSS writes `no-autospace`.
    pub const NONE: Self = Self { ideograph_alpha: false, ideograph_numeric: false };

    /// The value CSS writes as `text`: `normal`, `auto`, which is the same
    /// here, `no-autospace`, or either or both of `ideograph-alpha` and
    /// `ideograph-numeric`, with `insert` beside any of them. `None` for
    /// anything else, `punctuation` and `replace` among it.
    pub fn parse(text: &str) -> Option<Self> {
        let mut words: Vec<&str> = text.split_whitespace().collect();
        match words[..] {
            ["normal" | "auto" | "insert"] => return Some(Self::NORMAL),
            ["no-autospace"] => return Some(Self::NONE),
            _ => {}
        }
        if let Some(insert) = words.iter().position(|word| *word == "insert") {
            words.remove(insert);
        }
        let mut stated = Self::NONE;
        for word in words {
            match word {
                "ideograph-alpha" if !stated.ideograph_alpha => stated.ideograph_alpha = true,
                "ideograph-numeric" if !stated.ideograph_numeric => stated.ideograph_numeric = true,
                _ => return None,
            }
        }
        (stated != Self::NONE).then_some(stated)
    }

    /// Whether two that stand side by side are given room.
    fn parts(self, one: Class, other: Class) -> bool {
        match (one, other) {
            (Class::Ideograph, beside) | (beside, Class::Ideograph) => {
                beside == Class::Letter && self.ideograph_alpha || beside == Class::Digit && self.ideograph_numeric
            }
            _ => false,
        }
    }
}

impl Default for TextAutospace {
    fn default() -> Self {
        Self::NORMAL
    }
}

/// What a character is to the characters beside it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Class {
    /// A Han character or a kana, and no mark of punctuation among them.
    Ideograph,
    /// A letter as wide as it is drawn, and not as wide as a Han character.
    Letter,
    Digit,
    /// Anything else, a space and punctuation among it.
    Other,
}

impl Class {
    pub(crate) fn of(character: char) -> Self {
        let category = CodePointMapData::<GeneralCategory>::new().get(character);
        let is_letter = GeneralCategoryGroup::Letter.contains(category);
        // The zero of Chinese is a number of one letter, and is set as one.
        let written = is_letter || category == GeneralCategory::LetterNumber;
        let is_han = || written && ScriptWithExtensions::new().has_script(character, Script::Han);
        if matches!(character, '\u{3041}'..='\u{30FF}') && !unicode::is_punctuation(character)
            || matches!(character, '\u{31C0}'..='\u{31FF}')
            || character >= '\u{2E80}' && is_han()
        {
            return Self::Ideograph;
        }
        match (category, CodePointMapData::<EastAsianWidth>::new().get(character)) {
            (_, EastAsianWidth::Fullwidth) => Self::Other,
            (GeneralCategory::DecimalNumber, _) => Self::Digit,
            (_, EastAsianWidth::Wide) => Self::Other,
            _ if is_letter => Self::Letter,
            _ => Self::Other,
        }
    }
}

/// A character of a line with its marks, or several drawn as one.
struct Unit {
    bytes: std::ops::Range<usize>,
    /// What stands at the left end of it, and what at the right.
    left: Class,
    right: Class,
    /// The characters at its two ends in the order of the text, and the size of
    /// their type.
    first: char,
    last: char,
    size: f32,
    /// How wide a Han character is in its face.
    wide: f32,
}

impl Paragraph {
    /// The room of this text between its Han characters and kana and the letters
    /// and digits beside them, and what its [`Mojikumi`](crate::Mojikumi) says of
    /// any two. `set` is the text shaped.
    pub(crate) fn autospaces(&self, set: &mut parley::Layout<Ink>) -> Vec<Opening> {
        let stated: Vec<&Span> = self.spans.iter().filter(|span| is_stated_by(&span.style)).collect();
        let none = self.style.text_autospace == TextAutospace::NONE
            && stated.iter().all(|span| matches!(span.style.text_autospace, None | Some(TextAutospace::NONE)));
        if self.mojikumi.is_empty() && (none || !self.text.chars().any(unicode::is_ideographic)) {
            return Vec::new();
        }
        // What is between two characters is of the text that holds both.
        let at = |between: usize| {
            let holding = stated.iter().filter(|span| span.range.start < between && between < span.range.end);
            holding.fold((self.style.text_autospace, self.style.text_autospace_size), |(own, size), span| {
                (span.style.text_autospace.unwrap_or(own), span.style.text_autospace_size.unwrap_or(size))
            })
        };
        set.break_all_lines(None);
        let mut openings = Vec::new();
        for line in set.lines() {
            // What stands beside what is so once the line is in its order.
            let units: Vec<Unit> = line.runs().flat_map(|run| self.units_of(&run)).collect();
            for pair in units.windows(2) {
                let [left, right] = pair else {
                    continue;
                };
                let follows = left.bytes.end == right.bytes.start;
                if follows || right.bytes.end == left.bytes.start {
                    let (before, after) = if follows { (left, right) } else { (right, left) };
                    if let Some(room) = self.mojikumi.between(before.last, after.first) {
                        let room = room * before.size;
                        if room != 0.0 {
                            openings.push(Opening {
                                at: left.bytes.clone(),
                                object: None,
                                left: 0.0,
                                right: room,
                                between: Some(after.bytes.start),
                            });
                        }
                        continue;
                    }
                }
                if left.right != Class::Ideograph && right.left != Class::Ideograph {
                    continue;
                }
                let is_left = left.right == Class::Ideograph;
                let (own, other) = if is_left { (left, right) } else { (right, left) };
                let between = if other.bytes.start > own.bytes.start { own.bytes.end } else { own.bytes.start };
                let (autospace, size) = at(between);
                let room = own.wide * size;
                if !autospace.parts(left.right, right.left) || !(room > 0.0 && room.is_finite()) {
                    continue;
                }
                // Where the text turns from one direction to the other, which
                // letter is beside the character goes by where a line ends, and
                // the character is given the room itself.
                let turns = left.bytes.end != right.bytes.start && left.bytes.start != right.bytes.end;
                let (at, left, right) = if turns && !is_left { (own, room, 0.0) } else { (left, 0.0, room) };
                openings.push(Opening { at: at.bytes.clone(), object: None, left, right, between: Some(between) });
            }
        }
        openings
    }

    /// The characters of `run` from its left to its right.
    fn units_of(&self, run: &parley::Run<'_, Ink>) -> Vec<Unit> {
        let mut units: Vec<Unit> = Vec::new();
        for cluster in run.clusters() {
            let bytes = cluster.text_range();
            let Some(character) = self.text[bytes.clone()].chars().next() else {
                continue;
            };
            let category = CodePointMapData::<GeneralCategory>::new().get(character);
            let unseen = GeneralCategoryGroup::Mark.contains(category) || unicode::is_ignorable(character);
            match units.last_mut() {
                Some(last) if unseen || cluster.is_ligature_continuation() => {
                    last.bytes.end = bytes.end;
                    if !unseen {
                        last.last = character;
                        last.right = Class::of(character);
                    }
                }
                _ => {
                    let class = Class::of(character);
                    // A letter or a digit that stands in a column is set as the
                    // characters round it are.
                    let class = if run.is_upright() && class != Class::Ideograph { Class::Other } else { class };
                    let wide = if class == Class::Ideograph { wide(run, cluster.style().brush.scale) } else { 0.0 };
                    units.push(Unit {
                        bytes,
                        left: class,
                        right: class,
                        first: character,
                        last: character,
                        size: run.font_size(),
                        wide,
                    });
                }
            }
        }
        if run.is_rtl() {
            units.reverse();
            for unit in &mut units {
                std::mem::swap(&mut unit.left, &mut unit.right);
            }
        }
        units
    }
}

fn is_stated_by(partial: &Partial) -> bool {
    partial.text_autospace.is_some() || partial.text_autospace_size.is_some()
}

/// How long the room of a Han character is along a line in the face of `run`,
/// drawn at `scale` of its width: that of the one CSS measures, or the size of the
/// type where the face lacks it or it stands in a column.
fn wide(run: &parley::Run<'_, Ink>, scale: f32) -> f32 {
    let size = run.font_size();
    if run.is_upright() {
        return size;
    }
    let coords: Vec<NormalizedCoord> = run.normalized_coords().iter().map(|coord| NormalizedCoord::from_bits(coord.to_bits())).collect();
    FontRef::from_index(run.font().data.as_ref(), run.font().index)
        .ok()
        .and_then(|font| {
            let glyph = font.charmap().map('\u{6C34}')?;
            font.glyph_metrics(Size::new(size), LocationRef::new(&coords)).advance_width(glyph)
        })
        .unwrap_or(size)
        * scale
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testing::{HAN_THEN_SANS, fonts};
    use crate::{Align, Block, InlineBox, Layout, OBJECT, Ruby, Style, TextCombineUpright, TextOrientation, Wrap, WritingMode};

    /// A Han character and a kana are ten wide, a letter and a digit six and a
    /// space three.
    fn paragraph(text: &str) -> Paragraph {
        Paragraph::new(text, Style { family: HAN_THEN_SANS.into(), size: 10.0, ..Style::default() })
    }

    fn set(paragraph: &Paragraph) -> Layout {
        paragraph.layout(&mut fonts())
    }

    /// How much wider a text is for the room in it.
    fn opened(text: &str, stated: TextAutospace) -> f32 {
        let width = |text_autospace| {
            let own = paragraph(text);
            set(&Paragraph { style: Style { text_autospace, ..own.style.clone() }, ..own }).width
        };
        width(stated) - width(TextAutospace::NONE)
    }

    fn places(layout: &Layout) -> Vec<f32> {
        layout.glyphs().iter().map(|glyph| glyph.x).collect()
    }

    #[test]
    fn the_words_are_the_ones_css_has() {
        let (alpha, numeric) = (
            TextAutospace { ideograph_numeric: false, ..TextAutospace::NORMAL },
            TextAutospace { ideograph_alpha: false, ..TextAutospace::NORMAL },
        );
        for (text, stated) in [
            ("normal", TextAutospace::NORMAL),
            ("auto", TextAutospace::NORMAL),
            ("insert", TextAutospace::NORMAL),
            ("no-autospace", TextAutospace::NONE),
            ("ideograph-alpha", alpha),
            ("insert ideograph-numeric", numeric),
            ("ideograph-numeric ideograph-alpha", TextAutospace::NORMAL),
        ] {
            assert_eq!(TextAutospace::parse(text), Some(stated), "{text}");
        }
        for text in ["", "none", "normal insert", "ideograph-alpha ideograph-alpha", "punctuation", "replace", "no-autospace insert"] {
            assert_eq!(TextAutospace::parse(text), None, "{text:?}");
        }
    }

    #[test]
    fn a_character_has_an_eighth_of_its_width_beside_a_letter_and_a_digit() {
        assert_eq!(places(&set(&paragraph("中a中"))), [0.0, 11.25, 18.5]);
        let of = |text| opened(text, TextAutospace::NORMAL);
        // Beside letters of any script with their marks, and digits.
        for text in ["中a", "aあ", "中1", "1中", "中é", "中e\u{301}", "中\u{301}a", "中α", "中\u{5E9}", "中\u{AD}a"] {
            assert!((of(text) - 1.25).abs() < 1e-3, "{text:?} {}", of(text));
        }
        // And beside nothing else: a space, a mark, a full-width letter, a
        // Korean one, a box.
        for text in ["中あ", "中 a", "中%", "中.a", "中。a", "「a", "中ａ", "中한", "aa1", "中"] {
            assert_eq!(of(text), 0.0, "{text:?}");
        }
        let boxed = Paragraph { inline_boxes: vec![InlineBox { width: 4.0, height: 4.0, ..InlineBox::default() }], ..paragraph(&format!("中{OBJECT}a")) };
        assert_eq!(set(&boxed).width, 20.0);
        // Each by its own word.
        let alpha = TextAutospace { ideograph_numeric: false, ..TextAutospace::NORMAL };
        assert_eq!((opened("a中1", alpha), opened("中1", alpha)), (1.25, 0.0));
        assert_eq!(opened("a中1", TextAutospace::NORMAL), 2.5);
    }

    #[test]
    fn a_line_that_ends_between_two_has_none_and_what_fits_is_counted_with_it() {
        for wrap in [Wrap::Wrap, Wrap::Pretty] {
            let own = |text: &str, width| Paragraph { width: Some(width), wrap, ..paragraph(text) };
            let layout = set(&own("中中aa", 22.0));
            assert_eq!(layout.lines.iter().map(|line| line.width).collect::<Vec<_>>(), [20.0, 12.0], "{wrap:?}");
            // Thirty-two and what is between.
            assert_eq!(set(&own("中中aa", 33.0)).lines.len(), 2, "{wrap:?}");
            assert_eq!(set(&own("中中aa", 33.3)).lines.len(), 1, "{wrap:?}");
        }
        let end = Paragraph { width: Some(40.0), align: Align::End, ..paragraph("中a") };
        assert_eq!(set(&end).lines[0].left, 40.0 - 17.25);
        // A justified line opens beside it.
        let justified = Paragraph { width: Some(20.0), align: Align::Justify, ..paragraph("中a中") };
        assert_eq!(places(&set(&justified)), [0.0, 14.0, 0.0]);
        let flowed = paragraph("中中aa").layout_in(&mut fonts(), &mut Block { width: 33.0, height: None });
        assert_eq!(flowed.lines.len(), 2);
    }

    #[test]
    fn what_is_between_two_is_as_the_text_that_holds_both_says() {
        let span = |range, text_autospace, text_autospace_size| Span {
            range,
            style: Partial { text_autospace, text_autospace_size, ..Partial::default() },
        };
        let width = |spans| set(&Paragraph { spans, ..paragraph("中a中") }).width;
        // A span over one of the two says nothing of what is between them.
        assert_eq!(width(vec![span(0..3, Some(TextAutospace::NONE), None)]), 28.5);
        assert_eq!(width(vec![span(0..4, Some(TextAutospace::NONE), None)]), 27.25);
        assert_eq!(width(vec![span(0..4, None, Some(0.25))]), 29.75);
        let mut own = paragraph("中a");
        own.style.text_autospace_size = 0.5;
        assert_eq!(set(&own).width, 21.0);
        // By the size of the character's type, not the letter's.
        let small = Span { range: 3..4, style: Partial { size: Some(5.0), ..Partial::default() } };
        assert_eq!(set(&Paragraph { spans: vec![small], ..paragraph("中a") }).width, 14.25);
    }

    #[test]
    fn it_is_given_where_two_stand_side_by_side_and_not_where_they_are_written_so() {
        // Two Hebrew letters stand the later at the left.
        let text = "中\u{5D0}\u{5D1}中";
        let layout = set(&paragraph(text));
        let at = |byte: usize| layout.glyphs().into_iter().find(|glyph| glyph.text == byte).unwrap();
        let (first, later, earlier, last) = (at(0), at(5), at(3), at(7));
        assert!((later.x - (first.x + 10.0) - 1.25).abs() < 0.01, "{first:?} {later:?}");
        assert!((last.x - (earlier.x + earlier.advance) - 1.25).abs() < 0.01, "{earlier:?} {last:?}");
        assert!((layout.width - last.x - 10.0).abs() < 0.01);
    }

    #[test]
    fn letters_that_lie_in_a_column_have_it_and_those_that_stand_there_do_not() {
        let column = |change: &dyn Fn(&mut Style)| {
            let mut own = Paragraph { writing_mode: WritingMode::VerticalRl, ..paragraph("中aa中") };
            change(&mut own.style);
            set(&own).height
        };
        assert_eq!(column(&|_| {}), 34.5);
        assert_eq!(column(&|style| style.text_combine_upright = TextCombineUpright::All), 10.0);
        assert_eq!(column(&|style| style.text_orientation = TextOrientation::Upright), 40.0);
        assert_eq!(column(&|style| style.text_orientation = TextOrientation::Sideways), 34.5);
    }

    #[test]
    fn a_base_holds_the_room_within_it_and_its_annotation_stands_over_it_all() {
        let mut own = paragraph("aa中a");
        own.ruby = vec![Ruby { range: 2..6, text: "aa".into(), style: Partial::default() }];
        let layout = set(&own);
        assert_eq!(layout.width, 30.5);
        // The base is the character, the room and the letter, from 13.25.
        let rect = layout.annotations[0].rect;
        assert!((rect.center().x - (13.25 + 17.25 / 2.0)).abs() < 0.01, "{rect:?}");
    }
}
