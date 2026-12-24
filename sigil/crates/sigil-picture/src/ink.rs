//! Where a picture's operations can leave ink.
//!
//! Every operation answers a rectangle, in the picture's units, outside
//! which it changes no pixel, whatever scale the picture is drawn at: its
//! shape under its transform, grown by a stroke's width and joins, a glyph
//! run by its font's outlines, a blur by how far the executors carry it,
//! and then grown by the filters and cut by the clips of the layers it
//! stands in. A layer reaches as far as everything it holds, and so does a
//! recording that is held. The rectangle is never smaller than the ink and
//! may be larger.

use kurbo::{Affine, Rect};

use crate::reach::{EVERYWHERE, control_box, grow, own_reach, replaces_beneath, spread, union};
use crate::recording::{Held, Item, Reading};
use crate::{Layer, Op};

/// Where each item of a recording can leave ink, in the layers of the
/// recording it stands in and in the recording's units.
pub(crate) struct Ink {
    spots: Vec<Spot>,
    whole: Option<Rect>,
    /// Whether any layer has a filter that carries ink.
    filtered: bool,
    /// The layers each recording that is held stands in, outermost first, by
    /// the recording's index and in their order.
    around: Vec<(usize, Vec<Around>)>,
}

/// Where one item can leave ink.
#[derive(Clone, Copy, Default)]
struct Spot {
    /// `None` where it can leave none. A push answers for its whole layer,
    /// and a recording for all it holds.
    reach: Option<Rect>,
    /// Whether the rectangle is as large as it is by how far a filter
    /// carries ink.
    filtered: bool,
}

/// What a layer does to a rectangle inside it: grows it by as far as its
/// filter carries what it holds, given as a rectangle around the origin,
/// and cuts it to its clip in the picture's units, itself grown by the
/// filter, since a clip may cut what the filter reads or what it makes.
#[derive(Clone, Copy, Debug)]
struct Around {
    spread: Rect,
    cut: Option<Rect>,
}

impl Around {
    fn filters(&self) -> bool {
        self.spread != Rect::ZERO
    }
}

/// The layers a reading of operations is inside, outermost first.
#[derive(Default)]
struct Layers {
    open: Vec<Around>,
}

impl Layers {
    /// Opens `layer`, drawn under `at`, and answers what it can ink whatever
    /// it holds: one that replaces what lies beneath it where it holds
    /// nothing changes every pixel its clip lets it.
    fn enter(&mut self, layer: &Layer, at: Affine) -> Option<Rect> {
        let Layer {
            clip,
            // By either rule what is inside lies in the box round the outline.
            clip_rule: _,
            // It is drawn under `at`, which that is part of.
            transform: _,
            blend,
            opacity: _,
            filter,
        } = layer;
        let spread = spread(filter.as_ref(), at);
        let clipped = clip.as_ref().map(|clip| at.transform_rect_bbox(control_box(clip).unwrap_or(Rect::ZERO)));
        let held = if replaces_beneath(blend.compose) { self.land(clipped.unwrap_or(EVERYWHERE)) } else { None };
        self.open.push(Around { spread, cut: clipped.map(|clipped| grow(clipped, spread)) });
        held
    }

    /// `reach` as it lands through the layers it stands in: from the
    /// innermost out each grows it by its filter and cuts it to its clip.
    fn land(&self, reach: Rect) -> Option<Rect> {
        let mut reach = reach;
        for layer in self.open.iter().rev() {
            reach = grow(reach, layer.spread);
            if let Some(cut) = layer.cut {
                reach = reach.intersect(cut);
            }
        }
        (reach.x0 < reach.x1 && reach.y0 < reach.y1 || reach.is_nan()).then_some(reach)
    }
}

/// Where `ops`, each with the transform it is drawn under, can leave ink
/// together. A pop that closes no layer opened among them is the end of
/// them.
pub(crate) fn bounds<'a>(ops: impl Iterator<Item = (&'a Op, Affine)>) -> Option<Rect> {
    let mut layers = Layers::default();
    let mut whole = None;
    for (op, at) in ops {
        let reach = match op {
            Op::Push(layer) => layers.enter(layer, at),
            Op::Pop if layers.open.pop().is_none() => break,
            op => own_reach(op, at).and_then(|reach| layers.land(reach)),
        };
        whole = union(whole, reach);
    }
    whole
}

