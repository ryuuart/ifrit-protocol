//! How a failure or a panic becomes a reason, and how a page that panicked
//! refuses everything after.

use std::any::Any;
use std::panic::{AssertUnwindSafe, catch_unwind};

/// Runs `body`, turning a panic into a failure with a reason.
pub(crate) fn catching<R>(body: impl FnOnce() -> Result<R, String>) -> Result<R, String> {
    catch_unwind(AssertUnwindSafe(body)).unwrap_or_else(|payload| Err(panicked(payload.as_ref())))
}

/// A value whose use panicked once is never used again: every later use
/// fails with the reason the first panic gave.
#[derive(Debug)]
pub(crate) struct Guarded<T> {
    value: T,
    failure: Option<String>,
}

impl<T> Guarded<T> {
    pub(crate) fn new(value: T) -> Self {
        Self {
            value,
            failure: None,
        }
    }

    /// Runs `body` on the value, unless an earlier use panicked.
    ///
    /// A value left part-way through a change by a panic is not trusted
    /// again, so the panic's reason is kept and returned from then on.
    pub(crate) fn run<R>(
        &mut self,
        body: impl FnOnce(&mut T) -> Result<R, String>,
    ) -> Result<R, String> {
        if let Some(failure) = &self.failure {
            return Err(failure.clone());
        }
        let value = &mut self.value;
        match catch_unwind(AssertUnwindSafe(|| body(value))) {
            Ok(outcome) => outcome,
            Err(payload) => {
                let reason = panicked(payload.as_ref());
                self.failure = Some(reason.clone());
                Err(reason)
            }
        }
    }
}

fn panicked(payload: &(dyn Any + Send)) -> String {
    let message = payload
        .downcast_ref::<&str>()
        .map(|message| (*message).to_owned())
        .or_else(|| payload.downcast_ref::<String>().cloned());
    match message {
        Some(message) => format!("the page engine panicked: {message}"),
        None => "the page engine panicked".to_owned(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_value_that_panicked_refuses_what_follows_with_the_first_reason() {
        let mut guarded = Guarded::new(0);
        let first = guarded.run(|_| -> Result<(), String> { panic!("the layout broke") });
        assert_eq!(
            first,
            Err("the page engine panicked: the layout broke".to_owned())
        );
        let mut reached = false;
        let later = guarded.run(|value| {
            reached = true;
            *value += 1;
            Ok(*value)
        });
        assert_eq!(
            later,
            Err("the page engine panicked: the layout broke".to_owned())
        );
        assert!(!reached);

        let caught = catching(|| -> Result<(), String> { panic!("{} faces", 2) });
        assert_eq!(caught, Err("the page engine panicked: 2 faces".to_owned()));
    }
}
