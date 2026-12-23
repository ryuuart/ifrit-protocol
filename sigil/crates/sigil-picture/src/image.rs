use std::collections::HashMap;
use std::fmt;
use std::io::Cursor;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex, OnceLock, PoisonError, Weak};

use kurbo::{Rect, Vec2};
use sigil_core::{Error, Result};
use vello_common::geometry::RectU16;
use vello_common::paint::ImageSource;

/// Pixels: straight (unpremultiplied) sRGB, eight bits a channel, four
/// channels a pixel in R, G, B, A order, rows from the top.
///
/// This is the layout a PNG decodes to and the one an array library hands
/// over, so pixels cross into and out of the renderer without a conversion
/// an author has to know about. An image is immutable and cheap to copy;
/// copies share their pixels.
#[derive(Clone)]
pub struct Image {
    inner: Arc<Inner>,
}

struct Inner {
    id: u64,
    width: u32,
    height: u32,
    rgba: Vec<u8>,
    source: OnceLock<ImageSource>,
    /// The parts cut out of it, by their left, top, right and bottom.
    parts: Mutex<HashMap<[u16; 4], Image>>,
}

impl Image {
    /// Wraps straight RGBA8 pixels. The buffer must hold exactly
    /// `width * height * 4` bytes, and each side is 1 to 65535 pixels, the
    /// largest an executor samples.
    pub fn from_rgba8(width: u32, height: u32, rgba: Vec<u8>) -> Result<Self> {
        if width == 0 || height == 0 {
            return Err(Error::new(format!(
                "an image {width} by {height} has no pixels: each side is 1 or more"
            )));
        }
        let expected = width as usize * height as usize * 4;
        if rgba.len() != expected {
            return Err(Error::new(format!(
                "an image {width} by {height} holds {expected} bytes of RGBA, and {} were given",
                rgba.len()
            )));
        }
        if width > u32::from(u16::MAX) || height > u32::from(u16::MAX) {
            return Err(Error::new(format!(
                "an image {width} by {height} is larger than 65535 on a side"
            )));
        }
        Ok(Self {
            inner: Arc::new(Inner {
                id: NEXT_ID.fetch_add(1, Ordering::Relaxed),
                width,
                height,
                rgba,
                source: OnceLock::new(),
                parts: Mutex::default(),
            }),
        })
    }

    /// A number shared by every copy of this image and by no other image
    /// in the process. An executor keys what it has prepared from the
    /// pixels on it, since comparing the pixels themselves each frame would
    /// cost more than the preparation saves.
    pub fn id(&self) -> u64 {
        self.inner.id
    }

    /// This image as something prepared from it holds it: without keeping
    /// its pixels, and able to tell when no copy of the image is left, at
    /// which point nothing can show it again.
    pub fn downgrade(&self) -> WeakImage {
        WeakImage(Arc::downgrade(&self.inner))
    }

    pub fn width(&self) -> u32 {
        self.inner.width
    }

    pub fn height(&self) -> u32 {
        self.inner.height
    }

    /// The pixels, straight RGBA8, row by row from the top.
    pub fn rgba8(&self) -> &[u8] {
        &self.inner.rgba
    }

    /// The pixel at a column and row, straight RGBA8.
    pub fn pixel(&self, x: u32, y: u32) -> [u8; 4] {
        let offset = (y as usize * self.inner.width as usize + x as usize) * 4;
        let bytes = &self.inner.rgba[offset..offset + 4];
        [bytes[0], bytes[1], bytes[2], bytes[3]]
    }

    /// What of this image lies inside `source`, in its pixels, and where
    /// the corner of the whole of `source` is, as a move from the image's
    /// own: all of the image and none without a source. `None` where they
    /// have nothing in common.
    pub(crate) fn shown(&self, source: Option<Rect>) -> Option<(Rect, Vec2)> {
        let whole = Rect::new(0.0, 0.0, f64::from(self.width()), f64::from(self.height()));
        let Some(source) = source else {
            return Some((whole, Vec2::ZERO));
        };
        let source = source.abs();
        let shown = source.intersect(whole);
        (source.is_finite() && !shown.is_zero_area()).then(|| (shown, source.origin().to_vec2()))
    }

    /// The pixels of a part of this image as an image of their own, or this
    /// one where the part is all of it. The part lies inside the image.
    ///
    /// A part is cut once and kept with the image, until those kept hold
    /// more pixels than the image does: the frames of a sheet are all kept,
    /// and a window that moves across a picture keeps no trail of itself.
    pub(crate) fn part(&self, part: RectU16) -> Image {
        let (width, height) = (usize::from(part.width()), usize::from(part.height()));
        if (width, height) == (self.width() as usize, self.height() as usize) {
            return self.clone();
        }
        let sides = [part.x0, part.y0, part.x1, part.y1];
        let mut parts = self.inner.parts.lock().unwrap_or_else(PoisonError::into_inner);
        if let Some(kept) = parts.get(&sides) {
            return kept.clone();
        }
        let [left, right] = [part.x0, part.x1].map(|side| usize::from(side) * 4);
        let mut rgba = Vec::with_capacity(width * height * 4);
        for row in self.rgba8().chunks_exact(self.width() as usize * 4).skip(usize::from(part.y0)).take(height) {
            rgba.extend_from_slice(&row[left..right]);
        }
        let kept: usize = parts.values().map(|kept| kept.rgba8().len()).sum();
        if kept + rgba.len() > self.rgba8().len() {
            parts.clear();
        }
        let cut = Self::from_rgba8(u32::from(part.width()), u32::from(part.height()), rgba)
            .expect("the rows cut from an image are as long as the part of it");
        parts.insert(sides, cut.clone());
        cut
    }

