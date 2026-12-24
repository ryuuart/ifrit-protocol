//! Reading and writing a file with the programs of FFmpeg, which are run
//! and never linked.
//!
//! `ffprobe` says what the file is. One `ffmpeg` then decodes it from some
//! place on to its end, handing over each picture as bytes on a pipe, and
//! stands still while the pipe is full. Reading from another time is
//! another `ffmpeg`. A file is written by one that is handed the pictures.

mod encoder;
mod pictures;
mod probe;
mod program;

use std::sync::Arc;

use crate::closing::Closing;
use crate::conform::{Conform, Difference, fits};
use crate::reader::{Opened, rounding};
use crate::source::Source;
use crate::{Error, Frame};
use pictures::Pictures;
use probe::File;
pub(crate) use encoder::{Drawn, Encoder, Intake};
use program::{Begin, Program};

/// A file read through `ffmpeg`.
#[derive(Debug)]
pub(crate) struct Reader {
    source: Source,
    closing: Arc<Closing>,
    device: wgpu::Device,
    queue: wgpu::Queue,
    file: File,
    pictures: Pictures,
    /// The planes each picture is written to on its way to being a frame.
    /// The next is written only once the pass over the one before has been
    /// handed to the queue, which keeps to that order.
    planes: Vec<wgpu::Texture>,
    conform: Conform,
    /// The bytes of the picture being read.
    bytes: Vec<u8>,
    /// The program that is decoding, begun when a frame is first wanted.
    program: Option<Program>,
    /// Whether the program has given no frame yet of a file it reads from
    /// its start.
    empty: bool,
    /// A frame read while looking for the one to begin with.
    pending: Option<Frame>,
    /// The time of the frame last read, for saying where decoding failed.
    reached: f64,
    /// How long a frame stands, about.
    apart: f64,
}

impl Reader {
    pub(crate) fn open(
        source: Source,
        device: &wgpu::Device,
        queue: &wgpu::Queue,
        closing: &Arc<Closing>,
    ) -> Result<(Self, Opened), Error> {
        let file = probe::file(&source)?;
        fits(device, (file.width, file.height))?;
        fits(device, (file.info.width, file.info.height))?;
        let pictures = Pictures::of(&file, || program::converts_light(source.path()))?;
        let planes = pictures.sizes.iter().map(|size| plane(device, *size)).collect();
        let opened = Opened {
            info: file.info.clone(),
            rounding: rounding(file.ticks, file.info.frame_rate),
        };
        let mut reader = Self {
            source,
            closing: Arc::clone(closing),
            device: device.clone(),
            queue: queue.clone(),
            conform: Conform::new(device, Some(pictures.planes)),
            bytes: vec![0; pictures.sizes.iter().map(|(width, height)| *width as usize * *height as usize).sum()],
            planes,
            pictures,
            program: None,
            empty: false,
            pending: None,
            reached: 0.0,
            apart: if file.info.frame_rate > 0.0 { 1.0 / file.info.frame_rate } else { 0.05 },
            file,
        };
        // Begun here, so that a missing program is said where the file is
        // opened, and the first frame is on its way.
        reader.begin(Begin::Start)?;
        Ok((reader, opened))
    }

    /// Begins again so that the next frame read is one at or before
    /// `time`, or the file's first when there is none before.
    ///
    /// Told a time, `ffmpeg` gives the first frame that begins at it or
    /// after, so it is told one a little early. That frame may still be
    /// past `time`, as after one that stands for seconds, or there may be
    /// none, as where the sound goes on alone. It then begins at the last
    /// place before `time` that can be decoded alone, and from further and
    /// further back, at last with the file. Further back is needed where
    /// alpha lies beside the pictures as pictures of its own: it need not be
    /// decodable alone at the places the pictures are, and what is decoded
    /// from such a place is refused until it is.
    pub(crate) fn seek(&mut self, time: f64) -> Result<(), Error> {
        let time = time.min(self.file.info.duration);
        let further_back = (0..).map(|step| Begin::Before(time - 2.0_f64.powi(step)));
        for begin in [Begin::At(time - 2.0 * self.apart), Begin::Before(time)].into_iter().chain(further_back) {
            let from_start = matches!(begin, Begin::At(start) | Begin::Before(start) if start <= 0.0);
            self.reached = time.max(0.0);
            self.begin(if from_start { Begin::Start } else { begin })?;
            if from_start || self.closing.is_closed() {
                break;
            }
            // What went wrong from here may go well from further back, and
            // where it does not it is said when reading comes to it.
            if let Ok(Some(frame)) = self.read()
                && frame.time <= time
            {
                self.pending = Some(frame);
                break;
            }
        }
        Ok(())
    }

    /// The next frame, or none at the end of the file.
    pub(crate) fn next(&mut self) -> Result<Option<Frame>, Error> {
        match self.pending.take() {
            Some(frame) => Ok(Some(frame)),
            None => self.read(),
        }
    }

    fn begin(&mut self, begin: Begin) -> Result<(), Error> {
        self.pending = None;
        self.empty = begin == Begin::Start;
        // The one before is gone before the next is started.
        self.program = None;
        self.source.unchanged()?;
        self.program = Program::start(&self.source, &self.file, &self.pictures.filter, begin, &self.closing)?;
        Ok(())
    }

    fn read(&mut self) -> Result<Option<Frame>, Error> {
        // None is running only where the video is being dropped.
        let Some(program) = &mut self.program else {
            return Ok(None);
        };
        let failed = |time: f64, reason: String| Error::Decode {
            path: self.source.path().to_owned(),
            time,
            reason,
        };
        let Some(time) = program.read(&mut self.bytes).map_err(|reason| failed(self.reached, reason))? else {
            // A file cut short is told apart from one whose pictures end
            // before its sound by what ffmpeg said of reading it.
            let short = self.reached + 2.0 * self.apart < self.file.info.duration;
            return match program.cut_short() {
                Some(reason) if short => Err(failed(self.reached, reason.to_owned())),
                _ if self.empty && !self.closing.is_closed() => Err(failed(0.0, program.went_wrong())),
                _ => Ok(None),
            };
        };
        self.empty = false;
        self.reached = time;
        Ok(Some(Frame {
            texture: self.texture(),
            time,
        }))
    }

    /// The frame of the picture whose bytes were read.
    fn texture(&self) -> wgpu::Texture {
        let mut rest = &self.bytes[..];
        for (plane, (width, height)) in self.planes.iter().zip(&self.pictures.sizes) {
            let (bytes, after) = rest.split_at(*width as usize * *height as usize);
            rest = after;
            self.queue.write_texture(
                plane.as_image_copy(),
                bytes,
                wgpu::TexelCopyBufferLayout {
                    offset: 0,
                    bytes_per_row: Some(*width),
                    rows_per_image: None,
                },
                plane.size(),
            );
        }
        let whole = Difference {
            width: self.file.info.width,
            height: self.file.info.height,
            corners: [[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]],
            straight: true,
        };
        self.conform.frame(&self.device, &self.queue, &self.planes, whole)
    }
}

/// A texture of one value a pixel.
fn plane(device: &wgpu::Device, (width, height): (u32, u32)) -> wgpu::Texture {
    device.create_texture(&wgpu::TextureDescriptor {
        label: Some("video plane"),
        size: wgpu::Extent3d {
            width,
            height,
            depth_or_array_layers: 1,
        },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format: wgpu::TextureFormat::R8Unorm,
        usage: wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_DST,
        view_formats: &[],
    })
}

#[cfg(all(test, target_os = "macos"))]
mod tests;
