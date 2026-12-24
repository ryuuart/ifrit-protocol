//! Reading a file with AVFoundation.
//!
//! An `AVAssetReader` decodes a stretch of a file from its start to its
//! end and is then spent, so reading from another time is a reader begun
//! anew over the same open file. The first picture of a stretch that
//! starts inside a frame is that frame, with the start of the stretch
//! given as its time and not its own.

mod surface;

use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};

use objc2::rc::{Retained, autoreleasepool};
use objc2::runtime::AnyObject;
use objc2_av_foundation::{
    AVAssetReader, AVAssetReaderStatus, AVAssetReaderTrackOutput, AVAssetTrack, AVError, AVMediaCharacteristicContainsAlphaChannel,
    AVMediaType, AVMediaTypeAudio, AVMediaTypeVideo, AVURLAsset, AVURLAssetPreferPreciseDurationAndTimingKey,
    AVVideoColorPrimariesKey, AVVideoColorPrimaries_ITU_R_709_2, AVVideoColorPropertiesKey,
    AVVideoTransferFunction_ITU_R_709_2, AVVideoTransferFunctionKey, AVVideoYCbCrMatrix_ITU_R_709_2, AVVideoYCbCrMatrixKey,
};
use objc2_core_foundation::CFString;
use objc2_core_media::{
    CMFormatDescription, CMTime, CMTimeRange, kCMFormatDescriptionColorPrimaries_ITU_R_709_2,
    kCMFormatDescriptionExtension_ColorPrimaries, kCMFormatDescriptionExtension_TransferFunction,
    kCMFormatDescriptionTransferFunction_sRGB, kCMTimePositiveInfinity,
};
use objc2_core_video::{
    kCVPixelBufferIOSurfacePropertiesKey, kCVPixelBufferMetalCompatibilityKey, kCVPixelBufferPixelFormatTypeKey,
    kCVPixelFormatType_32BGRA,
};
use objc2_foundation::{NSArray, NSDictionary, NSError, NSNumber, NSString, NSURL};

use crate::reader::Opened;
use crate::{Error, Frame, Info};
use surface::Surfaces;

/// How many ticks to a second a time asked of the system is given in:
/// enough that no frame rate in use falls between two.
const TICKS: i32 = 6_000_000;

/// The least rounding any time is allowed, in seconds, for one worked out
/// in floating point.
const ROUNDING: f64 = 1e-6;

type Settings = Retained<NSDictionary<NSString, AnyObject>>;

/// A file open in AVFoundation.
#[derive(Debug)]
pub(crate) struct Reader {
    path: PathBuf,
    asset: Retained<AVURLAsset>,
    track: Retained<AVAssetTrack>,
    settings: Settings,
    surfaces: Surfaces,
    /// The stretch being read, begun when a frame of it is first wanted.
    stretch: Option<Stretch>,
    /// A frame read while looking for the one to begin with.
    pending: Option<Frame>,
    /// The time of the frame last read, for saying where decoding failed.
    reached: f64,
    /// When the last frame is over.
    end: f64,
    /// How long before a wanted time a stretch is begun, at first.
    lead: f64,
}

