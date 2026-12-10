//! What the command line asks for.

use std::path::PathBuf;

/// What `--help` prints.
pub const USAGE: &str = "\
sketchbook [PATH] [--environment FOLDER] [--scale PIXELS]

Runs a Sigil sketch in a window and takes its new code whenever its file is
saved.

  PATH                  a sketch's Python file, which is run, or a folder of
                        sketches to choose from; the working directory when
                        left out
  --environment FOLDER  the Python environment the sigil package is installed
                        in; else the one VIRTUAL_ENV names, else the nearest
                        .venv at or above the sketch, the working directory
                        or this program
  --scale PIXELS        pixels a unit the frames are drawn at; else as many
                        as the window shows a unit with

In the window: Ctrl+O lists the folder's sketches, Ctrl+N starts a new one,
Ctrl+R restarts the sketch, Ctrl+P pauses it, Ctrl+S saves the frame as a
PNG beside the sketch. A Python file dropped on the window is opened.
";

/// The command line, read.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Arguments {
    /// The sketch's file or the folder of sketches, as given.
    pub path: Option<PathBuf>,
    /// The Python environment named with `--environment`.
    pub environment: Option<PathBuf>,
    /// The pixels a unit named with `--scale`.
    pub scale: Option<f64>,
}

/// Reads the words after the program's name. `Ok(None)` is a request for
/// the usage text; `Err` says what was not understood.
pub fn read(words: impl IntoIterator<Item = String>) -> Result<Option<Arguments>, String> {
    let mut arguments = Arguments::default();
    let mut words = words.into_iter();
    while let Some(word) = words.next() {
        match word.as_str() {
            "-h" | "--help" => return Ok(None),
            "--environment" => {
                let folder = words.next().ok_or("--environment takes the folder of a Python environment")?;
                arguments.environment = Some(PathBuf::from(folder));
            }
            "--scale" => {
                let pixels = words.next().ok_or("--scale takes a number of pixels a unit")?;
                let scale = pixels.parse::<f64>().ok().filter(|scale| scale.is_finite() && *scale > 0.0);
                arguments.scale =
                    Some(scale.ok_or_else(|| format!("--scale takes more than zero pixels a unit, not '{pixels}'"))?);
            }
            option if option.starts_with('-') && option.len() > 1 => {
                return Err(format!("'{option}' is not an option of sketchbook; --help lists them"));
            }
            _ if arguments.path.is_some() => {
                return Err(format!("sketchbook opens one sketch or folder, and '{word}' is a second"));
            }
            _ => arguments.path = Some(PathBuf::from(word)),
        }
    }
    Ok(Some(arguments))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn words(line: &str) -> Vec<String> {
        line.split_whitespace().map(str::to_owned).collect()
    }

    #[test]
    fn the_command_line_names_a_path_an_environment_and_a_scale() {
        assert_eq!(read(words("")), Ok(Some(Arguments::default())));
        assert_eq!(
            read(words("sketches/bounce.py --scale 2 --environment /opt/env")),
            Ok(Some(Arguments {
                path: Some(PathBuf::from("sketches/bounce.py")),
                environment: Some(PathBuf::from("/opt/env")),
                scale: Some(2.0),
            }))
        );
        assert_eq!(read(words("--help sketches")), Ok(None));
    }

    #[test]
    fn what_is_not_understood_is_refused_with_its_own_words() {
        for (line, part) in [
            ("--scale", "takes a number"),
            ("--scale none", "not 'none'"),
            ("--scale 0", "not '0'"),
            ("--environment", "takes the folder"),
            ("--fullscreen", "'--fullscreen' is not an option"),
            ("one.py two.py", "'two.py' is a second"),
        ] {
            let refusal = read(words(line)).expect_err(line);
            assert!(refusal.contains(part), "{line}: {refusal}");
        }
    }
}
