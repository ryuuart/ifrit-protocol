//! A picture that holds another by reference held to one that has it copied
//! in, operation by operation.

use std::borrow::Cow;
use std::collections::HashMap;

use kurbo::{Affine, BezPath, Cap, Circle, Rect, Shape, Stroke};
use peniko::{BlendMode, Compose, Extend, Fill, ImageQuality, Mix};
use sigil_core::{Color, Part};

use crate::recording::{DEEPEST, Item};
use crate::test_fonts::{fonts, run};
use crate::{Filter, Font, Image, Instances, Layer, Op, Paint, Picture, cpu};

pub(crate) const WIDTH: f64 = 90.0;
pub(crate) const HEIGHT: f64 = 70.0;
pub(crate) const SURFACES: [&str; 3] = ["glow", "grain", "marble"];

/// Numbers that are the same at every run.
struct Dice(u64);

impl Dice {
    fn below(&mut self, sides: u64) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 >> 11) % sides
    }

    fn between(&mut self, low: f64, high: f64) -> f64 {
        low + (high - low) * (self.below(1 << 20) as f64 / f64::from(1 << 20))
    }

    fn color(&mut self) -> Color {
        let mut channel = || self.between(0.0, 1.0) as f32;
        let [red, green, blue] = [channel(), channel(), channel()];
        Color::rgba(red, green, blue, [1.0, 1.0, 0.6][self.below(3) as usize])
    }

    /// Where a recording is held: moved, turned, scaled, mirrored, skewed or
    /// left where it is, and now and then flattened to a line or a point.
    fn placing(&mut self) -> Affine {
        let moved = Affine::translate((self.between(-40.0, 40.0), self.between(-30.0, 30.0)));
        match self.below(9) {
            0 => Affine::IDENTITY,
            1 => moved * Affine::rotate(self.between(-3.0, 3.0)),
            2 => moved * Affine::scale(self.between(0.4, 1.6)),
            3 => moved * Affine::scale_non_uniform(-self.between(0.5, 1.5), self.between(0.5, 1.5)),
            4 => moved * Affine::skew(self.between(-0.6, 0.6), self.between(-0.3, 0.3)),
            5 if self.below(3) == 0 => moved * Affine::scale_non_uniform(1.0, 0.0),
            6 if self.below(3) == 0 => Affine::scale(0.0),
            _ => moved,
        }
    }

    fn rect(&mut self) -> Rect {
        let (x, y) = (self.between(-20.0, 80.0), self.between(-20.0, 60.0));
        Rect::new(x, y, x + self.between(1.0, 30.0), y + self.between(1.0, 25.0))
    }

    fn outline(&mut self) -> BezPath {
        let rect = self.rect();
        if self.below(2) == 0 { rect.to_path(0.1) } else { Circle::new(rect.center(), rect.height() / 2.0).to_path(0.1) }
    }

    fn surface(&mut self) -> String {
        SURFACES[self.below(SURFACES.len() as u64) as usize].to_owned()
    }
}

/// One thing recorded, or a picture of its own appended.
#[allow(clippy::large_enum_variant)]
enum Step {
    Op(Op),
    Push(Layer),
    Pop,
    Append(Vec<Step>, Affine),
}

struct Maker {
    dice: Dice,
    font: Font,
    image: Image,
    surfaces: bool,
}

impl Maker {
    fn paint(&mut self) -> Paint {
        match self.dice.below(6) {
            0 | 1 => peniko::Gradient::new_linear((0.0, 0.0), (30.0, 20.0))
                .with_stops([self.dice.color().into(), self.dice.color().into()] as [peniko::Color; 2])
                .into(),
            // Carried on and not repeated, which a transform that is all but
            // flat cannot be.
            2 => Paint::Image { image: self.image.clone(), extend: Extend::Pad, quality: ImageQuality::Medium },
            3 if self.surfaces => Paint::Surface { name: self.dice.surface(), width: 30.0, height: 20.0 },
            _ => self.dice.color().into(),
        }
    }

