//! A picture: a drawing recorded as a list of operations, and the verbs
//! that record them.

use std::borrow::Cow;
use std::collections::{HashMap, HashSet};

use kurbo::{Affine, Shape, Stroke};
use peniko::Fill;

use crate::ink::{Appended, Ink, Kept, Walk};
use crate::outlines::outline;
use crate::replay::on_whole_pixels;
use crate::{GlyphRun, Image, Layer, Op, Paint};

/// A drawing recorded as a list of operations.
///
/// A picture is a value: it is built once, never changes afterwards except
/// by appending, compares with `==`, and can be drawn any number of times at
/// any size by any executor. Recording is cheap; nothing is rasterised until
/// an executor is asked.
#[derive(Clone, Debug, Default)]
pub struct Picture {
    ops: Vec<Op>,
    open_layers: usize,
    ink: Kept,
    /// The recordings appended with what they can ink known, in order and
    /// none inside another. Like `ink` no part of the picture's value:
    /// operations are only ever added after them.
    appended: Vec<Appended>,
}

impl PartialEq for Picture {
    fn eq(&self, other: &Self) -> bool {
        self.open_layers == other.open_layers && self.ops == other.ops
    }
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
    pub fn ink_bounds(&self) -> Option<kurbo::Rect> {
        self.ink().whole()
    }

    /// Where each operation can leave ink, worked out once.
    pub(crate) fn ink(&self) -> &Ink {
        self.ink.get_or_work_out(&self.ops)
    }

    /// Where each operation can leave ink, when that was worked out.
    #[cfg(test)]
    pub(crate) fn worked_out(&self) -> Option<&Ink> {
        self.ink.get()
    }

