//! Clips the tests write for themselves with the system's own writer, and
//! what is read back off a frame of one.
//!
//! Each frame of a clip carries its number as eight blocks along its upper
//! half, white for a one and black for a nought, and a colour in each
//! eighth of its lower half.
#![allow(unsafe_code, dead_code)]

use std::io::Write;
use std::path::{Path, PathBuf};
use std::sync::mpsc;
use std::time::Duration;

use block2::RcBlock;
use objc2::{AnyThread, Message};
use objc2::rc::{Retained, autoreleasepool};
use objc2::runtime::AnyObject;
use objc2_av_foundation::*;
use objc2_core_foundation::{CFRetained, CGAffineTransform};
use objc2_core_media::CMTime;
use objc2_core_video::*;
use objc2_foundation::{NSDictionary, NSNumber, NSString, NSURL};
use sigil_compositor::Gpu;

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

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Coding {
    H264,
    /// Keeps alpha, and hands it back not multiplied into the colour.
    ProRes4444,
    /// Keeps alpha.
    HevcWithAlpha,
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
    /// How the file says its frames are turned.
    pub transform: CGAffineTransform,
    /// The shape of a pixel, across to down.
    pub pixel: (i32, i32),
    /// The part of a frame that is meant to be seen, in its middle.
    pub seen: Option<(i32, i32)>,
    /// Whether its colours are written as those of a wide display and not
    /// as sRGB's.
    pub wide: bool,
    /// Whether it has a sound track.
    pub sound: bool,
    /// How many frames there may be between two that stand alone.
    pub apart: i32,
    /// Whether what is needed to open the file is written before the
    /// frames.
    pub header_first: bool,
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
            transform: CGAffineTransform {
                a: 1.0,
                b: 0.0,
                c: 0.0,
                d: 1.0,
                tx: 0.0,
                ty: 0.0,
            },
            pixel: (1, 1),
            seen: None,
            wide: false,
            sound: false,
            apart: 45,
            header_first: false,
        }
    }

    pub fn frames(&self) -> usize {
        self.times.len() - 1
    }

    /// When a frame starts, in seconds.
    pub fn time(&self, frame: usize) -> f64 {
        self.times[frame] as f64 / f64::from(self.clock)
    }

    /// Whether the file is an mp4, which keeps no alpha and takes sound
    /// only once it has been coded.
    fn is_mp4(&self) -> bool {
        self.coding == Coding::H264 && !self.sound
    }

    /// Writes the clip and answers its file, which is removed when it is
    /// let go.
    pub fn write(&self, name: &str) -> File {
        let extension = if self.is_mp4() { "mp4" } else { "mov" };
        let file = File::new(&format!("{name}.{extension}"));
        autoreleasepool(|_| self.encode(file.path()));
        file
    }

    fn encode(&self, path: &Path) {
        let url = NSURL::from_file_path(path).unwrap();
        // SAFETY: the writer is given the settings its documentation names,
        // is used on this thread only, and each buffer is written to while
        // it is locked, inside its own rows.
        unsafe {
            let kind = if self.is_mp4() { AVFileTypeMPEG4 } else { AVFileTypeQuickTimeMovie };
            let writer = AVAssetWriter::assetWriterWithURL_fileType_error(&url, kind.unwrap()).unwrap();
            writer.setShouldOptimizeForNetworkUse(self.header_first);
            let input = AVAssetWriterInput::assetWriterInputWithMediaType_outputSettings(
                AVMediaTypeVideo.unwrap(),
                Some(&self.settings()),
            );
            input.setTransform(self.transform);
            input.setMediaTimeScale(self.clock);
            let format: Retained<AnyObject> = NSNumber::new_u32(kCVPixelFormatType_32BGRA).into();
            let attributes = NSDictionary::from_retained_objects(
                &[&*NSString::from_str(&kCVPixelBufferPixelFormatTypeKey.to_string())],
                &[format],
            );
            let adaptor = AVAssetWriterInputPixelBufferAdaptor::initWithAssetWriterInput_sourcePixelBufferAttributes(
                AVAssetWriterInputPixelBufferAdaptor::alloc(),
                &input,
                Some(&attributes),
            );
            writer.addInput(&input);
            let tone = self.sound.then(|| {
                let input = AVAssetWriterInput::assetWriterInputWithMediaType_outputSettings(AVMediaTypeAudio.unwrap(), None);
                writer.addInput(&input);
                input
            });
            assert!(writer.startWriting(), "the writer did not start: {:?}", writer.error());
            writer.startSessionAtSourceTime(CMTime::new(0, self.clock));
            let pool = adaptor.pixelBufferPool().expect("a writer that has started has a pool");
            for frame in 0..self.frames() {
                while !input.isReadyForMoreMediaData() {
                    std::thread::sleep(Duration::from_micros(200));
                }
                let mut buffer: *mut CVPixelBuffer = std::ptr::null_mut();
                assert_eq!(CVPixelBufferPool::create_pixel_buffer(None, &pool, (&mut buffer).into()), 0);
                let buffer = CFRetained::from_raw(std::ptr::NonNull::new(buffer).unwrap());
                self.draw(&buffer, frame);
                assert!(
                    adaptor.appendPixelBuffer_withPresentationTime(&buffer, CMTime::new(self.times[frame], self.clock)),
                    "frame {frame} was not taken: {:?}",
                    writer.error()
                );
            }
            input.markAsFinished();
            if let Some(input) = tone {
                copy_sound(&input);
            }
            writer.endSessionAtSourceTime(CMTime::new(*self.times.last().unwrap(), self.clock));
            let (done, finished) = mpsc::channel();
            writer.finishWritingWithCompletionHandler(&RcBlock::new(move || done.send(()).unwrap()));
            finished.recv().unwrap();
            assert_eq!(writer.status(), AVAssetWriterStatus::Completed, "{:?}", writer.error());
        }
    }

    unsafe fn settings(&self) -> Retained<NSDictionary<NSString, AnyObject>> {
        let number = |value: i32| -> Retained<AnyObject> { NSNumber::new_i32(value).into() };
        // SAFETY: constants of the framework's.
        unsafe {
            let coding = match self.coding {
                Coding::H264 => AVVideoCodecTypeH264,
                Coding::ProRes4444 => AVVideoCodecTypeAppleProRes4444,
                Coding::HevcWithAlpha => AVVideoCodecTypeHEVCWithAlpha,
            };
            let color = NSDictionary::from_slices(
                &[AVVideoColorPrimariesKey.unwrap(), AVVideoTransferFunctionKey.unwrap(), AVVideoYCbCrMatrixKey.unwrap()],
                &[
                    if self.wide { AVVideoColorPrimaries_P3_D65 } else { AVVideoColorPrimaries_ITU_R_709_2 }.unwrap(),
                    AVVideoTransferFunction_ITU_R_709_2.unwrap(),
                    AVVideoYCbCrMatrix_ITU_R_709_2.unwrap(),
                ],
            );
            let mut keys = vec![
                AVVideoCodecKey.unwrap(),
                AVVideoWidthKey.unwrap(),
                AVVideoHeightKey.unwrap(),
                AVVideoColorPropertiesKey.unwrap(),
            ];
            let mut values: Vec<Retained<AnyObject>> = vec![
                coding.unwrap().retain().into(),
                number(self.width as i32),
                number(self.height as i32),
                color.into(),
            ];
            if self.coding == Coding::H264 {
                let apart = NSDictionary::from_retained_objects(
                    &[AVVideoMaxKeyFrameIntervalKey.unwrap()],
                    &[number(self.apart)],
                );
                keys.push(AVVideoCompressionPropertiesKey.unwrap());
                values.push(apart.into());
            }
            if self.pixel != (1, 1) {
                let shape = NSDictionary::from_retained_objects(
                    &[
                        AVVideoPixelAspectRatioHorizontalSpacingKey.unwrap(),
                        AVVideoPixelAspectRatioVerticalSpacingKey.unwrap(),
                    ],
                    &[number(self.pixel.0), number(self.pixel.1)],
                );
                keys.push(AVVideoPixelAspectRatioKey.unwrap());
                values.push(shape.into());
            }
            if let Some((width, height)) = self.seen {
                let seen = NSDictionary::from_retained_objects(
                    &[
                        AVVideoCleanApertureWidthKey.unwrap(),
                        AVVideoCleanApertureHeightKey.unwrap(),
                        AVVideoCleanApertureHorizontalOffsetKey.unwrap(),
                        AVVideoCleanApertureVerticalOffsetKey.unwrap(),
                    ],
                    &[number(width), number(height), number(0), number(0)],
                );
                keys.push(AVVideoCleanApertureKey.unwrap());
                values.push(seen.into());
            }
            NSDictionary::from_retained_objects(&keys, &values)
        }
    }

    /// Draws a frame's number and colours. A clip that keeps alpha is half
    /// see-through on its left.
    unsafe fn draw(&self, buffer: &CVPixelBuffer, frame: usize) {
        let row = CVPixelBufferGetBytesPerRow(buffer);
        // SAFETY: the buffer is locked for as long as its rows are borrowed,
        // and holds as many rows as it is high.
        unsafe {
            assert_eq!(CVPixelBufferLockBaseAddress(buffer, CVPixelBufferLockFlags(0)), 0);
            let start = CVPixelBufferGetBaseAddress(buffer).cast::<u8>();
            let rows = std::slice::from_raw_parts_mut(start, row * self.height);
            for (y, row) in rows.chunks_exact_mut(row).enumerate() {
                for (x, pixel) in row[..self.width * 4].as_chunks_mut::<4>().0.iter_mut().enumerate() {
                    let block = x * 8 / self.width;
                    let color = if y >= self.height / 2 {
                        COLORS[block]
                    } else if frame >> (7 - block) & 1 == 1 {
                        [255; 3]
                    } else {
                        [0; 3]
                    };
                    let alpha: u8 = if self.coding != Coding::H264 && x < self.width / 2 { 128 } else { 255 };
                    // The one coding is documented to be given colour that
                    // is multiplied by its alpha, and the other not.
                    let part = |channel: u8| match self.coding {
                        Coding::HevcWithAlpha => (u32::from(channel) * u32::from(alpha) / 255) as u8,
                        _ => channel,
                    };
                    *pixel = [part(color[2]), part(color[1]), part(color[0]), alpha];
                }
            }
            CVPixelBufferUnlockBaseAddress(buffer, CVPixelBufferLockFlags(0));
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

/// Copies a sound file's samples into a writer's sound track.
#[allow(deprecated)]
unsafe fn copy_sound(input: &AVAssetWriterInput) {
    let file = silence("tone.wav");
    let url = NSURL::from_file_path(file.path()).unwrap();
    // SAFETY: the reader is this function's own and each sample is handed
    // on once.
    unsafe {
        let asset = AVURLAsset::URLAssetWithURL_options(&url, None);
        let track = asset.tracksWithMediaType(AVMediaTypeAudio.unwrap()).firstObject().unwrap();
        let reader = AVAssetReader::assetReaderWithAsset_error(&asset).unwrap();
        let output = AVAssetReaderTrackOutput::assetReaderTrackOutputWithTrack_outputSettings(&track, None);
        reader.addOutput(&output);
        assert!(reader.startReading());
        while let Some(sample) = output.copyNextSampleBuffer() {
            while !input.isReadyForMoreMediaData() {
                std::thread::sleep(Duration::from_micros(200));
            }
            assert!(input.appendSampleBuffer(&sample));
        }
        input.markAsFinished();
    }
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
        let folder = std::env::temp_dir().join(format!("sigil-video-{}-{name}", std::process::id()));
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
