use std::fmt::{self, Write as _};

use kurbo::{Affine, BezPath, PathEl, Rect, Shape, Stroke};
use peniko::{BlendMode, Fill, Gradient};
use sigil_core::Color;

use crate::Image;

/// A font file and the face within it, as the executors read glyph outlines
/// from. Two fonts are equal when they are the same bytes and index.
pub type Font = peniko::FontData;

/// What a shape is filled or stroked with.
#[derive(Clone, Debug, PartialEq)]
pub enum Paint {
    Solid(Color),
    /// A gradient whose points are in the coordinates of the shape it
    /// paints, so it moves and scales with the shape.
    Gradient(Gradient),
    /// An image laid with its top-left corner on the shape's origin, one
    /// image pixel to one unit, repeated or clamped per `extend`.
    Image { image: Image, extend: peniko::Extend },
    /// A texture the executor is handed under `name` when the picture is
    /// drawn, laid over the rectangle from the shape's origin to
    /// `(width, height)` whatever its own size in pixels, and carried on
    /// past that rectangle by its edge.
    ///
    /// The pixels are someone else's to make and stay on the device they
    /// were made on, so only a device executor draws with this paint.
    Surface { name: String, width: f64, height: f64 },
}

impl Paint {
    /// The name of the surface this paint is, when it is one.
    fn surface(&self) -> Option<&String> {
        match self {
            Paint::Surface { name, .. } => Some(name),
            _ => None,
        }
    }

    fn surface_mut(&mut self) -> Option<&mut String> {
        match self {
            Paint::Surface { name, .. } => Some(name),
            _ => None,
        }
    }
}

impl Op {
    /// The name of the surface this operation shows or paints with, when
    /// it does either.
    fn surface(&self) -> Option<&String> {
        match self {
            Op::Surface { name, .. } => Some(name),
            Op::Fill { paint, .. } | Op::Stroke { paint, .. } => paint.surface(),
            Op::Glyphs(run) => run.paint.surface(),
            _ => None,
        }
    }

    fn surface_mut(&mut self) -> Option<&mut String> {
        match self {
            Op::Surface { name, .. } => Some(name),
            Op::Fill { paint, .. } | Op::Stroke { paint, .. } => paint.surface_mut(),
            Op::Glyphs(run) => run.paint.surface_mut(),
            _ => None,
        }
    }
}

impl From<Color> for Paint {
    fn from(color: Color) -> Self {
        Self::Solid(color)
    }
}

impl From<Gradient> for Paint {
    fn from(gradient: Gradient) -> Self {
        Self::Gradient(gradient)
    }
}

/// An effect applied to everything drawn inside a layer, once, when the
/// layer closes.
///
/// These are the effects both executors implement, so a picture that uses
/// one looks the same on either.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Filter {
    /// A Gaussian blur; `sigma` is the standard deviation in the layer's
    /// units.
    Blur { sigma: f32 },
    /// The layer's content with a blurred, tinted copy of its silhouette
    /// beneath it, offset by `(dx, dy)`.
    DropShadow {
        dx: f32,
        dy: f32,
        sigma: f32,
        color: Color,
    },
}

/// A group drawn apart and then composited as one: clipped, faded, blended
/// or filtered together.
#[derive(Clone, Debug, PartialEq)]
pub struct Layer {
    /// The region the layer's content is confined to, in the coordinates
    /// `transform` maps to the surface. `None` leaves it unconfined.
    pub clip: Option<BezPath>,
    pub transform: Affine,
    pub blend: BlendMode,
    /// Multiplies the finished group's alpha; 1 leaves it as drawn.
    pub opacity: f32,
    pub filter: Option<Filter>,
}

impl Default for Layer {
    fn default() -> Self {
        Self {
            clip: None,
            transform: Affine::IDENTITY,
            blend: BlendMode::default(),
            opacity: 1.0,
            filter: None,
        }
    }
}

/// One glyph of a run: which outline, and where its origin sits on the
/// baseline in the run's coordinates.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Glyph {
    pub id: u32,
    pub x: f32,
    pub y: f32,
}

