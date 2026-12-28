//! The line to a running sketch.
//!
//! A sketch run by `python -m sigil watch` or `repl` serves its frames and
//! takes its input over HTTP on this machine. A [`Link`] asks for each new
//! frame on one thread and posts input on another, so the window's own
//! loop never waits on the sketch: it takes whatever frames have arrived
//! and hands over whatever input happened.
//!
//! `GET /frame?after=N&pixels=rgba8` waits for a frame newer than frame
//! `N`. It answers 200 with straight RGBA8 pixels, row after row from the
//! top, `X-Frame` the frame's number, `X-Width` and `X-Height` the pixel
//! counts, and `X-Status` the sketch's status as percent-encoded JSON; or
//! 204 when no frame came in time. With `pixels=none` the answer has no
//! pixels, for a window that has the frame as a texture and wants the
//! status. `POST /event` takes one JSON object.

use std::fmt;
use std::mem::discriminant;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{Receiver, Sender, TryRecvError, channel};
use std::thread;
use std::time::Duration;

use percent_encoding::percent_decode_str;
use serde::{Deserialize, Serialize};

/// The largest frame taken: the pixels of a 8192 by 8192 surface.
const LARGEST_BODY: u64 = 8192 * 8192 * 4;

/// How long a refused or broken request waits before the next one, so a
/// sketch that is not up yet, or is being restarted, is found again.
const RETRY: Duration = Duration::from_millis(300);

/// What a sketch says of itself with every frame.
#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct Status {
    #[serde(default)]
    pub name: String,
    /// The frame's width in the sketch's units.
    pub width: f32,
    /// The frame's height in the sketch's units.
    pub height: f32,
    /// Seconds on the sketch's clock.
    #[serde(default)]
    pub time: f64,
    #[serde(default)]
    pub playing: bool,
    /// How many pixels to a unit the frame was drawn with.
    #[serde(default)]
    pub pixel_ratio: Option<f64>,
    /// The most the sketch would be drawn with, however large it is shown.
    #[serde(default)]
    pub finest_pixel_ratio: Option<f32>,
    /// What went wrong last, or `None` while all is well.
    #[serde(default)]
    pub error: Option<String>,
    /// The identity of the publication the sketch's frames are shared
    /// through as textures, when they are.
    #[serde(default)]
    pub syphon: Option<String>,
}

/// One frame of the sketch.
#[derive(Clone, PartialEq)]
pub struct Frame {
    pub index: u64,
    pub width: u32,
    pub height: u32,
    /// Straight RGBA8, `width * height * 4` bytes, or empty when only the
    /// status changed and the pixels on show stand.
    pub pixels: Vec<u8>,
    pub status: Status,
}

impl fmt::Debug for Frame {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter
            .debug_struct("Frame")
            .field("index", &self.index)
            .field("width", &self.width)
            .field("height", &self.height)
            .field("status", &self.status)
            .finish_non_exhaustive()
    }
}

/// Why no frames are coming, in words. They resume on their own.
#[derive(Debug, Clone, PartialEq)]
pub enum Lost {
    /// Nothing answers: the sketch is not up yet, or has stopped, or is too
    /// busy to.
    Silent(String),
    /// Something answers, and not as a sketch does.
    Garbled(String),
}

/// What arrives from the sketch.
#[derive(Debug, Clone, PartialEq)]
enum Arrival {
    Frame(Frame),
    /// The sketch answers again, and has no new frame.
    Answered,
    Lost(Lost),
}