    fn op(&mut self) -> Op {
        let transform = if self.dice.below(2) == 0 { Affine::IDENTITY } else { self.dice.placing() };
        match self.dice.below(9) {
            0 | 1 => Op::Fill {
                shape: self.dice.outline(),
                rule: if self.dice.below(4) == 0 { Fill::EvenOdd } else { Fill::NonZero },
                paint: self.paint(),
                paint_transform: Affine::IDENTITY,
                transform,
            },
            2 => Op::Stroke {
                shape: self.dice.outline(),
                stroke: Stroke::new(self.dice.between(0.5, 5.0)).with_caps(Cap::Square),
                paint: self.paint(),
                paint_transform: Affine::IDENTITY,
                transform,
            },
            3 | 4 => {
                let mut run = run(&self.font, self.dice.between(6.0, 30.0) as f32, transform, None);
                run.paint = self.paint();
                Op::Glyphs(run)
            }
            5 => Op::BlurredRect {
                rect: self.dice.rect(),
                radius: 2.0,
                sigma: self.dice.between(0.5, 4.0),
                color: self.dice.color(),
                within: (self.dice.below(2) == 0).then(|| self.dice.outline()),
                inverted: false,
                transform,
            },
            6 => Op::Image {
                image: self.image.clone(),
                source: None,
                quality: ImageQuality::Medium,
                transform: transform * Affine::scale(4.0),
                opacity: 0.8,
            },
            7 if self.surfaces => Op::Surface {
                name: self.dice.surface(),
                width: 30.0,
                height: 20.0,
                transform: if self.dice.below(2) == 0 { Affine::translate((3.0, 7.0)) } else { transform },
                opacity: [1.0, 0.5][self.dice.below(2) as usize],
            },
            _ => {
                // The mark holds a picture appended to it.
                let mut dot = Picture::new();
                dot.fill(&Rect::new(-2.0, -2.0, 2.0, 2.0), self.dice.color(), Affine::IDENTITY);
                let mut mark = Picture::new();
                mark.append(&dot, Affine::translate((1.0, 0.0)));
                mark.append(&dot, Affine::rotate(0.4));
                let places = (0..self.dice.below(6)).map(|_| self.dice.placing()).collect();
                Op::Instances(Instances::new(&mark, places, None, None, transform).unwrap())
            }
        }
    }

    fn layer(&mut self) -> Layer {
        let blend = match self.dice.below(8) {
            0 => BlendMode::new(Mix::Multiply, Compose::SrcOver),
            1 => BlendMode::new(Mix::Normal, Compose::DestOut),
            2 => BlendMode::new(Mix::Normal, Compose::SrcIn),
            _ => BlendMode::default(),
        };
        Layer {
            clip: (self.dice.below(2) == 0).then(|| self.dice.outline()),
            transform: if self.dice.below(2) == 0 { Affine::IDENTITY } else { self.dice.placing() },
            opacity: [1.0, 0.5][self.dice.below(2) as usize],
            filter: match self.dice.below(6) {
                0 => Some(Filter::Blur { sigma: self.dice.between(0.5, 3.0) as f32 }),
                1 => Some(Filter::DropShadow { dx: 4.0, dy: -3.0, sigma: 1.5, color: self.dice.color() }),
                _ => None,
            },
            blend,
            ..Layer::default()
        }
    }

    /// Steps that hold pictures as deep as `depth`, some of whose layers are
    /// left open.
    fn steps(&mut self, depth: usize) -> Vec<Step> {
        (0..1 + self.dice.below(5))
            .map(|_| match self.dice.below(8) {
                0 => Step::Push(self.layer()),
                1 => Step::Pop,
                2..=5 if depth > 0 => Step::Append(self.steps(depth - 1), self.dice.placing()),
                _ => Step::Op(self.op()),
            })
            .collect()
    }
}

/// The steps recorded, each picture among them appended.
fn shared(steps: &[Step]) -> Picture {
    let mut picture = Picture::new();
    for step in steps {
        match step {
            Step::Op(op) => picture.record(op.clone()),
            Step::Push(layer) => picture.push(layer.clone()),
            Step::Pop => picture.pop(),
            Step::Append(steps, transform) => picture.append(&shared(steps), *transform),
        }
    }
    picture
}