/// Glyphs of one face at one size in one paint.
#[derive(Clone, Debug, PartialEq)]
pub struct GlyphRun {
    pub font: Font,
    /// The em size in the run's units.
    pub size: f32,
    /// The position on each variation axis, normalised, in the face's axis
    /// order. Empty for the default instance.
    pub coords: Vec<i16>,
    pub glyphs: Vec<Glyph>,
    pub paint: Paint,
    pub transform: Affine,
    /// Applied to each glyph's outline about its own origin before it is
    /// placed, which is how a face with no italic is slanted.
    pub glyph_transform: Option<Affine>,
    /// With a stroke the outlines are stroked; without one they are filled.
    pub stroke: Option<Stroke>,
}

/// One drawing operation. Every operation carries the transform from its own
/// coordinates to the surface, so an operation means the same thing wherever
/// it sits in a picture.
#[derive(Clone, Debug, PartialEq)]
pub enum Op {
    Fill {
        shape: BezPath,
        rule: Fill,
        paint: Paint,
        /// Maps the paint's own coordinates to the shape's. The identity
        /// lays a gradient or an image in the shape's coordinates.
        paint_transform: Affine,
        transform: Affine,
    },
    Stroke {
        shape: BezPath,
        stroke: Stroke,
        paint: Paint,
        paint_transform: Affine,
        transform: Affine,
    },
    Glyphs(GlyphRun),
    /// A rounded rectangle blurred by a Gaussian of standard deviation
    /// `sigma`, computed in closed form with no offscreen pass: the shape of
    /// a box shadow.
    ///
    /// `within` confines the paint to a region and is filled by the non-zero
    /// rule. With `inverted` the coverage is the complement, full outside
    /// the rectangle and falling off inwards, which needs `within` to bound
    /// it and is ignored without one.
    BlurredRect {
        rect: Rect,
        radius: f64,
        sigma: f64,
        color: Color,
        within: Option<BezPath>,
        inverted: bool,
        transform: Affine,
    },
    /// An image with its top-left corner on the origin, one pixel to one
    /// unit, under `transform`.
    Image {
        image: Image,
        transform: Affine,
        opacity: f32,
    },
    /// A texture the executor is handed under `name` when the picture is
    /// drawn, laid over the rectangle from the origin to `(width, height)`
    /// under `transform`, whatever the texture's own size in pixels.
    ///
    /// The pixels are someone else's to make and stay on the device they
    /// were made on, so only a device executor draws this operation.
    Surface {
        name: String,
        width: f64,
        height: f64,
        transform: Affine,
        opacity: f32,
    },
    Push(Layer),
    Pop,
}

/// A drawing recorded as a list of operations.
///
/// A picture is a value: it is built once, never changes afterwards except
/// by appending, compares with `==`, and can be drawn any number of times at
/// any size by any executor. Recording is cheap; nothing is rasterised until
/// an executor is asked.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Picture {
    ops: Vec<Op>,
    open_layers: usize,
}

impl Picture {
    pub fn new() -> Self {
        Self::default()
    }

    pub fn ops(&self) -> &[Op] {
        &self.ops
    }

    pub fn is_empty(&self) -> bool {
        self.ops.is_empty()
    }

    pub fn fill(&mut self, shape: &impl Shape, paint: impl Into<Paint>, transform: Affine) {
        self.fill_with(shape, Fill::NonZero, paint, transform);
    }

    pub fn fill_with(
        &mut self,
        shape: &impl Shape,
        rule: Fill,
        paint: impl Into<Paint>,
        transform: Affine,
    ) {
        self.ops.push(Op::Fill {
            shape: shape.to_path(TOLERANCE),
            rule,
            paint: paint.into(),
            paint_transform: Affine::IDENTITY,
            transform,
        });
    }

