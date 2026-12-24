use std::io::{self, BufRead, BufReader, Write};
use std::path::{Path, PathBuf};
use std::process::{ChildStderr, Command, Stdio};
use std::sync::Arc;
use std::sync::mpsc::channel;
use std::thread::{self, JoinHandle};

use super::program::{command, file_name, missing, output, spawn};
use crate::closing::Closing;
use crate::coding::{Coding, Container, Plan};
use crate::deliver::{Alpha, Deliver, FORMAT, lay};
use crate::encoder::wait;
use crate::Error;

/// Makes the bytes of frames, which is what a pipe takes.
#[derive(Debug)]
pub(crate) struct Intake {
    width: u32,
    height: u32,
    alpha: Alpha,
}

/// The pixels of a frame, in rows of blue, green, red and alpha.
#[derive(Debug)]
pub(crate) enum Drawn {
    Bytes(Vec<u8>),
    /// Rows the device lays into `buffer`, `row` bytes from one to the next,
    /// of which `width` count.
    Copied {
        device: wgpu::Device,
        submitted: wgpu::SubmissionIndex,
        buffer: wgpu::Buffer,
        row: usize,
        width: usize,
    },
}

impl Intake {
    pub(crate) fn new(plan: &Plan) -> Self {
        Self {
            width: plan.width,
            height: plan.height,
            alpha: plan.alpha,
        }
    }

    pub(crate) fn pixels(&self, rgba: &[u8]) -> Drawn {
        let mut rows = vec![0; rgba.len()];
        lay(rgba, self.width, self.alpha, &mut rows, self.width as usize * 4);
        Drawn::Bytes(rows)
    }

    pub(crate) fn texture(&self, deliver: &Deliver, queue: &wgpu::Queue, frame: &wgpu::Texture) -> Drawn {
        let device = &deliver.device;
        let size = wgpu::Extent3d {
            width: self.width,
            height: self.height,
            depth_or_array_layers: 1,
        };
        let drawn = device.create_texture(&wgpu::TextureDescriptor {
            label: Some("video written"),
            size,
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: FORMAT,
            usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::COPY_SRC,
            view_formats: &[],
        });
        let width = self.width * 4;
        let row = width.next_multiple_of(wgpu::COPY_BYTES_PER_ROW_ALIGNMENT);
        let buffer = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("video written"),
            size: u64::from(row) * u64::from(self.height),
            usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
            mapped_at_creation: false,
        });
        let mut encoder =
            device.create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("video written") });
        deliver.draw(frame, &drawn, &mut encoder);
        encoder.copy_texture_to_buffer(
            drawn.as_image_copy(),
            wgpu::TexelCopyBufferInfo {
                buffer: &buffer,
                layout: wgpu::TexelCopyBufferLayout {
                    offset: 0,
                    bytes_per_row: Some(row),
                    rows_per_image: None,
                },
            },
            size,
        );
        Drawn::Copied {
            device: device.clone(),
            submitted: queue.submit([encoder.finish()]),
            buffer,
            row: row as usize,
            width: width as usize,
        }
    }
}

/// An `ffmpeg` at work, coding the pictures it is handed.
#[derive(Debug)]
pub(crate) struct Encoder {
    path: PathBuf,
    /// What holds the running program.
    closing: Arc<Closing>,
    /// Where pictures are handed over, until the last has been.
    pictures: Option<Pictures>,
    /// The thread that listens to what the program says went wrong, until
    /// it has been heard out.
    listening: Option<JoinHandle<Option<String>>>,
}