/// The steps recorded, every operation of each picture among them copied
/// under its transform and the layers it leaves open closed after them.
fn copied(steps: &[Step]) -> Picture {
    let mut picture = Picture::new();
    for step in steps {
        match step {
            Step::Op(op) => picture.record(op.clone()),
            Step::Push(layer) => picture.push(layer.clone()),
            Step::Pop => picture.pop(),
            Step::Append(steps, transform) => {
                let inner: Vec<Op> = copied(steps).ops().map(Cow::into_owned).collect();
                let mut open = 0_usize;
                for op in inner {
                    match op {
                        Op::Push(_) => open += 1,
                        Op::Pop => open -= 1,
                        _ => {}
                    }
                    picture.record(op.under(*transform));
                }
                (0..open).for_each(|_| picture.pop());
            }
        }
    }
    picture
}

/// Holds an executor to it that a part drawn alone has the pixels it has in
/// the whole, wherever it begins: every one but on an edge, which the rounding
/// of where it lies may turn by a little. `render` draws a picture of this
/// module's size, or a part of it, at 3 pixels a unit.
pub(crate) fn assert_parts_are_of_the_whole(surfaces: bool, mut render: impl FnMut(&Picture, Option<Part>) -> Image) {
    let mut off = |picture: &Picture| {
        let whole = render(picture, None);
        let mut off = Vec::new();
        for (left, top, width, height) in [(128, 0, 90, 210), (37, 21, 100, 61), (150, 131, 120, 79)] {
            let part = Part { left, top, width, height, whole: (270, 210) };
            let row = |y: u32| (left..left + width).flat_map({ let whole = &whole; move |x| whole.pixel(x, y) });
            let cut = Image::from_rgba8(width, height, (top..top + height).flat_map(row).collect()).unwrap();
            let comparison = crate::compare(&cut, &render(picture, Some(part))).unwrap();
            if !comparison.within(2, 0) {
                off.push(format!("{part:?}: {comparison:?}"));
            }
        }
        off
    };
    let mut soft = Picture::new();
    for sigma in [0.5, 3.0, 12.0] {
        soft.push(Layer { filter: Some(crate::Filter::Blur { sigma }), ..Layer::default() });
        soft.fill(&Circle::new((20.0 + 4.0 * f64::from(sigma), 33.0), 14.0), Color::rgba(0.2, 0.6, 0.9, 0.8), Affine::IDENTITY);
        soft.pop();
    }
    assert_eq!(off(&soft), Vec::<String>::new());
    let made: Vec<String> = pairs(surfaces).iter().flat_map(|(picture, _)| off(picture)).collect();
    assert!(made.is_empty(), "{} of 450 are off:\n{}", made.len(), made.join("\n"));
}

/// Pictures built twice from the same random steps: holding the pictures
/// among them, and with each copied in.
pub(crate) fn pairs(surfaces: bool) -> Vec<(Picture, Picture)> {
    let pixels = (0..6 * 6_u8).flat_map(|index| [index * 7, 255 - index * 7, 128, 200]).collect();
    let mut maker = Maker {
        dice: Dice(0x9e37_79b9_7f4a_7c15),
        font: fonts().remove(0).1,
        image: Image::from_rgba8(6, 6, pixels).unwrap(),
        surfaces,
    };
    (0..150)
        .map(|round| {
            let steps = maker.steps(round % 6);
            (shared(&steps), copied(&steps))
        })
        .collect()
}

/// Everything a picture answers but its pixels.
fn answers(picture: &Picture) -> String {
    let mut whole: Vec<_> = [1.0, 2.0, 0.75].map(|scale| picture.surfaces_on_whole_pixels(scale)).into_iter().flatten().collect();
    whole.sort();
    format!(
        "{}\n{:?}\n{:?} {whole:?}\n{:?}\n{}",
        picture.transcript(),
        picture.ink_bounds(),
        picture.surfaces(),
        [1.0, 1.7].map(|scale| picture.alone(scale)),
        picture.len(),
    )
}