/// Input as the sketch takes it.
#[derive(Debug, Clone, PartialEq, Serialize)]
#[serde(tag = "type", rename_all = "lowercase")]
pub enum Input {
    /// The pointer, in the sketch's units from its top left corner.
    Pointer {
        x: f32,
        y: f32,
        /// Whether `button` went down or came up here; `None` for a move,
        /// which leaves every button as it was.
        pressed: Option<bool>,
        inside: bool,
        /// Which button, as a browser's `MouseEvent.button` counts them: 0
        /// the main one, 1 the middle one, 2 the second.
        button: u16,
    },
    /// A turn of the wheel where the pointer is, in pixels: more than 0 is
    /// to the right, and down.
    Wheel { delta_x: f32, delta_y: f32 },
    /// A key, named as a browser's `KeyboardEvent.key` names it.
    Key { key: String, pressed: bool },
    /// How many of the screen's pixels a unit of the sketch is shown with, for
    /// it to draw its frames with.
    View { pixel_ratio: f32 },
    /// `toggle` pauses or plays the sketch's clock; `restart` starts the
    /// sketch again from its setup.
    Command { name: &'static str },
}

/// Both directions of a running sketch.
#[derive(Debug)]
pub struct Link {
    arrivals: Receiver<Arrival>,
    inputs: Sender<Input>,
    /// Why no frames were coming as of the last [`Link::take`].
    lost: Option<Lost>,
    /// Whether it was lost in the last [`Link::take`], though it may have
    /// answered again since.
    broke_off: bool,
    /// Whether frames are asked for with their pixels.
    pixels: Arc<AtomicBool>,
}

impl Link {
    /// Starts asking the sketch at `url` (such as `http://127.0.0.1:8765/`)
    /// for frames. Nothing is checked here: of a sketch that is not there
    /// [`Link::lost`] comes to say so.
    pub fn open(url: &str) -> Self {
        let base = url.trim_end_matches('/').to_owned();
        let (arrived, arrivals) = channel();
        let (inputs, taken) = channel();
        let frames_base = base.clone();
        let pixels = Arc::new(AtomicBool::new(true));
        let wanted = Arc::clone(&pixels);
        thread::Builder::new()
            .name("sigil frames".into())
            .spawn(move || ask(&frames_base, &arrived, &wanted))
            .expect("the system starts a thread");
        thread::Builder::new()
            .name("sigil input".into())
            .spawn(move || post(&base, &taken))
            .expect("the system starts a thread");
        Self {
            arrivals,
            inputs,
            lost: None,
            broke_off: false,
            pixels,
        }
    }

    /// Says whether frames are to come with their pixels. A window that
    /// has the frame as a texture asks for none, and the sketch then reads
    /// none back from its graphics device.
    pub fn pixels(&self, wanted: bool) {
        self.pixels.store(wanted, Ordering::Relaxed);
    }

    /// The newest frame that arrived since the last call. Frames older than
    /// the newest are skipped: a window shows the present.
    pub fn take(&mut self) -> Option<Frame> {
        let mut newest: Option<Frame> = None;
        self.broke_off = false;
        loop {
            match self.arrivals.try_recv() {
                Ok(Arrival::Frame(mut frame)) => {
                    self.lost = None;
                    if frame.pixels.is_empty()
                        && let Some(before) = newest.take()
                    {
                        // A status alone does not hide the pixels that came just before it.
                        frame.width = before.width;
                        frame.height = before.height;
                        frame.pixels = before.pixels;
                    }
                    newest = Some(frame);
                }
                Ok(Arrival::Answered) => self.lost = None,
                Ok(Arrival::Lost(lost)) => {
                    self.lost = Some(lost);
                    self.broke_off = true;
                }
                Err(TryRecvError::Empty | TryRecvError::Disconnected) => return newest,
            }
        }
    }

    /// Why no frames are coming, as of the last [`Link::take`], or `None`
    /// while the sketch answers and before it was asked.
    pub fn lost(&self) -> Option<&Lost> {
        self.lost.as_ref()
    }

    /// Whether the last [`Link::take`] found that the sketch had stopped
    /// answering, though a frame may have come after that. What was told before
    /// may be unknown to what answers now, which may have been started anew.
    pub fn broke_off(&self) -> bool {
        self.broke_off
    }

