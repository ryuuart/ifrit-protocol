//! Which Python a sketch is run with.
//!
//! A sketch needs a Python that has the `sigil` package, which is seldom
//! the machine's own. Where none is said, it is looked for where the tools
//! that keep virtual environments look: the environment that is active,
//! then a `.venv` in the working folder or the nearest folder above it.

use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

/// The Python to run: `given` on the command line, or the one that
/// `SIGIL_PYTHON` names, or that of the environment `VIRTUAL_ENV` names, or
/// that of a `.venv` in `folder` or the nearest above it that has one, or
/// `python3`. `variable` answers a variable of the environment.
pub fn find(given: Option<String>, variable: impl Fn(&str) -> Option<String>, folder: &Path) -> PathBuf {
    let said = |name: &str| variable(name).filter(|value| !value.is_empty());
    given
        .or_else(|| said("SIGIL_PYTHON"))
        .map(PathBuf::from)
        .or_else(|| said("VIRTUAL_ENV").and_then(|environment| within(Path::new(&environment))))
        .or_else(|| folder.ancestors().find_map(|folder| within(&folder.join(".venv"))))
        .unwrap_or_else(|| "python3".into())
}

/// The Python of a virtual environment, if one is there. A link is left as
/// it is, since a Python knows its environment by the path it was run by.
fn within(environment: &Path) -> Option<PathBuf> {
    let python = environment.join(if cfg!(windows) { "Scripts/python.exe" } else { "bin/python" });
    python.is_file().then_some(python)
}

/// What the check below ends with where there is no package.
const ABSENT: i32 = 3;

/// Whether `python` runs and has no `sigil` package. The package is looked
/// for and not run. A folder that is only named `sigil` has no origin.
pub fn lacks_sigil(python: &Path) -> bool {
    let check = format!(
        "import sys; from importlib.util import find_spec; found = find_spec('sigil'); \
         sys.exit(0 if found and found.origin else {ABSENT})"
    );
    Command::new(python)
        .args(["-c", &check])
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .status()
        .is_ok_and(|status| status.code() == Some(ABSENT))
}

/// What to do where the Python that was run is not the one meant.
pub const ADVICE: &str = "name the Python of an environment that has it, as in --python .venv/bin/python, \
                          or in SIGIL_PYTHON";

#[cfg(all(test, unix))]
mod tests {
    use std::fs;

    use super::*;

    /// A folder of its own for a test, with a virtual environment in each
    /// of `environments`.
    fn folder(name: &str, environments: &[&str]) -> PathBuf {
        let folder = std::env::temp_dir().join(format!("sigil-window-{}-{name}", std::process::id()));
        let _ = fs::remove_dir_all(&folder);
        for environment in environments {
            let programs = folder.join(environment).join("bin");
            fs::create_dir_all(&programs).unwrap();
            fs::write(programs.join("python"), "").unwrap();
        }
        folder
    }

    #[test]
    fn a_python_that_is_said_goes_before_an_environment_and_the_active_one_before_the_nearest() {
        let tree = folder("order", &[".venv", "active", "project/.venv"]);
        let deep = tree.join("project/sketches/deep");
        fs::create_dir_all(&deep).unwrap();
        // One that was made and has no Python in it is passed over.
        fs::create_dir_all(tree.join("project/sketches/.venv")).unwrap();
        let active = tree.join("active");
        let found = |given: Option<&str>, named: Option<&str>, active: Option<&Path>, folder: &Path| {
            let variable = |name: &str| match name {
                "SIGIL_PYTHON" => named.map(str::to_owned),
                "VIRTUAL_ENV" => active.map(|path| path.display().to_string()),
                _ => None,
            };
            find(given.map(str::to_owned), variable, folder)
        };
        assert_eq!(found(Some("given"), Some("named"), Some(&active), &deep), Path::new("given"));
        assert_eq!(found(None, Some("named"), Some(&active), &deep), Path::new("named"));
        assert_eq!(found(None, Some(""), Some(&active), &deep), active.join("bin/python"));
        assert_eq!(found(None, None, None, &deep), tree.join("project/.venv/bin/python"));
        assert_eq!(found(None, None, Some(&tree.join("gone")), &tree), tree.join(".venv/bin/python"));
        fs::remove_dir_all(&tree).unwrap();
        assert_eq!(found(None, None, None, &tree), Path::new("python3"));
    }

    #[test]
    fn only_a_python_that_answers_that_it_has_no_package_lacks_it() {
        // Neither a program that fails in some other way nor one that is not there says so.
        assert!(!lacks_sigil(Path::new("/usr/bin/false")));
        assert!(!lacks_sigil(Path::new("/no/such/python")));
    }
}
