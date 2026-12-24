use std::io::{self, BufRead, BufReader, Read};
use std::path::Path;
use std::process::{Child, ChildStderr, ChildStdout, Command, Output, Stdio};
use std::sync::mpsc::{Receiver, Sender, channel};
use std::sync::{Arc, Mutex, PoisonError};
use std::thread::{self, JoinHandle};

use super::probe::File;
use crate::Error;
use crate::closing::Closing;
use crate::source::Source;

/// Where in a file to begin decoding.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(super) enum Begin {
    /// With the file's first frame.
    Start,
    /// With the first frame at this time or after it.
    At(f64),
    /// With the last frame before this time that is coded without looking
    /// at another.
    Before(f64),
}

/// An `ffmpeg` at work, decoding a file from some place to its end.
/// Letting go of it ends it and waits for it to be gone.
#[derive(Debug)]
pub(super) struct Program {
    /// What holds the running program.
    closing: Arc<Closing>,
    pictures: ChildStdout,
    /// The time of each picture, said before the picture is handed over.
    times: Receiver<f64>,
    /// The thread that listens to what the program says, until it has been
    /// heard out.
    listening: Option<JoinHandle<Said>>,
    said: Said,
    /// What the file's times are ahead of the timeline's by.
    origin: f64,
}

/// What a program said went wrong, in its own words.
#[derive(Debug, Default)]
struct Said {
    /// The first thing.
    first: Option<String>,
    /// The last about reading the file, and not about decoding it.
    reading: Option<String>,
}

impl Program {
    /// Starts decoding, unless the video is being dropped. Each picture
    /// comes as `filter` leaves it.
    pub(super) fn start(
        source: &Source,
        file: &File,
        filter: &str,
        begin: Begin,
        closing: &Arc<Closing>,
    ) -> Result<Option<Self>, Error> {
        let path = source.path();
        let mut command = command("ffmpeg");
        // It says when each picture is shown in the log, at the level of
        // information; every line of that says its own level, by which a
        // failure is told from the rest.
        command.args(["-nostdin", "-nostats", "-loglevel", "repeat+level+info", "-copyts"]);
        if let Some(decoder) = file.decoder {
            command.args([&format!("-c:{}", file.stream), decoder]);
        }
        match begin {
            Begin::Start => {}
            Begin::At(time) => {
                command.args(["-ss", &format!("{time:.6}")]);
            }
            Begin::Before(time) => {
                command.args(["-noaccurate_seek", "-ss", &format!("{time:.6}")]);
            }
        }
        let name = hand(&mut command, source).map_err(|problem| unreadable(path, &problem))?;
        command.arg("-i").arg(name);
        // Each picture of the file is handed over once, whatever its time,
        // and those that cannot be decoded are passed over, however many.
        command.args(["-max_error_rate", "1", "-map", &format!("0:{}", file.stream), "-fps_mode", "passthrough"]);
        command.args(["-vf", &format!("{filter},showinfo=checksum=0"), "-f", "rawvideo", "pipe:1"]);

        let mut pipes = None;
        let running = closing.run(|| {
            let mut child = spawn(&mut command)?;
            pipes = child.stdout.take().zip(child.stderr.take());
            Ok(child)
        });
        let running = running.map_err(|problem| missing(path, "ffmpeg", &problem))?;
        let Some((pictures, log)) = pipes.filter(|_| running) else {
            return Ok(None);
        };
        let (time, times) = channel();
        let demuxer = file.demuxer.clone();
        let listening = thread::Builder::new()
            .name("sigil video log".to_owned())
            .spawn(move || listen(log, &demuxer, &time))
            .map_err(|problem| {
                closing.reap(false);
                missing(path, "ffmpeg", &problem)
            })?;
        Ok(Some(Self {
            closing: Arc::clone(closing),
            pictures,
            times,
            listening: Some(listening),
            said: Said::default(),
            origin: file.origin,
        }))
    }

    /// Fills `picture` with the next one and answers its time, or none
    /// when there is no other.
    pub(super) fn read(&mut self, picture: &mut [u8]) -> Result<Option<f64>, String> {
        let mut read = 0;
        while read < picture.len() {
            match self.pictures.read(&mut picture[read..]) {
                Ok(0) => break,
                Ok(more) => read += more,
                Err(problem) if problem.kind() == io::ErrorKind::Interrupted => {}
                Err(problem) => return Err(format!("the pipe from ffmpeg broke: {problem}")),
            }
        }
        if read == picture.len()
            && let Ok(time) = self.times.recv()
        {
            return Ok(Some(time - self.origin));
        }
        let failed = self.end(true).is_some_and(|status| !status.success());
        if self.closing.is_closed() || read == 0 && !failed {
            return Ok(None);
        }
        Err(self.went_wrong())
    }

    /// Why no picture came, once it is known that none does.
    pub(super) fn went_wrong(&self) -> String {
        self.said.first.clone().unwrap_or_else(|| "ffmpeg gave no picture and does not say why".to_owned())
    }

