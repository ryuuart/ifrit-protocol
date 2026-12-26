//! Writing a file with AVFoundation.
//!
//! Frames are put on surfaces that the graphics device draws and the
//! system's encoder reads, taken from a pool that gives each out again once
//! the encoder is done with it, so what is given as a texture does not
//! cross the processor.

use std::path::{Path, PathBuf};
use std::ptr::{NonNull, null_mut};
use std::slice;
use std::sync::Arc;
use std::sync::mpsc::channel;
use std::time::Duration;

use block2::RcBlock;
use objc2::rc::{Retained, autoreleasepool};
use objc2::runtime::AnyObject;
use objc2::{AnyThread, Message, available};
use objc2_av_foundation::{
    AVAssetWriter, AVAssetWriterInput, AVAssetWriterInputPixelBufferAdaptor, AVAssetWriterStatus,
    AVFileTypeMPEG4, AVFileTypeQuickTimeMovie, AVVideoAverageBitRateKey, AVVideoCodecKey, AVVideoCodecTypeAppleProRes4444,
    AVVideoCodecTypeH264, AVVideoCodecTypeHEVC, AVVideoCodecTypeHEVCWithAlpha, AVVideoColorPrimariesKey,
    AVVideoColorPrimaries_ITU_R_709_2, AVVideoColorPropertiesKey, AVVideoCompressionPropertiesKey, AVVideoHeightKey,
    AVVideoMaxKeyFrameIntervalKey, AVVideoTransferFunctionKey, AVVideoTransferFunction_ITU_R_709_2, AVVideoWidthKey,
    AVVideoYCbCrMatrixKey, AVVideoYCbCrMatrix_ITU_R_709_2,
};
use objc2_core_foundation::{CFDictionary, CFRetained};
use objc2_core_media::CMTime;
use objc2_core_video::{
    CVAttachmentMode, CVPixelBuffer, CVPixelBufferGetBaseAddress, CVPixelBufferGetBytesPerRow, CVPixelBufferLockBaseAddress,
    CVPixelBufferLockFlags, CVPixelBufferPool, CVPixelBufferUnlockBaseAddress, kCVImageBufferAlphaChannelModeKey,
    kCVImageBufferAlphaChannelMode_PremultipliedAlpha, kCVImageBufferAlphaChannelMode_StraightAlpha,
    kCVImageBufferColorPrimariesKey, kCVImageBufferColorPrimaries_ITU_R_709_2, kCVImageBufferTransferFunctionKey,
    kCVImageBufferTransferFunction_ITU_R_709_2, kCVImageBufferTransferFunction_sRGB, kCVPixelBufferHeightKey,
    kCVPixelBufferIOSurfacePropertiesKey, kCVPixelBufferMetalCompatibilityKey, kCVPixelBufferPixelFormatTypeKey,
    kCVPixelBufferWidthKey, kCVPixelFormatType_32BGRA, kCVReturnSuccess,
};
use objc2_foundation::{NSDictionary, NSNumber, NSString, NSURL};

use super::surface::{Held, Use, over};
use super::{Settings, said, text, video};
use crate::Error;
use crate::closing::Closing;
use crate::coding::{Coding, Container, Plan};
use crate::deliver::{Alpha, Deliver, lay};
use crate::encoder::wait;

/// Puts frames on surfaces the encoder reads.
#[derive(Debug)]
pub(crate) struct Intake {
    path: PathBuf,
    pool: Pool,
    width: u32,
    height: u32,
    alpha: Alpha,
}

/// The buffers frames are put in, each of a surface of its own.
#[derive(Debug)]
struct Pool(CFRetained<CVPixelBufferPool>);

// SAFETY: a pool belongs to no thread. It is asked for buffers by the one
// thread that holds it, and takes them back from whichever lets go of them,
// which is what it is made for.
unsafe impl Send for Pool {}
// SAFETY: as above; nothing is asked of it through a shared reference but a
// buffer, which it guards itself.
unsafe impl Sync for Pool {}

/// A frame on its surface, which the device may still be drawing.
#[derive(Debug)]
pub(crate) struct Drawn {
    buffer: Held,
    drawing: Option<(wgpu::Device, wgpu::SubmissionIndex)>,
}

