//! Glyphs of a layout put where a caller chooses.
//!
//! A layout says where every glyph rests. An author who moves letters
//! (dropping them in one by one, turning each, running them along a curve)
//! keeps the layout and says where each glyph goes instead.

use sigil_core::{Error, Result};
use sigil_picture::kurbo::Affine;
use sigil_picture::{Glyph, Paint, Picture};

use crate::over_parley::Layout;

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
            picture.glyphs(single);
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::over_parley::{Fonts, Paragraph, Style};

    fn layout() -> Layout {
        let mut fonts = Fonts::new();
        let names = fonts
            .register(include_bytes!("../../../../assets/fonts/Sans.ttf").to_vec())
            .unwrap();
        fonts.set_default(&names[0]).unwrap();
        Paragraph::new(
            "ab",
            Style {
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
        };
        let refused = layout.draw_placed(&mut Picture::new(), &[missing], Affine::IDENTITY);
        assert_eq!(refused.unwrap_err().to_string(), "run 0 has no glyph 9");
    }
}
