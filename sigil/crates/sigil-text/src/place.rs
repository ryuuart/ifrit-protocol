//! Glyphs of a layout put where a caller chooses.
//!
//! A layout says where every glyph rests. An author who moves letters
//! (dropping them in one by one, turning each, running them along a curve)
//! keeps the layout and says where each glyph goes instead.

use std::borrow::Cow;

use sigil_core::{Error, Result};
use sigil_picture::kurbo::Affine;
use sigil_picture::{Glyph, Paint, Picture};
use skrifa::{FontRef, MetadataProvider, Tag};

use crate::Layout;

/// One glyph of a layout and where to draw it.
#[derive(Clone, Debug, PartialEq)]
pub struct Placed {
    pub run: usize,
    pub index: usize,
    /// Where the glyph's origin on the baseline goes, and how the glyph is
    /// turned and scaled about it.
    pub transform: Affine,
    /// The paint to draw it in; `None` keeps the layout's own.
    pub paint: Option<Paint>,
    /// Where on an axis of its face the glyph is drawn, each by the axis's
    /// four-letter tag and its value; the axes not named, and all where none
    /// is, stay where the layout has them. It changes the ink alone: the glyph
    /// and those after it are where they were, however wide the face would set
    /// them there. An axis the face lacks is passed over.
    pub variations: Vec<([u8; 4], f32)>,
}

impl Layout {
    /// Where the layout itself puts a glyph: the placement that draws it
    /// exactly as [`Layout::draw`] does.
    pub fn rest(&self, run: usize, index: usize) -> Option<Placed> {
        let glyph = self.runs.get(run)?.glyphs.glyphs.get(index)?;
        Some(Placed {
            run,
            index,
            transform: Affine::translate((f64::from(glyph.x), f64::from(glyph.y))),
            paint: None,
            variations: Vec::new(),
        })
    }

    /// Records each placed glyph into `picture`, in the order given, under
    /// `transform`. Decorations belong to lines and are not drawn.
    pub fn draw_placed(&self, picture: &mut Picture, placed: &[Placed], transform: Affine) -> Result<()> {
        for place in placed {
            let run = self
                .runs
                .get(place.run)
                .ok_or_else(|| Error::new(format!("the layout has no run {}", place.run)))?;
            let glyph = run
                .glyphs
                .glyphs
                .get(place.index)
                .ok_or_else(|| Error::new(format!("run {} has no glyph {}", place.run, place.index)))?;
            let mut single = run.glyphs.clone();
            single.glyphs = vec![Glyph {
                id: glyph.id,
                x: 0.0,
                y: 0.0,
            }];
            single.transform = transform * place.transform;
            if let Some(paint) = &place.paint {
                single.paint = paint.clone();
            }
            if let Ok(font) = FontRef::from_index(run.glyphs.font.data.as_ref(), run.glyphs.font.index) {
                single.coords = varied(&font, &run.glyphs.coords, &place.variations).into_owned();
            }
            picture.glyphs(single);
        }
        Ok(())
    }
}

