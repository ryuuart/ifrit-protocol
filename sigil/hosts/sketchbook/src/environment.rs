//! Which Python environment the sketches run in.
//!
//! The interpreter this program starts is the machine's own, with the
//! machine's packages. The `sigil` package, and whatever else a sketch
//! imports, usually lives in a virtual environment instead: a folder with
//! a `pyvenv.cfg` in it and the packages under `lib`. The environment is
//! the one named on the command line, else the one `VIRTUAL_ENV` names,
//! else the nearest `.venv` at or above the sketch, the working directory
//! or this program.

use std::path::{Path, PathBuf};

/// The file every virtual environment has at its root.
const MARKER: &str = "pyvenv.cfg";

/// The environment to use: `named` if given, else `activated` (what
/// `VIRTUAL_ENV` holds), else the nearest `.venv` at or above the first of
/// `starts` that has one.
pub fn find(named: Option<&Path>, activated: Option<&Path>, starts: &[PathBuf]) -> Option<PathBuf> {
    if let Some(named) = named {
        return Some(named.to_path_buf());
    }
    if let Some(activated) = activated.filter(|path| path.join(MARKER).is_file()) {
        return Some(activated.to_path_buf());
    }
    starts.iter().find_map(|start| {
        start.ancestors().find_map(|folder| {
            let candidate = folder.join(".venv");
            candidate.join(MARKER).is_file().then_some(candidate)
        })
    })
}

/// Where an environment keeps the packages of the interpreter `major.minor`.
pub fn packages(environment: &Path, major: u8, minor: u8) -> PathBuf {
    if cfg!(windows) {
        environment.join("Lib").join("site-packages")
    } else {
        environment
            .join("lib")
            .join(format!("python{major}.{minor}"))
            .join("site-packages")
    }
}

/// The interpreters an environment holds packages for, as `3.13`, in
/// order; what to say when the one wanted is not among them.
pub fn interpreters(environment: &Path) -> Vec<String> {
    let Ok(entries) = std::fs::read_dir(environment.join("lib")) else {
        return Vec::new();
    };
    let mut found: Vec<String> = entries
        .filter_map(|entry| entry.ok())
        .filter(|entry| entry.path().join("site-packages").is_dir())
        .filter_map(|entry| entry.file_name().to_str()?.strip_prefix("python").map(str::to_owned))
        .collect();
    found.sort();
    found
}

#[cfg(test)]
mod tests {
    use super::*;

    /// An empty folder of this test's own under the system's temporary one.
    fn scratch(name: &str) -> PathBuf {
        let folder = std::env::temp_dir().join(format!("sigil-sketchbook-{}-{name}", std::process::id()));
        let _ = std::fs::remove_dir_all(&folder);
        std::fs::create_dir_all(&folder).expect("the temporary folder takes a folder");
        folder
    }

    fn environment_at(folder: &Path, interpreter: &str) {
        std::fs::create_dir_all(folder.join("lib").join(interpreter).join("site-packages"))
            .expect("the temporary folder takes folders");
        std::fs::write(folder.join(MARKER), "home = /usr/bin\n").expect("the temporary folder takes a file");
    }

    #[test]
    fn the_environment_is_the_named_one_then_the_activated_one_then_the_nearest() {
        let root = scratch("find");
        let (near, far, other) = (root.join("project/.venv"), root.join(".venv"), root.join("other"));
        for folder in [&near, &far, &other] {
            environment_at(folder, "python3.13");
        }
        let deep = root.join("project/sketches/studies");
        std::fs::create_dir_all(&deep).expect("the temporary folder takes folders");
        let starts = [deep.clone()];

        assert_eq!(find(Some(&other), Some(&far), &starts), Some(other.clone()));
        assert_eq!(find(None, Some(&other), &starts), Some(other.clone()));
        assert_eq!(find(None, None, &starts), Some(near.clone()));
        // A variable left over from an environment that is gone is not believed.
        assert_eq!(find(None, Some(&root.join("gone")), &starts), Some(near));
        // The first start with an environment above it wins, in the order given.
        assert_eq!(find(None, None, &[root.join("other"), deep]), Some(far));
        assert_eq!(find(None, None, &[]), None);
        let _ = std::fs::remove_dir_all(root);
    }

    #[test]
    fn an_environment_says_which_interpreters_it_holds_packages_for() {
        let root = scratch("interpreters");
        environment_at(&root, "python3.12");
        environment_at(&root, "python3.13");
        std::fs::create_dir_all(root.join("lib/not-an-interpreter")).expect("the temporary folder takes folders");
        assert_eq!(interpreters(&root), ["3.12", "3.13"]);
        if !cfg!(windows) {
            assert!(packages(&root, 3, 13).is_dir());
            assert!(!packages(&root, 3, 11).is_dir());
        }
        let _ = std::fs::remove_dir_all(root);
    }
}
