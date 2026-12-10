//! Analysis: a paragraph's text cut into words, from the text and its
//! settings alone. No font is touched.

use crate::paragraph::opportunities::{self, trailing_space_start};
use crate::paragraph::{Paragraph, Word};
use crate::unicode::{OBJECT_REPLACEMENT, SOFT_HYPHEN, TAB, is_full_width, levels, script_runs};

impl Paragraph {
    /// Cuts the text into words, if an edit left the words stale; otherwise
    /// does nothing.
    ///
    /// Analysis reads the text and the settings and nothing else, so it
    /// takes no fonts. It forgets every shaped word; shaping, through the
    /// collection's cache, is what makes analysing a whole text again after
    /// a small edit cheap.
    ///
    /// 1. to 4. The places a line may break, filtered by the settings (soft
    ///    hyphens, kinsoku, pattern hyphenation).
    /// 5. The runs of one script, which shaping cuts segments at.
    /// 6. The bidirectional levels, one for the whole text when it needs no
    ///    reordering.
    /// 7. The words: one between each two places that survive, with what
    ///    each says of itself.
    pub fn analyse(&mut self) {
        if !self.analysis.stale {
            return;
        }
        let analysis = &mut self.analysis;
        analysis.stale = false;
        analysis.words.clear();
        self.shaping.restart();
        let text = self.text.as_str();

        // 1. to 4. The places a line may break.
        opportunities::find(
            text,
            &self.spans,
            &self.settings,
            &mut analysis.opportunities,
            &mut analysis.merged,
        );

        // 5. Script runs.
        analysis.scripts.clear();
        analysis.scripts.extend(script_runs(text));

        // 6. Bidirectional levels.
        analysis.levels = levels(text, self.settings.base_direction);

        if text.is_empty() {
            return;
        }

        // 7. The words.
        let mut placeholders_seen = 0;
        let mut start = 0;
        for place in &analysis.opportunities {
            let boundary = place.offset;
            if boundary <= start {
                continue;
            }

            // 7a. An inline slot is a word of its own with no glyphs. It is
            // usually a segment by itself, but closing punctuation after it
            // joins its segment ("￼."), so slots are peeled off the front.
            while start < boundary
                && text[start..].starts_with(OBJECT_REPLACEMENT)
                && placeholders_seen < self.placeholders.len()
            {
                let end = start + OBJECT_REPLACEMENT.len_utf8();
                analysis.words.push(Word {
                    text: start..end,
                    end,
                    level: analysis.levels.at(start),
                    mandatory_break: false,
                    tab: false,
                    hyphen: false,
                    ideographic: false,
                    placeholder: Some(placeholders_seen),
                });
                placeholders_seen += 1;
                start = end;
            }
            if boundary <= start {
                continue;
            }

            // 7b. The trailing white space, hard breaks included, is split
            // from the content; a typed soft hyphen at the content's end is
            // a place a hyphen is drawn, and is not shaped. A place a
            // hyphenator gave takes no character: the word just ends there.
            let mut content_end = trailing_space_start(text, start, boundary);
            let mut hyphen = place.hyphen;
            if text[start..content_end].ends_with(SOFT_HYPHEN) {
                content_end -= SOFT_HYPHEN.len_utf8();
                hyphen = true;
            }

            // 7c. Whether the glue holds a tab, and whether the content opens
            // in a full-width cell.
            let tab = text[content_end..boundary].contains(TAB);
            let ideographic = text[start..content_end].chars().next().is_some_and(is_full_width);

            analysis.words.push(Word {
                text: start..content_end,
                end: boundary,
                level: analysis.levels.at(start),
                mandatory_break: place.mandatory,
                tab,
                hyphen,
                ideographic,
                placeholder: None,
            });
            start = boundary;
        }
    }

    /// Marks the words as no longer following from the text, forgetting
    /// them and every shaped word, and moves the words revision.
    pub(super) fn mark_stale(&mut self) {
        self.analysis.stale = true;
        self.analysis.words.clear();
        self.shaping.restart();
        self.words_revision += 1;
    }
}