impl Ink {
    /// Where `items` can leave ink. A recording among them answers with the
    /// rectangle it has worked out for itself, placed as it is held.
    pub(crate) fn of(items: &[Item]) -> Self {
        let mut spots = vec![Spot::default(); items.len()];
        let mut layers = Layers::default();
        let mut pushes: Vec<usize> = Vec::new();
        let mut around = Vec::new();
        let (mut whole, mut filtered) = (None, false);
        for (index, item) in items.iter().enumerate() {
            let spot = match item {
                Item::Op(Op::Push(layer)) => {
                    let reach = layers.enter(layer, layer.transform);
                    pushes.push(index);
                    spots[index] = Spot { reach, filtered: layers.open.iter().any(Around::filters) };
                    // What it answers for counts towards the layer around it
                    // when it closes, and is part of the whole already.
                    whole = union(whole, reach);
                    filtered |= spots[index].filtered;
                    continue;
                }
                Item::Op(Op::Pop) => {
                    layers.open.pop();
                    close(&mut spots, &mut pushes);
                    continue;
                }
                Item::Op(op) => Spot { reach: own_reach(op, op.transform()), filtered: false },
                Item::Held(held) => {
                    around.push((index, layers.open.clone()));
                    Spot { reach: held_reach(held), filtered: held.recording.ink().filtered }
                }
            };
            let spot = Spot {
                reach: spot.reach.and_then(|reach| layers.land(reach)),
                filtered: spot.filtered || layers.open.iter().any(Around::filters),
            };
            spots[index] = spot;
            whole = union(whole, spot.reach);
            filtered |= spot.filtered;
            if let Some(innermost) = pushes.last() {
                spots[*innermost] = spots[*innermost].with(spot);
            }
        }
        // A layer left open runs to the end.
        while !pushes.is_empty() {
            close(&mut spots, &mut pushes);
        }
        Self { spots, whole, filtered, around }
    }

    /// Where everything can leave ink.
    pub(crate) fn whole(&self) -> Option<Rect> {
        self.whole
    }

    /// Where the item at `index` can leave ink, in the layers it stands in.
    #[cfg(test)]
    fn reach(&self, index: usize) -> Option<Rect> {
        self.spots[index].reach
    }
}

impl Spot {
    /// What this and `other` can ink together.
    fn with(self, other: Self) -> Self {
        Self { reach: union(self.reach, other.reach), filtered: self.filtered || other.filtered }
    }
}

/// Closes the innermost layer still open: its push answers for everything it
/// held, and that counts towards the layer around it.
fn close(spots: &mut [Spot], pushes: &mut Vec<usize>) {
    if let Some(closed) = pushes.pop()
        && let Some(outer) = pushes.last()
    {
        spots[*outer] = spots[*outer].with(spots[closed]);
    }
}

/// Whether a transform neither turns nor skews and can be undone, so that
/// what it makes of the rectangle round some ink is the rectangle round what
/// it makes of the ink, however far a filter carried it.
fn upright(transform: Affine) -> bool {
    let [a, b, c, d, _, _] = transform.as_coeffs();
    b == 0.0 && c == 0.0 && a != 0.0 && d != 0.0 && transform.is_finite()
}

/// Where a recording can leave ink where it is held.
///
/// A filter works along the target's axes, so what one carries in a
/// recording that is turned lies outside what it carried, turned: that is
/// read again from the operations as they stand.
fn held_reach(held: &Held) -> Option<Rect> {
    let ink = held.recording.ink();
    if ink.filtered && !upright(held.transform) {
        return bounds(Reading::held(held));
    }
    let whole = ink.whole?;
    let bounded = whole.is_finite() && held.transform.is_finite();
    Some(if bounded { held.transform.transform_rect_bbox(whole) } else { EVERYWHERE })
}

/// Whether what reaches `reach` leaves nothing inside `within`.
pub(crate) fn apart(reach: Rect, within: Rect) -> bool {
    reach.x1 <= within.x0 || reach.x0 >= within.x1 || reach.y1 <= within.y0 || reach.y0 >= within.y1
}

/// What of a recording can leave ink in what is drawn.
///
/// What is drawn is known in the recording's own units, so an item is told
/// by the rectangle the recording worked out for it once, wherever it is
/// held, and a recording held in it by one test for all it holds.
#[derive(Clone)]
pub(crate) struct Seen<'a> {
    ink: &'a Ink,
    /// Ink that lies outside this reaches nothing that is drawn.
    window: Rect,
    /// Whether the recording's axes are not the target's, along which a
    /// filter works: then how far one carries ink is not told here.
    turned: bool,
}

impl<'a> Seen<'a> {
    /// What of the recording `ink` was worked out of can leave ink inside
    /// `within`, in its units, its axes the target's.
    pub(crate) fn new(ink: &'a Ink, within: Rect) -> Self {
        Self { ink, window: within, turned: false }
    }

