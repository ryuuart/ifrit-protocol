//! What an engine hands back through a [`Reply`]: text and node lists,
//! copied out of the engine's memory while the call lasts.

use std::ffi::c_void;
use std::panic::{AssertUnwindSafe, catch_unwind};

use sigil_core::Error;
use sigil_page_interface::{Bytes, Reply};

use crate::crossing;

/// What one engine call answered.
#[derive(Debug, Default)]
pub(crate) struct Answer {
    /// The text it gave: the value asked for, or the reason it failed.
    pub(crate) text: Option<String>,
    /// The nodes it gave.
    pub(crate) nodes: Vec<u64>,
    /// The first failure of this side's own reply functions.
    pub(crate) failure: Option<Error>,
}

impl Answer {
    /// The reply that writes into this answer. It points at `self`, so it
    /// is handed to one call while `self` stays where it is.
    pub(crate) fn reply(&mut self) -> Reply {
        Reply {
            context: (self as *mut Self).cast::<c_void>(),
            text,
            nodes,
        }
    }

    fn take(context: *mut c_void, work: impl FnOnce(&mut Self) -> Result<(), Error>) {
        // SAFETY: the reply rule that its functions are called only during
        // the call the reply was handed to, on that call's thread: the
        // context is the `Answer` `reply` was made from, alive and borrowed
        // by nothing else until that call returns.
        let answer = unsafe { &mut *context.cast::<Self>() };
        if answer.failure.is_some() {
            return;
        }
        let outcome = catch_unwind(AssertUnwindSafe(|| work(answer)));
        if let Err(error) = outcome.unwrap_or_else(|panic| Err(crossing::from_panic(&*panic))) {
            answer.failure = Some(error);
        }
    }
}

unsafe extern "C" fn text(context: *mut c_void, text: Bytes) {
    Answer::take(context, |answer| {
        // SAFETY: the rule that a pointer paired with a length is never
        // null, and that the bytes are borrowed for this call.
        let bytes = unsafe { crossing::bytes(text) };
        let text = std::str::from_utf8(bytes)
            .map_err(|_| Error::new("the page engine answered with text that is not UTF-8"))?;
        answer.text = Some(text.to_owned());
        Ok(())
    });
}

unsafe extern "C" fn nodes(context: *mut c_void, nodes: *const u64, length: usize) {
    Answer::take(context, |answer| {
        // SAFETY: the reply's own rule for `nodes`: `length` numbers,
        // borrowed for this call and never null.
        let nodes = unsafe { std::slice::from_raw_parts(nodes, length) };
        answer.nodes.extend_from_slice(nodes);
        Ok(())
    });
}
