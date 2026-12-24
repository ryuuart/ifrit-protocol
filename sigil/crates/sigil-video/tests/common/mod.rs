//! Clips the tests write for themselves and what is read back off a frame
//! of one.
//!
//! A clip that a `Writer` makes is written by one. Those that ask for more
//! than it does, such as frames of uneven length or turned on their side,
//! and those in codings it does not write, have writers of their own here.
//!
//! Each frame of a clip carries its number as eight blocks along its upper
//! half, white for a one and black for a nought, and a colour in each
//! eighth of its lower half.
#![allow(dead_code)]

#[cfg(target_os = "macos")]
mod apple;
mod ffmpeg;

use std::io::Write;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicUsize, Ordering};

use sigil_compositor::Gpu;
use sigil_video::{Settings, Writer};

/// The colours along the lower half of a frame, red, green, blue.
pub const COLORS: [[u8; 3]; 8] = [
    [255, 0, 0],
    [0, 255, 0],
    [0, 0, 255],
    [128, 128, 128],
    [255, 255, 255],
    [0, 0, 0],
    [200, 90, 30],
    [30, 90, 200],
];

/// The machine's device, or none, said by the name of the test that is
/// skipped for want of it. It is said past the test runner, which keeps
/// what a test that passes prints to itself.
pub fn device(test: &str) -> Option<Gpu> {
    match Gpu::headless() {
        Ok(gpu) => Some(gpu),
        Err(problem) => {
            let _ = writeln!(std::io::stderr(), "skipped: {test}: {}", problem.message());
            None
        }
    }
}

