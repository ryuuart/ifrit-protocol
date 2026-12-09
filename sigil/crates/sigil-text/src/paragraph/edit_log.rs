//! The log of a paragraph's text edits, which lets anything that keeps
//! ranges into the text (markers, a selection) follow the edits without
//! being told of each.

/// One edit to a paragraph's text, in bytes: at `start`, `removed` bytes
/// were taken out and `inserted` bytes put in their place.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub struct TextEdit {
    /// Where the edit applied.
    pub start: usize,
    /// How many bytes were taken out at `start`.
    pub removed: usize,
    /// How many bytes were put in at `start`.
    pub inserted: usize,
}

/// How many edits the log holds before it forgets its older half. A
/// follower can always reach back half as many.
const CAPACITY: usize = 256;

/// The edits since the log's base, one a revision.
#[derive(Clone, Debug, Default)]
pub(super) struct EditLog {
    edits: Vec<TextEdit>,
    /// The revision before the oldest edit kept.
    base: u64,
}

impl EditLog {
    /// The revision after the newest edit: the number of edits ever made.
    pub(super) fn revision(&self) -> u64 {
        self.base + self.edits.len() as u64
    }

    /// Records an edit as the next revision. A full log forgets its older
    /// half at once, so forgetting costs nothing on most edits.
    pub(super) fn record(&mut self, edit: TextEdit) {
        if self.edits.len() >= CAPACITY {
            self.edits.drain(..CAPACITY / 2);
            self.base += (CAPACITY / 2) as u64;
        }
        self.edits.push(edit);
    }

    /// The edits made after `revision`, oldest first; `None` when the log
    /// no longer reaches back that far, or `revision` is still to come.
    pub(super) fn since(&self, revision: u64) -> Option<&[TextEdit]> {
        if revision > self.revision() || revision < self.base {
            return None;
        }
        Some(&self.edits[(revision - self.base) as usize..])
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_log_reaches_back_at_least_half_its_capacity() {
        let mut log = EditLog::default();
        for start in 0..CAPACITY {
            log.record(TextEdit {
                start,
                ..TextEdit::default()
            });
        }
        assert_eq!(log.since(0).map(<[TextEdit]>::len), Some(CAPACITY));
        assert_eq!(log.since(CAPACITY as u64), Some(&[][..]));
        assert_eq!(log.since(CAPACITY as u64 + 1), None, "a revision still to come");

        // One more forgets the older half at once.
        log.record(TextEdit::default());
        assert_eq!(log.revision(), CAPACITY as u64 + 1);
        assert_eq!(log.since(0), None);
        assert_eq!(log.since(CAPACITY as u64 / 2 - 1), None);
        let kept = log.since(CAPACITY as u64 / 2).unwrap();
        assert_eq!(kept.len(), CAPACITY / 2 + 1);
        assert_eq!(kept[0].start, CAPACITY / 2, "oldest first");
    }
}
