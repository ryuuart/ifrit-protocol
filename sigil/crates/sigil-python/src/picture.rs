use kurbo::{Affine, Cap, Join, Point, Rect, Stroke};
use peniko::{BlendMode, Compose, Extend, Fill, ImageQuality, Mix};
use pyo3::buffer::PyBuffer;
use pyo3::exceptions::{PyTypeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::{PyBytes, PyDict, PyString};
use sigil_picture::{Filter, Layer, Op, Paint, check_dashes, cpu};

use crate::convert::{affine, color, colors, refused, rows};
use crate::part::part;
use crate::outline::{Path, finite};

/// A colour that changes across a shape.
///
/// `spread_method` says what lies before the first stop and past the last,
/// in the words SVG gives a gradient's `spreadMethod`: `pad` carries the end
/// colours on, `repeat` begins the colours again and `reflect` runs them
/// back and forth.
#[pyclass(module = "sigil._native", frozen, from_py_object)]
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Gradient {
    pub(crate) inner: peniko::Gradient,
}

#[pymethods]
impl Gradient {
    /// Colours along the line from `(x0, y0)` to `(x1, y1)`. Each stop is
    /// `(colour, offset)` with the offset from 0 to 1.
    #[staticmethod]
    #[pyo3(signature = (x0, y0, x1, y1, stops, *, spread_method="pad"))]
    fn linear(
        x0: f64,
        y0: f64,
        x1: f64,
        y1: f64,
        stops: Vec<Bound<'_, PyAny>>,
        spread_method: &str,
    ) -> PyResult<Self> {
        finite([("x0", x0), ("y0", y0), ("x1", x1), ("y1", y1)])?;
        Self::with(peniko::Gradient::new_linear((x0, y0), (x1, y1)), stops, spread_method)
    }

    /// Colours outward from a centre to a radius. `focus` is the point the
    /// first colour stands at, the centre when it is not said: the circle
    /// the last colour is reached at stays where it is, as with the `fx` and
    /// `fy` of SVG. From a focus outside the circle the colours fill the
    /// cone from it to the circle and nothing beside that.
    #[staticmethod]
    #[pyo3(signature = (x, y, radius, stops, *, focus=None, spread_method="pad"))]
    fn radial(
        x: f64,
        y: f64,
        radius: f32,
        stops: Vec<Bound<'_, PyAny>>,
        focus: Option<(f64, f64)>,
        spread_method: &str,
    ) -> PyResult<Self> {
        let focus = focus.unwrap_or((x, y));
        finite([("x", x), ("y", y), ("radius", f64::from(radius)), ("focus", focus.0), ("focus", focus.1)])?;
        Self::with(peniko::Gradient::new_two_point_radial(focus, 0.0, (x, y), radius), stops, spread_method)
    }

    /// Colours around a centre from the angle `start` to `end`, in radians
    /// clockwise from the x axis, as a canvas's conic gradient counts them.
    /// The two may be said in any turn, so a whole one from any angle is
    /// `start` and `start + tau`, and an `end` before `start` runs the
    /// colours the other way. The rest of the turn is the last colour, but
    /// where the sweep lies between 0 and a whole turn each end's colour is
    /// carried on to the x axis.
    #[staticmethod]
    #[pyo3(signature = (x, y, start, end, stops, *, spread_method="pad"))]
    fn conic(
        x: f64,
        y: f64,
        start: f32,
        end: f32,
        stops: Vec<Bound<'_, PyAny>>,
        spread_method: &str,
    ) -> PyResult<Self> {
        finite([("x", x), ("y", y), ("start", f64::from(start)), ("end", f64::from(end))])?;
        Ok(Self {
            inner: sigil_picture::sweep(Point::new(x, y), start, end, &Self::stops(stops)?, extend(spread_method)?),
        })
    }

    fn __eq__(&self, other: &Self) -> bool {
        self == other
    }
}

impl Gradient {
    fn with(gradient: peniko::Gradient, stops: Vec<Bound<'_, PyAny>>, spread_method: &str) -> PyResult<Self> {
        Ok(Self {
            inner: gradient.with_extend(extend(spread_method)?).with_stops(Self::stops(stops)?.as_slice()),
        })
    }

    fn stops(stops: Vec<Bound<'_, PyAny>>) -> PyResult<Vec<(f32, peniko::Color)>> {
        if stops.len() < 2 {
            return Err(PyValueError::new_err("a gradient needs at least two stops"));
        }
        let mut read = Vec::with_capacity(stops.len());
        for stop in &stops {
            let (given, offset) = stop
                .extract::<(Bound<'_, PyAny>, f32)>()
                .ok()
                .filter(|(given, _)| given.extract::<f64>().is_err())
                .ok_or_else(|| {
                    PyTypeError::new_err(format!(
                        "a gradient's stop is (colour, offset), its colour and then where it stands from 0 to 1, \
                         not {stop}"
                    ))
                })?;
            finite([("stops", f64::from(offset))])?;
            read.push((offset, peniko::Color::from(color(&given)?)));
        }
        Ok(read)
    }
}

/// What a paint does past its edge, by SVG's word for it.
fn extend(spread_method: &str) -> PyResult<Extend> {
    match spread_method {
        "pad" => Ok(Extend::Pad),
        "repeat" => Ok(Extend::Repeat),
        "reflect" => Ok(Extend::Reflect),
        other => Err(PyValueError::new_err(format!(
            "'{other}' is not a spread_method: use pad, repeat or reflect"
        ))),
    }
}

/// How an image is sampled, by CSS's word for it.
fn quality(image_rendering: &str) -> PyResult<ImageQuality> {
    match image_rendering {
        "auto" => Ok(ImageQuality::Medium),
        "pixelated" => Ok(ImageQuality::Low),
        other => Err(PyValueError::new_err(format!(
            "'{other}' is not an image_rendering: use auto or pixelated"
        ))),
    }
}

/// An image as a paint that says what it does past its own edge and how it
/// is sampled, made by `Image.pattern`.
#[pyclass(module = "sigil._native", frozen, from_py_object)]
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Pattern {
    image: sigil_picture::Image,
    extend: Extend,
    quality: ImageQuality,
}

#[pymethods]
impl Pattern {
    fn __eq__(&self, other: &Self) -> bool {
        self == other
    }

    fn __repr__(&self) -> String {
        let spread_method = match self.extend {
            Extend::Pad => "pad",
            Extend::Repeat => "repeat",
            Extend::Reflect => "reflect",
        };
        let image_rendering = if self.quality == ImageQuality::Low { "pixelated" } else { "auto" };
        format!(
            "Image({}x{}).pattern({spread_method:?}, image_rendering={image_rendering:?})",
            self.image.width(),
            self.image.height()
        )
    }
}

/// Pixels: straight-alpha RGBA, eight bits a channel, rows from the top.
#[pyclass(module = "sigil._native", frozen, from_py_object)]
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Image {
    pub(crate) inner: sigil_picture::Image,
}

#[pymethods]
impl Image {
    /// An image from its pixels, `width * height * 4` bytes. Anything that
    /// holds bytes as a buffer (`bytes`, a `bytearray`, a `memoryview`, an
    /// `array.array` of bytes, an array of NumPy's) is copied whole; any
    /// other sequence of numbers is read one at a time.
    #[staticmethod]
    fn from_rgba8(py: Python<'_>, width: u32, height: u32, data: &Bound<'_, PyAny>) -> PyResult<Self> {
        let pixels = match PyBuffer::<u8>::get(data) {
            Ok(buffer) => buffer.to_vec(py)?,
            Err(_) => data.extract::<Vec<u8>>().map_err(|_| {
                PyTypeError::new_err(format!(
                    "an image's pixels are bytes, or a buffer or sequence of numbers from 0 to 255, not {}",
                    data.get_type().name().map_or_else(|_| "that".to_owned(), |name| name.to_string())
                ))
            })?,
        };
        sigil_picture::Image::from_rgba8(width, height, pixels)
            .map(|inner| Self { inner })
            .map_err(refused)
    }

    #[staticmethod]
    fn from_png(data: &[u8]) -> PyResult<Self> {
        sigil_picture::Image::from_png(data)
            .map(|inner| Self { inner })
            .map_err(refused)
    }

    #[getter]
    fn width(&self) -> u32 {
        self.inner.width()
    }

    #[getter]
    fn height(&self) -> u32 {
        self.inner.height()
    }

    fn rgba8<'py>(&self, py: Python<'py>) -> Bound<'py, PyBytes> {
        PyBytes::new(py, self.inner.rgba8())
    }

    /// The image as PNG bytes. Other threads run while it is encoded.
    fn to_png<'py>(&self, py: Python<'py>) -> Bound<'py, PyBytes> {
        let encoded = py.detach(|| self.inner.to_png());
        PyBytes::new(py, &encoded)
    }

    /// The image as a paint that goes on past its own edge: `repeat` lays it
    /// again and again, `reflect` turns every other one over, and `pad`
    /// carries its edge on, as an image given as a paint itself does.
    /// `image_rendering` is `auto` to mix neighbouring pixels where the
    /// image is drawn at another size, or `pixelated` to show the nearest.
    #[pyo3(signature = (spread_method="repeat", *, image_rendering="auto"))]
    fn pattern(&self, spread_method: &str, image_rendering: &str) -> PyResult<Pattern> {
        Ok(Pattern {
            image: self.inner.clone(),
            extend: extend(spread_method)?,
            quality: quality(image_rendering)?,
        })
    }

    fn pixel(&self, x: u32, y: u32) -> PyResult<(u8, u8, u8, u8)> {
        if x >= self.inner.width() || y >= self.inner.height() {
            return Err(PyValueError::new_err(format!(
                "({x}, {y}) is outside an image of {} by {}",
                self.inner.width(),
                self.inner.height()
            )));
        }
        let [r, g, b, a] = self.inner.pixel(x, y);
        Ok((r, g, b, a))
    }

    fn __eq__(&self, other: &Self) -> bool {
        self == other
    }

    fn __repr__(&self) -> String {
        format!("Image({}x{})", self.inner.width(), self.inner.height())
    }
}

