//! A picture drawn alone into a texture that is laid where the picture
//! would have been drawn: whether the texture can stand for the picture,
//! where it has to start, and what drawing the picture costs the device.

use kurbo::Rect;
use peniko::{BlendMode, Mix};

use crate::{Op, Picture};

/// A picture as a texture of its own holds it, at one number of pixels a
/// unit.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Alone {
    /// The pixels its ink covers, counted from its origin and rounded out
    /// to whole ones; empty where it changes none.
    pub covers: Rect,
    /// What the texture's corner is a multiple of each way, in pixels of
    /// the frame it is laid on. A filter works on the pixels of its layer
    /// in groups of four counted from its target's corner, so a picture
    /// that holds one is drawn alone as in the frame only from such a
    /// corner; any other from any pixel.
    pub corner: u32,
    /// What drawing the picture costs the device, in glyphs of text, of
    /// which most of what a picture that holds text costs is made.
    pub cost: f64,
}

/// How many operations cost as much as a glyph wherever they are drawn.
const OPERATIONS: f64 = 4.0;

/// How many pixels along the side of the square it would cover, if the
/// operations shared the picture's pixels equally, cost as much as a glyph
/// for each operation.
const SIDE: f64 = 28.0;

/// The groups of pixels a filter works in.
const GROUP: u32 = 4;

impl Picture {
    /// What the picture drawn alone at `scale` pixels a unit is, or `None`
    /// when a texture of it cannot stand for it, its pixels on the frame's:
    ///
    /// - a layer outside every other, or a mark at many places, blends or
    ///   composites otherwise than normally, so the picture reads what lies beneath it. A layer
    ///   inside another blends only with what that one holds;
    /// - it holds a filter and a layer that mixes its colours with those
    ///   beneath it, which magnifies the little a filter differs by where
    ///   the target's edge cuts it. A layer that composites by coverage
    ///   alone magnifies nothing;
    /// - it shows a surface, whose pixels it does not hold;
    /// - its ink has no bounds.
    pub fn alone(&self, scale: f64) -> Option<Alone> {
        let (mut depth, mut filtered, mut mixed, mut glyphs) = (0_usize, false, false, 0);
        for op in self.ops() {
            match op {
                Op::Push(layer) => {
                    if layer.blend != BlendMode::default() && depth == 0 {
                        return None;
                    }
                    mixed |= layer.blend.mix != Mix::Normal;
                    filtered |= layer.filter.is_some();
                    depth += 1;
                }
                Op::Pop => depth = depth.saturating_sub(1),
                Op::Glyphs(run) => glyphs += run.glyphs.len(),
                Op::Instances(instances) => {
                    if let Some(blend) = instances.blend() {
                        if depth == 0 {
                            return None;
                        }
                        mixed |= blend.mix != Mix::Normal;
                    }
                    let of_one = instances.marks().iter().map(|op| if let Op::Glyphs(run) = op { run.glyphs.len() } else { 0 });
                    glyphs += of_one.sum::<usize>() * instances.len();
                }
                Op::Fill { .. } | Op::Stroke { .. } | Op::BlurredRect { .. } | Op::Image { .. } | Op::Surface { .. } => {}
            }
        }
        if filtered && mixed || !self.surfaces().is_empty() {
            return None;
        }
        let Some(ink) = self.ink_bounds() else {
            return Some(Alone { covers: Rect::ZERO, corner: 1, cost: 0.0 });
        };
        let covers = Rect::new(ink.x0 * scale, ink.y0 * scale, ink.x1 * scale, ink.y1 * scale).expand();
        if !covers.is_finite() {
            return None;
        }
        let operations = self.ops().iter().map(Op::operations).sum::<usize>() as f64;
        Some(Alone {
            covers,
            corner: if filtered { GROUP } else { 1 },
            cost: glyphs as f64 + operations / OPERATIONS + (operations * covers.area()).sqrt() / SIDE,
        })
    }
}

#[cfg(test)]
mod tests {
    use kurbo::Affine;
    use peniko::Compose;
    use sigil_core::Color;

    use super::*;
    use crate::outlines::outline;
    use crate::{Filter, Font, Glyph, GlyphRun, Layer, cpu};

    fn ink() -> Color {
        Color::parse("#c0804080").unwrap()
    }

