//! Writes a clip that asks for more than a `Writer` does, in H.264 with the
//! Mac's own writer.
#![allow(unsafe_code)]

use std::path::Path;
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

use super::{Clip, Coding, silence};

impl Clip {
    /// Writes the clip to `path`, in the kind of file it is.
    pub(super) fn encode(&self, path: &Path) {
        autoreleasepool(|_| self.encoded(path));
    }

    fn encoded(&self, path: &Path) {
        assert_eq!(self.coding, Coding::H264, "nothing more is asked of a clip in another coding");
        let url = NSURL::from_file_path(path).unwrap();
        // SAFETY: the writer is given the settings its documentation names,
        // is used on this thread only, and each buffer is written to while
        // it is locked, inside its own rows.
        unsafe {
            let kind = if self.sound { AVFileTypeQuickTimeMovie } else { AVFileTypeMPEG4 };
            let writer = AVAssetWriter::assetWriterWithURL_fileType_error(&url, kind.unwrap()).unwrap();
            writer.setShouldOptimizeForNetworkUse(!self.header_last);
            let input = AVAssetWriterInput::assetWriterInputWithMediaType_outputSettings(
                AVMediaTypeVideo.unwrap(),
                Some(&self.settings()),
            );
            let [a, b, c, d, tx, ty] = self.transform;
            input.setTransform(CGAffineTransform { a, b, c, d, tx, ty });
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
                AVVideoCodecTypeH264.unwrap().retain().into(),
                number(self.width as i32),
                number(self.height as i32),
                color.into(),
            ];
            if let Some(apart) = self.apart {
                let apart = NSDictionary::from_retained_objects(&[AVVideoMaxKeyFrameIntervalKey.unwrap()], &[number(apart)]);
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

    unsafe fn draw(&self, buffer: &CVPixelBuffer, frame: usize) {
        let mut pixels = vec![0; self.width * self.height * 4];
        self.paint(frame, &mut pixels);
        let row = CVPixelBufferGetBytesPerRow(buffer);
        // SAFETY: the buffer is locked for as long as its rows are borrowed,
        // and holds as many rows as it is high.
        unsafe {
            assert_eq!(CVPixelBufferLockBaseAddress(buffer, CVPixelBufferLockFlags(0)), 0);
            let start = CVPixelBufferGetBaseAddress(buffer).cast::<u8>();
            let rows = std::slice::from_raw_parts_mut(start, row * self.height);
            for (from, to) in pixels.chunks_exact(self.width * 4).zip(rows.chunks_mut(row)) {
                for (from, to) in from.as_chunks::<4>().0.iter().zip(to.as_chunks_mut::<4>().0) {
                    *to = [from[2], from[1], from[0], from[3]];
                }
            }
            CVPixelBufferUnlockBaseAddress(buffer, CVPixelBufferLockFlags(0));
        }
    }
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