    /// Hands input to the sketch. It is posted in the order given.
    pub fn send(&self, input: Input) {
        // The posting thread ends only with the process.
        let _ = self.inputs.send(input);
    }
}

fn agent() -> ureq::Agent {
    ureq::Agent::config_builder()
        .timeout_global(Some(Duration::from_secs(30)))
        .build()
        .into()
}

fn ask(base: &str, arrived: &Sender<Arrival>, pixels: &AtomicBool) {
    let agent = agent();
    let mut after = 0u64;
    // How the sketch is lost, as it was last told: each way once, however
    // often it is asked in vain.
    let mut lost = None;
    let mut with_pixels = true;
    loop {
        let wanted = pixels.load(Ordering::Relaxed);
        if wanted && !with_pixels {
            // The frame that stands was taken without its pixels, so it is
            // asked for again with them.
            after = 0;
        }
        with_pixels = wanted;
        match frame(&agent, base, after, with_pixels) {
            Ok(Some(frame)) => {
                lost = None;
                // A sketch started again counts its frames from one.
                after = frame.index;
                if arrived.send(Arrival::Frame(frame)).is_err() {
                    return;
                }
            }
            Ok(None) => {
                if lost.take().is_some() && arrived.send(Arrival::Answered).is_err() {
                    return;
                }
            }
            Err(reason) => {
                let way = Some(discriminant(&reason));
                if lost != way && arrived.send(Arrival::Lost(reason)).is_err() {
                    return;
                }
                lost = way;
                after = 0;
                thread::sleep(RETRY);
            }
        }
    }
}

/// One request for a frame after `after`, with its pixels or without: the
/// frame, or `None` when none came in time.
fn frame(agent: &ureq::Agent, base: &str, after: u64, pixels: bool) -> Result<Option<Frame>, Lost> {
    let form = if pixels { "rgba8" } else { "none" };
    let mut reply = agent
        .get(format!("{base}/frame?after={after}&pixels={form}"))
        .call()
        .map_err(|problem| match problem {
            ureq::Error::StatusCode(_) => Lost::Garbled(problem.to_string()),
            _ => Lost::Silent(problem.to_string()),
        })?;
    if reply.status().as_u16() == 204 {
        return Ok(None);
    }
    let header = |name: &str| -> Result<String, Lost> {
        reply
            .headers()
            .get(name)
            .and_then(|value| value.to_str().ok())
            .map(str::to_owned)
            .ok_or_else(|| Lost::Garbled(format!("the reply has no {name}")))
    };
    let index: u64 = number(&header("X-Frame")?, "X-Frame")?;
    let status = header("X-Status")?;
    let status = percent_decode_str(&status)
        .decode_utf8()
        .map_err(|problem| Lost::Garbled(format!("the status is not UTF-8: {problem}")))?;
    let status: Status = serde_json::from_str(&status)
        .map_err(|problem| Lost::Garbled(format!("the status does not read: {problem}")))?;
    let size = (header("X-Width"), header("X-Height"));
    let pixels = reply
        .body_mut()
        .with_config()
        .limit(LARGEST_BODY)
        .read_to_vec()
        .map_err(|problem| Lost::Silent(problem.to_string()))?;
    let (width, height) = if pixels.is_empty() {
        (0, 0)
    } else {
        let width: u32 = number(&size.0?, "X-Width")?;
        let height: u32 = number(&size.1?, "X-Height")?;
        if u64::from(width) * u64::from(height) * 4 != pixels.len() as u64 {
            return Err(Lost::Garbled(format!(
                "{} bytes came for a frame of {width} by {height}",
                pixels.len()
            )));
        }
        (width, height)
    };
    Ok(Some(Frame {
        index,
        width,
        height,
        pixels,
        status,
    }))
}

fn number<T: std::str::FromStr>(text: &str, name: &str) -> Result<T, Lost> {
    text.trim()
        .parse()
        .map_err(|_| Lost::Garbled(format!("its {name} is '{text}', not a number")))
}

fn post(base: &str, taken: &Receiver<Input>) {
    let agent = agent();
    let url = format!("{base}/event");
    while let Ok(mut input) = taken.recv() {
        // Of a run of moves only the last matters, unless the edge changed
        // between them. A press and a release are each where they were.
        while let Input::Pointer {
            pressed: None, inside, ..
        } = input
        {
            match taken.try_recv() {
                Ok(
                    next @ Input::Pointer {
                        pressed: None,
                        inside: next_inside,
                        ..
                    },
                ) if next_inside == inside => {
                    input = next;
                }
                Ok(other) => {
                    send(&agent, &url, &input);
                    input = other;
                }
                Err(_) => break,
            }
        }
        send(&agent, &url, &input);
    }
}

fn send(agent: &ureq::Agent, url: &str, input: &Input) {
    let body = serde_json::to_string(input).expect("input is plain values");
    // Input given while the sketch is away is input the sketch never saw.
    let _ = agent.post(url).send(body.as_str());
}

#[cfg(test)]
pub(crate) mod tests {
    use std::io::{BufRead, BufReader, Read, Write};
    use std::net::TcpListener;
    use std::sync::{Arc, Mutex};
    use std::time::Instant;