/// As [`device`], for a test that also needs FFmpeg's programs and what
/// they write VP8 and VP9 with.
pub fn device_and_ffmpeg(test: &str) -> Option<Gpu> {
    let lacking = |program: &str, needed: &str| match Command::new(program).arg("-encoders").output() {
        Err(problem) => Some(format!("{program} could not be started: {problem}")),
        Ok(told) => (!String::from_utf8_lossy(&told.stdout).contains(needed)).then(|| format!("{program} has no {needed}")),
    };
    if let Some(reason) = lacking("ffmpeg", "libvpx-vp9").or_else(|| lacking("ffprobe", "")) {
        let _ = writeln!(std::io::stderr(), "skipped: {test}: {reason}");
        return None;
    }
    device(test)
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Coding {
    H264,
    /// Keeps alpha, and hands it back not multiplied into the colour.
    ProRes4444,
    /// Keeps alpha.
    HevcWithAlpha,
    /// This and the ones after it are written by ffmpeg, as WebM, which
    /// tells time in thousandths of a second.
    Vp8,
    Vp8WithAlpha,
    Vp9,
    Vp9WithAlpha,
}

/// What clip to write.
#[derive(Clone, Debug)]
pub struct Clip {
    /// When each frame starts, in ticks of `clock`, and last when the last
    /// one is over.
    pub times: Vec<i64>,
    /// Ticks to a second.
    pub clock: i32,
    pub coding: Coding,
    pub width: usize,
    pub height: usize,
    /// How the file says its frames are turned: an affine transform's a, b,
    /// c, d, tx and ty.
    pub transform: [f64; 6],
    /// The shape of a pixel, across to down.
    pub pixel: (i32, i32),
    /// The part of a frame that is meant to be seen, in its middle.
    pub seen: Option<(i32, i32)>,
    /// Whether its colours are written as those of a wide display and not
    /// as sRGB's.
    pub wide: bool,
    /// Whether it has a sound track.
    pub sound: bool,
    /// How many frames there may be between two that stand alone, where it
    /// matters.
    pub apart: Option<i32>,
    /// Whether what is needed to open the file is written after the
    /// frames.
    pub header_last: bool,
}

impl Clip {
    /// `frames` frames, each `ticks` long by a clock of `clock` ticks a
    /// second.
    pub fn new(frames: i64, ticks: i64, clock: i32) -> Self {
        Self {
            times: (0..=frames).map(|frame| frame * ticks).collect(),
            clock,
            coding: Coding::H264,
            width: 128,
            height: 96,
            transform: [1.0, 0.0, 0.0, 1.0, 0.0, 0.0],
            pixel: (1, 1),
            seen: None,
            wide: false,
            sound: false,
            apart: None,
            header_last: false,
        }
    }

    pub fn frames(&self) -> usize {
        self.times.len() - 1
    }

    /// When a frame starts, in seconds.
    pub fn time(&self, frame: usize) -> f64 {
        self.times[frame] as f64 / f64::from(self.clock)
    }

    /// How long each frame is, in ticks, where all are of one length.
    fn step(&self) -> Option<i64> {
        let step = self.times.get(1)? - self.times[0];
        self.times.windows(2).all(|pair| pair[1] - pair[0] == step).then_some(step)
    }

    /// Whether nothing is asked of the file that a `Writer` does not do.
    fn is_plain(&self) -> bool {
        self.step().is_some_and(|step| step > 0)
            && (self.transform, self.pixel, self.seen) == ([1.0, 0.0, 0.0, 1.0, 0.0, 0.0], (1, 1), None)
            && !(self.wide || self.sound || self.header_last || self.apart.is_some())
    }

    fn keeps_alpha(&self) -> bool {
        !matches!(self.coding, Coding::H264 | Coding::Vp8 | Coding::Vp9)
    }

    /// Writes the clip and answers its file, which is removed when it is
    /// let go.
    pub fn write(&self, name: &str) -> File {
        if matches!(self.coding, Coding::Vp8 | Coding::Vp8WithAlpha | Coding::Vp9 | Coding::Vp9WithAlpha) {
            let file = File::new(&format!("{name}.webm"));
            self.convert(file.path());
            return file;
        }
        // An mp4 keeps no alpha and takes sound only once it has been coded.
        let is_mp4 = self.coding == Coding::H264 && !self.sound;
        let file = File::new(&format!("{name}.{}", if is_mp4 { "mp4" } else { "mov" }));
        if !self.is_plain() {
            #[cfg(target_os = "macos")]
            self.encode(file.path());
            return file;
        }
        let rate = (self.clock as u32, self.step().unwrap() as u32);
        let mut settings = Settings::new(self.width as u32, self.height as u32, rate);
        settings.coding = Some(match self.coding {
            Coding::ProRes4444 => sigil_video::Coding::ProRes4444,
            Coding::HevcWithAlpha => sigil_video::Coding::Hevc,
            _ => sigil_video::Coding::H264,
        });
        let mut writer = Writer::create(file.path(), &settings).unwrap();
        let mut pixels = vec![0; self.width * self.height * 4];
        for frame in 0..self.frames() {
            self.paint(frame, &mut pixels);
            writer.write_pixels(&pixels).unwrap();
        }
        writer.finish().unwrap();
        file
    }

    /// Draws a frame's number and colours as rows of red, green, blue and
    /// alpha, the colour not multiplied by it. A clip that keeps alpha is
    /// half see-through on its left.
    pub fn paint(&self, frame: usize, rows: &mut [u8]) {
        for (y, row) in rows.chunks_exact_mut(self.width * 4).enumerate() {
            for (x, pixel) in row.as_chunks_mut::<4>().0.iter_mut().enumerate() {
                let block = x * 8 / self.width;
                let [red, green, blue] = if y >= self.height / 2 {
                    COLORS[block]
                } else if frame >> (7 - block) & 1 == 1 {
                    [255; 3]
                } else {
                    [0; 3]
                };
                let alpha = if self.keeps_alpha() && x < self.width / 2 { 128 } else { 255 };
                *pixel = [red, green, blue, alpha];
            }
        }
    }
}

/// Writes a second of silence as a sound file.
pub fn silence(name: &str) -> File {
    let samples = [0_u8; 16000];
    let length = samples.len() as u32;
    let mut wave = b"RIFF".to_vec();
    wave.extend((36 + length).to_le_bytes());
    // One channel of 8000 samples a second, two bytes each.
    wave.extend(b"WAVEfmt \x10\0\0\0\x01\0\x01\0\x40\x1f\0\0\x80\x3e\0\0\x02\0\x10\0data");
    wave.extend(length.to_le_bytes());
    wave.extend(samples);
    let file = File::new(name);
    std::fs::write(file.path(), wave).unwrap();
    file
}

/// A file of a test's own, in a folder of its own, both removed when it is
/// let go.
#[derive(Debug)]
pub struct File {
    folder: PathBuf,
    path: PathBuf,
}

impl File {
    pub fn new(name: &str) -> Self {
        static COUNT: AtomicUsize = AtomicUsize::new(0);
        let number = COUNT.fetch_add(1, Ordering::Relaxed);
        let folder = std::env::temp_dir().join(format!("sigil-video-{}-{number}", std::process::id()));
        let _ = std::fs::remove_dir_all(&folder);
        std::fs::create_dir_all(&folder).unwrap();
        let path = folder.join(name);
        Self { folder, path }
    }

    pub fn path(&self) -> &Path {
        &self.path
    }
}

impl Drop for File {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.folder);
    }
}