impl Intake {
    pub(crate) fn new(path: &Path, plan: &Plan) -> Result<Self, Error> {
        autoreleasepool(|_| {
            // SAFETY: constants of the framework's.
            let keys = unsafe {
                [
                    kCVPixelBufferPixelFormatTypeKey,
                    kCVPixelBufferWidthKey,
                    kCVPixelBufferHeightKey,
                    kCVPixelBufferIOSurfacePropertiesKey,
                    kCVPixelBufferMetalCompatibilityKey,
                ]
            }
            .map(text);
            let values: [Retained<AnyObject>; 5] = [
                NSNumber::new_u32(kCVPixelFormatType_32BGRA).into(),
                NSNumber::new_u32(plan.width).into(),
                NSNumber::new_u32(plan.height).into(),
                NSDictionary::<NSString, AnyObject>::new().into(),
                NSNumber::new_bool(true).into(),
            ];
            let keys: Vec<&NSString> = keys.iter().map(|key| &**key).collect();
            let attributes = NSDictionary::from_retained_objects(&keys, &values);
            // SAFETY: the two are one type under two names, which the system
            // documents, and the dictionary is held past the call.
            let attributes = unsafe { &*Retained::as_ptr(&attributes).cast::<CFDictionary>() };
            let mut pool = null_mut();
            // SAFETY: the attributes are those a buffer is documented to
            // have, and the pointer is to a place of this function's.
            let answer = unsafe { CVPixelBufferPool::create(None, None, Some(attributes), NonNull::from(&mut pool)) };
            let made = NonNull::new(pool).filter(|_| answer == kCVReturnSuccess);
            let pool = made.ok_or_else(|| Error::Encode {
                path: path.to_owned(),
                reason: format!("the system makes no surfaces of this size, which it calls error {answer}"),
            })?;
            Ok(Self {
                path: path.to_owned(),
                // SAFETY: the pool was made for this caller, who owns it.
                pool: Pool(unsafe { CFRetained::from_raw(pool) }),
                width: plan.width,
                height: plan.height,
                alpha: plan.alpha,
            })
        })
    }

    pub(crate) fn texture(
        &self,
        deliver: &Deliver,
        queue: &wgpu::Queue,
        frame: &wgpu::Texture,
    ) -> Result<Drawn, Error> {
        autoreleasepool(|_| {
            let buffer = self.buffer()?;
            let target = over(&deliver.device, &buffer, Use::Draw)?;
            let mut encoder = deliver
                .device
                .create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("video written") });
            deliver.draw(frame, &target, &mut encoder);
            let submitted = queue.submit([encoder.finish()]);
            Ok(Drawn {
                buffer: Held(buffer),
                drawing: Some((deliver.device.clone(), submitted)),
            })
        })
    }

    pub(crate) fn pixels(&self, rgba: &[u8]) -> Result<Drawn, Error> {
        let buffer = self.buffer()?;
        // SAFETY: the buffer is this function's own and is locked for as
        // long as its rows are borrowed, of which it has as many as it is
        // high.
        unsafe {
            let locked = CVPixelBufferLockBaseAddress(&buffer, CVPixelBufferLockFlags(0));
            if locked != kCVReturnSuccess {
                return Err(self.failed(locked));
            }
            let row = CVPixelBufferGetBytesPerRow(&buffer);
            let start = CVPixelBufferGetBaseAddress(&buffer).cast::<u8>();
            lay(rgba, self.width, self.alpha, slice::from_raw_parts_mut(start, row * self.height as usize), row);
            CVPixelBufferUnlockBaseAddress(&buffer, CVPixelBufferLockFlags(0));
        }
        Ok(Drawn {
            buffer: Held(buffer),
            drawing: None,
        })
    }

    /// A buffer for the next frame, which says what its colour is.
    fn buffer(&self) -> Result<CFRetained<CVPixelBuffer>, Error> {
        let mut buffer = null_mut();
        // SAFETY: the pointer is to a place of this function's.
        let answer = unsafe { CVPixelBufferPool::create_pixel_buffer(None, &self.pool.0, NonNull::from(&mut buffer)) };
        let made = NonNull::new(buffer).filter(|_| answer == kCVReturnSuccess).ok_or_else(|| self.failed(answer))?;
        // SAFETY: the buffer was made for this caller, who owns it.
        let buffer = unsafe { CFRetained::from_raw(made) };
        // SAFETY: constants of the framework's, each the value its key is
        // documented to have.
        unsafe {
            let curve =
                if knows_srgb() { kCVImageBufferTransferFunction_sRGB } else { kCVImageBufferTransferFunction_ITU_R_709_2 };
            let mode = match self.alpha {
                Alpha::Straight => kCVImageBufferAlphaChannelMode_StraightAlpha,
                _ => kCVImageBufferAlphaChannelMode_PremultipliedAlpha,
            };
            for (key, value) in [
                (kCVImageBufferColorPrimariesKey, kCVImageBufferColorPrimaries_ITU_R_709_2),
                (kCVImageBufferTransferFunctionKey, curve),
                (kCVImageBufferAlphaChannelModeKey, mode),
            ] {
                buffer.set_attachment(key, value.as_ref(), CVAttachmentMode::ShouldPropagate);
            }
        }
        Ok(buffer)
    }

    fn failed(&self, answer: i32) -> Error {
        Error::Encode {
            path: self.path.clone(),
            reason: format!("the system gave no surface for a frame, which it calls error {answer}"),
        }
    }
}

