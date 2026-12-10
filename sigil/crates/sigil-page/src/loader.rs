//! Finding the page engine library and loading it, once per process.
//!
//! The library is never unloaded: an engine keeps thread-local and static
//! state that must outlive every call into it, so the loaded library is
//! leaked on purpose and its table read for the life of the process.

use std::path::{Path, PathBuf};
use std::sync::Mutex;

use sigil_core::{Error, Result};
use sigil_page_interface::{ENTRY_SYMBOL, Engine, Entry, VERSION};

/// The environment variable that names the engine library's file.
pub(crate) const VARIABLE: &str = "SIGIL_PAGE_ENGINE";

/// The name the engine library is built under, before the platform's prefix
/// and extension are added.
const LIBRARY: &str = "sigil_page_blitz";

/// The directory a host named with [`set_engine_directory`].
static DIRECTORY: Mutex<Option<PathBuf>> = Mutex::new(None);

/// The table of the engine once loaded.
static LOADED: Mutex<Option<&'static Engine>> = Mutex::new(None);

/// Names a directory the page engine library may be found in, such as the
/// one a host ships it in. The file named by `SIGIL_PAGE_ENGINE` is looked
/// for first and this directory second; once an engine has loaded, this
/// changes nothing.
pub fn set_engine_directory(directory: impl Into<PathBuf>) {
    *lock(&DIRECTORY) = Some(directory.into());
}

/// Whether the page engine library can be found and loaded.
pub fn available() -> bool {
    engine().is_ok()
}

/// The engine's table, loading the library the first time it is asked for.
/// A search that fails is tried again on the next call, so a directory
/// named afterwards is still looked in.
pub(crate) fn engine() -> Result<&'static Engine> {
    let mut loaded = lock(&LOADED);
    if let Some(engine) = *loaded {
        return Ok(engine);
    }
    let variable = std::env::var_os(VARIABLE).map(PathBuf::from);
    let directory = lock(&DIRECTORY).clone();
    let built = built();
    let search = Search {
        variable: variable.as_deref(),
        directory: directory.as_deref(),
        built: &built,
    };
    let engine = load(&search.locate(|path| path.is_file())?, search.variable.is_some())?;
    *loaded = Some(engine);
    Ok(engine)
}

/// Where this source tree builds the engine.
fn built() -> PathBuf {
    let sigil = Path::new(env!("CARGO_MANIFEST_DIR")).join("..").join("..");
    let sigil = sigil.canonicalize().unwrap_or(sigil);
    sigil.join("engines").join("blitz").join("target").join("release")
}

/// The places an engine library is looked for, in order.
#[derive(Clone, Copy, Debug)]
pub(crate) struct Search<'a> {
    /// The file `SIGIL_PAGE_ENGINE` names. When there is one it is the only
    /// place looked.
    pub(crate) variable: Option<&'a Path>,
    /// The directory a host named.
    pub(crate) directory: Option<&'a Path>,
    /// The directory this source tree builds the engine into.
    pub(crate) built: &'a Path,
}

impl Search<'_> {
    /// The file to load: the one the variable names, whether or not it is
    /// there, or else the first library file that `exists` in the
    /// directories, in order.
    pub(crate) fn locate(&self, exists: impl Fn(&Path) -> bool) -> Result<PathBuf> {
        if let Some(file) = self.variable {
            return Ok(file.to_path_buf());
        }
        let name = libloading::library_filename(LIBRARY);
        let directories: Vec<&Path> = self.directory.into_iter().chain([self.built]).collect();
        for directory in &directories {
            let file = directory.join(&name);
            if exists(&file) {
                return Ok(file);
            }
        }
        let places: Vec<String> =
            directories.iter().map(|directory| directory.display().to_string()).collect();
        Err(Error::new(format!(
            "the page engine library {} is not in {}; build it with `cargo build --release` in \
             sigil/engines/blitz, or name its file in {VARIABLE}",
            name.to_string_lossy(),
            places.join(" or "),
        )))
    }
}

/// The refusal of a library whose table is of another version.
pub(crate) fn version_mismatch(file: &Path, version: u32) -> Error {
    Error::new(format!(
        "the page engine at {} implements interface version {version} and this program needs \
         version {VERSION}; rebuild the engine with `cargo build --release` in sigil/engines/blitz",
        file.display(),
    ))
}

/// The refusal of a library that could not be opened or has no entry.
pub(crate) fn unloadable(file: &Path, named: bool, reason: &str) -> Error {
    let source = if named { format!(", which {VARIABLE} names,") } else { String::new() };
    Error::new(format!(
        "the page engine at {}{source} could not be loaded: {reason}",
        file.display(),
    ))
}