    /// Whether the item at `index`, a whole layer for a push, leaves no ink
    /// in what is drawn. A rectangle that is not a number anywhere is never
    /// said to.
    pub(crate) fn misses(&self, index: usize) -> bool {
        let spot = self.ink.spots[index];
        !(self.turned && spot.filtered) && spot.reach.is_none_or(|reach| apart(reach, self.window))
    }

    /// The same of the recording held at `index`.
    pub(crate) fn inside(&self, index: usize, held: &'a Held) -> Self {
        let around = self.ink.around.binary_search_by_key(&index, |(held, _)| *held);
        let layers = around.map_or(&[][..], |found| &self.ink.around[found].1);
        let mut window = self.window;
        // What a layer cuts away is not drawn, and what its filter carries
        // is, from as far off as it carries it.
        for Around { spread, cut } in layers {
            if self.turned && *spread != Rect::ZERO {
                window = EVERYWHERE;
                continue;
            }
            if let Some(cut) = cut {
                window = window.intersect(*cut);
            }
            window = Rect::new(window.x0 - spread.x1, window.y0 - spread.y1, window.x1 - spread.x0, window.y1 - spread.y0);
        }
        Self {
            ink: held.recording.ink(),
            window: undone(held.transform, window),
            turned: self.turned || !upright(held.transform),
        }
    }
}

/// The rectangle that holds everything `transform` places inside `window`.
/// It is a little larger, by more than either can be out by for having been
/// rounded.
fn undone(transform: Affine, window: Rect) -> Rect {
    let back = transform.inverse();
    if !(window.is_finite() && back.is_finite()) {
        return EVERYWHERE;
    }
    let [a, b, c, d, _, _] = back.as_coeffs();
    let largest = |rect: Rect| [rect.x0, rect.y0, rect.x1, rect.y1].iter().fold(0.0_f64, |most, side| most.max(side.abs()));
    let placed = back.transform_rect_bbox(window);
    let grown = 1e-12 * (largest(placed) + (a.abs() + b.abs() + c.abs() + d.abs()) * largest(window));
    if grown.is_finite() { placed.inflate(grown, grown) } else { EVERYWHERE }
}

#[cfg(test)]
pub(crate) mod tests {
    use kurbo::{BezPath, Cap, Circle, Join, Line, Rect, Shape, Stroke};
    use peniko::Compose;
    use sigil_core::Color;
    use skrifa::MetadataProvider;
    use skrifa::instance::{LocationRef, Size};
    use skrifa::raw::types::F2Dot14;

    use std::borrow::Cow;

    use super::*;
    use crate::test_fonts::{self, fonts};
    use crate::{Filter, Glyph, GlyphRun, Image, Paint, Picture, cpu};

    const SANS: &[u8] = include_bytes!("../../../assets/fonts/Sans.ttf");
    /// `wght`, `wdth` and `GRAD` axes, each of whose far ends carries the
    /// ink past the box the font states for its default instance.
    const VARIABLE: &[u8] = include_bytes!("../../../assets/fonts/Variable.ttf");
    /// A `slnt` axis whose far end shears every letter.
    const OBLIQUE: &[u8] = include_bytes!("../../../assets/fonts/Oblique.ttf");

    /// An `A` and a `V`, whose corners are sharp.
    const OPTICAL: &[u8] = include_bytes!("../../../assets/fonts/Optical.ttf");

    /// The surface the specimens are drawn on, in units, and the scales
    /// they are drawn at: whole, finer, and one whose pixels fall between
    /// units.
    pub(crate) const WIDTH: f64 = 160.0;
    pub(crate) const HEIGHT: f64 = 120.0;
    pub(crate) const SCALES: [f64; 3] = [1.0, 2.0, 0.75];

    /// The surface the specimens that show one name.
    pub(crate) const SURFACE: &str = "glow";

    fn colour(text: &str) -> Color {
        Color::parse(text).unwrap()
    }

    fn font(data: &'static [u8]) -> crate::Font {
        peniko::FontData::new(peniko::Blob::from(data.to_vec()), 0)
    }