/// Where a run of `font` drawn at `coords` on its axes is once those that
/// `variations` name are moved.
pub(crate) fn varied<'run>(font: &FontRef<'_>, coords: &'run [i16], variations: &[([u8; 4], f32)]) -> Cow<'run, [i16]> {
    if variations.is_empty() {
        return Cow::Borrowed(coords);
    }
    let axes = font.axes();
    let stated: Vec<(Tag, f32)> = variations.iter().map(|(tag, value)| (Tag::new(tag), *value)).collect();
    let location = axes.location(&stated);
    let mut moved = coords.to_vec();
    moved.resize(axes.len(), 0);
    for ((axis, own), stands) in axes.iter().zip(&mut moved).zip(location.coords()) {
        if stated.iter().any(|(tag, _)| *tag == axis.tag()) {
            *own = stands.to_bits();
        }
    }
    Cow::Owned(moved)
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::Shape;

    use super::*;
    use crate::{Paragraph, Style};

    fn layout() -> Layout {
        let mut fonts = crate::testing::fonts();
        Paragraph::new(
            "ab",
            Style {
                family: crate::testing::SANS.into(),
                size: 10.0,
                ..Style::default()
            },
        )
        .layout(&mut fonts)
    }

    #[test]
    fn a_glyph_placed_at_rest_is_where_the_layout_draws_it() {
        let layout = layout();
        let rest = layout.rest(0, 1).unwrap();
        assert_eq!(rest.transform.translation().x, 6.0);
        let mut picture = Picture::new();
        layout.draw_placed(&mut picture, &[rest], Affine::translate((100.0, 0.0))).unwrap();
        let transcript = picture.transcript();
        assert!(transcript.starts_with("glyphs 1 size 10 from (0, 0)"), "{transcript}");
        assert!(transcript.contains("at (106, "), "{transcript}");
    }

    #[test]
    fn a_glyph_the_layout_does_not_hold_is_refused_by_name() {
        let layout = layout();
        assert!(layout.rest(0, 2).is_none());
        let missing = Placed {
            run: 0,
            index: 9,
            transform: Affine::IDENTITY,
            paint: None,
            variations: Vec::new(),
        };
        let refused = layout.draw_placed(&mut Picture::new(), &[missing], Affine::IDENTITY);
        assert_eq!(refused.unwrap_err().to_string(), "run 0 has no glyph 9");
    }

    #[test]
    fn a_glyph_is_drawn_elsewhere_on_an_axis_and_nothing_else_moves() {
        // The face has three axes, and its grade thickens a letter whose
        // advance stays.
        let style = Style {
            family: "Sigil Instrument Variable".into(),
            size: 100.0,
            weight: 650.0,
            ..Style::default()
        };
        let layout = Paragraph::new("HHH", style).layout(&mut crate::testing::fonts());
        let at = |variations: &[([u8; 4], f32)]| Placed { variations: variations.to_vec(), ..layout.rest(0, 1).unwrap() };
        // The columns that have any ink.
        let drawn = |middle: Placed| {
            let mut picture = Picture::new();
            let placed = [layout.rest(0, 0).unwrap(), middle, layout.rest(0, 2).unwrap()];
            layout.draw_placed(&mut picture, &placed, Affine::IDENTITY).unwrap();
            let width = layout.width.into();
            let image = sigil_picture::cpu::render(&picture, width, 120.0, &sigil_picture::cpu::Options::default()).unwrap();
            let inked = |x: u32| (0..image.height()).any(|y| image.pixel(x, y)[3] > 127);
            (0..image.width()).filter(|x| inked(*x)).collect::<Vec<u32>>()
        };
        let plain = drawn(at(&[]));
        let (thin, thick) = (drawn(at(&[(*b"GRAD", -100.0)])), drawn(at(&[(*b"GRAD", 150.0)])));
        assert!(thin.len() < plain.len() && plain.len() < thick.len(), "{} {} {}", thin.len(), plain.len(), thick.len());
        // Every other letter is as it was: the first ends at sixty and the last
        // starts at a hundred and fifty.
        let others = |inked: &[u32]| inked.iter().copied().filter(|x| !(60..150).contains(x)).collect::<Vec<_>>();
        assert_eq!((others(&thin), others(&thick)), (others(&plain), others(&plain)));
        // The weight stays where the text has it, and an axis there is none
        // of changes nothing.
        assert_eq!(drawn(at(&[(*b"GRAD", 0.0)])), plain);
        assert_eq!(drawn(at(&[(*b"NONE", 1.0)])), plain);
        assert_eq!(drawn(at(&[(*b"wght", 650.0)])), plain);
        // Its outline is that of the letter so drawn.
        let across = |variations: &[([u8; 4], f32)]| layout.glyph_outline(0, 1, variations).unwrap().bounding_box().width();
        assert!(across(&[(*b"GRAD", -100.0)]) < across(&[]) && across(&[]) < across(&[(*b"GRAD", 150.0)]));
    }
}