/// What a shape is painted with: a colour, a gradient, an image, a pattern
/// of one, or
/// `(name, width, height)`, the texture a device is handed under a name,
/// laid over that many units from the shape's origin.
pub(crate) fn paint(value: &Bound<'_, PyAny>) -> PyResult<Paint> {
    if let Ok((name, width, height)) = value.extract::<(String, f64, f64)>() {
        return Ok(Paint::Surface { name, width, height });
    }
    if let Ok(gradient) = value.cast::<Gradient>() {
        return Ok(Paint::Gradient(gradient.get().inner.clone()));
    }
    if let Ok(image) = value.cast::<Image>() {
        return Ok(Paint::Image {
            image: image.get().inner.clone(),
            extend: Extend::Pad,
            quality: ImageQuality::Medium,
        });
    }
    if let Ok(pattern) = value.cast::<Pattern>() {
        let Pattern { image, extend, quality } = pattern.get().clone();
        return Ok(Paint::Image { image, extend, quality });
    }
    color(value).map(Paint::Solid).map_err(|problem| {
        // Text can only be a colour, so what is wrong with it is said.
        if value.is_instance_of::<PyString>() {
            return problem;
        }
        PyTypeError::new_err("a paint is a colour, a Gradient, an Image, a Pattern or a surface's name with its size")
    })
}

