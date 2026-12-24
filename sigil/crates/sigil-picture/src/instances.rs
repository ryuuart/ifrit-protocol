//! One mark at many places, as one operation.

use std::borrow::Cow;
use std::sync::Arc;

use kurbo::{Affine, Rect};
use peniko::BlendMode;
use sigil_core::{Color, Error, Result};

use crate::reach::{own_reach, replaces_beneath, union};
use crate::{Op, Paint, Picture};

/// A mark drawn again at every one of many places, in their order.
///
/// It draws what the mark's operations would under each place's transform
/// in turn, so marks that overlap cover one another as marks drawn one by
/// one do. The lists are shared, so an operation placed again is copied
/// without them, and two that share a list are not read to compare it, even
/// where it holds something not a number.
#[derive(Clone, Debug)]
pub struct Instances {
    marks: Arc<[Op]>,
    places: Arc<[Affine]>,
    fills: Option<Arc<[Color]>>,
    strokes: Option<Arc<[Color]>>,
    opacities: Option<Arc<[f32]>>,
    tints: Option<Arc<[Color]>>,
    even_strokes: bool,
    blend: BlendMode,
    pub transform: Affine,
}

impl PartialEq for Instances {
    // Every field is named, so that one added later does not compile until
    // it is compared.
    fn eq(&self, other: &Self) -> bool {
        let Self { marks, places, fills, strokes, opacities, tints, even_strokes, blend, transform } = self;
        (even_strokes, blend, transform) == (&other.even_strokes, &other.blend, &other.transform)
            && same(marks, &other.marks)
            && same(places, &other.places)
            && both(fills, &other.fills)
            && both(strokes, &other.strokes)
            && both(opacities, &other.opacities)
            && both(tints, &other.tints)
    }
}

/// Whether two lists are one, or equal.
fn same<T: PartialEq>(one: &Arc<[T]>, other: &Arc<[T]>) -> bool {
    Arc::ptr_eq(one, other) || one == other
}

/// Whether two lists are the [`same`], or neither is there.
fn both<T: PartialEq>(one: &Option<Arc<[T]>>, other: &Option<Arc<[T]>>) -> bool {
    match (one, other) {
        (Some(one), Some(other)) => same(one, other),
        (one, other) => one.is_none() && other.is_none(),
    }
}

/// One of the places a mark is drawn at.
pub(crate) struct Place {
    /// From the mark's units to those the whole operation is placed in.
    within: Affine,
    /// From the mark's units through the whole operation's transform.
    pub(crate) placed: Affine,
    pub(crate) repainted: Repainted,
}

/// What stands in place of a mark's own paint at one place.
#[derive(Clone, Copy, Debug, Default)]
pub(crate) struct Repainted {
    pub(crate) fill: Option<Color>,
    pub(crate) stroke: Option<Color>,
    /// Multiplies the opacity of an image.
    pub(crate) opacity: Option<f32>,
    /// Multiplies the colours and the alpha of whatever is painted.
    pub(crate) tint: Option<Color>,
}

impl Repainted {
    /// This, and where it stands in place of nothing, `inner`.
    pub(crate) fn or(self, inner: Self) -> Self {
        Self {
            fill: self.fill.or(inner.fill),
            stroke: self.stroke.or(inner.stroke),
            opacity: match (self.opacity, inner.opacity) {
                (Some(outer), Some(inner)) => Some(outer * inner),
                (outer, inner) => outer.or(inner),
            },
            tint: match (self.tint, inner.tint) {
                (Some(outer), Some(inner)) => Some(outer.multiplied(inner)),
                (outer, inner) => outer.or(inner),
            },
        }
    }
}