    /// What was said of reading the file, once the last picture has been
    /// read, if it could not be read to its end.
    pub(super) fn cut_short(&self) -> Option<&str> {
        self.said.reading.as_deref()
    }

    /// Waits for the program to be gone and hears it out.
    fn end(&mut self, over: bool) -> Option<std::process::ExitStatus> {
        let listening = self.listening.take()?;
        let status = self.closing.reap(over);
        self.said = listening.join().unwrap_or_default();
        status
    }
}

impl Drop for Program {
    fn drop(&mut self) {
        self.end(false);
    }
}

/// Listens to what a program says until it is gone, sending on the time of
/// each picture. It is a thread's work because the program stands still
/// when nobody listens, and might while its pictures are waited for.
fn listen(log: ChildStderr, demuxer: &str, times: &Sender<f64>) -> Said {
    let mut said = Said::default();
    let (mut tick, mut last) = (1.0, 0.0);
    for line in BufReader::new(log).split(b'\n').map_while(Result::ok) {
        let line = String::from_utf8_lossy(&line);
        let word = |after: &str| line.split_once(after)?.1.split_whitespace().next();
        if let Some(base) = word("config in time_base:") {
            tick = super::probe::fraction(base.trim_end_matches(',')).unwrap_or(tick);
        } else if line.starts_with("[Parsed_showinfo") && let Some(ticks) = word(" pts:") {
            // One that has no time of its own stands where the one before
            // it does.
            last = ticks.parse::<f64>().map_or(last, |ticks| ticks * tick);
            // Nobody hears it once the video is being dropped.
            let _ = times.send(last);
        } else if let Some((from, problem)) = line.split_once("[error] ").or_else(|| line.split_once("[fatal] ")) {
            said.first.get_or_insert_with(|| problem.to_owned());
            // The part that reads is called by its number in some releases
            // and by its format alone in others.
            if from.starts_with("[in#") || from.strip_prefix('[').is_some_and(|from| from.starts_with(demuxer)) {
                said.reading = Some(problem.to_owned());
            }
        }
    }
    said
}

/// Whether `ffmpeg` can bring one range of light into another, which its
/// older releases cannot.
pub(super) fn converts_light(path: &Path) -> Result<bool, Error> {
    let told = output(path, "ffmpeg", command("ffmpeg").args(["-h", "filter=scale"]))?;
    Ok(String::from_utf8_lossy(&told.stdout).contains("out_primaries"))
}

/// Runs a program to its end and answers all it said.
pub(super) fn output(path: &Path, program: &'static str, command: &mut Command) -> Result<Output, Error> {
    spawn(command).and_then(Child::wait_with_output).map_err(|problem| missing(path, program, &problem))
}

/// One of the programs, given nothing and with both its outputs on pipes
/// unless it is told otherwise.
pub(super) fn command(program: &str) -> Command {
    let mut command = Command::new(program);
    command.arg("-hide_banner");
    // Set, it would put colours between the words that are read.
    command.env_remove("AV_LOG_FORCE_COLOR");
    command.stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::piped());
    command
}

/// A file's name as the programs take it: one that has a colon in it or
/// starts with a dash is not to be read as anything else.
pub(super) fn file_name(path: &Path) -> std::ffi::OsString {
    let mut name = std::ffi::OsString::from("file:");
    name.push(path);
    name
}

/// Hands `command` a file as its input, and answers the name it is read by.
/// It is that file whatever has come to its path since it was opened, and
/// it can be sought in.
#[cfg(unix)]
pub(super) fn hand(command: &mut Command, source: &Source) -> io::Result<&'static str> {
    command.stdin(source.input()?);
    Ok("file:/dev/stdin")
}

/// Where a program's input has no name it is told the file's own.
#[cfg(not(unix))]
pub(super) fn hand(_: &mut Command, source: &Source) -> io::Result<std::ffi::OsString> {
    Ok(file_name(source.path()))
}

pub(super) fn unreadable(path: &Path, problem: &io::Error) -> Error {
    Error::NotFound {
        path: path.to_owned(),
        reason: problem.to_string(),
    }
}

/// Starts a program.
///
/// Only one is started at a time. Where the system cannot make a pipe
/// closed to other programs in one step, one started on another thread
/// between the two steps keeps an end of it open, and the end of what is
/// read from the pipe is then not seen until that program ends too.
pub(super) fn spawn(command: &mut Command) -> io::Result<Child> {
    static STARTING: Mutex<()> = Mutex::new(());
    let _one_at_a_time = STARTING.lock().unwrap_or_else(PoisonError::into_inner);
    command.spawn()
}

pub(super) fn missing(path: &Path, program: &'static str, problem: &io::Error) -> Error {
    Error::MissingProgram {
        path: path.to_owned(),
        program,
        reason: match problem.kind() {
            io::ErrorKind::NotFound => "it is not installed".to_owned(),
            _ => problem.to_string(),
        },
    }
}