    /// The operations walked for what can ink inside `within`. The
    /// recordings appended with what they can ink known are not worked out
    /// again.
    pub(crate) fn walk(&self, within: kurbo::Rect) -> Walk<'_> {
        match self.ink.get() {
            None if !self.appended.is_empty() => {
                let ink = Ink::of(&self.ops, &self.appended);
                Walk::new(Cow::Owned(ink), &self.appended, within)
            }
            _ => Walk::new(Cow::Borrowed(self.ink()), &[], within),
        }
    }

    /// The operations, to be changed: what was worked out from them is let
    /// go.
    fn edit(&mut self) -> &mut Vec<Op> {
        self.ink = Kept::default();
        &mut self.ops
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
        self.edit().push(Op::Fill {
            shape: outline(shape),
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
        self.edit().push(Op::Stroke {
            shape: outline(shape),
            stroke: stroke.clone(),
            paint: paint.into(),
            paint_transform: Affine::IDENTITY,
            transform,
        });
    }

    pub fn glyphs(&mut self, run: GlyphRun) {
        if !run.glyphs.is_empty() {
            self.edit().push(Op::Glyphs(run));
        }
    }

    pub fn image(&mut self, image: &Image, transform: Affine, opacity: f32) {
        self.edit().push(Op::Image {
            image: image.clone(),
            transform,
            opacity,
        });
    }

    /// Shows the texture an executor is handed under `name` over the
    /// rectangle from the origin to `(width, height)`, under `transform`.
    pub fn surface(&mut self, name: impl Into<String>, width: f64, height: f64, transform: Affine, opacity: f32) {
        self.edit().push(Op::Surface {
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
        let mut met = HashSet::new();
        self.ops
            .iter()
            .filter_map(Op::surface)
            .filter(|name| met.insert(name.as_str()))
            .cloned()
            .collect()
    }

    /// The names of the surfaces that, with the picture drawn at `scale`,
    /// are shown only where their own pixels land one for one on the
    /// target's: unturned, on whole pixels, over as many pixels as their
    /// size comes to. Such a surface is shown as well from pixels that lie
    /// beside others' in one texture. A surface used as a paint is none.
    pub fn surfaces_on_whole_pixels(&self, scale: f64) -> HashSet<String> {
        let mut names: HashMap<&str, bool> = HashMap::new();
        for op in &self.ops {
            let Some(name) = op.surface() else { continue };
            let whole = if let Op::Surface {
                width,
                height,
                transform,
                ..
            } = op
            {
                let fitted = |length: f64| length / (length * scale).ceil();
                let fitted = Affine::scale_non_uniform(fitted(*width), fitted(*height));
                on_whole_pixels(Affine::scale(scale) * *transform * fitted)
            } else {
                false
            };
            *names.entry(name).or_insert(true) &= whole;
        }
        names
            .into_iter()
            .filter(|(_, whole)| *whole)
            .map(|(name, _)| name.to_owned())
            .collect()
    }

    /// Whether drawing the picture over something reads what lies beneath
    /// it otherwise than by laying the picture over it: a layer outside
    /// every other blends or composites otherwise than normally. A picture
    /// that does not draws over anything as it draws alone with the result
    /// laid over that, since a layer inside another blends only with what
    /// that one holds.
    pub fn reads_beneath(&self) -> bool {
        let mut depth = 0_usize;
        for op in &self.ops {
            match op {
                Op::Push(layer) => {
                    if depth == 0 && layer.blend != peniko::BlendMode::default() {
                        return true;
                    }
                    depth += 1;
                }
                Op::Pop => depth = depth.saturating_sub(1),
                Op::Fill { .. }
                | Op::Stroke { .. }
                | Op::BlurredRect { .. }
                | Op::Glyphs(_)
                | Op::Image { .. }
                | Op::Surface { .. } => {}
            }
        }
        false
    }

    /// Whether a layer of the picture is filtered: blurred, or casting a
    /// shadow. A filter is worked out on the pixels of the target the layer
    /// is drawn on, so a filtered picture drawn alone into a texture and
    /// the texture laid where the picture would have been drawn is not the
    /// picture drawn in place, even on whole pixels.
    pub fn filtered(&self) -> bool {
        self.ops
            .iter()
            .any(|op| matches!(op, Op::Push(layer) if layer.filter.is_some()))
    }

    /// How many glyphs the picture's runs hold. A glyph is drawn from its
    /// outline, and in a picture that holds text they are most of what
    /// drawing it costs.
    pub fn glyph_count(&self) -> usize {
        self.ops
            .iter()
            .map(|op| match op {
                Op::Glyphs(run) => run.glyphs.len(),
                _ => 0,
            })
            .sum()
    }

    /// This picture with each surface for whose name `pictures` answers a
    /// picture drawn from that picture instead: under the surface's
    /// transform and the layers it stands in, faded by its opacity, and
    /// whole, not cut to the rectangle the surface states. A surface used
    /// as a paint is left as it is.
    pub fn with_surfaces<'a>(&self, pictures: impl Fn(&str) -> Option<&'a Picture>) -> Picture {
        let mut drawn = Picture::new();
        for op in &self.ops {
            let Op::Surface {
                name,
                transform,
                opacity,
                ..
            } = op
            else {
                drawn.ops.push(op.clone());
                continue;
            };
            let Some(picture) = pictures(name) else {
                drawn.ops.push(op.clone());
                continue;
            };
            let faded = *opacity != 1.0;
            if faded {
                drawn.ops.push(Op::Push(Layer {
                    opacity: *opacity,
                    ..Layer::default()
                }));
            }
            drawn.append(picture, *transform);
            if faded {
                drawn.ops.push(Op::Pop);
            }
        }
        drawn.open_layers = self.open_layers;
        drawn
    }

    /// Gives each surface named by a key of `names` the name it maps to.
    /// Every name is read before any is written, so two surfaces can trade
    /// names.
    pub fn rename_surfaces(&mut self, names: &HashMap<String, String>) {
        for op in self.edit() {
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
            op => self.edit().push(op),
        }
    }

    /// Opens a layer. Everything recorded until the matching [`pop`] is
    /// drawn apart and composited as one.
    ///
    /// [`pop`]: Picture::pop
    pub fn push(&mut self, layer: Layer) {
        self.edit().push(Op::Push(layer));
        self.open_layers += 1;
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
        if self.open_layers > 0 {
            self.edit().push(Op::Pop);
            self.open_layers -= 1;
        }
    }

    /// Records another picture inside this one, under `transform`.
    ///
    /// Layers the other picture left open are closed at the end of what is
    /// appended, so a fragment can never swallow what follows it.
    pub fn append(&mut self, other: &Picture, transform: Affine) {
        let start = self.ops.len();
        match other.ink.to_append(&other.ops) {
            Some(ink) if other.open_layers == 0 && !other.is_empty() => {
                self.appended.extend(Appended::new(start, other.ops.len(), ink, transform));
            }
            _ => {
                let nested = other.appended.iter().filter_map(|recording| recording.within(start, transform));
                self.appended.extend(nested);
            }
        }
        let ops = self.edit();
        ops.reserve(other.ops.len() + other.open_layers);
        for op in &other.ops {
            ops.push(op.transformed(transform));
        }
        for _ in 0..other.open_layers {
            ops.push(Op::Pop);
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
    fn a_picture_counts_the_glyphs_of_every_run_it_holds_and_of_what_was_appended_to_it() {
        use crate::{Font, Glyph};

        let run = |count: u32| GlyphRun {
            font: Font::new(peniko::Blob::from(Vec::new()), 0),
            size: 12.0,
            coords: Vec::new(),
            glyphs: (0..count).map(|id| Glyph { id, x: 0.0, y: 0.0 }).collect(),
            paint: ink().into(),
            transform: Affine::IDENTITY,
            glyph_transform: None,
            stroke: None,
        };
        let mut inner = Picture::new();
        inner.glyphs(run(3));
        inner.fill(&Rect::new(0.0, 0.0, 10.0, 10.0), ink(), Affine::IDENTITY);
        let mut picture = Picture::new();
        picture.append(&inner, Affine::IDENTITY);
        picture.glyphs(run(4));
        assert_eq!([Picture::new(), inner, picture].map(|each| each.glyph_count()), [0, 3, 7]);
    }

    #[test]
    fn a_picture_is_filtered_when_a_layer_of_it_is_blurred_or_casts_a_shadow() {
        use crate::Filter;

        let holding = |filter: Option<Filter>| {
            let mut inner = Picture::new();
            inner.push(Layer {
                filter,
                ..Layer::default()
            });
            inner.fill(&Rect::new(0.0, 0.0, 10.0, 10.0), ink(), Affine::IDENTITY);
            inner.pop();
            let mut picture = Picture::new();
            picture.push(Layer {
                opacity: 0.5,
                ..Layer::default()
            });
            picture.append(&inner, Affine::IDENTITY);
            picture.pop();
            picture
        };
        let shadow = Filter::DropShadow {
            dx: 1.0,
            dy: 2.0,
            sigma: 3.0,
            color: ink(),
        };
        let found = [None, Some(Filter::Blur { sigma: 2.0 }), Some(shadow)].map(|filter| holding(filter).filtered());
        assert_eq!(found, [false, true, true]);
    }

    #[test]
    fn a_picture_reads_beneath_it_only_through_a_layer_outside_every_other_that_blends_otherwise() {
        use peniko::{BlendMode, Compose, Mix};

        use crate::{Filter, cpu};

        let square = |picture: &mut Picture, x: f64, color: &str| {
            let color = Color::parse(color).unwrap();
            picture.fill(&Rect::new(x, 8.0, x + 20.0, 32.0), color, Affine::IDENTITY);
        };
        let layer = |blend: BlendMode| Layer {
            blend,
            ..Layer::default()
        };
        let multiply = BlendMode::new(Mix::Multiply, Compose::SrcOver);
        let cut = BlendMode::new(Mix::Normal, Compose::DestOut);
        let drawn = |build: &dyn Fn(&mut Picture)| {
            let mut picture = Picture::new();
            build(&mut picture);
            picture
        };
        let cases = [
            ("shapes", drawn(&|picture| {
                square(picture, 4.0, "#ff000080");
                square(picture, 14.0, "#00ff00");
            }), false),
            ("a faded, clipped and blurred layer", drawn(&|picture| {
                picture.push(Layer {
                    clip: Some(outline(&Rect::new(0.0, 0.0, 30.0, 40.0))),
                    opacity: 0.5,
                    filter: Some(Filter::Blur { sigma: 2.0 }),
                    ..Layer::default()
                });
                square(picture, 4.0, "#ffffff");
                picture.pop();
            }), false),
            ("a multiply layer inside a plain one", drawn(&|picture| {
                picture.push(Layer::default());
                square(picture, 4.0, "#ffcc00");
                picture.push(layer(multiply));
                square(picture, 14.0, "#00ccff");
                picture.pop();
                picture.pop();
            }), false),
            ("a multiply layer outside every other", drawn(&|picture| {
                square(picture, 4.0, "#ffcc00");
                picture.push(layer(multiply));
                square(picture, 14.0, "#00ccff");
                picture.pop();
            }), true),
            ("a cut outside every other", drawn(&|picture| {
                picture.push(layer(cut));
                square(picture, 14.0, "#000000");
                picture.pop();
            }), true),
        ];
        // What lies beneath: two colours, side by side.
        let mut beneath = Picture::new();
        beneath.fill(&Rect::new(0.0, 0.0, 20.0, 40.0), Color::parse("#3366cc").unwrap(), Affine::IDENTITY);
        beneath.fill(&Rect::new(20.0, 0.0, 40.0, 40.0), Color::parse("#cc6633").unwrap(), Affine::IDENTITY);
        let options = cpu::Options {
            precision: cpu::Precision::Reference,
            ..cpu::Options::default()
        };
        let render = |picture: &Picture| cpu::render(picture, 40.0, 40.0, &options).unwrap();
        for (case, picture, reads) in cases {
            assert_eq!(picture.reads_beneath(), reads, "{case}");
            let mut over = beneath.clone();
            over.append(&picture, Affine::IDENTITY);
            let mut laid = beneath.clone();
            laid.image(&render(&picture), Affine::IDENTITY, 1.0);
            let (over, laid) = (render(&over), render(&laid));
            let most = over
                .rgba8()
                .iter()
                .zip(laid.rgba8())
                .map(|(one, other)| one.abs_diff(*other))
                .max()
                .unwrap();
            assert_eq!(most > 2, reads, "{case}: the two differ by {most}");
        }
    }

    #[test]
    fn closing_a_layer_that_was_never_opened_records_nothing() {
        let mut picture = Picture::new();
        picture.pop();
        assert!(picture.is_empty());
    }
}