impl Instances {
    /// `mark` at each of `places`, each a transform from the mark's units
    /// to those `transform` places. A place may have a colour of its own
    /// for what the mark fills, for what it strokes, or for both, in place
    /// of the mark's paint.
    ///
    /// A surface the mark is filled or stroked with lies where `transform`
    /// places it whatever the place, so every mark is a window onto one
    /// surface. Any other paint goes with the mark.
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
        let marks: Vec<Op> = mark.ops().map(Cow::into_owned).collect();
        for op in &marks {
            if matches!(op, Op::Push(_) | Op::Pop) || matches!(op, Op::Instances(inner) if inner.blend().is_some()) {
                return Err(Error::new("a mark drawn at many places holds no layer: open one around them all"));
            }
            if !matches!(op, Op::Fill { .. } | Op::Stroke { .. }) && op.surfaces().next().is_some() {
                return Err(Error::new("a mark drawn at many places shows no surface: it is filled or stroked with one"));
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
            marks: Arc::from(marks),
            places: Arc::from(places),
            fills: fills.map(Arc::from),
            strokes: strokes.map(Arc::from),
            opacities: None,
            tints: None,
            even_strokes: false,
            blend: BlendMode::default(),
            transform,
        })
    }

    /// The same with an opacity for each place, which multiplies that of
    /// the images the mark shows there.
    pub fn with_opacities(mut self, opacities: Vec<f32>) -> Result<Self> {
        if opacities.len() != self.places.len() {
            return Err(Error::new(format!(
                "'opacity' holds {} numbers for {} places: there is one for each",
                opacities.len(),
                self.places.len()
            )));
        }
        self.opacities = Some(Arc::from(opacities));
        Ok(self)
    }

    /// The same with a colour for each place, which multiplies the colours
    /// and the alpha of all that the mark paints there: what is white
    /// becomes the colour, a gradient and an image keep their shades, and
    /// white changes nothing.
    pub fn with_tints(mut self, tints: Vec<Color>) -> Result<Self> {
        if tints.len() != self.places.len() {
            return Err(Error::new(format!(
                "'tint' holds {} colours for {} places: there is one for each",
                tints.len(),
                self.places.len()
            )));
        }
        self.tints = Some(Arc::from(tints));
        Ok(self)
    }

    /// The same with every stroke as wide, and painted as, one drawn where
    /// the mark is placed: a place moves the outline and not the stroke.
    pub fn with_even_strokes(mut self) -> Self {
        self.even_strokes = true;
        self
    }

    /// The same with the mark at each place blended with what is beneath
    /// it, the marks at the places before among that, as a layer of that
    /// blend round it alone would be.
    ///
    /// Refused for a blend that changes what lies beneath where the mark
    /// is not: each mark would do so to all of the marks before it.
    pub fn with_blend(mut self, blend: BlendMode) -> Result<Self> {
        if replaces_beneath(blend.compose) {
            return Err(Error::new(
                "a mark drawn at many places leaves what is beneath as it is beside it, which this blend does not: \
                 open a layer that blends so around them all",
            ));
        }
        self.blend = blend;
        Ok(self)
    }

    /// The same placed by `transform` in place of its own. The lists are
    /// shared.
    pub(crate) fn at(&self, transform: Affine) -> Self {
        Self { transform, ..self.clone() }
    }

    /// The operations drawn at each place, none of them a layer's.
    pub fn marks(&self) -> &[Op] {
        &self.marks
    }

    /// The marks to be changed where any is painted with a surface, and
    /// none where none is, so that marks are copied for nothing else.
    pub(crate) fn windows_mut(&mut self) -> &mut [Op] {
        if self.marks.iter().any(|mark| mark.surface().is_some()) {
            Arc::make_mut(&mut self.marks)
        } else {
            &mut []
        }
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

    /// Whether any place has an opacity of its own.
    pub(crate) fn fades(&self) -> bool {
        self.opacities.is_some()
    }

    /// Whether a stroke is as wide wherever the mark is placed.
    pub(crate) fn has_even_strokes(&self) -> bool {
        self.even_strokes
    }

    /// How each mark is blended with what is beneath it, where that is
    /// otherwise than laid over it.
    pub(crate) fn blend(&self) -> Option<BlendMode> {
        (self.blend != BlendMode::default()).then_some(self.blend)
    }

    /// Whether any place has a colour of its own.
    pub(crate) fn repaints(&self) -> bool {
        self.fills.is_some() || self.strokes.is_some() || self.tints.is_some()
    }

    /// Each of the places, in order.
    pub(crate) fn places(&self) -> impl Iterator<Item = Place> {
        let color = |colors: &Option<Arc<[Color]>>, index: usize| colors.as_ref().map(|colors| colors[index]);
        self.places.iter().enumerate().map(move |(index, place)| Place {
            within: *place,
            placed: self.transform * *place,
            repainted: Repainted {
                fill: color(&self.fills, index),
                stroke: color(&self.strokes, index),
                opacity: self.opacities.as_ref().map(|opacities| opacities[index]),
                tint: color(&self.tints, index),
            },
        })
    }

    /// One of the marks as it is drawn at `place`, and the transform it is
    /// drawn under.
    pub(crate) fn mark_at<'a>(&self, mark: &'a Op, place: &Place) -> (Cow<'a, Op>, Affine) {
        match mark {
            Op::Stroke {
                shape,
                stroke,
                paint,
                paint_transform,
                transform,
            } if self.even_strokes => {
                let moved = Op::Stroke {
                    shape: place.within * *transform * shape,
                    stroke: stroke.clone(),
                    paint: paint.clone(),
                    paint_transform: *paint_transform,
                    transform: Affine::IDENTITY,
                };
                (Cow::Owned(moved), self.transform)
            }
            Op::Fill {
                transform,
                paint: Paint::Surface { .. },
                ..
            }
            | Op::Stroke {
                transform,
                paint: Paint::Surface { .. },
                ..
            } => {
                let laid = place.within * *transform;
                let mut window = mark.clone();
                // Under a place with no size nothing is drawn, and there is
                // no way back from it.
                if let Op::Fill { paint_transform, .. } | Op::Stroke { paint_transform, .. } = &mut window
                    && laid.determinant() != 0.0
                {
                    *paint_transform = laid.inverse() * *paint_transform;
                }
                (Cow::Owned(window), place.placed)
            }
            _ => (Cow::Borrowed(mark), place.placed),
        }
    }

    /// Where the mark can leave ink, in its own units.
    pub(crate) fn mark_reach(&self) -> Option<Rect> {
        self.marks.iter().fold(None, |whole, op| union(whole, own_reach(op, op.transform())))
    }

    /// Where the mark can leave ink at `place`, in the units the whole
    /// operation is placed in. `mark` is what [`Self::mark_reach`] answers.
    pub(crate) fn reach_at(&self, mark: Option<Rect>, place: &Place) -> Option<Rect> {
        if !self.even_strokes {
            return mark.map(|mark| place.placed.transform_rect_bbox(mark));
        }
        self.marks.iter().fold(None, |whole, mark| {
            let (mark, placed) = self.mark_at(mark, place);
            union(whole, own_reach(&mark, mark.transform()).map(|reach| placed.transform_rect_bbox(reach)))
        })
    }

    /// Where the mark can leave ink at any of its places.
    pub(crate) fn reach(&self) -> Option<Rect> {
        let mark = self.mark_reach();
        self.places().fold(None, |whole, place| union(whole, self.reach_at(mark, &place)))
    }
}