    pub fn stroke(
        &mut self,
        shape: &impl Shape,
        stroke: &Stroke,
        paint: impl Into<Paint>,
        transform: Affine,
    ) {
        self.ops.push(Op::Stroke {
            shape: shape.to_path(TOLERANCE),
            stroke: stroke.clone(),
            paint: paint.into(),
            paint_transform: Affine::IDENTITY,
            transform,
        });
    }

    pub fn glyphs(&mut self, run: GlyphRun) {
        if !run.glyphs.is_empty() {
            self.ops.push(Op::Glyphs(run));
        }
    }

    pub fn image(&mut self, image: &Image, transform: Affine, opacity: f32) {
        self.ops.push(Op::Image {
            image: image.clone(),
            transform,
            opacity,
        });
    }

    /// Shows the texture an executor is handed under `name` over the
    /// rectangle from the origin to `(width, height)`, under `transform`.
    pub fn surface(&mut self, name: impl Into<String>, width: f64, height: f64, transform: Affine, opacity: f32) {
        self.ops.push(Op::Surface {
            name: name.into(),
            width,
            height,
            transform,
            opacity,
        });
    }

    /// The names of the surfaces this picture shows or paints with, each
    /// once, in the order they are first met.
    pub fn surfaces(&self) -> Vec<String> {
        let mut names: Vec<String> = Vec::new();
        for op in &self.ops {
            if let Some(name) = op.surface()
                && !names.contains(name)
            {
                names.push(name.clone());
            }
        }
        names
    }

    /// Gives each surface named by a key of `names` the name it maps to.
    /// Every name is read before any is written, so two surfaces can trade
    /// names.
    pub fn rename_surfaces(&mut self, names: &std::collections::HashMap<String, String>) {
        for op in &mut self.ops {
            if let Some(name) = op.surface_mut()
                && let Some(renamed) = names.get(name.as_str())
            {
                name.clone_from(renamed);
            }
        }
    }

    /// Records one operation as written. This is the door for a recorder
    /// that builds operations itself; the verbs beside it are shorthands
    /// over it.
    pub fn record(&mut self, op: Op) {
        match op {
            Op::Push(layer) => self.push(layer),
            Op::Pop => self.pop(),
            Op::Glyphs(run) => self.glyphs(run),
            op => self.ops.push(op),
        }
    }

    /// Opens a layer. Everything recorded until the matching [`pop`] is
    /// drawn apart and composited as one.
    ///
    /// [`pop`]: Picture::pop
    pub fn push(&mut self, layer: Layer) {
        self.ops.push(Op::Push(layer));
        self.open_layers += 1;
    }

    /// Opens a layer that only confines what is drawn to `clip`.
    pub fn push_clip(&mut self, clip: &impl Shape, transform: Affine) {
        self.push(Layer {
            clip: Some(clip.to_path(TOLERANCE)),
            transform,
            ..Layer::default()
        });
    }

    /// Closes the innermost open layer. Closing with none open records
    /// nothing, so a picture's layers always balance.
    pub fn pop(&mut self) {
        if self.open_layers > 0 {
            self.ops.push(Op::Pop);
            self.open_layers -= 1;
        }
    }

    /// Records another picture inside this one, under `transform`.
    ///
    /// Layers the other picture left open are closed at the end of what is
    /// appended, so a fragment can never swallow what follows it.
    pub fn append(&mut self, other: &Picture, transform: Affine) {
        self.ops.reserve(other.ops.len() + other.open_layers);
        for op in &other.ops {
            self.ops.push(op.transformed(transform));
        }
        for _ in 0..other.open_layers {
            self.ops.push(Op::Pop);
        }
    }

    /// The picture as text: one line per operation, numbers rounded to two
    /// decimals, layers indented.
    ///
    /// A transcript says what was drawn without rasterising it, so a test
    /// can assert on it on any machine, and two transcripts differ on the
    /// line that changed.
    pub fn transcript(&self) -> String {
        let mut text = String::new();
        let mut depth = 0usize;
        for op in &self.ops {
            if matches!(op, Op::Pop) {
                depth = depth.saturating_sub(1);
            }
            let _ = writeln!(text, "{:indent$}{}", "", Transcribed(op), indent = depth * 2);
            if matches!(op, Op::Push(_)) {
                depth += 1;
            }
        }
        text
    }
}

