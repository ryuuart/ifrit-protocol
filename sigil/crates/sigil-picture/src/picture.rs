//! A picture: a drawing recorded as a list of operations, and the verbs
//! that record them.

use std::borrow::Cow;
use std::collections::{HashMap, HashSet};
use std::fmt;
use std::sync::Arc;

use kurbo::{Affine, Rect, Shape, Stroke};
use peniko::{Fill, ImageQuality};

use crate::contents::Contents;
use crate::outlines::outline;
use crate::recording::{Held, Item, Reading, Recording};
use crate::replay::on_whole_pixels;
use crate::{GlyphRun, Image, Layer, Op, Paint};

/// A drawing recorded as a list of operations.
///
/// A picture is a value: it is built once, never changes afterwards except
/// by appending, compares with `==`, and can be drawn any number of times at
/// any size by any executor. Recording is cheap; nothing is rasterised until
/// an executor is asked.
///
/// A copy of a picture, and a picture appended to another, share its
/// operations until either is drawn into again, which copies them first. A
/// picture is what its operations are, whichever of them it shares.
#[derive(Clone, Default, PartialEq)]
pub struct Picture {
    recording: Arc<Recording>,
}

impl fmt::Debug for Picture {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.debug_list().entries(self.ops()).finish()
    }
}

impl Picture {
    pub fn new() -> Self {
        Self::default()
    }