/// A file being written, on the thread that writes it.
#[derive(Debug)]
pub(crate) struct Encoder {
    path: PathBuf,
    closing: Arc<Closing>,
    writer: Retained<AVAssetWriter>,
    input: Retained<AVAssetWriterInput>,
    adaptor: Retained<AVAssetWriterInputPixelBufferAdaptor>,
    /// Ticks to a second of the file's clock.
    clock: i32,
    /// How many ticks each frame stands for.
    step: i64,
    /// How many frames have been written.
    frames: i64,
}

impl Encoder {
    pub(crate) fn start(path: &Path, unfinished: &Path, plan: &Plan, closing: &Arc<Closing>) -> Result<Self, Error> {
        autoreleasepool(|_| {
            let refused = |reason: String| Error::Encode {
                path: path.to_owned(),
                reason,
            };
            // The system writes only where there is no file yet.
            std::fs::remove_file(unfinished).map_err(|problem| refused(problem.to_string()))?;
            let url = NSURL::from_file_path(unfinished).ok_or_else(|| Error::NotWritable {
                path: path.to_owned(),
                reason: "its name cannot be a file's".to_owned(),
            })?;
            // SAFETY: constants of the framework's.
            let kind = unsafe { if plan.container == Container::Mp4 { AVFileTypeMPEG4 } else { AVFileTypeQuickTimeMovie } };
            // SAFETY: the kind is one of the framework's own, and the error
            // is handed back.
            let writer = unsafe {
                AVAssetWriter::assetWriterWithURL_fileType_error(&url, kind.expect("AVFoundation names the kinds of file"))
            }
            .map_err(|problem| refused(said(&problem)))?;
            let settings = settings(plan);
            // Asked first, because an input made with settings that are not
            // taken brings the process down.
            // SAFETY: the settings hold the keys and kinds of value that
            // are documented for a picture.
            if !unsafe { writer.canApplyOutputSettings_forMediaType(Some(&settings), video()) } {
                return Err(refused(format!(
                    "this machine does not write {} at {} by {} pixels to a .{} file",
                    plan.coding,
                    plan.width,
                    plan.height,
                    plan.container.extension()
                )));
            }
            // Each frame's time is a whole number of ticks of a clock that
            // the frame rate itself gives.
            let (clock, step) = (plan.frame_rate.0 as i32, i64::from(plan.frame_rate.1));
            // SAFETY: all of these are said before the writer starts, which
            // is when they may be, with settings it was asked about.
            let (input, adaptor, started) = unsafe {
                let input = AVAssetWriterInput::assetWriterInputWithMediaType_outputSettings(video(), Some(&settings));
                input.setMediaTimeScale(clock);
                writer.setMovieTimeScale(clock);
                // What is needed to show the file is put before its
                // pictures.
                writer.setShouldOptimizeForNetworkUse(true);
                let adaptor = AVAssetWriterInputPixelBufferAdaptor::initWithAssetWriterInput_sourcePixelBufferAttributes(
                    AVAssetWriterInputPixelBufferAdaptor::alloc(),
                    &input,
                    None,
                );
                let started = writer.canAddInput(&input) && {
                    writer.addInput(&input);
                    writer.startWriting()
                };
                if started {
                    writer.startSessionAtSourceTime(CMTime::new(0, clock));
                }
                (input, adaptor, started)
            };
            let encoder = Self {
                path: path.to_owned(),
                closing: Arc::clone(closing),
                writer,
                input,
                adaptor,
                clock,
                step,
                frames: 0,
            };
            if started { Ok(encoder) } else { Err(encoder.failed()) }
        })
    }

    pub(crate) fn write(&mut self, drawn: &Drawn) -> Result<(), Error> {
        if let Some((device, submitted)) = &drawn.drawing {
            wait(device, submitted)?;
        }
        autoreleasepool(|_| {
            // SAFETY: getters that may be asked for on any thread.
            while !unsafe { self.input.isReadyForMoreMediaData() } {
                // SAFETY: as above.
                if self.closing.is_closed() || unsafe { self.writer.status() } != AVAssetWriterStatus::Writing {
                    break;
                }
                std::thread::sleep(Duration::from_micros(500));
            }
            if self.closing.is_closed() {
                return Ok(());
            }
            // SAFETY: the writer has started and is used on this thread; the
            // input was seen to be ready, or the writer has failed and takes
            // no more, which is what it then answers. The device is done
            // with the buffer, and nothing writes to it from here on.
            let taken = unsafe {
                let time = CMTime::new(self.frames * self.step, self.clock);
                self.input.isReadyForMoreMediaData()
                    && self.adaptor.appendPixelBuffer_withPresentationTime(&drawn.buffer.0, time)
            };
            if !taken {
                return Err(self.failed());
            }
            self.frames += 1;
            Ok(())
        })
    }