impl Reader {
    pub(crate) fn open(path: &Path, device: &wgpu::Device, queue: &wgpu::Queue) -> Result<(Self, Opened), Error> {
        autoreleasepool(|_| {
            let missing = |reason: String| Error::NotFound {
                path: path.to_owned(),
                reason,
            };
            let file = std::fs::metadata(path).map_err(|problem| missing(problem.to_string()))?;
            if !file.is_file() {
                return Err(missing("it is not a file".to_owned()));
            }
            let url = NSURL::from_file_path(path).ok_or_else(|| missing("its name cannot be a file's".to_owned()))?;
            let asset = asset(&url);
            let Some(track) = tracks(&asset, video()).firstObject() else {
                // A file that could not be parsed has no tracks either; the
                // reader that will not start on it says which it is.
                return Err(match reader(&asset) {
                    Err(problem) => refused(path, &problem),
                    Ok(_) => Error::NoPicture { path: path.to_owned() },
                });
            };
            // SAFETY: each of these is a getter of a track, which blocks
            // until the file's header has been read; this is the video's
            // own thread.
            let (decodable, natural, transform, nominal, shortest, ticks, range, has_alpha) = unsafe {
                (
                    track.isDecodable(),
                    track.naturalSize(),
                    track.preferredTransform(),
                    f64::from(track.nominalFrameRate()),
                    track.minFrameDuration(),
                    track.naturalTimeScale(),
                    track.timeRange(),
                    AVMediaCharacteristicContainsAlphaChannel.is_some_and(|alpha| track.hasMediaCharacteristic(alpha)),
                )
            };
            if !decodable {
                return Err(Error::UnknownFormat {
                    path: path.to_owned(),
                    reason: "this machine has no decoder for its pictures".to_owned(),
                });
            }
            let surfaces = Surfaces::new(device, queue, natural, transform)?;
            let (width, height) = surfaces.size();
            let start = seconds(range.start);
            let end = start + seconds(range.duration);
            // SAFETY: a getter of the asset, as those of the track above.
            let whole = seconds(unsafe { asset.duration() });
            let frame_rate = frame_rate(nominal, seconds(shortest));
            let info = Info {
                width,
                height,
                duration: if whole > 0.0 { whole } else { end },
                frame_rate,
                has_alpha,
                has_sound: tracks(&asset, audio()).firstObject().is_some(),
            };
            let opened = Opened {
                info,
                rounding: rounding(ticks, frame_rate),
            };
            let settings = settings(&track);
            let reader = Self {
                path: path.to_owned(),
                asset,
                track,
                settings,
                surfaces,
                stretch: None,
                pending: None,
                reached: 0.0,
                end,
                lead: if frame_rate > 0.0 { 2.0 / frame_rate } else { 0.1 },
            };
            Ok((reader, opened))
        })
    }

    /// Begins again so that the next frame read is one at or before
    /// `time`, or the file's first when there is none before.
    ///
    /// The first picture of a stretch does not carry its own time, so the
    /// stretch is begun a little early and that picture is let go. Where
    /// the one after it is already past `time`, as with a frame that
    /// stands for seconds, the stretch is begun earlier and earlier, at
    /// last with the file itself, whose first picture is taken as it is.
    pub(crate) fn seek(&mut self, time: f64, closed: &AtomicBool) -> Result<(), Error> {
        self.pending = None;
        self.reached = time;
        let time = time.min(self.end);
        let mut lead = self.lead;
        loop {
            // The one before is let go first: each holds a decoder, and
            // the system has only so many.
            self.stretch = None;
            let start = time - lead;
            if start <= 0.0 || closed.load(Ordering::Relaxed) {
                return Ok(());
            }
            self.stretch = Some(self.begin(Some(start))?);
            if self.picture(|_, _| Ok(()))?.is_some()
                && let Some(frame) = self.read()?
                && frame.time <= time
            {
                self.pending = Some(frame);
                return Ok(());
            }
            lead *= 4.0;
        }
    }

    /// The next frame, or none at the end of the file.
    pub(crate) fn next(&mut self) -> Result<Option<Frame>, Error> {
        if let Some(frame) = self.pending.take() {
            return Ok(Some(frame));
        }
        if self.stretch.is_none() {
            self.stretch = Some(self.begin(None)?);
        }
        self.read()
    }

    fn read(&mut self) -> Result<Option<Frame>, Error> {
        let read = self.picture(|surfaces, picture| {
            let time = seconds(picture.time());
            let texture = surfaces.texture(picture)?;
            Ok(Frame { texture, time })
        })?;
        if let Some(frame) = &read {
            self.reached = frame.time;
        }
        Ok(read)
    }

    /// What `taken` makes of the next picture of the stretch, or none when
    /// the stretch is over.
    fn picture<T>(
        &mut self,
        taken: impl FnOnce(&mut Surfaces, &surface::Picture) -> Result<T, Error>,
    ) -> Result<Option<T>, Error> {
        autoreleasepool(|_| {
            let Some(Stretch { reader, output }) = &self.stretch else {
                return Ok(None);
            };
            loop {
                // SAFETY: the output belongs to the reader, which has
                // started and is used on this thread only.
                let Some(sample) = (unsafe { output.copyNextSampleBuffer() }) else {
                    // SAFETY: a getter of the reader.
                    let status = unsafe { reader.status() };
                    if status == AVAssetReaderStatus::Completed {
                        return Ok(None);
                    }
                    // SAFETY: as above.
                    return Err(self.failed(unsafe { reader.error() }.as_deref()));
                };
                // A stretch of the file with nothing to show gives a
                // sample with no picture.
                if let Some(picture) = surface::Picture::of(&sample) {
                    return taken(&mut self.surfaces, &picture).map(Some);
                }
            }
        })
    }

