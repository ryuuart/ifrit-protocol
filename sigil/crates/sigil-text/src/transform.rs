//! Text set in other letters than it is written in: in capitals or small
//! letters, and in characters as wide as a Han character.
//!
//! Which letter is another's capital is told by the language, and now and then
//! by the letters beside it, so a word is put in other letters whole, and only
//! then is it worked out which of them stands for which of the author's.

use std::borrow::Cow;
use std::ops::Range;

use icu_casemap::options::{LeadingAdjustment, TitlecaseOptions, TrailingCase};
use icu_casemap::{CaseMapper, TitlecaseMapper};
use icu_locale_core::LanguageIdentifier;
use icu_properties::CodePointMapData;
use icu_properties::props::{GeneralCategory, GeneralCategoryGroup};

use crate::rewriting::Written;
use crate::settings::stretches;
use crate::variants::once;
use crate::{Paragraph, Partial, unicode};

/// What letters a text is set in. The names are those of the values of the CSS
/// `text-transform` property, one of the case and either of the others beside
/// it, which are done in this order.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub struct TextTransform {
    pub case: TextCase,
    /// Each character that has a form as wide as a Han character is set in it,
    /// a space too, so that Latin stands among Han characters as they do.
    pub full_width: bool,
    /// Each small kana is set as the whole one, which stays legible in small
    /// type.
    pub full_size_kana: bool,
}

impl TextTransform {
    pub const NONE: Self = Self { case: TextCase::None, full_width: false, full_size_kana: false };
    pub const CAPITALIZE: Self = Self { case: TextCase::Capitalize, ..Self::NONE };
    pub const UPPERCASE: Self = Self { case: TextCase::Uppercase, ..Self::NONE };
    pub const LOWERCASE: Self = Self { case: TextCase::Lowercase, ..Self::NONE };

    /// The value CSS writes as `text`: `none`, or at most one of `capitalize`,
    /// `uppercase` and `lowercase` with `full-width` and `full-size-kana`, in any
    /// order. `None` for anything else.
    pub fn parse(text: &str) -> Option<Self> {
        let mut stated = Self::NONE;
        if text.trim() == "none" {
            return Some(stated);
        }
        for word in text.split_whitespace() {
            match word {
                "capitalize" => once(&mut stated.case, TextCase::Capitalize),
                "uppercase" => once(&mut stated.case, TextCase::Uppercase),
                "lowercase" => once(&mut stated.case, TextCase::Lowercase),
                "full-width" => once(&mut stated.full_width, true),
                "full-size-kana" => once(&mut stated.full_size_kana, true),
                _ => None,
            }?;
        }
        (stated != Self::NONE).then_some(stated)
    }
}

/// Which case letters are set in.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum TextCase {
    /// As they are written.
    #[default]
    None,
    /// The first letter of each word as a capital, and the rest as written.
    Capitalize,
    Uppercase,
    Lowercase,
}

impl TextCase {
    /// `word`, or a part of one, in this case by the rules of `language`.
    fn of<'a>(self, word: &'a str, language: &LanguageIdentifier) -> Cow<'a, str> {
        match self {
            Self::None => Cow::Borrowed(word),
            Self::Uppercase => CaseMapper::new().uppercase_to_string(word, language),
            Self::Lowercase => CaseMapper::new().lowercase_to_string(word, language),
            Self::Capitalize => {
                let mut options = TitlecaseOptions::default();
                options.leading_adjustment = Some(LeadingAdjustment::None);
                options.trailing_case = Some(TrailingCase::Unchanged);
                // Marks before the first letter or figure are no part of it.
                let Some(first) = word.find(is_letter_or_number) else {
                    return Cow::Borrowed(word);
                };
                let capital = TitlecaseMapper::new().titlecase_segment_to_string(&word[first..], language, options);
                Cow::Owned([&word[..first], &capital].concat())
            }
        }
    }
}