    /// `text` set in `font` at `size` from `(x, y)` on its baseline.
    fn run(font: &crate::Font, size: f32, coords: &[i16], text: &str, x: f32, y: f32) -> GlyphRun {
        let face = skrifa::FontRef::from_index(font.data.data(), 0).unwrap();
        let location: Vec<F2Dot14> = coords.iter().map(|coord| F2Dot14::from_bits(*coord)).collect();
        let metrics = face.glyph_metrics(Size::new(size), LocationRef::new(&location));
        let charmap = face.charmap();
        let mut pen = x;
        let glyphs = text
            .chars()
            .map(|character| {
                let id = charmap.map(character).unwrap();
                let glyph = Glyph { id: id.to_u32(), x: pen, y };
                pen += metrics.advance_width(id).unwrap();
                glyph
            })
            .collect();
        GlyphRun {
            font: font.clone(),
            size,
            coords: coords.to_vec(),
            glyphs,
            paint: Paint::Solid(colour("#f5d66e")),
            paint_transform: None,
            transform: Affine::IDENTITY,
            glyph_transform: None,
            embolden: 0.0,
            stroke: None,
            antialias: true,
        }
    }

    fn zigzag() -> BezPath {
        let mut path = BezPath::new();
        path.move_to((20.0, 90.0));
        path.line_to((40.0, 30.0));
        path.line_to((60.0, 92.0));
        path.line_to((80.0, 34.0));
        path.line_to((84.0, 95.0));
        path
    }

    fn bulge() -> BezPath {
        let mut path = BezPath::new();
        path.move_to((30.0, 60.0));
        path.curve_to((10.0, -10.0), (130.0, -20.0), (110.0, 60.0));
        path.quad_to((70.0, 130.0), (30.0, 60.0));
        path.close_path();
        path
    }

    fn checker() -> Image {
        let pixels: Vec<u8> = (0..6 * 6)
            .flat_map(|index| if (index % 6 + index / 6) % 2 == 0 { [255, 255, 255, 255] } else { [30, 60, 200, 160] })
            .collect();
        Image::from_rgba8(6, 6, pixels).unwrap()
    }