    use super::*;

    /// The sketch's end of a line that a test holds in its place.
    pub(crate) struct Sketched {
        arrived: Sender<Arrival>,
        told: Receiver<Input>,
    }

    impl Sketched {
        /// A line with no thread and no address: what is given here arrives when
        /// it is next looked for.
        pub(crate) fn line() -> (Link, Self) {
            let ((arrived, arrivals), (inputs, told)) = (channel(), channel());
            let pixels = Arc::new(AtomicBool::new(true));
            let link = Link { arrivals, inputs, lost: None, broke_off: false, pixels };
            (link, Self { arrived, told })
        }

        /// A frame of a sketch of `width` by `height` units, with the two pixels to each that are the most it has.
        pub(crate) fn draws(&self, width: u16, height: u16) {
            self.draws_with(2.0, width, height);
        }

        /// The same of a frame with `ratio` pixels to a unit.
        pub(crate) fn draws_with(&self, ratio: f64, width: u16, height: u16) {
            let pixels = |units: u16| (f64::from(units) * ratio).ceil() as u32;
            let (across, down) = (pixels(width), pixels(height));
            let status = Status {
                pixel_ratio: Some(ratio),
                finest_pixel_ratio: Some(2.0),
                name: "sketch".into(),
                width: width.into(),
                height: height.into(),
                time: 0.0,
                playing: true,
                error: None,
                syphon: None,
            };
            let pixels = vec![255; (across * down * 4) as usize];
            let frame = Frame { index: 1, width: across, height: down, pixels, status };
            self.arrived.send(Arrival::Frame(frame)).unwrap();
        }

        /// The sketch does not answer.
        pub(crate) fn is_away(&self) {
            self.arrived.send(Arrival::Lost(Lost::Silent("connection refused".into()))).unwrap();
        }

        /// What the sketch was told since this was last asked.
        pub(crate) fn told(&self) -> Vec<Input> {
            self.told.try_iter().collect()
        }
    }

    /// What a miniature endpoint was posted, and what it was asked for
    /// frames with.
    type Kept = Arc<Mutex<Vec<String>>>;