/// Refuses what a picture cannot be painted with, as recording a fill with
/// it would.
#[pyfunction]
pub(crate) fn check_paint(value: &Bound<'_, PyAny>) -> PyResult<()> {
    paint(value).map(drop)
}

/// A blend by its name. How the colours of a layer mix with what is
/// beneath goes by the names CSS gives `mix-blend-mode`; which of the two
/// shows where they overlap goes by the names a 2D canvas gives its
/// compositing operations, where the source is the layer and the
/// destination what is beneath it; `plus-lighter`, a name of CSS's, sums
/// them.
pub(crate) fn blend(name: &str) -> PyResult<BlendMode> {
    let compose = match name {
        "plus-lighter" => Some(Compose::Plus),
        "source-in" => Some(Compose::SrcIn),
        "source-out" => Some(Compose::SrcOut),
        "source-atop" => Some(Compose::SrcAtop),
        "destination-over" => Some(Compose::DestOver),
        "destination-in" => Some(Compose::DestIn),
        "destination-out" => Some(Compose::DestOut),
        "destination-atop" => Some(Compose::DestAtop),
        "xor" => Some(Compose::Xor),
        _ => None,
    };
    if let Some(compose) = compose {
        return Ok(BlendMode::new(Mix::Normal, compose));
    }
    let mix = match name {
        "normal" => Mix::Normal,
        "multiply" => Mix::Multiply,
        "screen" => Mix::Screen,
        "overlay" => Mix::Overlay,
        "darken" => Mix::Darken,
        "lighten" => Mix::Lighten,
        "color-dodge" => Mix::ColorDodge,
        "color-burn" => Mix::ColorBurn,
        "hard-light" => Mix::HardLight,
        "soft-light" => Mix::SoftLight,
        "difference" => Mix::Difference,
        "exclusion" => Mix::Exclusion,
        "hue" => Mix::Hue,
        "saturation" => Mix::Saturation,
        "color" => Mix::Color,
        "luminosity" => Mix::Luminosity,
        other => {
            return Err(PyValueError::new_err(format!(
                "'{other}' is not a blend: use a CSS mix-blend-mode name, or a canvas compositing name such as \
                 'destination-out'"
            )));
        }
    };
    Ok(BlendMode::new(mix, Compose::SrcOver))
}