    /// Pictures holding every kind of operation, each under transforms
    /// that turn, scale and skew it, inside layers that filter and clip
    /// it, and appended inside one another.
    pub(crate) fn specimens() -> Vec<(&'static str, Picture)> {
        let ink = colour("#8bd0bd");
        let turned = Affine::rotate_about(0.6, (80.0, 60.0));
        let skewed = Affine::new([1.1, 0.25, -0.45, 0.8, 40.0, 10.0]);
        let sans = font(SANS);
        let mut rows = Vec::new();
        let mut row = |name, record: &dyn Fn(&mut Picture)| {
            let mut picture = Picture::new();
            record(&mut picture);
            rows.push((name, picture));
        };

        row("a curve filled, turned, skewed and unevenly scaled", &|picture| {
            picture.fill(&bulge(), ink, turned);
            picture.fill(&bulge(), ink, skewed);
            picture.fill(&Circle::new((40.0, 40.0), 13.3), ink, Affine::scale_non_uniform(2.6, 0.7));
        });
        row("a fill painted with an image carried on past it", &|picture| {
            let paint = Paint::Image {
                image: checker(),
                extend: peniko::Extend::Repeat,
                quality: peniko::ImageQuality::Medium,
            };
            picture.fill(&Rect::new(20.5, 30.25, 70.75, 60.0), paint, turned);
        });
        row("strokes with miter joins, square caps and dashes", &|picture| {
            let mitred = Stroke::new(7.0).with_join(Join::Miter).with_miter_limit(12.0);
            picture.stroke(&zigzag(), &mitred, ink, Affine::IDENTITY);
            picture.stroke(&zigzag(), &Stroke::new(3.0).with_miter_limit(30.0), ink, skewed);
            let capped = Stroke::new(9.0).with_caps(Cap::Square);
            picture.stroke(&Line::new((100.0, 20.0), (140.0, 50.0)), &capped, ink, turned);
            let dashed = Stroke::new(4.0).with_dashes(1.0, [6.0, 3.0]).with_caps(Cap::Round);
            picture.stroke(&Circle::new((120.0, 90.0), 17.0), &dashed, ink, Affine::scale_about(1.3, (120.0, 90.0)));
            picture.stroke(&Line::new((5.0, 5.0), (150.0, 5.5)), &Stroke::new(0.3), ink, Affine::IDENTITY);
        });
        row("glyph runs at several sizes", &|picture| {
            picture.glyphs(run(&sans, 7.0, &[], "Hamburgefonts", 4.0, 12.0));
            picture.glyphs(run(&sans, 19.5, &[], "Wexy 0123", 6.0, 40.0));
            picture.glyphs(run(&sans, 61.0, &[], "Qj", 30.0, 105.0));
        });
        row("glyph runs slanted, stroked and turned", &|picture| {
            let mut slanted = run(&sans, 24.0, &[], "Slant", 10.0, 40.0);
            slanted.glyph_transform = Some(Affine::skew(-0.35, 0.0).into());
            picture.glyphs(slanted);
            let mut stroked = run(&sans, 30.0, &[], "Edge", 20.0, 80.0);
            stroked.stroke = Some(Stroke::new(2.5).with_miter_limit(8.0));
            stroked.transform = turned;
            picture.glyphs(stroked);
            let mut skewed_run = run(&sans, 15.0, &[], "skew", 0.0, 0.0);
            skewed_run.transform = skewed * Affine::translate((10.0, 100.0));
            picture.glyphs(skewed_run);
        });
        row("glyph runs emboldened, slanted, stroked and turned", &|picture| {
            let bolder = |text: &str, x, y| {
                let mut run = run(&sans, 24.0, &[], text, x, y);
                run.embolden = 2.0;
                run
            };
            picture.glyphs(bolder("Bold", 10.0, 30.0));
            let mut slanted = bolder("Slant", 10.0, 70.0);
            slanted.glyph_transform = Some(Affine::skew(-0.35, 0.0).into());
            slanted.stroke = Some(Stroke::new(1.5).with_miter_limit(8.0));
            picture.glyphs(slanted);
            let mut angled = run(&font(OPTICAL), 40.0, &[], "AV", 50.0, 90.0);
            angled.embolden = 3.0;
            angled.transform = turned;
            picture.glyphs(angled);
        });
        row("glyph runs at the far ends of a font's axes", &|picture| {
            let variable = font(VARIABLE);
            picture.glyphs(run(&variable, 18.0, &[16384, 16384, 16384], "Wide", 4.0, 30.0));
            picture.glyphs(run(&variable, 18.0, &[-16384, -16384, -16384], "Thin", 4.0, 60.0));
            picture.glyphs(run(&font(OBLIQUE), 26.0, &[-16384], "Lean", 4.0, 100.0));
        });
        row("blurred rectangles, alone, inside an outline and inverted in one", &|picture| {
            picture.record(Op::BlurredRect {
                rect: Rect::new(20.0, 20.0, 60.0, 50.0),
                radius: 6.0,
                sigma: 5.0,
                color: colour("#000000c0"),
                within: None,
                inverted: false,
                transform: turned,
            });
            picture.record(Op::BlurredRect {
                rect: Rect::new(90.0, 20.0, 130.0, 60.0),
                radius: 3.0,
                sigma: 8.0,
                color: colour("#203040"),
                within: Some(Rect::new(70.0, 10.0, 160.0, 75.0).to_path(0.1)),
                inverted: false,
                transform: Affine::IDENTITY,
            });
            picture.record(Op::BlurredRect {
                rect: Rect::new(40.0, 85.0, 70.0, 100.0),
                radius: 4.0,
                sigma: 3.0,
                color: colour("#405060"),
                within: Some(Rect::new(30.0, 78.0, 90.0, 110.0).to_path(0.1)),
                inverted: true,
                transform: skewed * Affine::translate((-30.0, -20.0)),
            });
        });
        row("images turned and scaled", &|picture| {
            picture.image(&checker(), turned * Affine::translate((40.0, 30.0)) * Affine::scale(5.5), 1.0);
            picture.image(&checker(), skewed * Affine::scale(2.0), 0.6);
            let part = Some(Rect::new(1.5, -4.0, 3.0, 2.25));
            picture.image_part(&checker(), part, peniko::ImageQuality::Low, turned * Affine::scale(6.0), 1.0);
        });
        row("layers blurred, shadowed and clipped", &|picture| {
            picture.push(Layer {
                filter: Some(Filter::Blur { sigma: 3.0 }),
                transform: Affine::scale_non_uniform(1.5, 0.8),
                ..Layer::default()
            });
            picture.fill(&Rect::new(10.0, 10.0, 40.0, 40.0), ink, Affine::IDENTITY);
            picture.pop();
            picture.push(Layer {
                filter: Some(Filter::DropShadow {
                    dx: 9.0,
                    dy: -6.0,
                    sigma: 2.5,
                    color: colour("#000000"),
                }),
                transform: turned,
                ..Layer::default()
            });
            picture.fill(&Circle::new((110.0, 40.0), 12.0), ink, Affine::IDENTITY);
            picture.pop();
            picture.push(Layer {
                clip: Some(Circle::new((50.0, 90.0), 20.0).to_path(0.1)),
                filter: Some(Filter::Blur { sigma: 1.5 }),
                transform: skewed * Affine::translate((-10.0, -20.0)),
                opacity: 0.7,
                ..Layer::default()
            });
            picture.fill(&Rect::new(0.0, 60.0, 160.0, 120.0), ink, Affine::IDENTITY);
            picture.fill(&Rect::new(-100.0, 0.0, 0.0, 120.0), ink, Affine::IDENTITY);
            picture.pop();
        });
        row("layers inside layers, one replacing what lies beneath it", &|picture| {
            picture.fill(&Rect::new(0.0, 0.0, 160.0, 120.0), colour("#152334"), Affine::IDENTITY);
            picture.push(Layer {
                clip: Some(Rect::new(10.0, 10.0, 120.0, 100.0).to_path(0.1)),
                ..Layer::default()
            });
            picture.push(Layer {
                filter: Some(Filter::Blur { sigma: 2.0 }),
                ..Layer::default()
            });
            picture.fill(&Rect::new(100.0, 20.0, 150.0, 60.0), ink, Affine::IDENTITY);
            picture.push(Layer {
                clip: Some(Rect::new(20.0, 50.0, 60.0, 90.0).to_path(0.1)),
                blend: peniko::BlendMode::new(peniko::Mix::Normal, Compose::Copy),
                ..Layer::default()
            });
            picture.fill(&Circle::new((40.0, 70.0), 8.0), colour("#ff3366"), Affine::IDENTITY);
            picture.pop();
            picture.pop();
            picture.pop();
            picture.push(Layer {
                blend: peniko::BlendMode::new(peniko::Mix::Multiply, Compose::SrcOver),
                opacity: 0.5,
                ..Layer::default()
            });
            picture.fill(&Circle::new((130.0, 95.0), 14.0), colour("#ffcc00"), Affine::IDENTITY);
            picture.pop();
        });
        row("pictures appended inside one another", &|picture| {
            let mut inner = Picture::new();
            inner.push(Layer {
                clip: Some(Rect::new(0.0, 0.0, 30.0, 20.0).to_path(0.1)),
                filter: Some(Filter::Blur { sigma: 1.0 }),
                ..Layer::default()
            });
            inner.fill(&Circle::new((15.0, 10.0), 14.0), ink, Affine::IDENTITY);
            inner.glyphs(run(&sans, 9.0, &[], "in", 2.0, 15.0));
            let mut middle = Picture::new();
            middle.push_clip(&Rect::new(0.0, 0.0, 60.0, 50.0), Affine::IDENTITY);
            middle.append(&inner, Affine::rotate(0.4) * Affine::translate((10.0, 5.0)));
            middle.append(&inner, Affine::translate((25.0, 25.0)));
            picture.append(&middle, Affine::translate((20.0, 20.0)) * Affine::scale(1.6));
            picture.append(&middle, skewed);
        });
        row("glyphs drawn from pictures and layers the font keeps of them", &|picture| {
            let slant = Affine::new([1.0, 0.0, -0.4, 1.0, 0.0, 0.0]);
            for (index, (_, font)) in fonts().iter().enumerate() {
                let (column, line) = (index % 2, index / 2);
                let placed = Affine::translate((10.0 + 70.0 * column as f64, 28.0 * line as f64 - 35.0));
                let turned = placed * Affine::rotate_about(0.2 * column as f64, (12.0, 60.0));
                picture.glyphs(test_fonts::run(font, 21.0, turned, (line == 1).then_some(slant)));
            }
        });
        row("surfaces shown and painted with", &|picture| {
            picture.surface(SURFACE, 40.0, 30.0, turned * Affine::translate((20.0, 20.0)), 0.8);
            let paint = Paint::Surface {
                name: SURFACE.to_owned(),
                width: 30.0,
                height: 30.0,
            };
            picture.fill(&Circle::new((110.0, 80.0), 22.0), paint, skewed * Affine::translate((-20.0, -15.0)));
        });
        rows
    }