fn is_letter_or_number(character: char) -> bool {
    let category = CodePointMapData::<GeneralCategory>::new().get(character);
    GeneralCategoryGroup::Letter.contains(category) || GeneralCategoryGroup::Number.contains(category)
}

/// The form of `character` that is as wide as a Han character, where it has
/// one.
fn full_width(character: char) -> char {
    const HALF_KANA: &str = "。「」、・ヲァィゥェォャュョッーアイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワン\u{3099}\u{309A}";
    let moved = |from: char, to: char| char::from_u32(u32::from(character) - u32::from(from) + u32::from(to));
    let wide = match character {
        ' ' => Some('\u{3000}'),
        '!'..='~' => moved('!', '！'),
        '¢' => Some('￠'),
        '£' => Some('￡'),
        '¬' => Some('￢'),
        '¯' => Some('￣'),
        '¦' => Some('￤'),
        '¥' => Some('￥'),
        '₩' => Some('￦'),
        '⦅' => Some('｟'),
        '⦆' => Some('｠'),
        '｡'..='ﾟ' => HALF_KANA.chars().nth(character as usize - '｡' as usize),
        '\u{FFA0}' => Some('\u{3164}'),
        'ﾡ'..='ﾾ' => moved('ﾡ', 'ㄱ'),
        'ￂ'..='ￇ' => moved('ￂ', 'ㅏ'),
        'ￊ'..='ￏ' => moved('ￊ', 'ㅕ'),
        'ￒ'..='ￗ' => moved('ￒ', 'ㅛ'),
        'ￚ'..='ￜ' => moved('ￚ', 'ㅡ'),
        '￨' => Some('│'),
        '￩'..='￬' => moved('￩', '←'),
        '￭' => Some('■'),
        '￮' => Some('○'),
        _ => None,
    };
    wide.unwrap_or(character)
}

/// The kana `character` is a small one of, where it is.
fn full_size_kana(character: char) -> char {
    const SMALL: &str = "ぁぃぅぇぉっゃゅょゎゕゖ\u{1B132}\u{1B150}\u{1B151}\u{1B152}\
                         ァィゥェォッャュョヮヵヶ\u{1B155}ㇰㇱㇲㇳㇴㇵㇶㇷㇸㇹㇺㇻㇼㇽㇾㇿ\u{1B164}\u{1B165}\u{1B166}\u{1B167}\
                         ｧｨｩｪｫｬｭｮｯ";
    const WHOLE: &str = "あいうえおつやゆよわかけこゐゑを\
                         アイウエオツヤユヨワカケコクシストヌハヒフヘホムラリルレロヰヱヲン\
                         ｱｲｳｴｵﾔﾕﾖﾂ";
    // Every other script is before the kana.
    if character < 'ぁ' {
        return character;
    }
    SMALL.chars().zip(WHOLE.chars()).find(|(small, _)| *small == character).map_or(character, |(_, whole)| whole)
}

/// The words of `text` that are told apart when their first letters are made
/// capitals: those of Unicode, parted besides at a full stop and a colon
/// between letters, as in browsers.
fn words(text: &str) -> impl Iterator<Item = Range<usize>> + '_ {
    unicode::words(text).flat_map(move |word| {
        let mut from = word.start;
        let stops = text[word.clone()].match_indices(['.', ':']);
        let mut ends: Vec<usize> = stops.map(|(at, _)| word.start + at + 1).filter(|end| *end < word.end).collect();
        ends.push(word.end);
        ends.into_iter().map(move |end| std::mem::replace(&mut from, end)..end)
    })
}