/// Loads the library at `file` and returns its table, after checking that
/// the table is of this interface's version. `named` says the file came from
/// the environment variable, for the error's sake.
fn load(file: &Path, named: bool) -> Result<&'static Engine> {
    // SAFETY: loading a library runs its initialisers. The file is a page
    // engine by where it was found or by the variable that names it, and an
    // engine library is built against this interface, whose rules leave
    // nothing for a taker to arrange before its symbol is looked up.
    let library = unsafe { libloading::Library::new(file) }
        .map_err(|error| unloadable(file, named, &error.to_string()))?;
    // The library stays loaded for the life of the process, so the table
    // and every function in it stay valid.
    let library: &'static libloading::Library = Box::leak(Box::new(library));
    // SAFETY: the interface's one-symbol rule: an engine exports `ENTRY`, a
    // function of type `Entry`.
    let entry = unsafe { library.get::<Entry>(ENTRY_SYMBOL) }
        .map_err(|error| unloadable(file, named, &error.to_string()))?;
    // SAFETY: `Entry` takes nothing and returns the engine's table, which
    // lives as long as the library stays loaded, which is forever.
    let table = unsafe { entry() };
    if table.is_null() {
        return Err(unloadable(file, named, "its entry returned no table"));
    }
    // SAFETY: the version-first rule: `version` is the table's first field
    // in every version of the interface, so it is read alone, before the
    // table is taken to have this version's layout.
    let version = unsafe { std::ptr::addr_of!((*table).version).read() };
    if version != VERSION {
        return Err(version_mismatch(file, version));
    }
    // SAFETY: the table is of this interface's version, so it has this
    // layout, and it lives as long as the library, which is never unloaded.
    Ok(unsafe { &*table })
}

fn lock<T>(mutex: &Mutex<T>) -> std::sync::MutexGuard<'_, T> {
    mutex.lock().unwrap_or_else(|poisoned| poisoned.into_inner())
}

#[cfg(test)]
mod tests {
    use std::cell::RefCell;

    use super::*;

    #[test]
    fn the_engine_is_looked_for_where_the_variable_then_the_host_then_the_tree_says() {
        let name = libloading::library_filename(LIBRARY);
        let named = Path::new("/elsewhere/engine.so");
        let host = Path::new("/host");
        let tree = Path::new("/tree");
        let asked = RefCell::new(Vec::new());
        let nowhere = |path: &Path| {
            asked.borrow_mut().push(path.to_path_buf());
            false
        };

        let variable = Search { variable: Some(named), directory: Some(host), built: tree };
        assert_eq!(variable.locate(nowhere).unwrap(), named, "the variable is taken as it is");
        assert!(asked.borrow().is_empty(), "with the variable set nothing else is looked at");

        let both = Search { variable: None, directory: Some(host), built: tree };
        let missing = both.locate(nowhere).unwrap_err();
        assert_eq!(*asked.borrow(), [host.join(&name), tree.join(&name)]);
        assert_eq!(
            missing.message(),
            format!(
                "the page engine library {} is not in /host or /tree; build it with `cargo build \
                 --release` in sigil/engines/blitz, or name its file in SIGIL_PAGE_ENGINE",
                name.to_string_lossy()
            )
        );

        let everywhere = |_: &Path| true;
        assert_eq!(both.locate(everywhere).unwrap(), host.join(&name));
        let tree_only = Search { variable: None, directory: None, built: tree };
        assert_eq!(tree_only.locate(everywhere).unwrap(), tree.join(&name));
        assert!(tree_only.locate(|_| false).unwrap_err().message().contains(" is not in /tree; "));
    }

    #[test]
    fn a_library_that_cannot_serve_is_refused_with_what_to_do() {
        let file = Path::new("/elsewhere/engine.so");
        assert_eq!(
            version_mismatch(file, VERSION + 1).message(),
            format!(
                "the page engine at /elsewhere/engine.so implements interface version {} and this \
                 program needs version {VERSION}; rebuild the engine with `cargo build --release` \
                 in sigil/engines/blitz",
                VERSION + 1
            )
        );

        let named = load(file, true).unwrap_err();
        assert!(
            named.message().starts_with(
                "the page engine at /elsewhere/engine.so, which SIGIL_PAGE_ENGINE names, could \
                 not be loaded: "
            ),
            "{named}"
        );
        let found = load(file, false).unwrap_err();
        assert!(
            found.message().starts_with("the page engine at /elsewhere/engine.so could not be loaded: "),
            "{found}"
        );
    }
}