impl Encoder {
    pub(crate) fn start(path: &Path, unfinished: &Path, plan: &Plan, closing: &Arc<Closing>) -> Result<Self, Error> {
        let encoder = encoder(plan.coding);
        // Asked first, because a program that has not got it says so only
        // once it has been handed pictures.
        let told = output(path, "ffmpeg", command("ffmpeg").args(["-h", &format!("encoder={encoder}")]))?;
        if !String::from_utf8_lossy(&told.stdout).contains(&format!("Encoder {encoder} ")) {
            return Err(Error::Encode {
                path: path.to_owned(),
                reason: format!("the ffmpeg that is installed was built without {encoder}, which codes {}", plan.coding),
            });
        }
        let mut command = command("ffmpeg");
        command.args(["-nostats", "-loglevel", "error", "-y"]);
        command.args(["-f", "rawvideo", "-pixel_format", "bgra"]);
        command.args(["-video_size", &format!("{}x{}", plan.width, plan.height)]);
        command.args(["-framerate", &format!("{}/{}", plan.frame_rate.0, plan.frame_rate.1)]);
        // Each picture is written once, at the time its place in line says.
        command.args(["-i", "pipe:0", "-fps_mode", "passthrough"]);
        coded(&mut command, plan, encoder);
        command.args(["-f", plan.container.extension()]).arg(file_name(unfinished));

        let mut held = None;
        let running = pictures(&mut command).and_then(|handing| {
            closing.run(|| {
                command.stdout(Stdio::null());
                let mut child = spawn(&mut command)?;
                held = handing(&mut child).zip(child.stderr.take());
                Ok(child)
            })
        });
        // The command holds the other end of what pictures are handed over
        // by, and the program is to be the only one that does.
        drop(command);
        running.map_err(|problem| missing(path, "ffmpeg", &problem))?;
        let mut started = Self {
            path: path.to_owned(),
            closing: Arc::clone(closing),
            pictures: None,
            listening: None,
        };
        // None is running only where the writer is being dropped.
        if let Some((pictures, log)) = held {
            started.pictures = Some(pictures);
            let listening = thread::Builder::new().name("sigil video log".to_owned()).spawn(move || first_said(log));
            started.listening = Some(listening.map_err(|problem| missing(path, "ffmpeg", &problem))?);
        }
        Ok(started)
    }

    pub(crate) fn write(&mut self, drawn: &Drawn) -> Result<(), Error> {
        let handed = match drawn {
            Drawn::Bytes(rows) => self.hand_over(rows),
            Drawn::Copied {
                device,
                submitted,
                buffer,
                row,
                width,
            } => {
                let refused = |reason: String| Error::Device { reason };
                let (answer, mapped) = channel();
                buffer.map_async(wgpu::MapMode::Read, .., move |outcome| drop(answer.send(outcome)));
                wait(device, submitted)?;
                mapped
                    .recv()
                    .map_err(|_| refused("it dropped the read of a frame".to_owned()))?
                    .map_err(|problem| refused(format!("a frame could not be read back: {problem}")))?;
                let rows = buffer
                    .get_mapped_range(..)
                    .map_err(|problem| refused(format!("a frame could not be read back: {problem}")))?;
                if row == width {
                    self.hand_over(&rows)
                } else {
                    rows.chunks_exact(*row).try_for_each(|row| self.hand_over(&row[..*width]))
                }
            }
        };
        handed.map_err(|problem| self.failed(&problem.to_string()))
    }

    fn hand_over(&mut self, bytes: &[u8]) -> io::Result<()> {
        self.pictures.as_mut().map_or(Ok(()), |pictures| pictures.write_all(bytes))
    }

    pub(crate) fn finish(mut self) -> Result<(), Error> {
        if let Some(pictures) = self.pictures.take() {
            over(pictures);
        }
        match self.closing.reap(true) {
            Some(status) if status.success() => Ok(()),
            Some(status) => Err(self.failed(&status.to_string())),
            None => Err(self.failed("ffmpeg was not running")),
        }
    }

    /// Ends the program and answers what it said went wrong, or `seen`,
    /// which is what was seen of it, where it said nothing.
    fn failed(&mut self, seen: &str) -> Error {
        // One that has ended by itself is not hurt by being ended.
        self.closing.reap(false);
        let said = self.listening.take().and_then(|listening| listening.join().ok()).flatten();
        Error::Encode {
            path: self.path.clone(),
            reason: said.unwrap_or_else(|| format!("ffmpeg stopped and does not say why: {seen}")),
        }
    }
}

impl Drop for Encoder {
    fn drop(&mut self) {
        self.closing.reap(false);
        if let Some(listening) = self.listening.take() {
            let _ = listening.join();
        }
    }
}

/// What FFmpeg calls the encoder a coding is written with.
fn encoder(coding: Coding) -> &'static str {
    match coding {
        Coding::H264 => "libx264",
        Coding::Hevc => "libx265",
        Coding::ProRes4444 => "prores_ks",
        Coding::Vp9 => "libvpx-vp9",
        Coding::Gif => "gif",
    }
}