    pub fn from_png(bytes: &[u8]) -> Result<Self> {
        let refuse = |problem: &dyn fmt::Display| Error::new(format!("not a readable PNG: {problem}"));
        let mut decoder = png::Decoder::new(Cursor::new(bytes));
        decoder.set_transformations(png::Transformations::EXPAND | png::Transformations::STRIP_16);
        let mut reader = decoder.read_info().map_err(|problem| refuse(&problem))?;
        let size = reader
            .output_buffer_size()
            .ok_or_else(|| refuse(&"its size overflows memory"))?;
        let mut buffer = vec![0; size];
        let frame = reader.next_frame(&mut buffer).map_err(|problem| refuse(&problem))?;
        buffer.truncate(frame.buffer_size());
        let rgba = match frame.color_type {
            png::ColorType::Rgba => buffer,
            png::ColorType::Rgb => buffer
                .as_chunks::<3>()
                .0
                .iter()
                .flat_map(|&[red, green, blue]| [red, green, blue, 255])
                .collect(),
            png::ColorType::Grayscale => buffer.iter().flat_map(|&v| [v, v, v, 255]).collect(),
            png::ColorType::GrayscaleAlpha => buffer
                .as_chunks::<2>()
                .0
                .iter()
                .flat_map(|&[level, alpha]| [level, level, level, alpha])
                .collect(),
            png::ColorType::Indexed => return Err(refuse(&"its palette was not expanded")),
        };
        Self::from_rgba8(frame.width, frame.height, rgba)
    }

    pub fn to_png(&self) -> Vec<u8> {
        let mut bytes = Vec::new();
        {
            let mut encoder = png::Encoder::new(&mut bytes, self.inner.width, self.inner.height);
            encoder.set_color(png::ColorType::Rgba);
            encoder.set_depth(png::BitDepth::Eight);
            let mut writer = encoder
                .write_header()
                .expect("writing a PNG header into memory cannot fail");
            writer
                .write_image_data(&self.inner.rgba)
                .expect("the buffer holds exactly the pixels the header declares");
        }
        bytes
    }

    /// The form the CPU executor samples: premultiplied, made once and
    /// shared by every copy of this image.
    pub(crate) fn pixmap_source(&self) -> ImageSource {
        self.inner
            .source
            .get_or_init(|| {
                let data = peniko::ImageData {
                    data: peniko::Blob::new(Arc::new(self.inner.rgba.clone())),
                    format: peniko::ImageFormat::Rgba8,
                    alpha_type: peniko::ImageAlphaType::Alpha,
                    width: self.inner.width,
                    height: self.inner.height,
                };
                ImageSource::from_peniko_image_data(&data)
            })
            .clone()
    }
}

static NEXT_ID: AtomicU64 = AtomicU64::new(1);

/// An image held without its pixels, as [`Image::downgrade`] gives it.
#[derive(Clone)]
pub struct WeakImage(Weak<Inner>);

impl WeakImage {
    /// Whether any copy of the image is still held anywhere. Once none
    /// is, its pixels are gone and its identity is never given again.
    pub fn is_held(&self) -> bool {
        self.0.strong_count() > 0
    }
}

impl fmt::Debug for WeakImage {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.debug_tuple("WeakImage").field(&self.is_held()).finish()
    }
}

/// Two images are equal when they are the same size and every byte agrees.
impl PartialEq for Image {
    fn eq(&self, other: &Self) -> bool {
        Arc::ptr_eq(&self.inner, &other.inner)
            || (self.inner.width == other.inner.width
                && self.inner.height == other.inner.height
                && self.inner.rgba == other.inner.rgba)
    }
}

impl fmt::Debug for Image {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(formatter, "Image({}x{})", self.inner.width, self.inner.height)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn png_round_trips_every_byte() {
        let rgba: Vec<u8> = (0..6 * 5 * 4).map(|value| (value * 7 % 256) as u8).collect();
        let image = Image::from_rgba8(6, 5, rgba).unwrap();
        let back = Image::from_png(&image.to_png()).unwrap();
        assert_eq!(back, image);
        assert_eq!(back.pixel(2, 3), image.pixel(2, 3));
    }

    #[test]
    fn a_buffer_of_the_wrong_length_is_refused() {
        let refusal = Image::from_rgba8(4, 4, vec![0; 60]).unwrap_err();
        assert!(refusal.message().contains("64 bytes"));
        assert!(Image::from_png(b"not a png").is_err());
    }

    #[test]
    fn an_image_of_no_size_is_refused() {
        for (width, height) in [(0, 0), (0, 4), (4, 0)] {
            let refusal = Image::from_rgba8(width, height, Vec::new()).unwrap_err();
            assert!(refusal.message().contains(&format!("{width} by {height} has no pixels")));
        }
    }

    #[test]
    fn a_part_is_cut_once_and_all_of_an_image_is_the_image() {
        let sheet = Image::from_rgba8(8, 4, (0..128).collect()).unwrap();
        let frame = |left: u16| RectU16::new(left, 1, left + 2, 3);
        let first = sheet.part(frame(2));
        assert_eq!(first.rgba8(), [&sheet.rgba8()[40..48], &sheet.rgba8()[72..80]].concat());
        assert_eq!(sheet.part(frame(2)).id(), first.id());
        assert_eq!(sheet.part(RectU16::new(0, 0, 8, 4)).id(), sheet.id());
        // A window that moves on for ever keeps no more pixels than the image has.
        for left in (0..6).cycle().take(40) {
            sheet.part(frame(left));
            let kept: usize = sheet.inner.parts.lock().unwrap().values().map(|part| part.rgba8().len()).sum();
            assert!(kept <= sheet.rgba8().len());
        }
    }
}
