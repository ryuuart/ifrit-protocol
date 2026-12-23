use kurbo::{BezPath, Point, Rect, Shape, Vec2};

/// The path SVG writes so.
pub(crate) fn svg(data: &str) -> BezPath {
    BezPath::from_svg(data).unwrap()
}

pub(crate) fn square(x: f64, y: f64, side: f64) -> BezPath {
    Rect::new(x, y, x + side, y + side).to_path(0.0)
}

pub(crate) fn ellipse(x: f64, y: f64, radius: f64) -> BezPath {
    let unit = sigil_picture::ellipse(Point::new(0.0, 0.0), Vec2::new(100.0, 100.0));
    kurbo::Affine::translate((x, y)) * kurbo::Affine::scale(radius / 100.0) * unit
}

#[track_caller]
pub(crate) fn near(found: f64, expected: f64, within: f64) {
    assert!((found - expected).abs() <= within, "{found} is not within {within} of {expected}");
}

/// Numbers that look like chance and are the same every run.
pub(crate) struct Scatter(pub u64);

impl Scatter {
    pub fn next(&mut self) -> f64 {
        self.0 = self.0.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1_442_695_040_888_963_407);
        // Whole numbers among them, so that edges and corners meet exactly.
        let number = (self.0 >> 40) % 10_000;
        if self.0 >> 63 == 0 { (number / 1000) as f64 * 10.0 } else { number as f64 / 100.0 }
    }
}