/// The flattening tolerance a shape is turned into a path with, in the
/// shape's own units. Curves stay curves; this bounds only the conversion of
/// primitives such as circles into cubic segments.
const TOLERANCE: f64 = 0.01;

impl Op {
    fn transformed(&self, outer: Affine) -> Op {
        let mut op = self.clone();
        match &mut op {
            Op::Fill { transform, .. }
            | Op::Stroke { transform, .. }
            | Op::Image { transform, .. }
            | Op::Surface { transform, .. }
            | Op::BlurredRect { transform, .. } => {
                *transform = outer * *transform;
            }
            Op::Glyphs(run) => run.transform = outer * run.transform,
            Op::Push(layer) => layer.transform = outer * layer.transform,
            Op::Pop => {}
        }
        op
    }
}

struct Transcribed<'a>(&'a Op);

impl fmt::Display for Transcribed<'_> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self.0 {
            Op::Fill {
                shape,
                rule,
                paint,
                transform,
                ..
            } => {
                write!(f, "fill {} {}", Path(shape), Painted(paint))?;
                if *rule == Fill::EvenOdd {
                    f.write_str(" even-odd")?;
                }
                write!(f, "{}", Placed(transform))
            }
            Op::Stroke {
                shape,
                stroke,
                paint,
                transform,
                ..
            } => write!(
                f,
                "stroke {} {} width {}{}",
                Path(shape),
                Painted(paint),
                Number(stroke.width),
                Placed(transform)
            ),
            Op::Glyphs(run) => {
                let first = run.glyphs.first().map_or((0.0, 0.0), |glyph| (glyph.x, glyph.y));
                write!(
                    f,
                    "glyphs {} size {} from ({}, {}) {}",
                    run.glyphs.len(),
                    Number(f64::from(run.size)),
                    Number(f64::from(first.0)),
                    Number(f64::from(first.1)),
                    Painted(&run.paint)
                )?;
                if run.stroke.is_some() {
                    f.write_str(" stroked")?;
                }
                write!(f, "{}", Placed(&run.transform))
            }
            Op::BlurredRect {
                rect,
                radius,
                sigma,
                color,
                within,
                inverted,
                transform,
            } => {
                write!(
                    f,
                    "blurred rect ({}, {}, {}, {}) radius {} blur {} {}",
                    Number(rect.x0),
                    Number(rect.y0),
                    Number(rect.x1),
                    Number(rect.y1),
                    Number(*radius),
                    Number(*sigma),
                    color.to_hex()
                )?;
                if *inverted {
                    f.write_str(" inverted")?;
                }
                if let Some(within) = within {
                    write!(f, " within {}", Path(within))?;
                }
                write!(f, "{}", Placed(transform))
            }
            Op::Image {
                image,
                transform,
                opacity,
            } => {
                write!(f, "image {}x{}", image.width(), image.height())?;
                if *opacity != 1.0 {
                    write!(f, " opacity {}", Number(f64::from(*opacity)))?;
                }
                write!(f, "{}", Placed(transform))
            }
            Op::Surface {
                name,
                width,
                height,
                transform,
                opacity,
            } => {
                write!(f, "surface {name} {} by {}", Number(*width), Number(*height))?;
                if *opacity != 1.0 {
                    write!(f, " opacity {}", Number(f64::from(*opacity)))?;
                }
                write!(f, "{}", Placed(transform))
            }
            Op::Push(layer) => {
                f.write_str("layer")?;
                if let Some(clip) = &layer.clip {
                    write!(f, " clip {}", Path(clip))?;
                }
                if layer.opacity != 1.0 {
                    write!(f, " opacity {}", Number(f64::from(layer.opacity)))?;
                }
                if layer.blend != BlendMode::default() {
                    write!(f, " blend {:?}/{:?}", layer.blend.mix, layer.blend.compose)?;
                }
                match layer.filter {
                    Some(Filter::Blur { sigma }) => write!(f, " blur {}", Number(f64::from(sigma)))?,
                    Some(Filter::DropShadow {
                        dx,
                        dy,
                        sigma,
                        color,
                    }) => write!(
                        f,
                        " shadow ({}, {}) blur {} {}",
                        Number(f64::from(dx)),
                        Number(f64::from(dy)),
                        Number(f64::from(sigma)),
                        color.to_hex()
                    )?,
                    None => {}
                }
                write!(f, "{}", Placed(&layer.transform))
            }
            Op::Pop => f.write_str("end"),
        }
    }
}