    /// Whether a pixel at `(x, y)` of a surface drawn at `scale` covers any
    /// of `reach`.
    fn touches(reach: Option<Rect>, x: u32, y: u32, scale: f64) -> bool {
        reach.is_some_and(|reach| {
            let pixel = Rect::new(f64::from(x), f64::from(y), f64::from(x + 1), f64::from(y + 1));
            let pixel = Rect::new(pixel.x0 / scale, pixel.y0 / scale, pixel.x1 / scale, pixel.y1 / scale);
            pixel.x0 < reach.x1 && pixel.x1 > reach.x0 && pixel.y0 < reach.y1 && pixel.y1 > reach.y0
        })
    }

    /// The pixels where two drawings of one size differ.
    fn differences(one: &Image, other: &Image) -> Vec<(u32, u32)> {
        let mut differ = Vec::new();
        for y in 0..one.height() {
            for x in 0..one.width() {
                if one.pixel(x, y) != other.pixel(x, y) {
                    differ.push((x, y));
                }
            }
        }
        differ
    }

    /// The same picture with every recording it holds copied into it, one
    /// operation after another.
    pub(crate) fn written_out(picture: &Picture) -> Picture {
        let mut flat = Picture::new();
        for op in picture.ops() {
            flat.record(op.into_owned());
        }
        flat
    }

