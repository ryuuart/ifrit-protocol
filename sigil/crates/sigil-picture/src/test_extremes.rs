//! Pictures for the tests whose numbers are past what a rasteriser can hold,
//! each with what is to be seen on a target of 100 by 100 all the same.

use kurbo::{Affine, BezPath, Circle, Rect, Shape, Stroke};
use sigil_core::Color;

use crate::test_fonts::{fonts, run};
use crate::{Filter, Image, Layer, Op, Picture};

/// What every picture ends with, so that one whose own part cannot be drawn
/// is seen to be drawn but for that.
const MARK: Rect = Rect::new(2.0, 2.0, 12.0, 12.0);

/// A pixel, and whether it is to be inked.
type Seen = ((u32, u32), bool);

/// A straight edge at `x = 50` drawn as curves that run `far` past the
/// target either way, and closed as far to the right.
fn edge(far: f64) -> BezPath {
    let mut path = BezPath::new();
    path.move_to((50.0, -far));
    path.quad_to((50.0, 0.3 * far), (50.0, far));
    path.curve_to((0.5 * far, far), (far, far), (far, 0.0));
    path.curve_to((far, -0.5 * far), (0.5 * far, -far), (50.0, -far));
    path.close_path();
    path
}

pub(crate) fn extremes() -> Vec<(String, Picture, Vec<Seen>)> {
    let ink = Color::parse("#8bd0bd").unwrap();
    let square = Rect::new(40.0, 40.0, 60.0, 60.0);
    let mut rows = Vec::new();
    let mut row = |name: String, seen: &[Seen], record: &dyn Fn(&mut Picture)| {
        let mut picture = Picture::new();
        record(&mut picture);
        picture.fill(&MARK, Color::BLACK, Affine::IDENTITY);
        let mut seen = seen.to_vec();
        seen.push(((7, 7), true));
        rows.push((name, picture, seen));
    };
    let within = [((48, 50), false), ((52, 50), true), ((90, 90), true)];
    let along = [((40, 50), false), ((48, 50), true), ((52, 50), true), ((60, 50), false)];
    for far in [1e8, 1e11, 1e15, 1e40, 1e160] {
        row(format!("a curve that runs {far} away filled"), &within, &|picture| {
            picture.fill(&edge(far), ink, Affine::IDENTITY);
        });
        row(format!("a curve that runs {far} away as a clip"), &within, &|picture| {
            picture.push_clip(&edge(far), Affine::IDENTITY);
            picture.fill(&Rect::new(0.0, 0.0, 100.0, 100.0), ink, Affine::IDENTITY);
            picture.pop();
        });
        row(format!("a curve that runs {far} away stroked"), &along, &|picture| {
            picture.stroke(&edge(far), &Stroke::new(10.0), ink, Affine::IDENTITY);
        });
        row(format!("a curve stroked and then enlarged by {far}"), &along, &|picture| {
            let shape = Affine::scale(1.0 / far) * edge(1e3 * far);
            picture.stroke(&shape, &Stroke::new(10.0 / far), ink, Affine::scale(far));
        });
        row(format!("a curve that runs {far} away stroked and then made small"), &along, &|picture| {
            let shape = Affine::scale(far) * edge(1e3);
            picture.stroke(&shape, &Stroke::new(10.0 * far), ink, Affine::scale(1.0 / far));
        });
    }
    for radius in [1e6, 1e12, 1e40, 1e160] {
        row(format!("a circle of radius {radius}"), &[((50, 50), true)], &|picture| {
            picture.fill(&Circle::new((50.0, 50.0), radius), ink, Affine::IDENTITY);
        });
    }
    for far in [f64::NAN, f64::INFINITY] {
        row(format!("a curve to {far}"), &[], &|picture| {
            picture.fill(&edge(far), ink, Affine::IDENTITY);
            picture.stroke(&edge(far), &Stroke::new(3.0), ink, Affine::IDENTITY);
            picture.fill(&Circle::new((50.0, 50.0), far), ink, Affine::IDENTITY);
            picture.fill(&Circle::new((far, 50.0), 1e300), ink, Affine::IDENTITY);
            picture.stroke(&square, &Stroke::new(far), ink, Affine::IDENTITY);
            picture.stroke(&square, &Stroke::new(3.0), ink, Affine::translate((far, 0.0)));
        });
    }
    row("dashes that cannot be laid".to_owned(), &[((50, 40), false)], &|picture| {
        for dash in [[1e-9, 1e-9], [-1.0, -1.0], [3.0, -1.0]] {
            picture.stroke(&square, &Stroke::new(3.0).with_dashes(0.0, dash), ink, Affine::IDENTITY);
        }
    });
    row("round corners and dashes past counting".to_owned(), &[], &|picture| {
        let round = |width: f64| Stroke::new(width).with_caps(kurbo::Cap::Round).with_join(kurbo::Join::Round);
        let long = Rect::new(20.0, 20.0, 80.0, 1e6);
        picture.stroke(&long, &round(1e9).with_dashes(0.0, [70.0, 230.0]), ink, Affine::IDENTITY);
        let mut waves = BezPath::new();
        waves.move_to((20.0, 50.0));
        for index in 0..4000 {
            waves.quad_to((40.0, if index % 2 == 0 { 4e8 } else { -4e8 }), (20.0 + 0.01 * f64::from(index), 50.0));
        }
        picture.fill(&waves, ink, Affine::IDENTITY);
        picture.stroke(&waves, &round(1e9), ink, Affine::IDENTITY);
    });
    row("glyphs of any size".to_owned(), &[], &|picture| {
        for (_, font) in fonts() {
            for size in [0.0, 1e-30, 30.0, 1e6, 1e12, 1e38, f32::INFINITY, f32::NAN] {
                let mut stroked = run(&font, size, Affine::IDENTITY, None);
                picture.glyphs(stroked.clone());
                stroked.stroke = Some(Stroke::new(2.0).with_dashes(0.0, [1e-12, 1e-12]));
                picture.glyphs(stroked);
            }
        }
    });

    let filtered = |picture: &mut Picture, filter: Filter, transform: Affine| {
        picture.push(Layer {
            filter: Some(filter),
            transform,
            ..Layer::default()
        });
        picture.fill(&square, ink, Affine::IDENTITY);
        picture.pop();
    };
    for sigma in [0.0, -4.0, f32::NEG_INFINITY, f32::NAN] {
        let sharp = [((38, 50), false), ((42, 50), true), ((58, 50), true), ((62, 50), false)];
        row(format!("a blur of deviation {sigma}"), &sharp, &|picture| {
            filtered(picture, Filter::Blur { sigma }, Affine::IDENTITY);
        });
    }
    let placed = [
        Affine::scale(1e30),
        Affine::scale(1e-30),
        Affine::new([1e9, 0.0, 0.0, 1e-9, 0.0, 0.0]),
        Affine::scale(f64::NAN),
    ];
    for (index, transform) in placed.into_iter().enumerate() {
        row(format!("filters under transform {index}"), &[], &|picture| {
            for sigma in [0.0, 1.0, f32::INFINITY] {
                filtered(picture, Filter::Blur { sigma }, transform);
            }
        });
    }
    row("a filter infinitely far away".to_owned(), &[], &|picture| {
        filtered(picture, Filter::Blur { sigma: 1.0 }, Affine::translate((f64::INFINITY, 0.0)));
    });
    for (dx, dy) in [(9e3, 0.0), (-2e4, 2e4), (1e6, -1e6), (1e30, 0.0), (f32::NEG_INFINITY, f32::INFINITY)] {
        // The shadow falls far from the target and what casts it does not.
        let cast = [((50, 50), true), ((38, 38), false), ((70, 70), false), ((95, 50), false)];
        row(format!("a shadow ({dx}, {dy}) away"), &cast, &|picture| {
            let shadow = Filter::DropShadow {
                dx,
                dy,
                sigma: 4.0,
                color: Color::BLACK,
            };
            filtered(picture, shadow, Affine::IDENTITY);
        });
    }
    row("blurs wider than any surface inside one another".to_owned(), &[], &|picture| {
        for _ in 0..8 {
            picture.push(Layer {
                filter: Some(Filter::Blur { sigma: 7e4 }),
                ..Layer::default()
            });
        }
        picture.fill(&Circle::new((50.0, 50.0), 30.0), ink, Affine::IDENTITY);
        (0..8).for_each(|_| picture.pop());
    });
    row("everything else far away".to_owned(), &[], &|picture| {
        let image = Image::from_rgba8(2, 2, vec![255; 16]).unwrap();
        for far in [6.6e4, 1e12, 1e300, f64::INFINITY, f64::NAN] {
            picture.image(&image, Affine::translate((far, 0.0)), 1.0);
            picture.image(&image, Affine::scale(far), 0.0);
            picture.fill(&Rect::new(far, far, 2.0 * far, 2.0 * far), ink, Affine::IDENTITY);
            picture.record(Op::BlurredRect {
                rect: Rect::new(far, 200.0, 2.0 * far, 300.0),
                radius: far,
                sigma: 1.0,
                color: ink,
                within: Some(Rect::new(200.0, 200.0, far, 300.0).to_path(0.1)),
                inverted: false,
                transform: Affine::IDENTITY,
            });
        }
    });
    rows
}

/// Which of `seen` an image drawn from a transparent target does not show.
pub(crate) fn unseen(image: &Image, seen: &[Seen]) -> Vec<Seen> {
    seen.iter()
        .filter(|((x, y), inked)| (image.pixel(*x, *y)[3] > 127) != *inked)
        .copied()
        .collect()
}
