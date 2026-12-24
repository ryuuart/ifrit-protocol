//! Fonts for the tests that hold every kind of picture a font can keep of
//! a glyph, each made by adding the tables of that kind to an instrument
//! font, so that no test needs a machine's own emoji.

use kurbo::Affine;
use sigil_core::Color;

use crate::{Font, Glyph, GlyphRun, Image, Paint};

const SANS: &[u8] = include_bytes!("../../../assets/fonts/Sans.ttf");

/// The glyph each font keeps a picture of, and one it keeps none of.
pub(crate) const PICTURED: u32 = 20;
pub(crate) const PLAIN: u32 = 30;

fn joined(parts: &[&[u8]]) -> Vec<u8> {
    parts.concat()
}

fn short(value: usize) -> [u8; 2] {
    (value as u16).to_be_bytes()
}

fn long(value: usize) -> [u8; 4] {
    (value as u32).to_be_bytes()
}

/// The instrument font with `tables` beside its own, or in place of those
/// of its own they name.
fn with(tables: &[(&[u8; 4], Vec<u8>)]) -> Font {
    made(tables, |_| true)
}

/// The instrument font with no table of this name.
#[cfg(feature = "gpu")]
pub(crate) fn without(tag: &[u8; 4]) -> Font {
    made(&[], |own| own != tag)
}

/// The instrument font holding `tables` and those of its own that `keeps`
/// says stay.
fn made(tables: &[(&[u8; 4], Vec<u8>)], keeps: impl Fn(&[u8; 4]) -> bool) -> Font {
    let read = |at: usize| u32::from_be_bytes(SANS[at..at + 4].try_into().unwrap()) as usize;
    let own = usize::from(u16::from_be_bytes([SANS[4], SANS[5]]));
    let mut all: Vec<([u8; 4], Vec<u8>)> = (0..own)
        .map(|index| 12 + 16 * index)
        .map(|at| (SANS[at..at + 4].try_into().unwrap(), SANS[read(at + 8)..read(at + 8) + read(at + 12)].to_vec()))
        .filter(|(tag, _): &([u8; 4], Vec<u8>)| keeps(tag) && tables.iter().all(|(given, _)| *given != tag))
        .collect();
    all.extend(tables.iter().map(|(tag, data)| (**tag, data.clone())));
    all.sort();
    let mut directory = joined(&[&SANS[..4], &short(all.len()), &[0; 6]]);
    let mut bodies = Vec::new();
    for (tag, data) in &all {
        let at = 12 + 16 * all.len() + bodies.len();
        directory.extend(joined(&[tag, &[0; 4], &long(at), &long(data.len())]));
        bodies.extend_from_slice(data);
        bodies.resize(bodies.len().next_multiple_of(4), 0);
    }
    directory.extend(bodies);
    Font::new(peniko::Blob::from(directory), 0)
}

/// A picture no two sides or corners of which are alike, partly see
/// through, as a PNG.
fn picture(width: u32, height: u32, blue: u8) -> Vec<u8> {
    let pixels = (0..height)
        .flat_map(|y| (0..width).map(move |x| (x, y)))
        .flat_map(|(x, y)| [(x * 255 / width) as u8, (y * 255 / height) as u8, blue, if x + y < 6 { 90 } else { 255 }])
        .collect();
    Image::from_rgba8(width, height, pixels).unwrap().to_png()
}

/// Pictures as Apple's fonts keep them, at each `(size, picture)`.
fn sbix(strikes: &[(usize, Vec<u8>)]) -> Font {
    with(&[(b"sbix", strikes_of(strikes))])
}

/// The same in a font of the name of Apple's own emoji, which the executors
/// draw lower than it says.
fn apples(strikes: &[(usize, Vec<u8>)]) -> Font {
    let name: Vec<u8> = "AppleColorEmoji".encode_utf16().flat_map(u16::to_be_bytes).collect();
    let record = [3, 1, 0x409, 6, name.len(), 0].map(short).concat();
    let names = joined(&[&short(0), &short(1), &short(18), &record, &name]);
    with(&[(b"sbix", strikes_of(strikes)), (b"name", names)])
}

fn strikes_of(strikes: &[(usize, Vec<u8>)]) -> Vec<u8> {
    let count = usize::from(u16::from_be_bytes([SANS[284], SANS[285]]));
    let mut table = joined(&[&short(1), &short(1), &long(strikes.len())]);
    let mut bodies = Vec::new();
    for (size, png) in strikes {
        table.extend(long(8 + 4 * strikes.len() + bodies.len()));
        let first = 4 + 4 * (count + 1);
        let glyph = joined(&[&short(2), &(-3_i16).to_be_bytes(), b"png ", png]);
        bodies.extend(joined(&[&short(*size), &short(72)]));
        for index in 0..=count {
            let past = index > PICTURED as usize;
            bodies.extend(long(first + if past { glyph.len() } else { 0 }));
        }
        bodies.extend(glyph);
    }
    table.extend(bodies);
    table
}