/// A number to two decimals with trailing zeros dropped, and never `-0`.
struct Number(f64);

impl fmt::Display for Number {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let rounded = (self.0 * 100.0).round() / 100.0;
        let rounded = if rounded == 0.0 { 0.0 } else { rounded };
        let text = format!("{rounded:.2}");
        f.write_str(text.trim_end_matches('0').trim_end_matches('.'))
    }
}

/// A path as the simplest thing it is: a rectangle by its corners, anything
/// else by its bounds and how many segments it has.
struct Path<'a>(&'a BezPath);

impl fmt::Display for Path<'_> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let bounds = self.0.bounding_box();
        let extent = |f: &mut fmt::Formatter<'_>, bounds: Rect| {
            write!(
                f,
                "({}, {}, {}, {})",
                Number(bounds.x0),
                Number(bounds.y0),
                Number(bounds.x1),
                Number(bounds.y1)
            )
        };
        if is_axis_aligned_rect(self.0, bounds) {
            f.write_str("rect ")?;
            extent(f, bounds)
        } else {
            write!(f, "path of {} in ", self.0.elements().len())?;
            extent(f, bounds)
        }
    }
}

fn is_axis_aligned_rect(path: &BezPath, bounds: Rect) -> bool {
    let elements = path.elements();
    let corners_only = elements.iter().all(|element| match element {
        PathEl::MoveTo(point) | PathEl::LineTo(point) => {
            (point.x == bounds.x0 || point.x == bounds.x1)
                && (point.y == bounds.y0 || point.y == bounds.y1)
        }
        PathEl::ClosePath => true,
        _ => false,
    });
    corners_only
        && elements
            .iter()
            .filter(|element| matches!(element, PathEl::MoveTo(_) | PathEl::LineTo(_)))
            .count()
            >= 4
        && elements.iter().filter(|element| matches!(element, PathEl::MoveTo(_))).count() == 1
}

struct Painted<'a>(&'a Paint);

impl fmt::Display for Painted<'_> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self.0 {
            Paint::Solid(color) => f.write_str(&color.to_hex()),
            Paint::Gradient(gradient) => write!(f, "gradient of {}", gradient.stops.len()),
            Paint::Image { image, .. } => write!(f, "image {}x{}", image.width(), image.height()),
            Paint::Surface { name, width, height } => write!(f, "surface {name} {width} by {height}"),
        }
    }
}

/// The transform, said only when it is not the identity: a translation as
/// `at (x, y)`, anything else as its six coefficients.
struct Placed<'a>(&'a Affine);

impl fmt::Display for Placed<'_> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let [a, b, c, d, e, g] = self.0.as_coeffs();
        if [a, b, c, d] == [1.0, 0.0, 0.0, 1.0] {
            if e == 0.0 && g == 0.0 {
                Ok(())
            } else {
                write!(f, " at ({}, {})", Number(e), Number(g))
            }
        } else {
            write!(
                f,
                " under [{} {} {} {} {} {}]",
                Number(a),
                Number(b),
                Number(c),
                Number(d),
                Number(e),
                Number(g)
            )
        }
    }
}

#[cfg(test)]
mod tests {
    use kurbo::{Circle, Rect};

    use super::*;

    fn ink() -> Color {
        Color::parse("#f5d66e").unwrap()
    }

