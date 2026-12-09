use crate::fonts::FaceMetrics;
use crate::style::Style;
use crate::testing::{self, EM};

#[test]
fn a_face_measures_what_its_tables_state_at_the_size() {
    // Sans states an ascent of 800 and a descent of 200 to its em of 1000,
    // with no leading, an x-height of 500 and a cap height of 700.
    let mut fonts = testing::fonts();
    let sans = fonts.face(&Style::default().shaping).unwrap();
    let metrics = FaceMetrics::of(&sans, 32.0);
    let measured = [
        metrics.ascent,
        metrics.descent,
        metrics.leading,
        metrics.x_height,
        metrics.cap_height,
    ];
    let stated = [800.0, 200.0, 0.0, 500.0, 700.0].map(|units| units * (32.0 / EM));
    assert_eq!(measured, stated);
    assert_eq!(metrics.line_height(), 32.0);
    // Sans gives its underline and strike-through no thickness, which is
    // stating none.
    assert_eq!((metrics.underline, metrics.strike_through), (None, None));
}

#[test]
fn a_glyph_advances_by_its_ems_across_and_by_the_line_down() {
    // Sans has no vertical advances of its own, so every glyph steps a
    // column by its line, ascent to descent.
    let mut fonts = testing::fonts();
    let sans = fonts.face(&Style::default().shaping).unwrap();
    let letter = sans.glyph('a').unwrap();
    let space = sans.glyph(' ').unwrap();
    assert_eq!(
        (sans.advance_em(letter, false), sans.advance_em(space, false)),
        (0.6, 0.3)
    );
    assert_eq!(
        (sans.advance_em(letter, true), sans.advance_em(space, true)),
        (1.0, 1.0)
    );
}