fn fill_rule(even_odd: bool) -> Fill {
    if even_odd { Fill::EvenOdd } else { Fill::NonZero }
}

/// How an outline is stroked, its cap and its join each by the name a
/// canvas gives it.
pub(crate) fn stroke(
    width: f64,
    linecap: &str,
    linejoin: &str,
    miterlimit: f64,
    dasharray: Option<Vec<f64>>,
    dashoffset: f64,
) -> PyResult<Stroke> {
    let cap = match linecap {
        "butt" => Cap::Butt,
        "round" => Cap::Round,
        "square" => Cap::Square,
        other => {
            return Err(PyValueError::new_err(format!(
                "'{other}' is not a line cap: use butt, round or square"
            )));
        }
    };
    let join = match linejoin {
        "miter" => Join::Miter,
        "round" => Join::Round,
        "bevel" => Join::Bevel,
        other => {
            return Err(PyValueError::new_err(format!(
                "'{other}' is not a line join: use miter, round or bevel"
            )));
        }
    };
    let stroke = Stroke::new(width)
        .with_caps(cap)
        .with_join(join)
        .with_miter_limit(miterlimit);
    Ok(match dasharray {
        Some(lengths) => stroke.with_dashes(dashoffset, lengths),
        None => stroke,
    })
}

/// A picture that counts every time it is reached to be changed, so that
/// whoever saw it at one count knows at the same count that it is as it
/// was, without reading it again.
#[derive(Clone, Debug, Default)]
pub(crate) struct Counted {
    picture: sigil_picture::Picture,
    edits: u64,
}

impl Counted {
    /// How many times the picture has been reached to be changed.
    pub(crate) fn edits(&self) -> u64 {
        self.edits
    }
}

