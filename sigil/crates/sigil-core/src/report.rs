use std::collections::HashSet;
use std::sync::{Arc, Mutex, OnceLock};

/// Receives every report: the library that speaks and what it says.
pub type Reporter = Arc<dyn Fn(&str, &str) + Send + Sync>;

struct Door {
    reporter: Option<Reporter>,
    said: HashSet<(String, String)>,
}

fn door() -> &'static Mutex<Door> {
    static DOOR: OnceLock<Mutex<Door>> = OnceLock::new();
    DOOR.get_or_init(|| {
        Mutex::new(Door {
            reporter: None,
            said: HashSet::new(),
        })
    })
}

/// Installs where reports go, or with `None` restores standard error.
///
/// Installing a reporter also forgets what [`report_once`] has already said,
/// so a new listener hears each standing condition once for itself.
pub fn set_reporter(reporter: Option<Reporter>) {
    let mut door = door().lock().unwrap_or_else(|poisoned| poisoned.into_inner());
    door.reporter = reporter;
    door.said.clear();
}

/// Says something a person should know and the program can survive: a
/// declaration that had no effect, a value that was clamped, a fallback
/// that was taken.
///
/// This is the one warning door. A library that notices a declaration can
/// have no effect says so here, naming the cause; it never stays silent.
pub fn report(library: &str, message: &str) {
    let reporter = {
        let door = door().lock().unwrap_or_else(|poisoned| poisoned.into_inner());
        door.reporter.clone()
    };
    match reporter {
        Some(reporter) => reporter(library, message),
        None => eprintln!("{library}: {message}"),
    }
}

/// [`report`], but each distinct sentence from a library is said once.
///
/// A condition that holds on every frame is one fact, so it is one report.
pub fn report_once(library: &str, message: &str) {
    let fresh = {
        let mut door = door().lock().unwrap_or_else(|poisoned| poisoned.into_inner());
        door.said.insert((library.to_owned(), message.to_owned()))
    };
    if fresh {
        report(library, message);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_standing_condition_is_reported_once_per_listener() {
        let heard = Arc::new(Mutex::new(Vec::new()));
        let sink = heard.clone();
        set_reporter(Some(Arc::new(move |library, message| {
            sink.lock().unwrap().push(format!("{library}: {message}"));
        })));

        report_once("compose", "flexGrow has no effect under an indefinite size");
        report_once("compose", "flexGrow has no effect under an indefinite size");
        report("compose", "said every time");
        report("compose", "said every time");

        assert_eq!(
            *heard.lock().unwrap(),
            [
                "compose: flexGrow has no effect under an indefinite size",
                "compose: said every time",
                "compose: said every time",
            ]
        );
        set_reporter(None);
    }
}
