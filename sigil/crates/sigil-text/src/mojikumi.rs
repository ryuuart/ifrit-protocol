//! Mojikumi: the room between two characters by what kind each is, in the
//! measure of whoever sets the text.

use crate::autospace::Class;
use crate::spacing::{Mark, mark};

/// A kind of character.
#[derive(Clone, Debug, PartialEq, Eq, Hash)]
pub enum CharacterClass {
    /// The Han characters and the kana, and no mark of punctuation among them.
    Ideographs,
    /// The letters of every other script, but those as wide as a Han character.
    Letters,
    /// The digits, but those as wide as a Han character.
    Digits,
    /// The full-width opening brackets and quotes, whose ink is on the later half
    /// of their width.
    Opening,
    /// The full-width closing brackets and quotes and the stops and commas, whose
    /// ink is on the earlier half.
    Closing,
    /// The full-width dots and colons, whose ink is in the middle, and the
    /// ideographic space.
    Middle,
    /// The characters of a text.
    Characters(String),
}

impl CharacterClass {
    /// The kind a table in words names as `text`: `ideographs`, `letters`,
    /// `digits`, `opening`, `closing` or `middle`, and otherwise the characters
    /// of it. `None` for a text with no characters, and for one with two Latin
    /// letters side by side, which is a word and names no kind.
    pub fn parse(text: &str) -> Option<Self> {
        let has_word = || text.as_bytes().windows(2).any(|pair| pair.iter().all(u8::is_ascii_alphabetic));
        Some(match text {
            "ideographs" => Self::Ideographs,
            "letters" => Self::Letters,
            "digits" => Self::Digits,
            "opening" => Self::Opening,
            "closing" => Self::Closing,
            "middle" => Self::Middle,
            "" => return None,
            _ if has_word() => return None,
            characters => Self::Characters(characters.to_owned()),
        })
    }

    fn holds(&self, character: char) -> bool {
        match self {
            Self::Ideographs => Class::of(character) == Class::Ideograph,
            Self::Letters => Class::of(character) == Class::Letter,
            Self::Digits => Class::of(character) == Class::Digit,
            Self::Opening => mark(character) == Some(Mark::Opening),
            Self::Closing => mark(character) == Some(Mark::Closing),
            Self::Middle => mark(character) == Some(Mark::Middle),
            Self::Characters(characters) => characters.contains(character),
        }
    }
}

/// How much room is put between a character of one kind and one of another
/// right after it, or taken from between them. The default says it of none.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Mojikumi {
    pairs: Vec<(CharacterClass, CharacterClass, f32)>,
}

impl Mojikumi {
    /// Each pair of kinds, the one before and the one after, with the room
    /// between them as a ratio of the size of the first, less than zero to bring
    /// them together. Of two that say it of the same characters the later does.
    pub fn new(pairs: impl IntoIterator<Item = (CharacterClass, CharacterClass, f32)>) -> Self {
        Self { pairs: pairs.into_iter().filter(|(.., room)| room.is_finite()).collect() }
    }

    /// Whether it says nothing.
    pub fn is_empty(&self) -> bool {
        self.pairs.is_empty()
    }

    /// What it says of the room between two, if anything.
    pub(crate) fn between(&self, before: char, after: char) -> Option<f32> {
        let holds = |(one, other, _): &&(CharacterClass, CharacterClass, f32)| one.holds(before) && other.holds(after);
        self.pairs.iter().rev().find(holds).map(|(.., room)| *room)
    }