    /// Starts reading at a time, or at the file's start.
    fn begin(&self, start: Option<f64>) -> Result<Stretch, Error> {
        autoreleasepool(|_| {
            let reader = reader(&self.asset).map_err(|problem| refused(&self.path, &problem))?;
            // SAFETY: the settings hold the keys and kinds of value a
            // track output is documented to take.
            let output = unsafe {
                AVAssetReaderTrackOutput::assetReaderTrackOutputWithTrack_outputSettings(&self.track, Some(&self.settings))
            };
            // SAFETY: all of these are said before the reader starts, which
            // is when they may be; the output is new and of this asset's
            // track, and is added only where the reader takes it.
            let started = unsafe {
                // The pictures are only ever read, so the decoder's own
                // buffers do and no copy of them is asked for.
                output.setAlwaysCopiesSampleData(false);
                if let Some(start) = start {
                    reader.setTimeRange(CMTimeRange {
                        start: CMTime::with_seconds(start, TICKS),
                        duration: kCMTimePositiveInfinity,
                    });
                }
                reader.canAddOutput(&output) && {
                    reader.addOutput(&output);
                    reader.startReading()
                }
            };
            let stretch = Stretch { reader, output };
            if started {
                Ok(stretch)
            } else {
                // SAFETY: a getter of the reader.
                Err(self.failed(unsafe { stretch.reader.error() }.as_deref()))
            }
        })
    }

    fn failed(&self, problem: Option<&NSError>) -> Error {
        Error::Decode {
            path: self.path.clone(),
            time: self.reached,
            reason: problem.map_or_else(|| "the system does not say why".to_owned(), said),
        }
    }
}

/// A reader that has been started, and its one output. Letting go of it
/// stops it and gives back its decoder.
#[derive(Debug)]
struct Stretch {
    reader: Retained<AVAssetReader>,
    output: Retained<AVAssetReaderTrackOutput>,
}

impl Drop for Stretch {
    fn drop(&mut self) {
        // SAFETY: a reader may be cancelled whatever its state, on the
        // thread that reads from it.
        autoreleasepool(|_| unsafe { self.reader.cancelReading() });
    }
}

fn asset(url: &NSURL) -> Retained<AVURLAsset> {
    // SAFETY: the key is a constant of the framework's, and its value is
    // documented to be a boolean number.
    unsafe {
        let precise = AVURLAssetPreferPreciseDurationAndTimingKey;
        let options = NSDictionary::<NSString, AnyObject>::from_slices(&[precise], &[&*NSNumber::new_bool(true)]);
        AVURLAsset::URLAssetWithURL_options(url, Some(&options))
    }
}

/// The asset's tracks of one kind, none where it could not be parsed.
//
// The call that replaces this one answers through a callback, for a
// thread that must not wait. This one is the video's own.
#[allow(deprecated)]
fn tracks(asset: &AVURLAsset, kind: &AVMediaType) -> Retained<NSArray<AVAssetTrack>> {
    // SAFETY: a getter of the asset that blocks until its header has been
    // read.
    unsafe { asset.tracksWithMediaType(kind) }
}

fn reader(asset: &AVURLAsset) -> Result<Retained<AVAssetReader>, Retained<NSError>> {
    // SAFETY: the asset is one just opened, and the error is handed back.
    unsafe { AVAssetReader::assetReaderWithAsset_error(asset) }
}

fn video() -> &'static AVMediaType {
    // SAFETY: a constant of the framework's.
    unsafe { AVMediaTypeVideo }.expect("AVFoundation names the kinds of track")
}

fn audio() -> &'static AVMediaType {
    // SAFETY: as above.
    unsafe { AVMediaTypeAudio }.expect("AVFoundation names the kinds of track")
}