    #[test]
    fn what_a_picture_costs_grows_with_its_glyphs_its_operations_and_the_pixels_they_cover() {
        let run = |count: u32| GlyphRun {
            font: Font::new(peniko::Blob::from(Vec::new()), 0),
            size: 12.0,
            coords: Vec::new(),
            glyphs: (0..count).map(|id| Glyph { id, x: 0.0, y: 0.0 }).collect(),
            paint: ink().into(),
            paint_transform: Affine::IDENTITY,
            transform: Affine::IDENTITY,
            glyph_transform: None,
            stroke: None,
            antialias: true,
        };
        let square = |side: f64, count: usize| {
            let mut picture = Picture::new();
            for _ in 0..count {
                picture.fill(&Rect::new(0.0, 0.0, side, side), ink(), Affine::IDENTITY);
            }
            picture
        };
        let cost = |picture: &Picture, scale: f64| picture.alone(scale).unwrap().cost;
        assert_eq!(cost(&Picture::new(), 1.0), 0.0);
        assert!(cost(&square(100.0, 2), 1.0) > cost(&square(100.0, 1), 1.0));
        assert!(cost(&square(200.0, 1), 1.0) > cost(&square(100.0, 1), 1.0));
        assert_eq!(cost(&square(100.0, 1), 2.0), cost(&square(200.0, 1), 1.0));
        // Appended, a run counts the glyphs it holds as one recorded there.
        let mut page = square(100.0, 1);
        page.push(Layer { clip: Some(outline(&Rect::new(0.0, 0.0, 50.0, 50.0))), ..Layer::default() });
        let mut inner = Picture::new();
        inner.glyphs(run(7));
        let before = {
            let mut empty = page.clone();
            let mut inner = Picture::new();
            inner.glyphs(run(1));
            empty.append(&inner, Affine::IDENTITY);
            empty.pop();
            cost(&empty, 1.0)
        };
        page.append(&inner, Affine::IDENTITY);
        page.pop();
        assert_eq!(cost(&page, 1.0) - before, 6.0);
    }

    #[test]
    fn a_picture_drawn_alone_covers_whole_pixels_and_starts_on_a_group_of_them_when_it_holds_a_filter() {
        let holding = |filter: Option<Filter>, blend: BlendMode| {
            let mut picture = Picture::new();
            picture.push(Layer { opacity: 0.5, ..Layer::default() });
            picture.push(Layer { filter, ..Layer::default() });
            picture.fill(&Rect::new(0.5, 1.0, 10.0, 10.2), ink(), Affine::IDENTITY);
            picture.pop();
            picture.push(Layer { blend, ..Layer::default() });
            picture.fill(&Rect::new(2.0, 2.0, 4.0, 4.0), ink(), Affine::IDENTITY);
            picture.pop();
            picture.pop();
            picture
        };
        let shadow = Filter::DropShadow { dx: 1.0, dy: 2.0, sigma: 3.0, color: ink() };
        let blur = Filter::Blur { sigma: 2.0 };
        let multiply = BlendMode::new(Mix::Multiply, Compose::SrcOver);
        let alone = |filter, blend| holding(filter, blend).alone(2.0);
        let plain = alone(None, BlendMode::default()).unwrap();
        assert_eq!((plain.covers, plain.corner), (Rect::new(1.0, 2.0, 20.0, 21.0), 1));
        for filter in [blur, shadow] {
            assert_eq!(alone(Some(filter), BlendMode::default()).unwrap().corner, 4);
            assert_eq!(alone(Some(filter), multiply), None, "a filter beside a mix of colours");
            let cut = BlendMode::new(Mix::Normal, Compose::DestOut);
            assert_eq!(alone(Some(filter), cut).unwrap().corner, 4, "a filter beside a cut");
        }
        assert_eq!(alone(None, multiply).unwrap().corner, 1);
    }

    #[test]
    fn a_picture_that_shows_a_surface_or_inks_without_bounds_cannot_be_drawn_alone() {
        let mut showing = Picture::new();
        showing.surface("glow", 10.0, 10.0, Affine::IDENTITY, 1.0);
        assert_eq!(showing.alone(1.0), None);
        let mut boundless = Picture::new();
        boundless.push(Layer::default());
        boundless.push(Layer { blend: BlendMode::new(Mix::Normal, Compose::Copy), ..Layer::default() });
        boundless.pop();
        boundless.pop();
        assert_eq!(boundless.alone(1.0), None);
    }

    #[test]
    fn a_picture_that_blends_with_what_is_beneath_it_cannot_be_drawn_alone() {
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
            ("nothing", Picture::new(), false),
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
            assert_eq!(picture.alone(1.0).is_none(), reads, "{case}");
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
}