#[cfg(test)]
mod tests {
    use kurbo::{Circle, Stroke};
    use peniko::{Compose, Mix};

    use super::*;
    use crate::{Layer, cpu};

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
        assert_eq!(many.len(), 1);
        assert_eq!(many.ink_bounds(), single.ink_bounds());
        let drawn = |picture: &Picture| cpu::render(picture, 140.0, 60.0, &cpu::Options::default()).unwrap();
        assert_eq!(drawn(&many), drawn(&single));
    }

    #[test]
    fn two_that_share_their_lists_are_equal_without_reading_them() {
        let mut mark = Picture::new();
        mark.fill(&Rect::new(0.0, 0.0, 1.0, 1.0), ink("red"), Affine::IDENTITY);
        // A place that equals nothing, itself among it, shows whether the list is read.
        let nowhere = || vec![Affine::translate((f64::NAN, 0.0)); 3];
        let made = || Instances::new(&mark, nowhere(), Some(vec![Color::WHITE; 3]), None, Affine::IDENTITY).unwrap();
        let one = made();
        assert_eq!(one, one.clone());
        assert_ne!(one, made());
        assert_ne!(one, one.at(Affine::scale(2.0)));
        assert_ne!(one, one.clone().with_opacities(vec![0.5; 3]).unwrap());

        let standing = |fill: Color| Instances::new(&mark, places(), Some(vec![fill; 60]), None, Affine::IDENTITY).unwrap();
        assert_eq!(standing(Color::WHITE), standing(Color::WHITE));
        assert_ne!(standing(Color::WHITE), standing(Color::BLACK));
    }

    #[test]
    fn an_even_stroke_is_as_wide_wherever_its_outline_is_stretched_to() {
        let stroke = Stroke::new(3.0);
        let line = kurbo::Line::new((0.0, 0.0), (1.0, 0.0));
        let outer = Affine::translate((2.0, 1.0)) * Affine::scale(1.5);
        let mut mark = Picture::new();
        mark.stroke(&line, &stroke, ink("white"), Affine::IDENTITY);
        let places = vec![Affine::new([20.0, 5.0, 0.0, 1.0, 4.0, 6.0]), Affine::new([-8.0, 20.0, 0.0, 1.0, 40.0, 8.0])];
        let instances = Instances::new(&mark, places, None, None, outer).unwrap().with_even_strokes();
        let mut many = Picture::new();
        many.record(Op::Instances(instances));

        let mut single = Picture::new();
        single.stroke(&kurbo::Line::new((4.0, 6.0), (24.0, 11.0)), &stroke, ink("white"), outer);
        single.stroke(&kurbo::Line::new((40.0, 8.0), (32.0, 28.0)), &stroke, ink("white"), outer);
        assert_eq!(many.ink_bounds(), single.ink_bounds());
        let drawn = |picture: &Picture| cpu::render(picture, 80.0, 50.0, &cpu::Options::default()).unwrap();
        assert_eq!(drawn(&many), drawn(&single));
    }

    #[test]
    fn marks_blended_are_the_marks_each_in_a_layer_of_that_blend() {
        let square = Rect::new(-5.0, -3.0, 5.0, 3.0);
        let mut mark = Picture::new();
        mark.fill(&square, ink("#804020"), Affine::IDENTITY);
        mark.stroke(&square, &Stroke::new(1.5), ink("#2060a0c0"), Affine::IDENTITY);
        let outer = Affine::translate((3.0, 4.0)) * Affine::scale(1.2);
        let instances = || Instances::new(&mark, places(), None, None, outer).unwrap();
        for blend in [
            BlendMode::new(Mix::Normal, Compose::Plus),
            BlendMode::new(Mix::Difference, Compose::SrcOver),
            BlendMode::new(Mix::Normal, Compose::Xor),
        ] {
            let ground = Rect::new(0.0, 0.0, 70.0, 60.0);
            let mut many = Picture::new();
            many.fill(&ground, ink("#102030"), Affine::IDENTITY);
            many.record(Op::Instances(instances().with_blend(blend).unwrap()));
            let mut single = Picture::new();
            single.fill(&ground, ink("#102030"), Affine::IDENTITY);
            for place in places() {
                single.push(Layer { blend, ..Layer::default() });
                single.append(&mark, outer * place);
                single.pop();
            }
            let drawn = |picture: &Picture| cpu::render(picture, 140.0, 60.0, &cpu::Options::default()).unwrap();
            assert_eq!(drawn(&many), drawn(&single), "{blend:?}");
            assert!(many.alone(1.0).is_none() && many.transcript().contains(" blend "));

            let mut held = Picture::new();
            held.record(Op::Instances(instances().with_blend(blend).unwrap()));
            assert!(Instances::new(&held, places(), None, None, outer).unwrap_err().message().contains("holds no layer"));
        }
        let cut = instances().with_blend(BlendMode::new(Mix::Normal, Compose::SrcIn));
        assert!(cut.unwrap_err().message().contains("open a layer"));
    }

    #[test]
    fn a_mark_painted_with_a_surface_is_a_window_onto_one_that_does_not_move() {
        let sky = |name: &str| Paint::Surface { name: name.to_owned(), width: 40.0, height: 30.0 };
        let square = Rect::new(-5.0, -3.0, 5.0, 3.0);
        let inner = Affine::translate((1.0, 2.0)) * Affine::rotate(0.4);
        let mut mark = Picture::new();
        mark.fill(&square, sky("sky"), inner);
        let instances = Instances::new(&mark, places(), None, None, Affine::scale(1.5)).unwrap();
        for place in instances.places() {
            let (window, placed) = instances.mark_at(&instances.marks()[0], &place);
            let Op::Fill { transform, paint_transform, .. } = window.as_ref() else { panic!("a fill is a fill") };
            let laid = (placed * *transform * *paint_transform).as_coeffs();
            assert!(laid.iter().zip([1.5, 0.0, 0.0, 1.5, 0.0, 0.0]).all(|(is, meant)| (is - meant).abs() < 1e-9), "{laid:?}");
        }

        let mut many = Picture::new();
        many.record(Op::Instances(instances));
        let before = many.clone();
        assert_eq!(many.surfaces(), ["sky"]);
        assert!(many.surfaces_on_whole_pixels(1.0).is_empty());
        many.rename_surfaces(&std::collections::HashMap::from([("sky".to_owned(), "sea".to_owned())]));
        assert_eq!((many.surfaces(), before.surfaces()), (vec!["sea".to_owned()], vec!["sky".to_owned()]));
    }

    #[test]
    fn a_mark_that_cannot_be_repeated_is_refused() {
        let refusal = |mark: &Picture, fills| Instances::new(mark, places(), fills, None, Affine::IDENTITY).unwrap_err();
        let mut layered = Picture::new();
        layered.push(Layer::default());
        layered.pop();
        assert!(refusal(&layered, None).message().contains("holds no layer"));

        let mut window = Picture::new();
        window.surface("sky", 1.0, 1.0, Affine::IDENTITY, 1.0);
        assert!(refusal(&window, None).message().contains("shows no surface"));

        let mut dot = Picture::new();
        dot.fill(&Circle::new((0.0, 0.0), 1.0), Color::WHITE, Affine::IDENTITY);
        assert!(refusal(&dot, Some(vec![Color::BLACK])).message().contains("'fill' holds 1 colours for 60 places"));
    }
}