/// What to ask the decoder for: 32-bit colour on a surface the graphics
/// device can read where it is, in the primaries of sRGB.
///
/// The system converts from other primaries, and from the curves of high
/// dynamic range and of linear light, to those of BT.709. That curve's
/// values are taken as sRGB's own, as web browsers take them, so that
/// white, black and every grey keep their value. A file whose values are
/// sRGB's already is asked for as it is for the same reason.
fn settings(track: &AVAssetTrack) -> Settings {
    // SAFETY: constants of the frameworks', each there on every system
    // this crate runs on.
    let (format, surface, metal, surfaces) = unsafe {
        (
            kCVPixelBufferPixelFormatTypeKey,
            kCVPixelBufferIOSurfacePropertiesKey,
            kCVPixelBufferMetalCompatibilityKey,
            NSDictionary::<NSString, AnyObject>::new(),
        )
    };
    let mut keys = vec![text(format), text(surface), text(metal)];
    let mut values: Vec<Retained<AnyObject>> = vec![
        NSNumber::new_u32(kCVPixelFormatType_32BGRA).into(),
        surfaces.into(),
        NSNumber::new_bool(true).into(),
    ];
    // SAFETY: as above.
    let (tagged_709, tagged_srgb) = unsafe {
        (
            tag(track, kCMFormatDescriptionExtension_ColorPrimaries)
                .is_none_or(|primaries| *primaries == *text(kCMFormatDescriptionColorPrimaries_ITU_R_709_2)),
            tag(track, kCMFormatDescriptionExtension_TransferFunction)
                .is_some_and(|curve| *curve == *text(kCMFormatDescriptionTransferFunction_sRGB)),
        )
    };
    if !(tagged_709 && tagged_srgb) {
        // SAFETY: as above.
        let named = unsafe {
            [
                (AVVideoColorPrimariesKey, AVVideoColorPrimaries_ITU_R_709_2),
                (AVVideoTransferFunctionKey, AVVideoTransferFunction_ITU_R_709_2),
                (AVVideoYCbCrMatrixKey, AVVideoYCbCrMatrix_ITU_R_709_2),
            ]
        };
        let (named, called): (Vec<_>, Vec<_>) = named
            .into_iter()
            .map(|(key, value)| (key.expect("AVFoundation names it"), value.expect("AVFoundation names it")))
            .unzip();
        // SAFETY: as above.
        let properties = unsafe { AVVideoColorPropertiesKey }.expect("AVFoundation names it");
        keys.push(properties.into());
        values.push(NSDictionary::from_slices(&named, &called).into());
    }
    let keys: Vec<&NSString> = keys.iter().map(|key| &**key).collect();
    NSDictionary::from_retained_objects(&keys, &values)
}

/// What the file says of its pictures' colour under `key`, if it says.
fn tag(track: &AVAssetTrack, key: &CFString) -> Option<Retained<NSString>> {
    // SAFETY: a getter of the track.
    let description = unsafe { track.formatDescriptions() }.firstObject()?;
    // SAFETY: the objects of this array are documented to be
    // CMFormatDescriptions, which this one stays for as long as it is held
    // here.
    let description = unsafe { &*Retained::as_ptr(&description).cast::<CMFormatDescription>() };
    // SAFETY: the description is whole and the key a string.
    let value = unsafe { description.extension(key) }?;
    value.downcast_ref::<CFString>().map(text)
}

fn text(string: &CFString) -> Retained<NSString> {
    NSString::from_str(&string.to_string())
}

/// Why the file could not be opened: a format the framework does not
/// know, or one it knows in a file that is not whole.
fn refused(path: &Path, problem: &NSError) -> Error {
    let (path, reason) = (path.to_owned(), said(problem));
    if problem.code() == AVError::FileFormatNotRecognized.0 {
        Error::UnknownFormat { path, reason }
    } else {
        Error::Damaged { path, reason }
    }
}

/// What the system says of a failure, in its own words.
fn said(problem: &NSError) -> String {
    let said = problem.localizedFailureReason().unwrap_or_else(|| problem.localizedDescription());
    said.to_string().trim_end_matches('.').to_owned()
}

/// A time in seconds, and 0 for one that is none.
fn seconds(time: CMTime) -> f64 {
    // SAFETY: a function of the time's fields alone.
    let seconds = unsafe { time.seconds() };
    if seconds.is_finite() { seconds } else { 0.0 }
}

/// The frames a second. The shortest frame's length says it exactly where
/// the frames are evenly spaced; the mean the system works out is a little
/// off, and is right where they are not.
fn frame_rate(mean: f64, shortest: f64) -> f64 {
    let exact = 1.0 / shortest;
    if (exact - mean).abs() < mean * 1e-4 { exact } else { mean }
}

/// How far a frame's time in the file may be from its true one: half a
/// tick of the file's clock, where the clock is finer than the frames and
/// their times had to be rounded to it. A clock that ticks once or twice a
/// frame was made for them, and rounded nothing.
fn rounding(ticks: i32, frame_rate: f64) -> f64 {
    let ticks = f64::from(ticks);
    if ticks > frame_rate * 4.0 { (0.5 / ticks).max(ROUNDING) } else { ROUNDING }
}