#[track_caller]
fn assert_same(held: &Picture, flat: &Picture) {
    for (one, other) in [(held, flat), (flat, held)] {
        assert!(one == other, "{}\nis not\n{}", one.transcript(), other.transcript());
    }
    assert_eq!(answers(held), answers(flat));
}

#[test]
fn a_picture_that_holds_another_answers_as_one_it_is_copied_into() {
    let (mut held, mut alone, mut told) = (0, 0, 0);
    for (picture, flat) in pairs(true).into_iter().chain(pairs(false)) {
        assert_same(&picture, &flat);
        assert!(picture.ops().map(Cow::into_owned).eq(flat.ops().map(Cow::into_owned)));
        assert_eq!(picture.len(), picture.ops().count());
        held += usize::from(picture.ops().any(|op| matches!(op, Cow::Owned(_))));
        alone += usize::from(picture.alone(1.0).is_some());
        told += usize::from(picture.surfaces_on_whole_pixels(1.0).is_empty() && !picture.surfaces().is_empty());

        // Another by its last operation, or by one more, is not equal.
        let mut ops: Vec<Op> = flat.ops().map(Cow::into_owned).collect();
        if let Some(op) = ops.iter_mut().rev().find(|op| !matches!(op, Op::Pop)) {
            *op = op.at(op.transform() * Affine::translate((0.5, 0.0)));
            let singular = op.transform().determinant() == 0.0;
            let mut other = Picture::new();
            ops.into_iter().for_each(|op| other.record(op));
            assert!(singular || picture != other && other != picture);
        }
        let mut more = picture.clone();
        more.fill(&Rect::new(0.0, 0.0, 1.0, 1.0), Color::WHITE, Affine::IDENTITY);
        assert!(more != picture && picture == flat);
    }
    assert!(held > 100 && alone > 50 && told > 10, "{held} {alone} {told}");
}

#[test]
fn a_picture_that_holds_another_has_the_pixels_of_one_it_is_copied_into() {
    let options = cpu::Options { precision: cpu::Precision::Reference, ..cpu::Options::default() };
    let mut inked = 0;
    for (picture, flat) in pairs(false) {
        let render = |picture: &Picture| cpu::render(picture, WIDTH, HEIGHT, &options).unwrap();
        let (drawn, expected) = (render(&picture), render(&flat));
        assert!(drawn == expected, "{}", flat.transcript());
        inked += usize::from(drawn.rgba8().iter().any(|channel| *channel != 0));
    }
    assert!(inked > 100, "{inked}");
}

#[test]
fn what_changes_a_picture_that_holds_another_changes_it_as_one_it_is_copied_into() {
    let traded = HashMap::from([
        ("glow".to_owned(), "grain".to_owned()),
        ("grain".to_owned(), "glow".to_owned()),
        ("nothing".to_owned(), "something".to_owned()),
    ]);
    let laid = Affine::translate((7.0, 3.0)) * Affine::rotate(0.2);
    let mut part = Picture::new();
    part.push_clip(&Rect::new(0.0, 0.0, 9.0, 9.0), Affine::rotate(0.1));
    part.fill(&Rect::new(0.0, 0.0, 10.0, 10.0), Color::WHITE, Affine::scale(1.1));
    for (picture, flat) in pairs(true) {
        // Asked first, so that what was worked out is there to go stale.
        let before = answers(&picture);
        let kept = picture.clone();
        let change = |change: &dyn Fn(&mut Picture)| {
            let (mut picture, mut flat) = (picture.clone(), flat.clone());
            change(&mut picture);
            change(&mut flat);
            assert_same(&picture, &flat);
        };
        change(&|picture| picture.rename_surfaces(&traded));
        for first in [0, flat.len() / 3, flat.len().saturating_sub(2), flat.len(), flat.len() + 4] {
            change(&|picture| picture.lay_paints(first, laid));
        }
        change(&|picture| *picture = picture.with_surfaces(|name| (name == "glow").then_some(&part)));
        change(&|picture| *picture = picture.with_surfaces(|_| None));
        assert_eq!(answers(&kept), before);
        assert_same(&kept, &flat);
    }
}