impl From<sigil_picture::Picture> for Counted {
    fn from(picture: sigil_picture::Picture) -> Self {
        Self { picture, edits: 0 }
    }
}

impl PartialEq for Counted {
    fn eq(&self, other: &Self) -> bool {
        self.picture == other.picture
    }
}

impl std::ops::Deref for Counted {
    type Target = sigil_picture::Picture;

    fn deref(&self) -> &Self::Target {
        &self.picture
    }
}

impl std::ops::DerefMut for Counted {
    fn deref_mut(&mut self) -> &mut Self::Target {
        self.edits += 1;
        &mut self.picture
    }
}

/// A drawing recorded as a list of operations.
#[pyclass(module = "sigil._native", from_py_object)]
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct Picture {
    pub(crate) inner: Counted,
}

#[pymethods]
impl Picture {
    #[new]
    fn new() -> Self {
        Self::default()
    }

    #[pyo3(signature = (path, paint, transform=None, even_odd=false, paint_transform=None))]
    fn fill(
        &mut self,
        path: &Path,
        paint: &Bound<'_, PyAny>,
        transform: Option<[f64; 6]>,
        even_odd: bool,
        paint_transform: Option<[f64; 6]>,
    ) -> PyResult<()> {
        self.inner.record(Op::Fill {
            shape: path.inner.clone(),
            rule: fill_rule(even_odd),
            paint: self::paint(paint)?,
            paint_transform: affine(paint_transform),
            transform: affine(transform),
        });
        Ok(())
    }