    /// The index of the pop that closes the layer pushed at `push`, or of the
    /// last operation where none does.
    fn closed_at(ops: &[Op], push: usize) -> usize {
        let mut open = 0;
        for (index, op) in ops.iter().enumerate().skip(push) {
            match op {
                Op::Push(_) => open += 1,
                Op::Pop => open -= 1,
                _ => {}
            }
            if open == 0 {
                return index;
            }
        }
        ops.len() - 1
    }

    /// Holds `picture`, drawn at `scale` by `render`, to its rectangles: the
    /// whole picture inks nowhere outside its own, and leaving out any one
    /// operation, or any one layer with what it holds, changes no pixel
    /// outside that one's. Answers what broke, one line a breach.
    pub(crate) fn breaches(picture: &Picture, scale: f64, render: &mut dyn FnMut(&Picture) -> Image) -> Vec<String> {
        let mut broken = Vec::new();
        let drawn = render(picture);
        let blank = render(&Picture::new());
        let inked = differences(&drawn, &blank);
        if inked.is_empty() {
            broken.push("it leaves no ink to hold".to_owned());
        }
        let whole = picture.ink_bounds();
        if let Some(&(x, y)) = inked.iter().find(|&&(x, y)| !touches(whole, x, y, scale)) {
            broken.push(format!("ink at pixel ({x}, {y}) lies outside the whole picture's {whole:?}"));
        }
        // Each operation is held to its own rectangle, those of the
        // recordings held too, so they are written out in one.
        let flat = written_out(picture);
        let ink = flat.ink();
        let ops: Vec<Op> = flat.ops().map(Cow::into_owned).collect();
        for (index, op) in ops.iter().enumerate() {
            if matches!(op, Op::Pop) {
                continue;
            }
            let end = if matches!(op, Op::Push(_)) { closed_at(&ops, index) } else { index };
            let mut without = Picture::new();
            for (kept, op) in ops.iter().enumerate() {
                if !(index..=end).contains(&kept) {
                    without.record(op.clone());
                }
            }
            let reach = ink.reach(index);
            let changed = differences(&drawn, &render(&without));
            if let Some(&(x, y)) = changed.iter().find(|&&(x, y)| !touches(reach, x, y, scale)) {
                broken.push(format!(
                    "leaving out operation {index} changes pixel ({x}, {y}), outside its {reach:?}:\n{}",
                    picture.transcript()
                ));
            }
        }
        broken
    }

    /// Every kind of operation leaves its ink inside the rectangle it
    /// answers, on the CPU executor, at every scale. What shows a surface
    /// is held on the device.
    #[test]
    fn every_operation_inks_only_inside_its_rectangle() {
        let mut broken = Vec::new();
        for (name, picture) in specimens() {
            if !picture.surfaces().is_empty() {
                continue;
            }
            for scale in SCALES {
                let options = cpu::Options {
                    scale,
                    precision: cpu::Precision::Reference,
                    ..cpu::Options::default()
                };
                let mut render = |picture: &Picture| cpu::render(picture, WIDTH, HEIGHT, &options).unwrap();
                for breach in breaches(&picture, scale, &mut render) {
                    broken.push(format!("{name} at {scale}: {breach}"));
                }
            }
        }
        assert!(broken.is_empty(), "{}", broken.join("\n"));
    }

    /// A glyph drawn from a picture or from painted layers has an extent as
    /// an outline has, about as large as its size.
    #[test]
    fn a_font_that_keeps_pictures_of_its_glyphs_says_how_far_they_reach() {
        for (name, font) in fonts() {
            let mut picture = Picture::new();
            picture.glyphs(test_fonts::run(&font, 20.0, Affine::IDENTITY, None));
            let bounds = picture.ink_bounds().unwrap();
            let near = Rect::new(-20.0, 20.0, 90.0, 90.0);
            assert_eq!(bounds.union(near), near, "{name}: {bounds:?}");
        }
    }

    /// Which of the operations of `picture` are drawn within `within`, by
    /// their places among all of them.
    fn shown(picture: &Picture, within: Rect) -> Vec<usize> {
        let mut all = picture.read().enumerate();
        let mut reading = picture.read_within(within);
        let mut drawn = Vec::new();
        while let Some(item) = reading.shown() {
            match item {
                Item::Held(held) => reading.enter(held),
                Item::Op(op) => {
                    let same = |(_, (other, at)): &(usize, (&Op, Affine))| {
                        matches!((op, other), (Op::Pop, Op::Pop)) || std::ptr::eq(op, *other) && *at == reading.placed(op)
                    };
                    drawn.push(all.find(same).expect("what is shown is read in order").0);
                }
            }
        }
        drawn
    }