    /// It by the bits of its numbers.
    pub(crate) fn exact(&self) -> impl Iterator<Item = (&CharacterClass, &CharacterClass, u32)> {
        self.pairs.iter().map(|(before, after, room)| (before, after, room.to_bits()))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testing::{HAN_THEN_SANS, fonts};
    use crate::{Block, Layout, Paragraph, Style, WritingMode};

    fn of(characters: &str) -> CharacterClass {
        CharacterClass::Characters(characters.into())
    }

    /// A Han character and a kana are ten wide, and a letter six.
    fn paragraph(text: &str, pairs: &[(CharacterClass, CharacterClass, f32)]) -> Paragraph {
        let style = Style { family: HAN_THEN_SANS.into(), size: 10.0, ..Style::default() };
        Paragraph { mojikumi: Mojikumi::new(pairs.iter().cloned()), ..Paragraph::new(text, style) }
    }

    fn places(layout: &Layout) -> Vec<f32> {
        layout.glyphs().iter().map(|glyph| glyph.x).collect()
    }

    #[test]
    fn a_pair_of_kinds_stands_as_far_apart_as_the_table_says() {
        use CharacterClass::{Digits, Ideographs, Letters};
        let set = |text: &str, pairs: &[_]| {
            let layout = paragraph(text, pairs).layout(&mut fonts());
            (places(&layout), layout.width)
        };
        // Half of an em nearer, and only in that order.
        let near = [(of("中"), of("あ"), -0.5)];
        assert_eq!(set("中あ", &near), (vec![0.0, 5.0], 15.0));
        assert_eq!(set("あ中", &near), (vec![0.0, 10.0], 20.0));
        // It is said in place of the room a Han character has beside a letter,
        // which stands where the table says nothing.
        assert_eq!(set("中a中", &[(Ideographs, Letters, 0.25)]), (vec![0.0, 12.5, 19.75], 29.75));
        assert_eq!(set("中a", &[(Ideographs, Letters, 0.0)]).0, [0.0, 10.0]);
        // The later of two says, and marks and digits have kinds too.
        let stops = [(of("."), Ideographs, 0.5), (Digits, of("."), 0.1), (of("."), of("あ"), 0.2)];
        let moved = |text| {
            let (with, without) = (set(text, &stops).0, set(text, &[]).0);
            with.iter().zip(without).map(|(with, without)| (with - without).round()).collect::<Vec<_>>()
        };
        assert_eq!((moved("1.中"), moved("1.あ")), (vec![0.0, 1.0, 6.0], vec![0.0, 1.0, 3.0]));
    }

    #[test]
    fn a_kind_is_named_by_a_word_and_any_other_text_is_its_characters() {
        let holds = |kind: &str| "中あー「（“、」。・　a1!".chars().filter(|own| CharacterClass::parse(kind).unwrap().holds(*own)).collect::<String>();
        assert_eq!(holds("ideographs"), "中あー");
        assert_eq!([holds("opening"), holds("closing"), holds("middle")], ["「（", "、」。", "・　"]);
        assert_eq!([holds("letters"), holds("digits"), holds("!中")], ["a", "1", "中!"]);
        assert_eq!([holds("a"), holds("a1!"), holds("a中")], ["a", "a1!", "中a"]);
    }

    #[test]
    fn a_word_that_names_no_kind_is_not_its_characters_and_neither_is_nothing() {
        for wrong in ["", "ideograph", "Ideographs", "letter", "letters ", "full-width", "中ab"] {
            assert_eq!(CharacterClass::parse(wrong), None, "{wrong:?}");
        }
    }

    #[test]
    fn two_on_two_lines_have_nothing_between_them_and_what_fits_counts_it() {
        let own = |width, room| Paragraph {
            width: Some(width),
            ..paragraph("中あ中あ", &[(CharacterClass::Ideographs, CharacterClass::Ideographs, room)])
        };
        let starts = |own: Paragraph| {
            let layout = own.layout(&mut fonts());
            let flowed = own.layout_in(&mut fonts(), &mut Block { width: own.width.unwrap(), height: None });
            assert_eq!((&flowed.lines, flowed.glyphs()), (&layout.lines, layout.glyphs()));
            layout.lines.iter().map(|line| (line.text.start, line.width)).collect::<Vec<_>>()
        };
        assert_eq!(starts(own(30.0, 0.0)), [(0, 30.0), (9, 10.0)]);
        assert_eq!(starts(own(30.0, 0.1)), [(0, 21.0), (6, 21.0)]);
        assert_eq!(starts(own(34.0, -0.2)), [(0, 34.0)]);
        // It is down a column as it is along a line.
        let mut column = own(30.0, 0.1);
        column.writing_mode = WritingMode::VerticalRl;
        let layout = column.layout(&mut fonts());
        assert_eq!(layout.lines.iter().map(|line| line.bottom).collect::<Vec<_>>(), [21.0, 21.0]);
        // Another table is another text.
        let mut kept = fonts();
        let widths = [0.1, 0.2, 0.1].map(|room| Paragraph { width: None, ..own(30.0, room) }.layout(&mut kept).width);
        assert_eq!(widths, [43.0, 46.0, 43.0]);
    }
}