#[test]
fn drawing_into_a_picture_that_was_appended_leaves_what_was_appended() {
    let square = |x: f64| Rect::new(x, 0.0, x + 10.0, 10.0);
    let mut part = Picture::new();
    part.fill(&square(0.0), Color::WHITE, Affine::IDENTITY);
    let mut page = Picture::new();
    page.append(&part, Affine::translate((5.0, 5.0)));
    let (asked, copy) = (answers(&page), page.clone());

    part.fill(&square(40.0), Color::WHITE, Affine::IDENTITY);
    assert_eq!((part.len(), page.len()), (2, 1));
    assert_eq!(part.ink_bounds(), Some(Rect::new(0.0, 0.0, 50.0, 10.0)));
    assert_eq!(answers(&page), asked);

    // Nor does drawing into the page reach the part, or a copy of the page.
    page.append(&part, Affine::IDENTITY);
    page.fill(&square(90.0), Color::WHITE, Affine::IDENTITY);
    assert_eq!((part.len(), page.len(), copy.len()), (2, 4, 1));
    assert_eq!(answers(&copy), asked);
}

#[test]
fn renaming_and_laying_in_one_picture_do_not_reach_another_that_holds_the_same() {
    let mut part = Picture::new();
    part.surface("glow", 10.0, 10.0, Affine::IDENTITY, 1.0);
    let paint = peniko::Gradient::new_linear((0.0, 0.0), (9.0, 0.0)).with_stops([peniko::Color::BLACK, peniko::Color::WHITE]);
    part.fill(&Rect::new(0.0, 0.0, 9.0, 9.0), paint, Affine::IDENTITY);
    let mut middle = Picture::new();
    middle.append(&part, Affine::translate((1.0, 0.0)));
    let page = |middle: &Picture| {
        let mut page = Picture::new();
        page.append(middle, Affine::translate((0.0, 2.0)));
        page
    };
    let (mut one, other) = (page(&middle), page(&middle));
    assert_eq!(one.surfaces(), ["glow"]);
    one.rename_surfaces(&HashMap::from([("glow".to_owned(), "grain".to_owned())]));
    one.lay_paints(0, Affine::translate((3.0, 3.0)));
    assert_eq!(one.surfaces(), ["grain"]);
    for untouched in [&other, &middle, &part] {
        assert_eq!(untouched.surfaces(), ["glow"]);
        let laid = |op: Cow<'_, Op>| matches!(&*op, Op::Fill { paint_transform, .. } if *paint_transform != Affine::IDENTITY);
        assert!(!untouched.ops().any(laid) && one.ops().any(laid));
    }
}

#[test]
fn layers_left_open_are_closed_where_what_was_appended_ends() {
    let mut inner = Picture::new();
    inner.push_clip(&Rect::new(0.0, 0.0, 4.0, 4.0), Affine::IDENTITY);
    inner.push(Layer { opacity: 0.5, ..Layer::default() });
    let mut middle = Picture::new();
    middle.push(Layer::default());
    middle.append(&inner, Affine::IDENTITY);
    let mut page = Picture::new();
    page.append(&middle, Affine::IDENTITY);
    page.fill(&Rect::new(0.0, 0.0, 1.0, 1.0), Color::WHITE, Affine::IDENTITY);
    assert_eq!(
        page.transcript(),
        "layer\n  layer clip rect (0, 0, 4, 4)\n    layer opacity 0.5\n    end\n  end\nend\nfill rect (0, 0, 1, 1) #ffffff\n"
    );
    assert_eq!(page.len(), 7);
}

/// A run of glyphs holds its font by count, so how many hold it says how many
/// copies of the runs there are.
#[test]
fn appending_a_recording_copies_no_operation_however_many_it_holds() {
    let font = fonts().remove(0).1;
    let mut recording = Picture::new();
    for index in 0..10_000 {
        recording.glyphs(run(&font, 12.0, Affine::translate((f64::from(index), 0.0)), None));
    }
    let held = font.data.strong_count();
    assert!(held > 10_000);
    let mut frame = Picture::new();
    for step in 0..20 {
        frame.append(&recording, Affine::translate((0.0, f64::from(step))));
    }
    let mut around = Picture::new();
    around.append(&frame, Affine::scale(0.5));
    let copy = around.clone();
    assert_eq!((copy.len(), font.data.strong_count()), (200_000, held));
    // Nor does asking a frame that holds it what it is.
    assert!(copy == around && copy.surfaces().is_empty() && copy.alone(1.0).is_some());
    assert_eq!(font.data.strong_count(), held);
    drop((frame, around, copy));
    assert_eq!(font.data.strong_count(), held);
}