/// Which bytes of `set` stand for which of `word`, which it was made of, in
/// order: a character for a character wherever that can be told, `alone`
/// saying what one by itself is made into.
fn aligned(word: &str, set: &str, alone: impl Fn(&str) -> String) -> Vec<(Range<usize>, Range<usize>)> {
    let starts = |text: &str| -> Vec<usize> { text.char_indices().map(|(at, _)| at).chain([text.len()]).collect() };
    // 1. What is the same at either end stands for itself.
    let mut head: usize = word.chars().zip(set.chars()).take_while(|(a, b)| a == b).map(|(a, _)| a.len_utf8()).sum();
    let ends = word[head..].chars().rev().zip(set[head..].chars().rev());
    let mut tail: usize = ends.take_while(|(a, b)| a == b).map(|(a, _)| a.len_utf8()).sum();
    if head + tail == word.len() && head + tail < set.len() {
        (head, tail) = (0, 0);
    }
    let (own, here) = (head..word.len() - tail, head..set.len() - tail);
    // 2. In between, what each character comes to by itself, if that is what
    //    they come to together; or as many characters, or clusters, in order.
    let (written, made) = (&word[own.clone()], &set[here.clone()]);
    let apart: Vec<String> = written.chars().map(|character| alone(character.encode_utf8(&mut [0; 4]))).collect();
    let clusters = |text: &str| -> Vec<usize> { unicode::grapheme_boundaries(text).collect() };
    let (from, to) = if apart.concat() == made {
        let ends = apart.iter().scan(0, |end, made| {
            *end += made.len();
            Some(*end)
        });
        (starts(written), [0].into_iter().chain(ends).collect())
    } else if starts(written).len() == starts(made).len() {
        (starts(written), starts(made))
    } else if clusters(written).len() == clusters(made).len() {
        (clusters(written), clusters(made))
    } else {
        (vec![0, written.len()], vec![0, made.len()])
    };
    let between = from.windows(2).zip(to.windows(2)).map(|(from, to)| {
        (own.start + from[0]..own.start + from[1], here.start + to[0]..here.start + to[1])
    });
    let same = |own: usize, here: usize, text: &str| {
        let starts = starts(text);
        (1..starts.len()).map(move |next| {
            let bytes = starts[next - 1]..starts[next];
            (own + bytes.start..own + bytes.end, here + bytes.start..here + bytes.end)
        })
    };
    same(0, 0, &word[..head]).chain(between).chain(same(own.end, here.end, &word[own.end..])).collect()
}

impl Paragraph {
    /// Whether any of the text is set in other letters than its own.
    pub(crate) fn transforms(&self) -> bool {
        let states = |transform: TextTransform| transform != TextTransform::NONE;
        states(self.style.text_transform) || self.spans.iter().any(|span| span.style.text_transform.is_some_and(states))
    }

    /// `written`, every character of which stands for one of the author's, in
    /// the letters the style of each has it set in.
    pub(crate) fn transformed(&self, written: &Written) -> Written {
        type Stated<'a> = (TextTransform, &'a str);
        let whole: Stated = (self.style.text_transform, &self.style.lang);
        let stated = stretches(
            &self.spans,
            self.text.len(),
            whole,
            |partial| partial.text_transform.is_some() || partial.lang.is_some(),
            |stated: &mut Stated, _, partial: &Partial| {
                stated.0 = partial.text_transform.unwrap_or(stated.0);
                stated.1 = partial.lang.as_deref().unwrap_or(stated.1);
            },
        );
        let stated_at = |byte: usize| {
            let next = stated.partition_point(|(range, _)| range.end <= byte);
            stated.get(next).filter(|(range, _)| range.contains(&byte)).map_or(whole, |(_, stated)| *stated)
        };
        let text = written.text();
        let own = |at: usize| written.authored(at, self.text.len());
        let mut set = Written::default();
        for word in words(text) {
            // The word as each style in it has it, of which the letters in that
            // style are taken.
            let mut from = word.start;
            while from < word.end {
                let asked = stated_at(own(from));
                let same = text[from..word.end].char_indices().find(|(at, _)| stated_at(own(from + at)) != asked);
                let to = same.map_or(word.end, |(at, _)| from + at);
                let (transform, lang) = asked;
                let language = LanguageIdentifier::try_from_locale_bytes(lang.as_bytes()).unwrap_or(LanguageIdentifier::UNKNOWN);
                let made = transform.case.of(&text[word.clone()], &language);
                for (bytes, made_of) in aligned(&text[word.clone()], &made, |one| transform.case.of(one, &language).into_owned()) {
                    let bytes = word.start + bytes.start..word.start + bytes.end;
                    if !(from..to).contains(&bytes.start) {
                        continue;
                    }
                    let last = text[bytes.clone()].chars().next_back().map_or(0, char::len_utf8);
                    let stands_for = own(bytes.start)..own(bytes.end - last) + last;
                    let wide = |character| if transform.full_width { full_width(character) } else { character };
                    let kana = |character| if transform.full_size_kana { full_size_kana(character) } else { character };
                    set.stand(&made[made_of].chars().map(wide).map(kana).collect::<String>(), stands_for);
                }
                from = to;
            }
        }
        set
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testing::{SANS, fonts};
    use crate::{FontVariantEmoji, Layout, ShapedParagraph, Span, Style, TextWrapMode, WhiteSpaceCollapse, WordBreak};