    #[test]
    fn two_pictures_recorded_the_same_way_are_equal() {
        let record = |radius: f64| {
            let mut picture = Picture::new();
            picture.fill(&Circle::new((320.0, 180.0), radius), ink(), Affine::IDENTITY);
            picture
        };
        assert_eq!(record(26.0), record(26.0));
        assert_ne!(record(26.0), record(27.0));
    }

    #[test]
    fn a_transcript_says_what_was_drawn_one_line_an_operation() {
        let mut picture = Picture::new();
        picture.fill(&Rect::new(0.0, 0.0, 640.0, 360.0), Color::BLACK, Affine::IDENTITY);
        picture.push(Layer {
            clip: Some(Rect::new(10.0, 10.0, 110.0, 60.0).to_path(0.1)),
            opacity: 0.5,
            filter: Some(Filter::Blur { sigma: 4.0 }),
            ..Layer::default()
        });
        picture.stroke(
            &kurbo::Line::new((0.0, 0.0), (84.0, 0.0)),
            &Stroke::new(2.0),
            ink(),
            Affine::translate((320.0, 180.0)),
        );
        picture.pop();

        assert_eq!(
            picture.transcript(),
            "fill rect (0, 0, 640, 360) #000000\n\
             layer clip rect (10, 10, 110, 60) opacity 0.5 blur 4\n\
             \x20 stroke path of 2 in (0, 0, 84, 0) #f5d66e width 2 at (320, 180)\n\
             end\n"
        );
    }

    #[test]
    fn appending_places_a_fragment_and_closes_what_it_left_open() {
        let mut fragment = Picture::new();
        fragment.push_clip(&Rect::new(0.0, 0.0, 10.0, 10.0), Affine::IDENTITY);
        fragment.fill(&Rect::new(0.0, 0.0, 10.0, 10.0), ink(), Affine::IDENTITY);

        let mut page = Picture::new();
        page.append(&fragment, Affine::translate((100.0, 50.0)));
        page.fill(&Rect::new(0.0, 0.0, 1.0, 1.0), ink(), Affine::IDENTITY);

        assert_eq!(
            page.transcript(),
            "layer clip rect (0, 0, 10, 10) at (100, 50)\n\
             \x20 fill rect (0, 0, 10, 10) #f5d66e at (100, 50)\n\
             end\n\
             fill rect (0, 0, 1, 1) #f5d66e\n"
        );
    }

    #[test]
    fn a_surface_is_named_placed_and_renamed_as_a_value() {
        let mut fragment = Picture::new();
        fragment.surface("glow", 250.0, 120.0, Affine::IDENTITY, 0.5);
        fragment.surface("grain", 250.0, 120.0, Affine::IDENTITY, 1.0);
        fragment.surface("glow", 10.0, 10.0, Affine::IDENTITY, 1.0);
        // A shape painted with a surface names it as one shown does.
        let marble = Paint::Surface {
            name: "marble".to_owned(),
            width: 250.0,
            height: 120.0,
        };
        fragment.fill(&Rect::new(0.0, 0.0, 10.0, 10.0), marble, Affine::IDENTITY);

        let mut page = Picture::new();
        page.append(&fragment, Affine::translate((40.0, 30.0)));
        assert_eq!(page.surfaces(), ["glow", "grain", "marble"]);

        // The two names are traded, which only works if both are read
        // first, and a paint is renamed as a surface shown is.
        page.rename_surfaces(&std::collections::HashMap::from([
            ("glow".to_owned(), "grain".to_owned()),
            ("grain".to_owned(), "glow".to_owned()),
            ("marble".to_owned(), "stone".to_owned()),
        ]));
        assert_eq!(
            page.transcript(),
            "surface grain 250 by 120 opacity 0.5 at (40, 30)\n\
             surface glow 250 by 120 at (40, 30)\n\
             surface grain 10 by 10 at (40, 30)\n\
             fill rect (0, 0, 10, 10) surface stone 250 by 120 at (40, 30)\n"
        );
    }

    #[test]
    fn closing_a_layer_that_was_never_opened_records_nothing() {
        let mut picture = Picture::new();
        picture.pop();
        assert!(picture.is_empty());
    }
}