/// How many recordings deep the deepest operation stands.
fn deepest(picture: &Picture) -> usize {
    let mut reading = picture.read();
    let mut depth = 0;
    while reading.next().is_some() {
        depth = depth.max(reading.outwards().count());
    }
    depth
}

/// Each frame draws the one before it and something over it, as a drawing
/// that leaves a trail does.
#[test]
fn a_picture_that_holds_the_one_before_it_thousands_of_times_over_is_held_no_deeper_than_dozens() {
    let square = Rect::new(0.0, 0.0, 3.0, 3.0);
    let step = Affine::translate((0.1, 0.3)) * Affine::rotate(0.01);
    let (mut last, mut flat) = (Picture::new(), Vec::<Op>::new());
    for frame in 0..3_000 {
        let mut next = Picture::new();
        next.fill(&square, Color::WHITE, Affine::translate((f64::from(frame), 0.0)));
        next.append(&last, step);
        flat.push(next.ops().next().unwrap().into_owned());
        last = next;
        assert!(frame % 500 != 0 || deepest(&last) <= DEEPEST);
    }
    assert!(deepest(&last) <= DEEPEST && last.len() == 3_000);
    // The last recorded is drawn first, and the first under every step since.
    let mut copied = Picture::new();
    for (steps, op) in flat.iter().rev().enumerate() {
        copied.record(op.at((0..steps).fold(op.transform(), |placed, _| step * placed)));
    }
    assert_same(&last, &copied);

    // What a deep one is written out to is shared by everything it is
    // appended to, and is written anew once it is drawn into.
    let mut deep = Picture::new();
    deep.surface("glow", 1.0, 1.0, Affine::IDENTITY, 1.0);
    for _ in 0..DEEPEST {
        let mut around = Picture::new();
        around.append(&deep, step);
        deep = around;
    }
    let page = |deep: &Picture| {
        let mut page = Picture::new();
        page.append(deep, step);
        page
    };
    let (before, again) = (page(&deep), page(&deep));
    let held = |page: &Picture| match page.read().step() {
        Some(Item::Held(held)) => std::sync::Arc::as_ptr(&held.recording),
        _ => panic!("a page holds what was appended to it"),
    };
    assert_eq!((deepest(&deep), deepest(&before)), (DEEPEST, 1));
    assert_eq!(held(&before), held(&again));
    deep.rename_surfaces(&HashMap::from([("glow".to_owned(), "grain".to_owned())]));
    assert_eq!((before.surfaces(), page(&deep).surfaces()), (vec!["glow".to_owned()], vec!["grain".to_owned()]));
    let paint = peniko::Gradient::new_linear((0.0, 0.0), (9.0, 0.0)).with_stops([peniko::Color::BLACK, peniko::Color::WHITE]);
    deep.fill(&square, paint, Affine::IDENTITY);
    assert_eq!(page(&deep).len(), 2);
    let plain = page(&deep);
    deep.lay_paints(0, Affine::translate((3.0, 3.0)));
    assert!(page(&deep) != plain && page(&deep).ops().last() != plain.ops().last());
}