/// A frame's pixels, read back as the device holds them.
#[derive(Debug)]
pub struct Pixels {
    width: usize,
    height: usize,
    bytes: Vec<u8>,
}

impl Pixels {
    pub fn read(gpu: &Gpu, texture: &wgpu::Texture) -> Self {
        assert_eq!(texture.format(), wgpu::TextureFormat::Bgra8Unorm);
        let (width, height) = (texture.width(), texture.height());
        let row = (width * 4).next_multiple_of(wgpu::COPY_BYTES_PER_ROW_ALIGNMENT);
        let buffer = gpu.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("frame read back"),
            size: u64::from(row * height),
            usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
            mapped_at_creation: false,
        });
        let mut encoder = gpu.device.create_command_encoder(&wgpu::CommandEncoderDescriptor::default());
        encoder.copy_texture_to_buffer(
            texture.as_image_copy(),
            wgpu::TexelCopyBufferInfo {
                buffer: &buffer,
                layout: wgpu::TexelCopyBufferLayout {
                    offset: 0,
                    bytes_per_row: Some(row),
                    rows_per_image: None,
                },
            },
            texture.size(),
        );
        gpu.queue.submit([encoder.finish()]);
        buffer.map_async(wgpu::MapMode::Read, .., |mapped| mapped.unwrap());
        gpu.device.poll(wgpu::PollType::wait_indefinitely()).unwrap();
        let mapped = buffer.get_mapped_range(..).unwrap();
        let bytes = mapped.chunks_exact(row as usize).flat_map(|row| row[..width as usize * 4].to_vec()).collect();
        Self {
            width: width as usize,
            height: height as usize,
            bytes,
        }
    }

    /// The colour at a place given in fractions of the frame's sides: red,
    /// green, blue, alpha, as the texture holds them.
    pub fn at(&self, across: f64, down: f64) -> [u8; 4] {
        let (x, y) = ((across * self.width as f64) as usize, (down * self.height as f64) as usize);
        let at = (y * self.width + x) * 4;
        [self.bytes[at + 2], self.bytes[at + 1], self.bytes[at], self.bytes[at + 3]]
    }

    /// The number the frame carries.
    pub fn number(&self) -> usize {
        (0..8).fold(0, |number, block| {
            number * 2 + usize::from(self.at((f64::from(block) + 0.5) / 8.0, 0.25)[1] > 100)
        })
    }
}

/// Whether two colours are one but for what coding them loses.
pub fn near(one: [u8; 4], other: [u8; 4]) -> bool {
    one.iter().zip(other).all(|(one, other)| one.abs_diff(other) <= 4)
}