    #[pyo3(signature = (path, paint, width=1.0, transform=None, linecap="butt", linejoin="miter",
                        miterlimit=4.0, dasharray=None, dashoffset=0.0, paint_transform=None))]
    #[allow(clippy::too_many_arguments)]
    fn stroke(
        &mut self,
        path: &Path,
        paint: &Bound<'_, PyAny>,
        width: f64,
        transform: Option<[f64; 6]>,
        linecap: &str,
        linejoin: &str,
        miterlimit: f64,
        dasharray: Option<Vec<f64>>,
        dashoffset: f64,
        paint_transform: Option<[f64; 6]>,
    ) -> PyResult<()> {
        let stroke = self::stroke(width, linecap, linejoin, miterlimit, dasharray, dashoffset)?;
        check_dashes(&path.inner, &stroke).map_err(refused)?;
        self.inner.record(Op::Stroke {
            shape: path.inner.clone(),
            stroke,
            paint: self::paint(paint)?,
            paint_transform: affine(paint_transform),
            transform: affine(transform),
        });
        Ok(())
    }

    /// An image with its top-left corner on the origin, one pixel a unit,
    /// or the part of it inside `source_rect`, `(x, y, width, height)` in
    /// its pixels, with that rectangle's top-left corner there.
    #[pyo3(signature = (image, transform=None, opacity=1.0, source_rect=None, image_rendering="auto"))]
    fn image(
        &mut self,
        image: &Image,
        transform: Option<[f64; 6]>,
        opacity: f32,
        source_rect: Option<[f64; 4]>,
        image_rendering: &str,
    ) -> PyResult<()> {
        let source = source_rect
            .map(|[x, y, width, height]| {
                finite([("source_rect", x), ("source_rect", y), ("source_rect", width), ("source_rect", height)])?;
                Ok::<_, PyErr>(Rect::new(x, y, x + width, y + height))
            })
            .transpose()?;
        self.inner
            .image_part(&image.inner, source, quality(image_rendering)?, affine(transform), opacity);
        Ok(())
    }

    /// `mark` drawn at many places as one operation. `places` is a buffer
    /// of 64-bit numbers, six a place, the coefficients of the transform
    /// from the mark's units to those `transform` places. `fills` and
    /// `strokes` are buffers of 32-bit numbers, four a place: the colour
    /// what the mark fills, or strokes, has there in place of its own.
    /// `opacities`, one 32-bit number a place, multiply those of its images,
    /// and `tints`, laid out as `fills` is, all the colours it paints.
    /// With `even_strokes` a place moves the outline of a stroke and leaves
    /// its width and its paint as they are where the mark is placed.
    /// `blend_mode` is how each mark meets what is beneath it, the marks before
    /// it among that, by a name `push` takes.
    #[pyo3(signature = (mark, places, transform=None, fills=None, strokes=None, opacities=None, tints=None,
                        even_strokes=false, blend_mode="normal"))]
    #[allow(clippy::too_many_arguments)]
    fn instances(
        &mut self,
        py: Python<'_>,
        mark: &Picture,
        places: PyBuffer<f64>,
        transform: Option<[f64; 6]>,
        fills: Option<PyBuffer<f32>>,
        strokes: Option<PyBuffer<f32>>,
        opacities: Option<PyBuffer<f32>>,
        tints: Option<PyBuffer<f32>>,
        even_strokes: bool,
        blend_mode: &str,
    ) -> PyResult<()> {
        let places: Vec<Affine> = rows("places", py, &places)?.into_iter().map(Affine::new).collect();
        let mut instances = sigil_picture::Instances::new(
            &mark.inner,
            places,
            fills.map(|fills| colors("fills", py, &fills)).transpose()?,
            strokes.map(|strokes| colors("strokes", py, &strokes)).transpose()?,
            affine(transform),
        )
        .map_err(refused)?;
        if let Some(opacities) = opacities {
            instances = instances.with_opacities(opacities.to_vec(py)?).map_err(refused)?;
        }
        if let Some(tints) = tints {
            instances = instances.with_tints(colors("tints", py, &tints)?).map_err(refused)?;
        }
        if even_strokes {
            instances = instances.with_even_strokes();
        }
        instances = instances.with_blend(blend(blend_mode)?).map_err(refused)?;
        if !instances.is_empty() {
            self.inner.record(Op::Instances(instances));
        }
        Ok(())
    }

    /// The texture a device is handed under `name`, laid over the rectangle
    /// from the origin to `(width, height)`.
    #[pyo3(signature = (name, width, height, transform=None, opacity=1.0))]
    fn surface(&mut self, name: &str, width: f64, height: f64, transform: Option<[f64; 6]>, opacity: f32) {
        self.inner.surface(name, width, height, affine(transform), opacity);
    }

    /// Lays the paint of every operation from the one numbered `first` on in
    /// the coordinates `transform` places, whatever transform each is drawn
    /// under, so that one gradient runs through them all as it runs through
    /// a shape drawn there. A mark of many places keeps its own.
    #[pyo3(signature = (first, transform=None))]
    fn lay_paints(&mut self, first: usize, transform: Option<[f64; 6]>) {
        self.inner.lay_paints(first, affine(transform));
    }

    /// The names of the surfaces this picture shows, each once, in the
    /// order they are first shown.
    fn surfaces(&self) -> Vec<String> {
        self.inner.surfaces()
    }

    /// Gives each surface named by a key of `names` the name it maps to.
    fn rename_surfaces(&mut self, names: std::collections::HashMap<String, String>) {
        self.inner.rename_surfaces(&names);
    }

    /// A rounded rectangle blurred in closed form: a soft shadow with no
    /// offscreen pass. `within` is an outline the shadow is confined to,
    /// filled by the non-zero rule. With `inverted` the shadow is everything
    /// but the rectangle, falling off inwards, as a shadow cast into a box
    /// is; it needs `within` to bound it.
    #[pyo3(signature = (x, y, width, height, corner_radius, std_deviation, color, transform=None, within=None, inverted=false))]
    #[allow(clippy::too_many_arguments)]
    fn blurred_rect(
        &mut self,
        x: f64,
        y: f64,
        width: f64,
        height: f64,
        corner_radius: f64,
        std_deviation: f64,
        color: &Bound<'_, PyAny>,
        transform: Option<[f64; 6]>,
        within: Option<&Path>,
        inverted: bool,
    ) -> PyResult<()> {
        if inverted && within.is_none() {
            return Err(PyValueError::new_err(
                "an inverted blurred rectangle covers everything outside it: give `within` to bound it",
            ));
        }
        self.inner.record(Op::BlurredRect {
            rect: Rect::new(x, y, x + width, y + height),
            radius: corner_radius,
            sigma: std_deviation.max(0.01),
            color: self::color(color)?,
            within: within.map(|path| path.inner.clone()),
            inverted,
            transform: affine(transform),
        });
        Ok(())
    }

    /// Opens a layer: what is drawn until the matching `pop` is drawn apart
    /// and composited as one. `blur` is the standard deviation of a Gaussian,
    /// and `shadow` is `(x, y, blur, colour)` as CSS writes a shadow, whose
    /// blur is twice that deviation. The clip is filled by the non-zero
    /// rule, or with `even_odd` by that one.
    #[pyo3(signature = (clip=None, transform=None, opacity=1.0, blend_mode="normal", blur=None, shadow=None,
                        even_odd=false))]
    #[allow(clippy::too_many_arguments)]
    fn push(
        &mut self,
        clip: Option<&Path>,
        transform: Option<[f64; 6]>,
        opacity: f32,
        blend_mode: &str,
        blur: Option<f32>,
        shadow: Option<(f32, f32, f32, Bound<'_, PyAny>)>,
        even_odd: bool,
    ) -> PyResult<()> {
        if !opacity.is_finite() {
            return Err(PyValueError::new_err(format!("'opacity' of a layer is a finite number, not {opacity}")));
        }
        let blurred = blur.or(shadow.as_ref().map(|shadow| shadow.2)).unwrap_or(0.0);
        if !(blurred.is_finite() && blurred >= 0.0) {
            let name = if blur.is_some() { "blur" } else { "shadow" };
            return Err(PyValueError::new_err(format!("'{name}' of a layer is a blur of 0 or more, not {blurred}")));
        }
        let filter = match (blur, shadow) {
            (Some(_), Some(_)) => {
                return Err(PyValueError::new_err(
                    "a layer takes one filter: nest two layers for a blur and a shadow",
                ));
            }
            (Some(sigma), None) => Some(Filter::Blur { sigma }),
            (None, Some((dx, dy, blur, color))) => Some(Filter::DropShadow {
                dx,
                dy,
                sigma: blur / 2.0,
                color: self::color(&color)?,
            }),
            (None, None) => None,
        };
        self.inner.push(Layer {
            clip: clip.map(|clip| clip.inner.clone()),
            clip_rule: fill_rule(even_odd),
            transform: affine(transform),
            blend: blend(blend_mode)?,
            opacity: opacity.clamp(0.0, 1.0),
            filter,
        });
        Ok(())
    }

    fn pop(&mut self) {
        self.inner.pop();
    }

    /// Records another picture inside this one, under `transform`.
    #[pyo3(signature = (other, transform=None))]
    fn append(&mut self, other: &Picture, transform: Option<[f64; 6]>) {
        self.inner.append(&other.inner, affine(transform));
    }

    /// A rectangle `(x, y, width, height)` in the picture's units outside
    /// which drawing it changes no pixel, at any scale, or `None` when it
    /// changes none. It may be larger than the ink, never smaller. Where the
    /// picture can change pixels without bound the width and the height are
    /// infinite, and all of that way is within it whatever `x` and `y` are.
    /// Worked out once, and kept until the picture changes.
    fn ink_bounds(&self) -> Option<(f64, f64, f64, f64)> {
        self.inner
            .ink_bounds()
            .map(|bounds| (bounds.x0, bounds.y0, bounds.width(), bounds.height()))
    }

    /// What the picture drawn alone into a texture is, at `scale` pixels a
    /// unit: the pixels it covers from its origin, `(left, top, right,
    /// bottom)`, what the texture's corner is a multiple of on the frame,
    /// and what drawing the picture costs in glyphs, as one row of six.
    /// `None` when a texture of it cannot stand for it.
    fn alone(&self, scale: f64) -> Option<(i64, i64, i64, i64, u32, f64)> {
        self.inner.alone(scale).map(|alone| {
            let covers = alone.covers;
            let [left, top, right, bottom] = [covers.x0, covers.y0, covers.x1, covers.y1].map(|side| side as i64);
            (left, top, right, bottom, alone.corner, alone.cost)
        })
    }

    /// This picture with each surface named in `pictures` drawn from the
    /// picture it maps to instead, under the surface's transform and
    /// opacity, whole. A surface used as a paint is left as it is.
    fn with_surfaces(&self, pictures: std::collections::HashMap<String, PyRef<'_, Picture>>) -> Self {
        Self {
            inner: self
                .inner
                .with_surfaces(|name| pictures.get(name).map(|picture| &*picture.inner))
                .into(),
        }
    }

    /// The picture as text, one line an operation.
    fn transcript(&self) -> String {
        self.inner.transcript()
    }

    fn copy(&self) -> Self {
        self.clone()
    }

    fn __len__(&self) -> usize {
        self.inner.len()
    }

    fn __eq__(&self, other: &Self) -> bool {
        self == other
    }
}