    /// A sketch's endpoint in miniature: it serves `frames` in order, then
    /// answers 204, and keeps the bodies posted to it and the requests for
    /// frames made of it.
    fn serve(frames: Vec<(u64, u32, u32, Vec<u8>, &'static str)>) -> (String, Kept, Kept) {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let url = format!("http://{}/", listener.local_addr().unwrap());
        let posted = Kept::default();
        let kept = posted.clone();
        let asked = Kept::default();
        let requests = asked.clone();
        thread::spawn(move || {
            let mut frames = frames.into_iter();
            for stream in listener.incoming() {
                let mut stream = stream.unwrap();
                let mut reader = BufReader::new(stream.try_clone().unwrap());
                let mut request = String::new();
                reader.read_line(&mut request).unwrap();
                let mut length = 0usize;
                loop {
                    let mut line = String::new();
                    reader.read_line(&mut line).unwrap();
                    if let Some(value) = line.to_ascii_lowercase().strip_prefix("content-length:") {
                        length = value.trim().parse().unwrap();
                    }
                    if line.trim().is_empty() {
                        break;
                    }
                }
                if request.starts_with("POST /event") {
                    let mut body = vec![0; length];
                    reader.read_exact(&mut body).unwrap();
                    kept.lock().unwrap().push(String::from_utf8(body).unwrap());
                    stream
                        .write_all(b"HTTP/1.0 204 No Content\r\nContent-Length: 0\r\n\r\n")
                        .unwrap();
                } else if let Some((index, width, height, pixels, status)) = {
                    requests.lock().unwrap().push(request.clone());
                    frames.next()
                } {
                    let head = format!(
                        "HTTP/1.0 200 OK\r\nContent-Length: {}\r\nX-Frame: {index}\r\nX-Width: {width}\r\n\
                         X-Height: {height}\r\nX-Status: {status}\r\n\r\n",
                        pixels.len()
                    );
                    stream.write_all(head.as_bytes()).unwrap();
                    stream.write_all(&pixels).unwrap();
                } else {
                    thread::sleep(Duration::from_millis(20));
                    stream
                        .write_all(b"HTTP/1.0 204 No Content\r\nContent-Length: 0\r\n\r\n")
                        .unwrap();
                }
            }
        });
        (url, posted, asked)
    }

    fn within<T>(mut found: impl FnMut() -> Option<T>) -> T {
        let start = Instant::now();
        loop {
            if let Some(value) = found() {
                return value;
            }
            assert!(start.elapsed() < Duration::from_secs(10), "nothing arrived in ten seconds");
            thread::sleep(Duration::from_millis(5));
        }
    }

    #[test]
    fn the_newest_frame_is_taken_and_a_status_alone_keeps_its_pixels() {
        let status = "%7B%22name%22%3A%20%22dot%22%2C%20%22width%22%3A%202.0%2C%20%22height%22%3A%201.0%2C%20\
                      %22time%22%3A%200.5%2C%20%22playing%22%3A%20true%2C%20%22error%22%3A%20null%7D";
        let failed = "%7B%22width%22%3A%202.0%2C%20%22height%22%3A%201.0%2C%20%22error%22%3A%20%22drawing%20failed%22%7D";
        let red = vec![255, 0, 0, 255, 255, 0, 0, 255];
        let blue = vec![0, 0, 255, 255, 0, 0, 255, 255];
        let (url, _, _) = serve(vec![
            (1, 2, 1, red, status),
            (2, 2, 1, blue.clone(), status),
            (3, 0, 0, Vec::new(), failed),
        ]);
        let mut link = Link::open(&url);
        let mut last = None;
        let frame = within(|| {
            last = link.take().or(last.take());
            last.clone().filter(|frame: &Frame| frame.index == 3)
        });
        assert_eq!((frame.width, frame.height), (2, 1));
        assert_eq!(frame.pixels, blue);
        assert_eq!(frame.status.error.as_deref(), Some("drawing failed"));
        assert_eq!(frame.status.name, "");
    }

    #[test]
    fn frames_come_without_their_pixels_while_none_are_wanted() {
        let status = "%7B%22width%22%3A%202.0%2C%20%22height%22%3A%201.0%7D";
        let (url, _, asked) = serve(vec![(7, 2, 1, vec![255, 0, 0, 255, 255, 0, 0, 255], status)]);
        let last = |wanted: &'static str| {
            let asked = asked.clone();
            move || asked.lock().unwrap().last().filter(|request| request.contains(wanted)).map(|_| ())
        };
        let link = Link::open(&url);
        within(last("after=7&pixels=rgba8"));
        link.pixels(false);
        within(last("after=7&pixels=none"));
        // The frame that stands was last taken without its pixels, so it
        // is asked for again with them.
        link.pixels(true);
        within(last("after=0&pixels=rgba8"));
    }

