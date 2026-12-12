//! A picture: a drawing recorded as a list of operations, and the verbs
//! that record them.

use kurbo::{Affine, Shape, Stroke};
use peniko::Fill;

use crate::{GlyphRun, Image, Layer, Op, Paint};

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
}

/// The flattening tolerance a shape is turned into a path with, in the
/// shape's own units. Curves stay curves; this bounds only the conversion of
/// primitives such as circles into cubic segments.
const TOLERANCE: f64 = 0.01;

#[cfg(test)]
mod tests {
    use kurbo::{Circle, Rect};
    use sigil_core::Color;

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