    fn paragraph(text: &str, lang: &str, text_transform: TextTransform) -> Paragraph {
        Paragraph::new(text, Style { family: SANS.into(), size: 10.0, lang: lang.into(), text_transform, ..Style::default() })
    }

    /// The text as it is set.
    fn written(paragraph: &Paragraph) -> String {
        paragraph.rewritten().map_or(paragraph.text.clone(), |own| own.paragraph.text)
    }

    /// Where each glyph is of the text, and how far along its line.
    fn glyphs(layout: &Layout) -> Vec<(usize, f32)> {
        layout.glyphs().iter().map(|glyph| (glyph.text, glyph.x)).collect()
    }

    #[test]
    fn a_value_is_read_as_css_writes_it() {
        let wide_capitals = TextTransform { full_width: true, ..TextTransform::UPPERCASE };
        assert_eq!(TextTransform::parse("full-width uppercase"), Some(wide_capitals));
        assert_eq!(TextTransform::parse("none"), Some(TextTransform::NONE));
        for wrong in ["", "none uppercase", "uppercase lowercase", "full-width full-width", "small"] {
            assert_eq!(TextTransform::parse(wrong), None, "{wrong}");
        }
    }

    #[test]
    fn letters_change_case_by_the_rules_of_the_language() {
        const FULL_WIDTH: TextTransform = TextTransform { full_width: true, ..TextTransform::NONE };
        const FULL_SIZE_KANA: TextTransform = TextTransform { full_size_kana: true, ..TextTransform::NONE };
        let table = [
            (TextTransform::UPPERCASE, "", "istanbul straße ﬁ é", "ISTANBUL STRASSE FI É"),
            (TextTransform::UPPERCASE, "tr", "istanbul ılık", "İSTANBUL ILIK"),
            (TextTransform::UPPERCASE, "el", "άνθρωπος Μαΐου ή άυλος", "ΑΝΘΡΩΠΟΣ ΜΑΪΟΥ Ή ΑΫΛΟΣ"),
            (TextTransform::UPPERCASE, "", "άυλος", "ΆΥΛΟΣ"),
            (TextTransform::LOWERCASE, "", "ΟΔΟΣ ΟΔΟΣ-ΟΔΟΣ İI", "οδος οδος-οδος i\u{307}i"),
            (TextTransform::LOWERCASE, "tr", "İI Iı", "iı ıı"),
            (TextTransform::LOWERCASE, "lt", "Ì J\u{301}", "i\u{307}\u{300} j\u{307}\u{301}"),
            // The first letter of a word, where marks before it are none and a
            // figure is one.
            (TextTransform::CAPITALIZE, "", "well-known foo_bar _foo don't 3d 'hello' (foo) $foo", "Well-Known Foo_bar _Foo Don't 3d 'Hello' (Foo) $Foo"),
            (TextTransform::CAPITALIZE, "", "a.m. foo.bar foo:bar", "A.M. Foo.Bar Foo:Bar"),
            (TextTransform::CAPITALIZE, "", "hELLO ßa ﬁne ǆep 中a a中b a\u{AD}b", "HELLO Ssa Fine ǅep 中A A中B A\u{AD}b"),
            (TextTransform::CAPITALIZE, "nl", "ijsland van ijs", "IJsland Van IJs"),
            (TextTransform::CAPITALIZE, "", "ijsland", "Ijsland"),
            (FULL_WIDTH, "", "aB 1é!¥", "ａＢ　１é！￥"),
            (FULL_WIDTH, "", "ﾊﾟｶ｡ﾡￜ￩", "ハ\u{309A}カ。ㄱㅣ←"),
            (FULL_SIZE_KANA, "", "ぁっァッㇰヶｧｯa", "あつアツクケｱﾂa"),
            (TextTransform { full_width: true, full_size_kana: true, ..TextTransform::UPPERCASE }, "", "aｧ", "Ａア"),
        ];
        for (transform, lang, text, set) in table {
            assert_eq!(written(&paragraph(text, lang, transform)), set, "{transform:?} {lang}");
        }
        for text in ["", " ", "a", "中"] {
            assert!(paragraph(text, "tr", TextTransform::NONE).rewritten().is_none());
        }
    }