    /// A recording that is held answers with the rectangles it worked out
    /// once: missing the target it is passed over whole, and reaching it each
    /// of its operations is passed over or drawn by its own, moved, grown by
    /// the layers around it and cut by them.
    #[test]
    fn a_recording_that_is_held_answers_with_the_rectangles_it_worked_out_once() {
        let square = |picture: &mut Picture, x: f64| {
            picture.fill(&Rect::new(x, 0.0, x + 10.0, 10.0), colour("#ffffff"), Affine::IDENTITY);
        };
        let mut recording = Picture::new();
        square(&mut recording, 0.0);
        square(&mut recording, 100.0);
        let worked_out: *const Ink = recording.ink();

        let mut picture = Picture::new();
        square(&mut picture, 5.0);
        picture.append(&recording, Affine::translate((500.0, 0.0)));
        picture.append(&recording, Affine::translate((-100.0, 0.0)));
        picture.append(&recording, Affine::scale(0.1));
        let within = Rect::new(0.0, 0.0, 50.0, 50.0);
        // The first square; none of the recording to the right; the second
        // square of the one to the left; both of the small one.
        assert_eq!(shown(&picture, within), [0, 4, 5, 6]);
        let mut reading = picture.read();
        while let Some(item) = reading.step() {
            assert!(matches!(item, Item::Op(_)) || matches!(item, Item::Held(held) if std::ptr::eq(held.recording.ink(), worked_out)));
        }

        // Held itself, it answers for what it holds.
        let mut around = Picture::new();
        around.push(Layer {
            clip: Some(Rect::new(0.0, 0.0, 20.0, 50.0).to_path(0.1)),
            filter: Some(Filter::Blur { sigma: 1.0 }),
            ..Layer::default()
        });
        around.append(&picture, Affine::translate((55.0, 0.0)));
        around.append(&picture, Affine::translate((-13.0, 0.0)));
        around.pop();
        around.append(&picture, Affine::translate((-300.0, 0.0)));
        // The blur carries eight units, so the layer reaches 28 across. The
        // first lies wholly past that; of the second, the square across the
        // left edge, the one that ends three units short of it and the
        // small one that ends two short reach in, and the small one that
        // ends twelve short does not; the last lies wholly to either side.
        assert_eq!(shown(&around, within), [0, 8, 12, 14, 15]);

        // Turned a quarter, the squares of what is held lie down the page and
        // are told apart all the same, for nothing in it has a filter.
        let mut turned = Picture::new();
        turned.append(&picture, Affine::rotate(std::f64::consts::FRAC_PI_2) * Affine::translate((-120.0, -30.0)));
        turned.append(&recording, Affine::translate((40.0, -60.0)) * Affine::rotate(std::f64::consts::FRAC_PI_2));
        assert_eq!(shown(&turned, within), [8]);
    }

    /// What is held turned answers no smaller than its ink, and what of it
    /// is within a blur is drawn: a blur works along the target's axes, past
    /// what it carries along the recording's own.
    #[test]
    fn a_blur_that_is_held_turned_is_told_as_far_as_it_carries_ink_there() {
        let mut inner = Picture::new();
        inner.push(Layer { filter: Some(Filter::Blur { sigma: 4.0 }), ..Layer::default() });
        inner.fill(&Rect::new(0.0, 0.0, 10.0, 10.0), colour("#ffffff"), Affine::IDENTITY);
        inner.pop();
        let turn = Affine::translate((60.0, 40.0)) * Affine::rotate(std::f64::consts::FRAC_PI_4);
        let mut picture = Picture::new();
        picture.append(&inner, turn);
        let exact = written_out(&picture).ink_bounds();
        assert_eq!(picture.ink().reach(0), exact);
        assert_eq!(picture.ink_bounds(), exact);

        // Beside it a square that lies apart from what is drawn is told so.
        inner.fill(&Rect::new(200.0, 0.0, 210.0, 10.0), colour("#ffffff"), Affine::IDENTITY);
        let mut picture = Picture::new();
        picture.append(&inner, turn);
        let corner = exact.unwrap();
        let within = Rect::new(corner.x0, corner.y0, corner.x0 + 1.0, corner.y0 + 1.0);
        assert_eq!(shown(&picture, within), [0, 1, 2]);
    }
}