/// Rasterises a picture on the CPU, at `pixel_ratio` pixels a unit. With
/// `reference` the result is the same bytes on every machine, which is what
/// a plate is compared against; without it the machine's vector
/// instructions and cores are used. `region`, a left, a top, a width and a
/// height in units, is the part of it to draw, or `None` for all of it.
#[pyfunction]
#[pyo3(signature = (picture, width, height, pixel_ratio=1.0, background=None, reference=true, region=None))]
#[allow(clippy::too_many_arguments)]
pub(crate) fn render_cpu(
    py: Python<'_>,
    picture: &Picture,
    width: f64,
    height: f64,
    pixel_ratio: f64,
    background: Option<&Bound<'_, PyAny>>,
    reference: bool,
    region: Option<[f64; 4]>,
) -> PyResult<Image> {
    let options = cpu::Options {
        scale: pixel_ratio,
        background: background.map(color).transpose()?,
        precision: if reference { cpu::Precision::Reference } else { cpu::Precision::Fast },
        part: part(region, width, height, pixel_ratio)?,
    };
    let picture = picture.inner.clone();
    py.detach(move || cpu::render(&picture, width, height, &options))
        .map(|inner| Image { inner })
        .map_err(refused)
}

/// Compares a candidate image with a reference, pixel by pixel, sorted by
/// the kind of pixel a difference lands on: `clear` where the reference is
/// empty, `graze` on edges both images agree are edges, `content`
/// everywhere else. Each bucket reports `pixels`, `differing`, `max` and
/// `mean`.
#[pyfunction]
pub(crate) fn compare_images<'py>(
    py: Python<'py>,
    reference: &Image,
    candidate: &Image,
) -> PyResult<Bound<'py, PyDict>> {
    let comparison =
        sigil_picture::compare(&reference.inner, &candidate.inner).map_err(refused)?;
    let report = PyDict::new(py);
    for (name, bucket) in [
        ("clear", &comparison.clear),
        ("graze", &comparison.graze),
        ("content", &comparison.content),
    ] {
        let entry = PyDict::new(py);
        entry.set_item("pixels", bucket.pixels)?;
        entry.set_item("differing", bucket.differing)?;
        entry.set_item("max", bucket.max)?;
        entry.set_item("mean", bucket.mean)?;
        report.set_item(name, entry)?;
    }
    report.set_item("identical", comparison.identical())?;
    Ok(report)
}