/// A picture as Google's older fonts keep them.
fn cbdt(size: u8, format: usize, picture: &[u8], width: u8, height: u8) -> Font {
    let metrics = [height, width, 1, height - 3, width];
    let body = if format == 17 { joined(&[&metrics, &long(picture.len()), picture]) } else { joined(&[&metrics, picture]) };
    let glyph = PICTURED as usize;
    let line = [0; 12];
    let subtable = joined(&[&short(glyph), &short(glyph), &long(8), &short(1), &short(format), &long(4), &long(0), &long(body.len())]);
    let places = joined(&[
        &long(0x0003_0000),
        &long(1),
        &long(56),
        &long(subtable.len()),
        &long(1),
        &long(0),
        &line,
        &line,
        &short(glyph),
        &short(glyph),
        &[size, size, 32, 1],
        &subtable,
    ]);
    with(&[(b"CBLC", places), (b"CBDT", joined(&[&long(0x0003_0000), &body]))])
}

/// Two colours, the second partly see through.
fn colours() -> Vec<u8> {
    let bgra = [40, 90, 240, 255, 230, 160, 20, 180];
    joined(&[&short(0), &short(2), &short(1), &short(2), &long(14), &short(0), &bgra])
}

/// A glyph painted as other glyphs, each in one colour, laid on one
/// another.
fn layered() -> Font {
    let layers = joined(&[&short(PLAIN as usize), &short(0), &short(PLAIN as usize + 1), &short(1)]);
    let table = joined(&[&short(0), &short(1), &long(14), &long(20), &short(2), &short(PICTURED as usize), &short(0), &short(2), &layers]);
    with(&[(b"COLR", table), (b"CPAL", colours())])
}

/// A glyph painted as another filled with a gradient, in the box the font
/// states for it.
fn graded() -> Font {
    let stops = joined(&[&short(0), &short(0), &short(0x4000), &short(0x4000), &short(1), &short(0x4000)]);
    let line = joined(&[&[0], &short(2), &stops]);
    let ends = [0, 0, 600, 700, 0, 100].map(|end: i16| end.to_be_bytes()).concat();
    let gradient = joined(&[&[4, 0, 0, 16], &ends, &line]);
    let paint = joined(&[&[10, 0, 0, 6], &short(PLAIN as usize), &gradient]);
    let paints = joined(&[&long(1), &short(PICTURED as usize), &long(10), &paint]);
    let edges = [-100, -250, 900, 950].map(|edge: i16| edge.to_be_bytes()).concat();
    let boxes = joined(&[&[1], &long(1), &short(PICTURED as usize), &short(PICTURED as usize), &[0, 0, 12], &[1], &edges]);
    let header = joined(&[
        &short(1),
        &short(0),
        &long(0),
        &long(0),
        &short(0),
        &long(34),
        &long(0),
        &long(34 + paints.len()),
        &long(0),
        &long(0),
    ]);
    with(&[(b"COLR", joined(&[&header, &paints, &boxes])), (b"CPAL", colours())])
}

/// A glyph drawn as an SVG document, which neither executor reads.
fn document() -> Font {
    let text = b"<svg xmlns=\"http://www.w3.org/2000/svg\"/>";
    let glyph = short(PICTURED as usize);
    let table = joined(&[&short(0), &long(10), &long(0), &short(1), &glyph, &glyph, &long(14), &long(text.len()), text]);
    with(&[(b"SVG ", table)])
}

/// A font for every kind of picture, and for those the executors cannot
/// read, which leave the glyph its outline.
pub(crate) fn fonts() -> Vec<(&'static str, Font)> {
    let raw: Vec<u8> = (0..8 * 8).flat_map(|index| [index as u8 * 3, 90, 200, 255]).collect();
    vec![
        ("sbix", sbix(&[(20, picture(20, 24, 30)), (64, picture(60, 70, 220))])),
        ("sbix of the name of Apple's emoji", apples(&[(64, picture(60, 70, 220))])),
        ("sbix holding a PNG that breaks off", sbix(&[(20, picture(20, 24, 30)[..60].to_vec())])),
        ("CBDT", cbdt(32, 17, &picture(30, 34, 120), 30, 34)),
        ("CBDT holding raw pixels", cbdt(32, 1, &raw, 8, 8)),
        ("COLR of version 0", layered()),
        ("COLR of version 1", graded()),
        ("SVG", document()),
    ]
}

/// A glyph with a picture between two without, set at `size` from
/// `(12, 60)`.
pub(crate) fn run(font: &Font, size: f32, transform: Affine, glyph_transform: Option<Affine>) -> GlyphRun {
    let glyphs = [PLAIN, PICTURED, PLAIN]
        .into_iter()
        .enumerate()
        .map(|(index, id)| Glyph {
            id,
            x: 12.0 + index as f32 * size * 0.8,
            y: 60.0,
        })
        .collect();
    GlyphRun {
        font: font.clone(),
        size,
        coords: Vec::new(),
        glyphs,
        paint: Paint::Solid(Color::parse("#8bd0bd").unwrap()),
        paint_transform: None,
        transform,
        glyph_transform: glyph_transform.map(Box::new),
        embolden: 0.0,
        stroke: None,
        antialias: true,
    }
}
