//! One mark at many places, as one operation.

use std::sync::Arc;

use kurbo::{Affine, Rect};
use sigil_core::{Color, Error, Result};

use crate::{Op, Picture};

/// A mark drawn again at every one of many places, in their order.
///
/// It draws what the mark's operations would under each place's transform
/// in turn, so marks that overlap cover one another as marks drawn one by
/// one do. The lists are shared, so an operation placed again is copied
/// without them.
#[derive(Clone, Debug, PartialEq)]
pub struct Instances {
    marks: Arc<[Op]>,
    places: Arc<[Affine]>,
    fills: Option<Arc<[Color]>>,
    strokes: Option<Arc<[Color]>>,
    pub transform: Affine,
}

/// What stands in place of a mark's own paint at one place.
#[derive(Clone, Copy, Debug, Default)]
pub(crate) struct Repainted {
    pub(crate) fill: Option<Color>,
    pub(crate) stroke: Option<Color>,
}

impl Repainted {
    /// This, and where it stands in place of nothing, `inner`.
    pub(crate) fn or(self, inner: Self) -> Self {
        Self {
            fill: self.fill.or(inner.fill),
            stroke: self.stroke.or(inner.stroke),
        }
    }
}

impl Instances {
    /// `mark` at each of `places`, each a transform from the mark's units
    /// to those `transform` places. A place may have a colour of its own
    /// for what the mark fills, for what it strokes, or for both, in place
    /// of the mark's paint.
    ///
    /// Refused where the mark holds a layer or shows a surface, and where
    /// there is not one colour for each place.
    pub fn new(
        mark: &Picture,
        places: Vec<Affine>,
        fills: Option<Vec<Color>>,
        strokes: Option<Vec<Color>>,
        transform: Affine,
    ) -> Result<Self> {
        for op in mark.ops() {
            if matches!(op, Op::Push(_) | Op::Pop) {
                return Err(Error::new("a mark drawn at many places holds no layer: open one around them all"));
            }
            if op.surface().is_some() {
                return Err(Error::new("a mark drawn at many places shows no surface and is painted with none"));
            }
        }
        for (what, colors) in [("fill", &fills), ("stroke", &strokes)] {
            if let Some(colors) = colors
                && colors.len() != places.len()
            {
                return Err(Error::new(format!(
                    "'{what}' holds {} colours for {} places: there is one for each",
                    colors.len(),
                    places.len()
                )));
            }
        }
        Ok(Self {
            marks: Arc::from(mark.ops()),
            places: Arc::from(places),
            fills: fills.map(Arc::from),
            strokes: strokes.map(Arc::from),
            transform,
        })
    }

    /// The operations drawn at each place, none of them a layer's.
    pub fn marks(&self) -> &[Op] {
        &self.marks
    }

    /// How many places the mark is drawn at.
    pub fn len(&self) -> usize {
        self.places.len()
    }

    pub fn is_empty(&self) -> bool {
        self.places.is_empty()
    }

    /// How many operations are drawn, at every place together.
    pub(crate) fn operations(&self) -> usize {
        let marks: usize = self.marks.iter().map(Op::operations).sum();
        marks * self.places.len()
    }

    /// Whether any place has a colour of its own.
    pub(crate) fn repaints(&self) -> bool {
        self.fills.is_some() || self.strokes.is_some()
    }

    /// Each place's transform, under the whole operation's, and what
    /// stands there in place of the mark's paint.
    pub(crate) fn places(&self) -> impl Iterator<Item = (Affine, Repainted)> {
        let color = |colors: &Option<Arc<[Color]>>, index: usize| colors.as_ref().map(|colors| colors[index]);
        self.places.iter().enumerate().map(move |(index, place)| {
            let repainted = Repainted {
                fill: color(&self.fills, index),
                stroke: color(&self.strokes, index),
            };
            (self.transform * *place, repainted)
        })
    }

    /// Where the mark can leave ink, in its own units.
    pub(crate) fn mark_reach(&self) -> Option<Rect> {
        self.marks
            .iter()
            .fold(None, |whole, op| crate::reach::union(whole, crate::reach::own_reach(op)))
    }

    /// Where the mark can leave ink at any of its places.
    pub(crate) fn reach(&self) -> Option<Rect> {
        let mark = self.mark_reach()?;
        self.places()
            .fold(None, |whole, (placed, _)| crate::reach::union(whole, Some(placed.transform_rect_bbox(mark))))
    }
}

#[cfg(test)]
mod tests {
    use kurbo::{Circle, Rect, Stroke};

    use super::*;
    use crate::{Layer, Paint, cpu};

    fn ink(text: &str) -> Color {
        Color::parse(text).unwrap()
    }

    /// Places that overlap, turned and scaled each its own way.
    fn places() -> Vec<Affine> {
        (0..60)
            .map(|index| {
                let step = f64::from(index);
                Affine::translate((8.0 + step * 1.7, 20.0 + 12.0 * (step * 0.7).sin()))
                    * Affine::rotate(step * 0.3)
                    * Affine::scale(0.5 + step * 0.02)
            })
            .collect()
    }

    #[test]
    fn a_mark_at_many_places_is_the_marks_drawn_one_by_one() {
        let square = Rect::new(-5.0, -3.0, 5.0, 3.0);
        let stroke = Stroke::new(1.5);
        let fills: Vec<Color> = (0..60_u8).map(|index| Color::rgba(f32::from(index) / 60.0, 0.4, 0.8, 0.7)).collect();
        let outer = Affine::translate((3.0, 4.0)) * Affine::scale(1.2);

        let mut mark = Picture::new();
        mark.fill(&square, ink("red"), Affine::IDENTITY);
        mark.stroke(&square, &stroke, ink("white"), Affine::IDENTITY);
        let mut many = Picture::new();
        many.record(Op::Instances(Instances::new(&mark, places(), Some(fills.clone()), None, outer).unwrap()));

        let mut single = Picture::new();
        for (place, fill) in places().into_iter().zip(fills) {
            single.fill(&square, fill, outer * place);
            single.stroke(&square, &stroke, ink("white"), outer * place);
        }
        assert_eq!(many.ops().len(), 1);
        assert_eq!(many.ink_bounds(), single.ink_bounds());
        let drawn = |picture: &Picture| cpu::render(picture, 140.0, 60.0, &cpu::Options::default()).unwrap();
        assert_eq!(drawn(&many), drawn(&single));
    }

    #[test]
    fn a_mark_that_cannot_be_repeated_is_refused() {
        let refusal = |mark: &Picture, fills| Instances::new(mark, places(), fills, None, Affine::IDENTITY).unwrap_err();
        let mut layered = Picture::new();
        layered.push(Layer::default());
        layered.pop();
        assert!(refusal(&layered, None).message().contains("holds no layer"));

        let mut window = Picture::new();
        let surface = Paint::Surface { name: "sky".to_owned(), width: 1.0, height: 1.0 };
        window.fill(&Circle::new((0.0, 0.0), 1.0), surface, Affine::IDENTITY);
        assert!(refusal(&window, None).message().contains("shows no surface"));

        let mut dot = Picture::new();
        dot.fill(&Circle::new((0.0, 0.0), 1.0), Color::WHITE, Affine::IDENTITY);
        assert!(refusal(&dot, Some(vec![Color::BLACK])).message().contains("'fill' holds 1 colours for 60 places"));
    }
}
