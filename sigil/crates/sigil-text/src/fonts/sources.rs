//! What a collection of fonts holds, for a holder that keeps faces of its
//! own.

use std::fmt;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex, MutexGuard};

use fontique::Blob;

/// What a collection of fonts holds, readable by a holder that does not set
/// text with this crate, such as a page engine that keeps faces of its own.
///
/// A handle is cheap and a clone shares: what the collection registers
/// afterwards is seen through every handle. The font files are the very
/// bytes the collection was given, shared and never copied.
#[derive(Clone)]
pub struct FontSources {
    identity: u64,
    system: bool,
    held: Arc<Mutex<Held>>,
}

struct Held {
    default_family: Option<String>,
    files: Vec<Blob<u8>>,
    revision: u64,
}

impl FontSources {
    pub(crate) fn new(system: bool) -> Self {
        static NEXT: AtomicU64 = AtomicU64::new(1);
        Self {
            identity: NEXT.fetch_add(1, Ordering::Relaxed),
            system,
            held: Arc::new(Mutex::new(Held {
                default_family: None,
                files: Vec::new(),
                revision: 0,
            })),
        }
    }

    /// A number no other collection in this process has.
    pub fn identity(&self) -> u64 {
        self.identity
    }

    /// Whether the collection also finds the fonts installed on this
    /// machine.
    pub fn system(&self) -> bool {
        self.system
    }

    /// The family every generic family name resolves to, when one was named.
    pub fn default_family(&self) -> Option<String> {
        self.held().default_family.clone()
    }

    /// Every font file registered, in the order it was registered, with its
    /// identity: a number that names those bytes alone within this process
    /// and whose top bit is clear.
    pub fn files(&self) -> Vec<(u64, Blob<u8>)> {
        self.held().files.iter().map(|file| (file.id(), file.clone())).collect()
    }

    /// A number that grows each time a file is registered or the default
    /// family is named, so a holder knows when to look again.
    pub fn revision(&self) -> u64 {
        self.held().revision
    }

    pub(crate) fn add_file(&self, file: Blob<u8>) {
        let mut held = self.held();
        held.files.push(file);
        held.revision += 1;
    }

    pub(crate) fn set_default_family(&self, family: &str) {
        let mut held = self.held();
        held.default_family = Some(family.to_owned());
        held.revision += 1;
    }

    fn held(&self) -> MutexGuard<'_, Held> {
        // A panic while the lock was held leaves nothing half written: each
        // change is one push or one assignment and one increment.
        self.held.lock().unwrap_or_else(|poisoned| poisoned.into_inner())
    }
}

impl fmt::Debug for FontSources {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("FontSources")
            .field("identity", &self.identity)
            .field("system", &self.system)
            .field("revision", &self.revision())
            .finish_non_exhaustive()
    }
}