    pub(crate) fn finish(self) -> Result<(), Error> {
        autoreleasepool(|_| {
            let (done, finished) = channel();
            // SAFETY: the writer has started, frames have been given in
            // their order, and this is the last that is asked of it. The
            // block holds nothing but the sender, which may be used on any
            // thread.
            unsafe {
                self.input.markAsFinished();
                self.writer.endSessionAtSourceTime(CMTime::new(self.frames * self.step, self.clock));
                self.writer.finishWritingWithCompletionHandler(&RcBlock::new(move || {
                    let _ = done.send(());
                }));
            }
            // It is told in every case; were it not, the status says so.
            let _ = finished.recv();
            // SAFETY: a getter of the writer.
            if unsafe { self.writer.status() } == AVAssetWriterStatus::Completed { Ok(()) } else { Err(self.failed()) }
        })
    }

    fn failed(&self) -> Error {
        // SAFETY: a getter of the writer.
        let problem = unsafe { self.writer.error() };
        Error::Encode {
            path: self.path.clone(),
            reason: problem.map_or_else(|| "the system does not say why".to_owned(), |problem| said(&problem)),
        }
    }
}

impl Drop for Encoder {
    fn drop(&mut self) {
        // SAFETY: a getter, and a call that may be made of a writer that is
        // writing, on the thread that writes. It removes the file.
        autoreleasepool(|_| unsafe {
            if self.writer.status() == AVAssetWriterStatus::Writing {
                self.writer.cancelWriting();
            }
        });
    }
}

/// Whether the system writes the curve of sRGB into a file. An older one is
/// told that of BT.709, whose values are widely taken as sRGB's.
fn knows_srgb() -> bool {
    available!(macos = 15.0)
}

/// How many bits a second the pictures are to take, which the system's
/// encoders have to be told: what was asked for, or what the size and the
/// rate make good, more than which is hardly seen.
fn bits(plan: &Plan) -> u32 {
    let (frames, seconds) = plan.frame_rate;
    let pixels = f64::from(plan.width) * f64::from(plan.height) * f64::from(frames) / f64::from(seconds);
    let for_each = if plan.coding == Coding::Hevc { 0.12 } else { 0.2 };
    // Small pictures take more for each pixel. A number too large for its
    // kind becomes the largest.
    plan.bit_rate.unwrap_or((pixels * for_each).max(2e6) as u32)
}

/// How the pictures are to be coded.
fn settings(plan: &Plan) -> Settings {
    let number = |value: u32| -> Retained<AnyObject> { NSNumber::new_u32(value).into() };
    let named = |name: Option<&'static NSString>| name.expect("AVFoundation names it");
    // SAFETY: constants of the frameworks', each there on every system this
    // crate runs on.
    unsafe {
        let coding = named(match plan.coding {
            Coding::Hevc if plan.has_alpha() => AVVideoCodecTypeHEVCWithAlpha,
            Coding::Hevc => AVVideoCodecTypeHEVC,
            Coding::ProRes4444 => AVVideoCodecTypeAppleProRes4444,
            Coding::H264 | Coding::Vp9 | Coding::Gif | Coding::WebP => AVVideoCodecTypeH264,
        });
        // The framework's own name for this curve is not there on older
        // systems, where a program that mentions it does not start; it is
        // the one CoreVideo has for it.
        let curve = if knows_srgb() {
            text(kCVImageBufferTransferFunction_sRGB)
        } else {
            named(AVVideoTransferFunction_ITU_R_709_2).retain()
        };
        let color = NSDictionary::from_slices(
            &[named(AVVideoColorPrimariesKey), named(AVVideoTransferFunctionKey), named(AVVideoYCbCrMatrixKey)],
            &[named(AVVideoColorPrimaries_ITU_R_709_2), &*curve, named(AVVideoYCbCrMatrix_ITU_R_709_2)],
        );
        let mut keys = vec![
            named(AVVideoCodecKey),
            named(AVVideoWidthKey),
            named(AVVideoHeightKey),
            named(AVVideoColorPropertiesKey),
        ];
        let mut values: Vec<Retained<AnyObject>> =
            vec![coding.retain().into(), number(plan.width), number(plan.height), color.into()];
        if plan.coding != Coding::ProRes4444 {
            let how = NSDictionary::from_retained_objects(
                &[named(AVVideoAverageBitRateKey), named(AVVideoMaxKeyFrameIntervalKey)],
                &[number(bits(plan)), number(plan.keyframes_apart())],
            );
            keys.push(named(AVVideoCompressionPropertiesKey));
            values.push(how.into());
        }
        NSDictionary::from_retained_objects(&keys, &values)
    }
}