/// Says how the pictures are to be coded.
fn coded(command: &mut Command, plan: &Plan, encoder: &str) {
    let alpha = plan.has_alpha();
    if plan.coding == Coding::Gif {
        // Each frame has colours of its own, so that a frame is written as
        // it comes and none is held back for the sake of the others. The
        // pattern that stands for the colours between them keeps its place
        // from frame to frame, so what stands still does.
        let clear = u8::from(alpha);
        command.args([
            "-vf",
            &format!(
                "split[all][seen];[all]palettegen=stats_mode=single:reserve_transparent={clear}[colors];                 [seen][colors]paletteuse=new=1:alpha_threshold=128:dither=bayer:bayer_scale=3"
            ),
        ]);
        return;
    }
    let pixels = match (plan.coding, alpha) {
        (Coding::ProRes4444, true) => "yuva444p10le",
        (Coding::ProRes4444, false) => "yuv444p10le",
        (_, true) => "yuva420p",
        (_, false) => "yuv420p",
    };
    command.args([
        "-vf",
        &format!(
            "scale=out_color_matrix=bt709:out_range=tv,format={pixels},\
             setparams=color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709"
        ),
    ]);
    command.args(["-color_primaries", "bt709", "-color_trc", "iec61966-2-1", "-colorspace", "bt709"]);
    command.args(["-c:v", encoder]);
    let quality = match plan.coding {
        Coding::H264 => "18",
        Coding::Hevc => "20",
        Coding::Vp9 => "24",
        Coding::ProRes4444 | Coding::Gif => "",
    };
    match plan.bit_rate {
        _ if quality.is_empty() => {}
        Some(bits) => drop(command.args(["-b:v", &bits.to_string()])),
        None => drop(command.args(["-crf", quality, "-b:v", "0"])),
    }
    let apart = plan.keyframes_apart().to_string();
    match plan.coding {
        Coding::Vp9 => {
            // Frames that stand alone are at fixed places, because the
            // colour and the alpha of a file are coded apart and each would
            // choose places of its own: a reader that seeks needs both.
            command.args(["-g", &apart, "-keyint_min", &apart, "-deadline", "good", "-cpu-used", "4", "-row-mt", "1"]);
            if alpha {
                // This coding keeps no alpha beside a picture that is not
                // shown.
                command.args(["-auto-alt-ref", "0"]);
            }
        }
        Coding::H264 | Coding::Hevc => {
            command.args(["-g", &apart]);
            if plan.coding == Coding::Hevc {
                // The name the Mac's players know it by, and quiet.
                command.args(["-tag:v", "hvc1", "-x265-params", "log-level=error"]);
            }
        }
        Coding::ProRes4444 => {
            command.args(["-profile:v", "4444", "-vendor", "apl0"]);
        }
        Coding::Gif => {}
    }
    if plan.container == Container::Mp4 {
        // What is needed to show the file is put before its pictures.
        command.args(["-movflags", "+faststart"]);
    }
}

/// What a program says first of what went wrong, once it has said it all:
/// it stands still when nobody listens.
fn first_said(log: ChildStderr) -> Option<String> {
    let mut lines = BufReader::new(log).split(b'\n').map_while(Result::ok);
    let first = lines.find(|line| !line.trim_ascii().is_empty());
    lines.for_each(drop);
    let first = String::from_utf8_lossy(&first?).into_owned();
    // Who in the program said it stands before it.
    Some(first.rsplit_once("] ").map_or(first.as_str(), |(_, said)| said).trim().to_owned())
}

/// The end of a line of bytes that pictures are handed over by.
///
/// The program knows that there are no more by the line having an end. That
/// of a pipe is there once everyone has let go of it, and where the system
/// cannot make a pipe closed to other programs in one step, any program of
/// this process that is started between the two steps holds on to it. A
/// socket can be told that nothing more comes, whoever holds it.
#[cfg(unix)]
type Pictures = std::os::unix::net::UnixStream;
#[cfg(not(unix))]
type Pictures = std::process::ChildStdin;

/// Readies `command` to be handed pictures, and answers how to come by this
/// end once it has been started.
#[cfg(unix)]
fn pictures(command: &mut Command) -> io::Result<impl FnOnce(&mut std::process::Child) -> Option<Pictures> + use<>> {
    let (this, other) = Pictures::pair()?;
    command.stdin(Stdio::from(std::os::fd::OwnedFd::from(other)));
    Ok(move |_: &mut std::process::Child| Some(this))
}

#[cfg(not(unix))]
fn pictures(command: &mut Command) -> io::Result<impl FnOnce(&mut std::process::Child) -> Option<Pictures> + use<>> {
    command.stdin(Stdio::piped());
    Ok(|child: &mut std::process::Child| child.stdin.take())
}

/// Tells the program that nothing more comes.
#[cfg(unix)]
fn over(pictures: Pictures) {
    // One that has gone away needs no telling.
    let _ = pictures.shutdown(std::net::Shutdown::Write);
}

#[cfg(not(unix))]
fn over(pictures: Pictures) {
    drop(pictures);
}