    #[test]
    fn a_sketch_that_is_not_there_is_lost_until_it_answers() {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        drop(listener);
        let mut link = Link::open(&format!("http://{address}/"));
        assert_eq!(link.lost(), None);
        within(|| {
            link.take();
            matches!(link.lost(), Some(Lost::Silent(reason)) if !reason.is_empty()).then_some(())
        });
        // It is told of once, however often it is asked.
        thread::sleep(RETRY * 3);
        assert!(link.arrivals.try_recv().is_err());
        assert!(matches!(link.lost(), Some(Lost::Silent(_))));
        // One that answers with no frame yet is there.
        let listener = TcpListener::bind(address).unwrap();
        thread::spawn(move || {
            for stream in listener.incoming() {
                let mut stream = stream.unwrap();
                let _ = stream.read(&mut [0; 1024]);
                let _ = stream.write_all(b"HTTP/1.0 204 No Content\r\nContent-Length: 0\r\n\r\n");
                thread::sleep(Duration::from_millis(20));
            }
        });
        within(|| {
            assert_eq!(link.take(), None);
            link.lost().is_none().then_some(())
        });
    }

    #[test]
    fn what_answers_as_no_sketch_does_is_told_apart_from_silence() {
        let (url, _, _) = serve(vec![(1, 2, 1, vec![0; 8], "no%20status")]);
        let mut link = Link::open(&url);
        within(|| {
            link.take();
            matches!(link.lost(), Some(Lost::Garbled(reason)) if reason.contains("status")).then_some(())
        });
    }

    #[test]
    fn input_is_posted_in_order_as_the_sketch_reads_it() {
        let (url, posted, _) = serve(Vec::new());
        let link = Link::open(&url);
        link.send(Input::Key {
            key: "ArrowLeft".into(),
            pressed: true,
        });
        link.send(Input::Pointer {
            x: 3.5,
            y: 4.0,
            pressed: Some(true),
            inside: true,
            button: 2,
        });
        link.send(Input::Wheel {
            delta_x: 0.0,
            delta_y: 40.0,
        });
        link.send(Input::View { pixel_ratio: 0.25 });
        link.send(Input::Command { name: "restart" });
        let posted = within(|| Some(posted.lock().unwrap().clone()).filter(|posted| posted.len() == 5));
        assert_eq!(
            posted,
            [
                r#"{"type":"key","key":"ArrowLeft","pressed":true}"#,
                r#"{"type":"pointer","x":3.5,"y":4.0,"pressed":true,"inside":true,"button":2}"#,
                r#"{"type":"wheel","delta_x":0.0,"delta_y":40.0}"#,
                r#"{"type":"view","pixel_ratio":0.25}"#,
                r#"{"type":"command","name":"restart"}"#,
            ]
        );
    }

    #[test]
    fn a_press_is_posted_where_it_was_however_many_moves_follow_it() {
        let (url, posted, _) = serve(Vec::new());
        let link = Link::open(&url);
        let at = |x: f32, pressed| Input::Pointer {
            x,
            y: 0.0,
            pressed,
            inside: true,
            button: 0,
        };
        for x in 0..50 {
            link.send(at(x as f32, None));
        }
        link.send(at(50.0, Some(true)));
        for x in 51..100 {
            link.send(at(x as f32, None));
        }
        link.send(at(100.0, Some(false)));
        let posted = within(|| {
            Some(posted.lock().unwrap().clone()).filter(|posted| posted.last().is_some_and(|last| last.contains("false")))
        });
        let presses: Vec<_> = posted.iter().filter(|body| !body.contains("null")).collect();
        assert_eq!(
            presses,
            [
                r#"{"type":"pointer","x":50.0,"y":0.0,"pressed":true,"inside":true,"button":0}"#,
                r#"{"type":"pointer","x":100.0,"y":0.0,"pressed":false,"inside":true,"button":0}"#,
            ]
        );
        // The last of the moves before each is posted before it.
        for (before, x) in [("99.0", 100), ("49.0", 50)] {
            let at = posted.iter().position(|body| body.contains(&format!("\"x\":{x}.0"))).unwrap();
            assert!(posted[at - 1].contains(before), "{} is before {x}", posted[at - 1]);
        }
    }
}