    #[test]
    fn a_layout_of_it_speaks_of_the_text_as_it_was_written() {
        // The sharp s is one letter of two bytes, and two capitals.
        let own = Paragraph { width: Some(30.0), ..paragraph("aßb cd", "de", TextTransform::UPPERCASE) };
        let mut fonts = fonts();
        let layout = own.layout(&mut fonts);
        assert_eq!(glyphs(&layout), [(0, 0.0), (1, 6.0), (1, 12.0), (3, 18.0), (4, 24.0), (5, 0.0), (6, 6.0)]);
        assert_eq!(layout.lines.iter().map(|line| line.text.clone()).collect::<Vec<_>>(), [0..5, 5..7]);
        assert_eq!((layout.clusters(), layout.words(), layout.width), (6, 2, 24.0));
        // The letters are capitals, seven tenths of the size tall.
        let tall = |layout: &Layout| {
            use sigil_picture::kurbo::Shape;
            layout.outline().bounding_box().height()
        };
        assert!((tall(&Paragraph { width: None, ..own.clone() }.layout(&mut fonts)) - 7.0).abs() < 0.01);
        // However it is held, and measured.
        let mut held = ShapedParagraph::new(own.clone());
        assert_eq!(held.measure(Some(30.0), &mut fonts), Some((layout.width, layout.height)));
        assert_eq!(held.layout(Some(30.0), &mut fonts), layout);
        assert_eq!(held.paragraph().text, "aßb cd");
        // Text cut short starts again at a letter of the author's.
        let mut cut = Paragraph { max_lines: Some(1), width: Some(12.0), ..own };
        cut.style.word_break = WordBreak::BreakAll;
        assert_eq!(cut.layout(&mut fonts).overflow, Some(1));
        // What is transformed shapes as the same text written so.
        assert_eq!(
            paragraph("ffi", "", TextTransform::UPPERCASE).layout(&mut fonts).glyphs(),
            paragraph("FFI", "", TextTransform::NONE).layout(&mut fonts).glyphs()
        );
    }