    /// Every operation in order, those of the pictures appended among them,
    /// each carrying the transform it is drawn under. One that is borrowed
    /// was recorded here, and one that is not stands in a picture appended.
    pub fn ops(&self) -> impl Iterator<Item = Cow<'_, Op>> {
        let mut reading = self.read();
        std::iter::from_fn(move || {
            let (op, at) = reading.next()?;
            let appended = reading.outwards().next().is_some();
            Some(if appended { Cow::Owned(op.at(at)) } else { Cow::Borrowed(op) })
        })
    }

    /// How many operations there are, those of the pictures appended among
    /// them.
    pub fn len(&self) -> usize {
        self.recording.count()
    }

    pub fn is_empty(&self) -> bool {
        self.recording.items().is_empty()
    }

    /// A rectangle in the picture's units outside which drawing the picture
    /// changes no pixel, at any scale and on either executor; `None` when
    /// it changes none anywhere.
    ///
    /// It is never smaller than the ink and may be larger. A shape answers
    /// the box of its points under its transform; a stroke grows that by
    /// half its width, as far as its joins and caps carry it; a glyph run
    /// answers its font's outlines at its size and position on the font's
    /// axes; a blur or a shadow grows what it filters by as far as the
    /// executors carry it, and a layer's clip cuts what it holds. A layer
    /// that replaces what lies beneath it where it holds nothing answers
    /// its whole clip, and without one reaches everywhere, as does a run
    /// that shows a glyph painted in layers the font states no box for:
    /// their sides are infinite.
    ///
    /// It is worked out the first time it is asked and kept until the
    /// picture changes.
    pub fn ink_bounds(&self) -> Option<Rect> {
        self.recording.bounds()
    }

    /// Reads every operation, with the transform each is drawn under.
    pub(crate) fn read(&self) -> Reading<'_> {
        Reading::of(&self.recording)
    }

    /// Reads the operations that can leave ink inside `within`.
    pub(crate) fn read_within(&self, within: Rect) -> Reading<'_> {
        Reading::within(&self.recording, within)
    }

    /// Where each thing recorded here can leave ink.
    #[cfg(test)]
    pub(crate) fn ink(&self) -> &crate::ink::Ink {
        self.recording.ink()
    }

    /// What the operations are and name.
    pub(crate) fn contents(&self) -> &Contents {
        self.recording.contents()
    }

    /// Adds to the end of the operations, copying them first where another
    /// picture shares them.
    fn add(&mut self, item: Item) {
        Arc::make_mut(&mut self.recording).add(item);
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
        self.add(Item::Op(Op::Fill {
            shape: outline(shape),
            rule,
            paint: paint.into(),
            paint_transform: Affine::IDENTITY,
            transform,
        }));
    }

    pub fn stroke(
        &mut self,
        shape: &impl Shape,
        stroke: &Stroke,
        paint: impl Into<Paint>,
        transform: Affine,
    ) {
        self.add(Item::Op(Op::Stroke {
            shape: outline(shape),
            stroke: stroke.clone(),
            paint: paint.into(),
            paint_transform: Affine::IDENTITY,
            transform,
        }));
    }

    pub fn glyphs(&mut self, run: GlyphRun) {
        if !run.glyphs.is_empty() {
            self.add(Item::Op(Op::Glyphs(run)));
        }
    }

    pub fn image(&mut self, image: &Image, transform: Affine, opacity: f32) {
        self.add(Item::Op(Op::Image {
            image: image.clone(),
            source: None,
            quality: ImageQuality::Medium,
            transform,
            opacity,
        }));
    }

    /// Shows the part of `image` inside `source`, a rectangle in its
    /// pixels, with that rectangle's top-left corner on the origin, or the
    /// whole of it; sampled per `quality`.
    pub fn image_part(
        &mut self,
        image: &Image,
        source: Option<Rect>,
        quality: ImageQuality,
        transform: Affine,
        opacity: f32,
    ) {
        self.add(Item::Op(Op::Image {
            image: image.clone(),
            source,
            quality,
            transform,
            opacity,
        }));
    }

    /// Shows the texture an executor is handed under `name` over the
    /// rectangle from the origin to `(width, height)`, under `transform`.
    pub fn surface(&mut self, name: impl Into<String>, width: f64, height: f64, transform: Affine, opacity: f32) {
        self.add(Item::Op(Op::Surface {
            name: name.into(),
            width,
            height,
            transform,
            opacity,
        }));
    }

    /// The names of the surfaces this picture shows or paints with, each
    /// once, in the order they are first met.
    pub fn surfaces(&self) -> Vec<String> {
        self.contents().surfaces.clone()
    }

    /// The names of the surfaces that, with the picture drawn at `scale`,
    /// are shown only where their own pixels land one for one on the
    /// target's: unturned, on whole pixels, over as many pixels as their
    /// size comes to. Such a surface is shown as well from pixels that lie
    /// beside others' in one texture. A surface used as a paint is none.
    pub fn surfaces_on_whole_pixels(&self, scale: f64) -> HashSet<String> {
        let mut names: HashMap<&str, bool> = HashMap::new();
        let mut reading = self.read();
        while let Some(item) = reading.step() {
            let op = match item {
                Item::Op(op) => op,
                Item::Held(held) => {
                    // One that names no surface has nothing to be asked.
                    if !held.recording.contents().surfaces.is_empty() {
                        reading.enter(held);
                    }
                    continue;
                }
            };
            let whole = if let Op::Surface { width, height, .. } = op {
                let fitted = |length: f64| length / (length * scale).ceil();
                let fitted = Affine::scale_non_uniform(fitted(*width), fitted(*height));
                on_whole_pixels(Affine::scale(scale) * reading.placed(op) * fitted)
            } else {
                false
            };
            for name in op.surfaces() {
                *names.entry(name).or_insert(true) &= whole;
            }
        }
        names
            .into_iter()
            .filter(|(_, whole)| *whole)
            .map(|(name, _)| name.to_owned())
            .collect()
    }

    /// This picture with each surface for whose name `pictures` answers a
    /// picture drawn from that picture instead: under the surface's
    /// transform and the layers it stands in, faded by its opacity, and
    /// whole, not cut to the rectangle the surface states. A surface used
    /// as a paint is left as it is.
    pub fn with_surfaces<'a>(&self, pictures: impl Fn(&str) -> Option<&'a Picture>) -> Picture {
        let answered = |contents: &Contents| contents.surfaces.iter().any(|name| pictures(name).is_some());
        if !answered(self.contents()) {
            return self.clone();
        }
        let mut drawn = Picture::new();
        let mut reading = self.read();
        while let Some(item) = reading.step() {
            let op = match item {
                Item::Op(op) => op,
                Item::Held(held) if answered(held.recording.contents()) => {
                    reading.enter(held);
                    continue;
                }
                Item::Held(held) => {
                    drawn.add(Item::Held(reading.outwards().fold(held.clone(), Held::under)));
                    continue;
                }
            };
            let at = reading.placed(op);
            let shown = if let Op::Surface { name, opacity, .. } = op { pictures(name).zip(Some(*opacity)) } else { None };
            let Some((picture, opacity)) = shown else {
                drawn.add(Item::Op(op.at(at)));
                continue;
            };
            let faded = opacity != 1.0;
            if faded {
                drawn.push(Layer { opacity, ..Layer::default() });
            }
            drawn.append(picture, at);
            if faded {
                drawn.pop();
            }
        }
        drawn
    }

    /// Gives each surface named by a key of `names` the name it maps to.
    /// Every name is read before any is written, so two surfaces can trade
    /// names.
    pub fn rename_surfaces(&mut self, names: &HashMap<String, String>) {
        let named = |recording: &Recording| recording.contents().surfaces.iter().any(|name| names.contains_key(name));
        if !named(&self.recording) {
            return;
        }
        // What another picture shares is copied before a name in it is
        // written, and what names none of them stays shared.
        let mut waiting = vec![Arc::make_mut(&mut self.recording)];
        while let Some(recording) = waiting.pop() {
            for item in recording.rename() {
                match item {
                    Item::Op(op) => {
                        for name in op.surfaces_mut() {
                            if let Some(renamed) = names.get(name.as_str()) {
                                name.clone_from(renamed);
                            }
                        }
                    }
                    Item::Held(held) if named(&held.recording) => waiting.push(Arc::make_mut(&mut held.recording)),
                    Item::Held(_) => {}
                }
            }
        }
    }

    /// Lays the paint of every fill, stroke and glyph run from the
    /// operation numbered `first` on in the coordinates `origin` places,
    /// whatever transform each is drawn under, so that one gradient or image
    /// runs through them all where it runs through a shape drawn there. An
    /// operation whose transform leaves it no size keeps its paint where it
    /// is, and so does a mark of many places.
    pub fn lay_paints(&mut self, first: usize, origin: Affine) {
        let laid = |paint: &Paint, transform: Affine| {
            (!matches!(paint, Paint::Solid(_)) && transform.determinant() != 0.0).then(|| transform.inverse() * origin)
        };
        let last = self.len().saturating_sub(first);
        if last == 0 {
            return;
        }
        // Each with the transforms it is held under, innermost first, and
        // how many of its operations, counted from its end, are laid.
        let mut waiting = vec![(Arc::make_mut(&mut self.recording), Vec::new(), last)];
        while let Some((recording, outwards, mut left)) = waiting.pop() {
            for item in recording.relay().iter_mut().rev() {
                if left == 0 {
                    break;
                }
                let count = item.count();
                match item {
                    Item::Op(op) => {
                        let at = outwards.iter().fold(op.transform(), |placed, outer: &Affine| *outer * placed);
                        match op {
                            Op::Fill { paint, paint_transform, .. } | Op::Stroke { paint, paint_transform, .. } => {
                                *paint_transform = laid(paint, at).unwrap_or(*paint_transform);
                            }
                            Op::Glyphs(run) => {
                                if let Some(laid) = laid(&run.paint, at) {
                                    run.paint_transform = (laid != Affine::IDENTITY).then(|| Box::new(laid));
                                }
                            }
                            _ => {}
                        }
                    }
                    Item::Held(held) if held.recording.contents().laid => {
                        // The pops that close it are the last of them.
                        let within = left.min(count).saturating_sub(held.recording.open_layers());
                        let outwards = std::iter::once(held.transform).chain(outwards.iter().copied()).collect();
                        waiting.push((Arc::make_mut(&mut held.recording), outwards, within));
                    }
                    Item::Held(_) => {}
                }
                left = left.saturating_sub(count);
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
            op => self.add(Item::Op(op)),
        }
    }

    /// Opens a layer. Everything recorded until the matching [`pop`] is
    /// drawn apart and composited as one.
    ///
    /// [`pop`]: Picture::pop
    pub fn push(&mut self, layer: Layer) {
        self.add(Item::Op(Op::Push(layer)));
    }

    /// Opens a layer that only confines what is drawn to `clip`.
    pub fn push_clip(&mut self, clip: &impl Shape, transform: Affine) {
        self.push(Layer {
            clip: Some(outline(clip)),
            transform,
            ..Layer::default()
        });
    }

    /// Closes the innermost open layer. Closing with none open records
    /// nothing, so a picture's layers always balance.
    pub fn pop(&mut self) {
        if self.recording.open_layers() > 0 {
            self.add(Item::Op(Op::Pop));
        }
    }

    /// Records another picture inside this one, under `transform`.
    ///
    /// Layers the other picture left open are closed at the end of what is
    /// appended, so a fragment can never swallow what follows it.
    ///
    /// The other picture's operations are shared and none is copied,
    /// however many there are, but where it holds pictures one in another
    /// dozens deep: then they are written out, once, and that is shared.
    /// Drawing into it afterwards changes nothing here.
    pub fn append(&mut self, other: &Picture, transform: Affine) {
        if !other.is_empty() {
            self.add(Item::Held(Held::new(&other.recording, transform)));
        }
    }
}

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
    fn a_surface_drawn_from_a_picture_is_that_picture_appended_in_its_place() {
        let mut part = Picture::new();
        part.fill(&Rect::new(0.0, 0.0, 10.0, 10.0), ink(), Affine::IDENTITY);
        part.push_clip(&Rect::new(0.0, 0.0, 4.0, 4.0), Affine::IDENTITY);

        let marble = Paint::Surface {
            name: "part".to_owned(),
            width: 10.0,
            height: 10.0,
        };
        let mut shown = Picture::new();
        shown.surface("part", 10.0, 10.0, Affine::translate((5.0, 6.0)), 1.0);
        shown.surface("glow", 10.0, 10.0, Affine::IDENTITY, 1.0);
        shown.surface("part", 10.0, 10.0, Affine::translate((20.0, 0.0)), 0.5);
        shown.fill(&Rect::new(0.0, 0.0, 10.0, 10.0), marble.clone(), Affine::IDENTITY);

        let mut expected = Picture::new();
        expected.append(&part, Affine::translate((5.0, 6.0)));
        expected.surface("glow", 10.0, 10.0, Affine::IDENTITY, 1.0);
        expected.push(Layer {
            opacity: 0.5,
            ..Layer::default()
        });
        expected.append(&part, Affine::translate((20.0, 0.0)));
        expected.pop();
        expected.fill(&Rect::new(0.0, 0.0, 10.0, 10.0), marble, Affine::IDENTITY);

        let drawn = shown.with_surfaces(|name| (name == "part").then_some(&part));
        assert_eq!(drawn.transcript(), expected.transcript());
        assert_eq!(drawn, expected);
    }

    #[test]
    fn closing_a_layer_that_was_never_opened_records_nothing() {
        let mut picture = Picture::new();
        picture.pop();
        assert!(picture.is_empty());
    }

    /// Glyphs turned, scaled, slanted and stroked, a fill and a stroke, each
    /// under a transform of its own, show at every pixel they cover the
    /// colour a rectangle over the whole target shows there.
    #[test]
    fn paints_laid_in_one_place_run_through_shapes_and_glyphs_wherever_each_is_drawn() {
        let origin = Affine::translate((6.0, 4.0)) * Affine::rotate(0.1);
        let rainbow = peniko::Gradient::new_linear((0.0, 0.0), (180.0, 60.0)).with_stops([
            peniko::Color::from_rgb8(255, 0, 0),
            peniko::Color::from_rgb8(0, 255, 0),
            peniko::Color::from_rgb8(0, 0, 255),
        ]);
        let font = crate::test_fonts::fonts().remove(0).1;
        let mut drawn = Picture::new();
        // One recorded before the first is left as it is.
        drawn.fill(&Rect::new(0.0, 0.0, 1.0, 1.0), rainbow.clone(), Affine::translate((300.0, 0.0)));
        for (index, slant) in [None, Some(Affine::skew(0.3, 0.0)), None].into_iter().enumerate() {
            let step = index as f64;
            let placed = Affine::translate((20.0 + 60.0 * step, 70.0 - 10.0 * step))
                * Affine::rotate(0.4 * step)
                * Affine::scale_non_uniform(1.0 + 0.5 * step, 1.0)
                * Affine::translate((-12.0, -60.0));
            let mut run = crate::test_fonts::run(&font, 40.0, origin * placed, slant);
            run.glyphs.truncate(1);
            run.stroke = (index == 2).then(|| Stroke::new(6.0));
            run.paint = rainbow.clone().into();
            drawn.glyphs(run);
        }
        drawn.fill(&Rect::new(0.0, 0.0, 9.0, 9.0), rainbow.clone(), Affine::translate((80.0, 80.0)) * Affine::scale(2.0));
        drawn.stroke(&Rect::new(0.0, 0.0, 9.0, 9.0), &Stroke::new(3.0), rainbow.clone(), Affine::scale_about(3.0, (90.0, -10.0)));
        drawn.glyphs(crate::test_fonts::run(&font, 9.0, Affine::scale(0.0), None));
        drawn.lay_paints(1, origin);
        assert_eq!(*drawn.ops().next().unwrap(), {
            let mut first = Picture::new();
            first.fill(&Rect::new(0.0, 0.0, 1.0, 1.0), rainbow.clone(), Affine::translate((300.0, 0.0)));
            first.ops().next().unwrap().into_owned()
        });

        let mut whole = Picture::new();
        whole.fill(&Rect::new(-500.0, -500.0, 500.0, 500.0), rainbow, origin);
        let render = |picture: &Picture| crate::cpu::render(picture, 200.0, 110.0, &crate::cpu::Options::default()).unwrap();
        let (drawn, whole) = (render(&drawn), render(&whole));
        let mut covered = [0; 4];
        for x in 0..200 {
            for y in 0..110 {
                let (ink, ground) = (drawn.pixel(x, y), whole.pixel(x, y));
                if ink[3] == 255 {
                    covered[x as usize / 50] += 1;
                    let apart = (0..3).map(|channel| ink[channel].abs_diff(ground[channel])).max();
                    assert!(apart <= Some(2), "{ink:?} at ({x}, {y}) where {ground:?} lies");
                }
            }
        }
        assert!(covered.iter().all(|pixels| *pixels > 100), "{covered:?}");
    }
}
