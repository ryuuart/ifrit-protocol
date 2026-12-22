use color::{AlphaColor, Srgb};

use crate::{Error, Result};

/// A colour as an author states it: straight (unpremultiplied) sRGB, each
/// channel a float where 0 is none and 1 is full.
///
/// Straight alpha is the stored form because it is what an author types and
/// what an image file holds; an executor premultiplies at the moment it
/// paints.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Color {
    pub r: f32,
    pub g: f32,
    pub b: f32,
    pub a: f32,
}

/// Opaque black: the ink text and strokes are in when nothing says otherwise.
impl Default for Color {
    fn default() -> Self {
        Self::BLACK
    }
}

impl Color {
    pub const TRANSPARENT: Self = Self::rgba(0.0, 0.0, 0.0, 0.0);
    pub const BLACK: Self = Self::rgba(0.0, 0.0, 0.0, 1.0);
    pub const WHITE: Self = Self::rgba(1.0, 1.0, 1.0, 1.0);

    pub const fn rgba(r: f32, g: f32, b: f32, a: f32) -> Self {
        Self { r, g, b, a }
    }

    pub const fn rgb(r: f32, g: f32, b: f32) -> Self {
        Self::rgba(r, g, b, 1.0)
    }

    pub fn rgba8(r: u8, g: u8, b: u8, a: u8) -> Self {
        Self::rgba(
            f32::from(r) / 255.0,
            f32::from(g) / 255.0,
            f32::from(b) / 255.0,
            f32::from(a) / 255.0,
        )
    }

    /// Reads CSS colour text: a name, `#rgb`, `#rrggbb`, `#rrggbbaa`,
    /// `rgb()`, `hsl()`, `oklch()` and the rest of the CSS Color 4 forms.
    ///
    /// Text that is not a colour is an error. A colour outside sRGB is
    /// clamped channel by channel into it.
    pub fn parse(text: &str) -> Result<Self> {
        let parsed = color::parse_color(text.trim())
            .map_err(|problem| Error::new(format!("'{text}' is not a colour: {problem}")))?;
        let [r, g, b, a] = parsed.to_alpha_color::<Srgb>().components;
        Ok(Self::rgba(
            r.clamp(0.0, 1.0),
            g.clamp(0.0, 1.0),
            b.clamp(0.0, 1.0),
            a.clamp(0.0, 1.0),
        ))
    }

    pub fn with_alpha(self, a: f32) -> Self {
        Self { a, ..self }
    }

    /// The colour faded by `opacity`, which multiplies the alpha it has.
    pub fn faded(self, opacity: f32) -> Self {
        Self {
            a: self.a * opacity,
            ..self
        }
    }

    /// Each part of this colour times the same part of `other`.
    pub fn multiplied(self, other: Self) -> Self {
        Self::rgba(self.r * other.r, self.g * other.g, self.b * other.b, self.a * other.a)
    }

    pub fn to_rgba8(self) -> [u8; 4] {
        let byte = |channel: f32| (channel.clamp(0.0, 1.0) * 255.0).round() as u8;
        [byte(self.r), byte(self.g), byte(self.b), byte(self.a)]
    }

    /// Lowercase `#rrggbb`, or `#rrggbbaa` when the colour is not opaque.
    pub fn to_hex(self) -> String {
        let [r, g, b, a] = self.to_rgba8();
        if a == 255 {
            format!("#{r:02x}{g:02x}{b:02x}")
        } else {
            format!("#{r:02x}{g:02x}{b:02x}{a:02x}")
        }
    }
}

impl From<Color> for AlphaColor<Srgb> {
    fn from(value: Color) -> Self {
        AlphaColor::new([value.r, value.g, value.b, value.a])
    }
}

impl From<AlphaColor<Srgb>> for Color {
    fn from(value: AlphaColor<Srgb>) -> Self {
        let [r, g, b, a] = value.components;
        Self::rgba(r, g, b, a)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn css_text_reads_as_straight_srgb() {
        let cases = [
            ("#f5d66e", [245, 214, 110, 255]),
            ("#f5d66e80", [245, 214, 110, 128]),
            ("#fff", [255, 255, 255, 255]),
            ("rebeccapurple", [102, 51, 153, 255]),
            ("rgb(10 20 30 / 50%)", [10, 20, 30, 128]),
            ("  white  ", [255, 255, 255, 255]),
            ("transparent", [0, 0, 0, 0]),
        ];
        for (text, expected) in cases {
            assert_eq!(Color::parse(text).unwrap().to_rgba8(), expected, "{text}");
        }
    }

    #[test]
    fn text_that_is_not_a_colour_is_refused_and_never_black() {
        for text in ["", "blurple", "#12", "rgb(", "12"] {
            let refusal = Color::parse(text).unwrap_err();
            assert!(refusal.message().contains("is not a colour"), "{text}");
        }
    }

    #[test]
    fn hex_round_trips_and_shows_alpha_only_when_it_matters() {
        assert_eq!(Color::parse("#8BD0BD").unwrap().to_hex(), "#8bd0bd");
        assert_eq!(Color::parse("#8bd0bd40").unwrap().to_hex(), "#8bd0bd40");
    }
}