    #[test]
    fn its_clusters_and_words_are_those_of_the_text_as_written_however_it_is_set() {
        use crate::{Align, InitialLetter, TextJustify};
        // Two capitals of one letter, a space that is left out, and one of two
        // characters that part no word.
        let mut own = Paragraph { width: Some(70.0), ..paragraph("aße  中\n中 ßa", "", TextTransform::UPPERCASE) };
        own.style.family = crate::testing::HAN_THEN_SANS.into();
        own.style.white_space_collapse = WhiteSpaceCollapse::Collapse;
        let units = |layout: &Layout| -> Vec<(usize, usize, usize)> {
            layout.glyphs().iter().map(|glyph| (glyph.text, glyph.cluster, glyph.word)).collect()
        };
        let mut fonts = fonts();
        let plain = own.layout(&mut fonts);
        assert_eq!((plain.clusters(), plain.words()), (9, 4));
        assert_eq!(units(&plain)[..5], [(0, 0, 0), (1, 1, 0), (1, 1, 0), (3, 2, 0), (4, 3, 0)]);
        // Both are asked for as a line is justified between its letters.
        let opened = Paragraph {
            align: Align::Justify,
            text_align_last: Some(Align::Justify),
            text_justify: TextJustify::InterCharacter,
            ..own.clone()
        };
        let opened = opened.layout(&mut fonts);
        assert_eq!((units(&opened), opened.clusters(), opened.words()), (units(&plain), 9, 4));
        assert!(opened.width > plain.width);
        // And as lines are left out, of which they are counted still.
        let short = Paragraph { width: Some(30.0), max_lines: Some(1), ..own.clone() }.layout(&mut fonts);
        assert_eq!((units(&short)[..4].to_vec(), short.clusters(), short.words()), (units(&plain)[..4].to_vec(), 9, 4));
        // The ellipsis is of the word it ends, each of its stops one more.
        let ended = Paragraph { width: Some(40.0), max_lines: Some(1), ellipsis: Some("...".into()), ..own.clone() }.layout(&mut fonts);
        assert_eq!(units(&ended), [(0, 0, 0), (1, 1, 0), (1, 1, 0), (3, 2, 0), (4, 3, 0), (4, 4, 0), (4, 5, 0)]);
        assert_eq!((ended.clusters(), ended.words()), (6, 1));
        // An initial is of the text with all the rest.
        let initial = Span { range: 0..1, style: Partial { initial_letter: Some(InitialLetter::new(2.0)), ..Partial::default() } };
        for max_lines in [None, Some(1)] {
            let layout = Paragraph { spans: vec![initial.clone()], max_lines, ..own.clone() }.layout(&mut fonts);
            assert_eq!(units(&layout)[..4], units(&plain)[..4], "{max_lines:?}");
            assert_eq!((layout.clusters(), layout.words()), (9, 4), "{max_lines:?}");
        }
    }

    #[test]
    fn a_line_that_ends_within_a_letter_set_as_two_holds_that_letter_and_so_does_the_next() {
        let mut own = Paragraph { width: Some(8.0), ..paragraph("ßa", "", TextTransform::UPPERCASE) };
        own.style.word_break = WordBreak::BreakAll;
        let layout = own.layout(&mut fonts());
        assert_eq!(layout.lines.iter().map(|line| line.text.clone()).collect::<Vec<_>>(), [0..2, 0..2, 2..3]);
        for run in &layout.runs {
            assert!(run.text.iter().all(|byte| layout.lines[run.line].text.contains(byte)), "{run:?}");
        }
        // Where a line ends before a letter it does not hold it.
        let layout = Paragraph { width: Some(14.0), ..own }.layout(&mut fonts());
        assert_eq!(layout.lines.iter().map(|line| line.text.clone()).collect::<Vec<_>>(), [0..2, 2..3]);
    }