/// Whatever is recorded at each level, layers left open among it, a picture
/// deeper than one is held is what it is written out in place.
#[test]
fn a_picture_deeper_than_one_is_held_answers_and_shows_as_one_it_is_copied_into() {
    let mut maker = Maker {
        dice: Dice(0x2545_f491_4f6c_dd1d),
        font: fonts().remove(0).1,
        image: Image::from_rgba8(1, 1, vec![9, 90, 200, 255]).unwrap(),
        surfaces: false,
    };
    let mut steps = Vec::new();
    for level in 0..3 * DEEPEST {
        let turn = Affine::rotate_about(maker.dice.between(-0.2, 0.2), (45.0, 35.0));
        let moved = Affine::translate((maker.dice.between(-3.0, 3.0), maker.dice.between(-3.0, 3.0)));
        let mut around = vec![Step::Op(maker.op())];
        if level % 40 == 7 {
            around.push(Step::Push(maker.layer()));
        }
        around.push(Step::Append(steps, moved * turn));
        around.push(Step::Op(maker.op()));
        if level % 80 == 7 {
            around.push(Step::Pop);
        }
        steps = around;
    }
    let (held, flat) = (shared(&steps), copied(&steps));
    assert!(held.len() > 6 * DEEPEST && deepest(&held) <= DEEPEST);
    assert_same(&held, &flat);
    let render = |picture: &Picture| cpu::render(picture, WIDTH, HEIGHT, &cpu::Options::default()).unwrap();
    let drawn = render(&held);
    assert!(drawn == render(&flat) && drawn.rgba8().iter().any(|channel| *channel != 0));
}

/// One that holds the one before it twice stands for more operations than
/// there is room for, and is never written out.
#[test]
fn a_picture_that_repeats_what_it_holds_past_any_number_is_not_written_out() {
    let double = || {
        let mut picture = Picture::new();
        picture.fill(&Rect::new(0.0, 0.0, 3.0, 3.0), Color::WHITE, Affine::IDENTITY);
        for _ in 0..2_000 {
            let mut twice = Picture::new();
            twice.append(&picture, Affine::IDENTITY);
            twice.append(&picture, Affine::translate((0.5, 0.0)));
            picture = twice;
        }
        assert!(picture.len() == usize::MAX && !picture.contents().filtered && picture.ink().whole().is_some());
    };
    std::thread::Builder::new().stack_size(512 << 10).spawn(double).unwrap().join().unwrap();
}

/// Read, compared, drawn and let go on a stack too small for a call inside a
/// call at every recording.
#[test]
fn a_recording_held_in_another_thousands_deep_is_read_and_let_go() {
    let deep = || {
        let square = Rect::new(0.0, 0.0, 3.0, 3.0);
        let make = || {
            let mut picture = Picture::new();
            picture.surface("glow", 1.0, 1.0, Affine::IDENTITY, 1.0);
            for level in 0..5_000 {
                let mut around = Picture::new();
                if level % 2_000 == 0 {
                    around.push(Layer { opacity: 0.9, ..Layer::default() });
                }
                around.fill(&square, Color::WHITE, Affine::IDENTITY);
                around.append(&picture, Affine::translate((0.01, 0.01)));
                picture = around;
            }
            picture
        };
        let (mut one, other) = (make(), make());
        assert!(one == other);
        assert_eq!(one.len(), 5_007);
        assert_eq!(one.transcript().lines().count(), 5_007);
        assert!(one.ink_bounds().is_some() && one.surfaces() == ["glow"] && !one.contents().filtered);
        one.rename_surfaces(&HashMap::from([("glow".to_owned(), "grain".to_owned())]));
        one.lay_paints(0, Affine::IDENTITY);
        assert_eq!(one.surfaces(), ["grain"]);
        assert!(one != other && other.surfaces() == ["glow"]);
        let nothing = Picture::new();
        let plain = one.with_surfaces(|_| Some(&nothing));
        assert_eq!(plain.len(), 5_006);
        let mut within = plain.read_within(Rect::new(0.0, 0.0, 2.0, 2.0));
        let mut drawn = 0;
        while let Some(item) = within.shown() {
            match item {
                crate::recording::Item::Held(held) => within.enter(held),
                crate::recording::Item::Op(_) => drawn += 1,
            }
        }
        assert!((200..5_000).contains(&drawn), "{drawn}");
        cpu::render(&plain, 60.0, 60.0, &cpu::Options { precision: cpu::Precision::Reference, ..Default::default() }).unwrap();
    };
    std::thread::Builder::new().stack_size(512 << 10).spawn(deep).unwrap().join().unwrap();
}
