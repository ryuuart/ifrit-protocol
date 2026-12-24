//! A text that is set again pays for its layout and for nothing it does not
//! ask for.

#![allow(unsafe_code)]

use std::alloc::{GlobalAlloc, Layout as Block, System};
use std::cell::Cell;

use sigil_text::{Align, Fonts, Paragraph, ShapedParagraph, Style, TextJustify};

thread_local! {
    static TAKEN: Cell<usize> = const { Cell::new(0) };
}

/// The system's allocator, counting what each thread takes from it. A list that
/// grows is still the one it was.
struct Counting;

// SAFETY: every call is handed on to the system's allocator as it is, and the
// count is a cell of the thread's own that needs no allocation.
unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, block: Block) -> *mut u8 {
        TAKEN.with(|taken| taken.set(taken.get() + 1));
        // SAFETY: the caller keeps to what `alloc` asks.
        unsafe { System.alloc(block) }
    }

    unsafe fn dealloc(&self, at: *mut u8, block: Block) {
        // SAFETY: the caller keeps to what `dealloc` asks.
        unsafe { System.dealloc(at, block) }
    }

    unsafe fn realloc(&self, at: *mut u8, block: Block, size: usize) -> *mut u8 {
        // SAFETY: the caller keeps to what `realloc` asks.
        unsafe { System.realloc(at, block, size) }
    }
}

#[global_allocator]
static COUNTING: Counting = Counting;

/// How many times `work` allocates.
fn taken<R>(work: impl FnOnce() -> R) -> usize {
    let before = TAKEN.with(Cell::get);
    let made = work();
    let after = TAKEN.with(Cell::get);
    drop(made);
    after - before
}

#[test]
fn a_plain_label_held_is_set_with_no_more_than_its_layout_takes() {
    let mut fonts = Fonts::new();
    let style = Style { family: "Sigil Instrument Sans".into(), ..Style::default() };
    assert!(fonts.has(&style.family), "the font '{}' is not installed: run `python assets/fonts/install.py`", style.family);
    for text_justify in [TextJustify::Auto, TextJustify::InterCharacter] {
        for align in [Align::Start, Align::Justify] {
            let own = Paragraph { align, text_justify, ..Paragraph::new("Label 42", style.clone()) };
            let mut held = ShapedParagraph::new(own);
            for width in [None, Some(200.0)] {
                let layout = held.layout(width, &mut fonts);
                assert_eq!((layout.lines.len(), layout.runs.len()), (1, 1));
                let parts = taken(|| layout.clone());
                let again = taken(|| held.layout(width, &mut fonts));
                // Besides those, the list the glyphs of a run are read into.
                assert!(again <= parts + 1, "{again} allocations for a layout of {parts} parts, {align:?} {text_justify:?} {width:?}");
            }
        }
    }
}