    #[test]
    fn a_span_lands_on_its_letters_and_may_have_others_of_its_own() {
        let big = |range| Span { range, style: Partial { size: Some(20.0), ..Partial::default() } };
        let sizes = |own: &Paragraph| -> Vec<(f32, Vec<usize>)> {
            own.layout(&mut fonts()).runs.iter().map(|run| (run.glyphs.size, run.text.clone())).collect()
        };
        // Over the sharp s alone, and over what follows it.
        let own = |spans| Paragraph { spans, ..paragraph("aßb", "de", TextTransform::UPPERCASE) };
        assert_eq!(sizes(&own(vec![big(1..3)])), [(10.0, vec![0]), (20.0, vec![1, 1]), (10.0, vec![3])]);
        assert_eq!(sizes(&own(vec![big(3..4)])), [(10.0, vec![0, 1, 1]), (20.0, vec![3])]);
        // A mark over a letter stays with it.
        let marked = Paragraph { spans: vec![big(0..3)], ..paragraph("e\u{301}a", "", TextTransform::UPPERCASE) };
        assert_eq!(marked.rewritten().unwrap().paragraph.spans[0].range, 0..3);
        // One of its own is laid over the text's, and which letter of a word
        // is first or last does not go by where a span ends.
        let own = |text: &str, whole, spans: &[(Range<usize>, TextTransform)]| {
            let spans = spans.iter().map(|(range, transform)| Span {
                range: range.clone(),
                style: Partial { text_transform: Some(*transform), ..Partial::default() },
            });
            written(&Paragraph { spans: spans.collect(), ..paragraph(text, "", whole) })
        };
        assert_eq!(own("one two", TextTransform::UPPERCASE, &[(4..7, TextTransform::NONE)]), "ONE two");
        assert_eq!(own("hello world", TextTransform::NONE, &[(1..11, TextTransform::CAPITALIZE)]), "hello World");
        assert_eq!(own("ΟΣΑ", TextTransform::LOWERCASE, &[(0..4, TextTransform::LOWERCASE)]), "οσα");
        assert_eq!(own("xyz", TextTransform::CAPITALIZE, &[(0..1, TextTransform::NONE)]), "xyz");
        // The language is one of its own as well.
        let mut turkish = paragraph("i i", "", TextTransform::UPPERCASE);
        turkish.spans = vec![Span { range: 2..3, style: Partial { lang: Some("tr".into()), ..Partial::default() } }];
        assert_eq!(written(&turkish), "I İ");
    }

    #[test]
    fn it_goes_with_the_other_ways_a_text_is_set_otherwise_than_written() {
        // A space made as wide as a character is one, however many it was.
        let mut own = paragraph("  a  b ❤ß ", "", TextTransform { full_width: true, ..TextTransform::UPPERCASE });
        own.style.white_space_collapse = WhiteSpaceCollapse::Collapse;
        own.style.font_variant_emoji = FontVariantEmoji::Text;
        assert_eq!(written(&own), "Ａ　Ｂ　❤\u{FE0E}ＳＳ");
        let mut bytes: Vec<usize> = own.layout(&mut fonts()).glyphs().iter().map(|glyph| glyph.text).collect();
        bytes.dedup();
        assert_eq!(bytes, [2, 3, 5, 6, 7, 10]);
        // And with a way of wrapping, which reads the text as it is set.
        let mut own = Paragraph { width: Some(6.0), ..paragraph("straße", "", TextTransform::UPPERCASE) };
        own.style.text_wrap_mode = TextWrapMode::Nowrap;
        assert_eq!(own.layout(&mut fonts()).width, 42.0);
    }

    #[test]
    fn a_letter_made_of_another_stands_for_it_wherever_that_can_be_told() {
        let pairs = |word: &str, set: &str| -> Vec<(usize, usize)> {
            let alone = |one: &str| one.to_uppercase();
            aligned(word, set, alone).iter().map(|(own, here)| (own.start, here.start)).collect()
        };
        assert_eq!(pairs("ßs", "SSS"), [(0, 0), (2, 2)]);
        assert_eq!(pairs("aßß", "ASSSS"), [(0, 0), (1, 1), (3, 3)]);
        // As many characters, though none alone is what it is here.
        assert_eq!(pairs("abc", "xyz"), [(0, 0), (1, 1), (2, 2)]);
        // As many clusters.
        assert_eq!(pairs("ab", "xy\u{301}"), [(0, 0), (1, 1)]);
        // And neither.
        assert_eq!(pairs("ab", "xyz"), [(0, 0)]);
        assert_eq!(pairs("ab", "abc"), [(0, 0)]);
        assert_eq!(pairs("", ""), []);
    }
}
