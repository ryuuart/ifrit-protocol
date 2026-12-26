//! Drawing what a layer holds into a texture of its own, when a picture's
//! layers take more passes than the device is handed at once.
//!
//! Between two layers of a picture the device can be handed what is recorded.
//! In the middle of one it cannot, since what the layer holds so far is only in
//! the renderer. So what a layer holds is drawn as a picture is, in as many
//! goes as it takes, and the layer shows the texture: clipped, faded, blended
//! and filtered as it would have been.

use std::collections::{HashMap, HashSet};

use kurbo::{Affine, Rect};
use peniko::BlendMode;
use sigil_core::Color;

use super::rasteriser::{Rasteriser, Undrawn, beside_pieces, seen};
use super::textures::Handed;
use crate::clip_mark::Confines;
use crate::recording::Item;
use crate::replay::{blended, passes};
use crate::{Op, Picture, outlines};

/// What the corner of such a texture is a multiple of each way, counted from
/// the corner of the target: the groups of pixels a filter works in.
const GROUP: f64 = 4.0;

/// What a layer held, to be drawn into a texture that the layer shows.
struct Held {
    /// The surface the texture stands for.
    name: String,
    picture: Picture,
    /// Which pixels of the target the texture lies on, some off it where a
    /// filter brings in what is there.
    pixels: Rect,
}

/// A layer that is open.
struct Open {
    /// Which of the operations is the first it holds.
    first: usize,
    /// About how many passes it takes, itself and what it holds.
    own: usize,
    holds: usize,
}

impl Rasteriser {
    /// Draws `picture` as [`draw_from`](Self::draw_from) does, what each layer
    /// holds that takes too many passes into a texture first, those inside
    /// others before them.
    #[allow(clippy::too_many_arguments)]
    pub(super) fn draw_in_layers(
        &mut self,
        picture: &Picture,
        target: &wgpu::TextureView,
        scale: f64,
        corner: (f64, f64),
        background: Option<Color>,
        surfaces: &Handed<'_>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<(), Undrawn> {
        let texture = target.texture();
        let (parted, held) = self.parted(picture, scale, corner, (texture.width(), texture.height()));
        let mut textures: HashMap<String, (wgpu::TextureView, Rect)> = HashMap::new();
        for Held { name, picture, pixels } in held {
            let (width, height) = (pixels.width() as u32, pixels.height() as u32);
            if width.max(height) > self.largest() {
                return Err(Undrawn::TooLarge);
            }
            let view = self.textures.apart(width, height, texture.format());
            let shown = |name: &str| textures.get(name).map(|(view, all)| (view, *all)).or_else(|| surfaces(name));
            let from = (corner.0 + pixels.x0, corner.1 + pixels.y0);
            self.draw_once(&picture, &view, scale, from, None, &shown, encoder)?;
            textures.insert(name, (view, pixels - pixels.origin().to_vec2()));
        }
        let shown = |name: &str| textures.get(name).map(|(view, all)| (view, *all)).or_else(|| surfaces(name));
        self.draw_once(&parted, target, scale, corner, background, &shown, encoder)
    }

    /// The picture with a surface in place of all that a layer holds, where
    /// the layer would take more than half of what the device is handed at
    /// once, and what each of those held, in the order they are drawn in.
    fn parted(&self, picture: &Picture, scale: f64, corner: (f64, f64), size: (u32, u32)) -> (Picture, Vec<Held>) {
        let surface = Affine::translate((-corner.0, -corner.1)) * Affine::scale(scale);
        let target = Rect::new(0.0, 0.0, f64::from(size.0), f64::from(size.1));
        let taken: HashSet<String> = picture.surfaces().into_iter().collect();
        let mut names = (0_usize..).map(|index| format!("held {index}")).filter(|name| !taken.contains(name));
        let mut reading = match self.leaves_out {
            true => picture.read_within(seen(scale, corner, size)),
            false => picture.read(),
        };
        let mut surround = beside_pieces(self.largest());
        let mut confines = Confines::new(target);
        let (mut ops, mut open, mut held): (Vec<Op>, Vec<Open>, Vec<Held>) = Default::default();
        loop {
            let op = match reading.shown() {
                Some(Item::Op(op)) => op,
                Some(Item::Held(held)) => {
                    reading.enter(held);
                    continue;
                }
                None if open.is_empty() => break,
                // One left open is closed at the end.
                None => &Op::Pop,
            };
            let at = reading.placed(op);
            match op {
                Op::Push(layer) => {
                    let placed = surface * at;
                    let filter = surround.enter(layer.filter, placed);
                    let own = passes(layer.blend != BlendMode::default(), filter.as_ref(), placed);
                    let clip = layer.clip.as_ref().map(|clip| (outlines::confining(clip, placed), layer.clip_rule));
                    confines.enter(clip, placed, filter);
                    open.push(Open { first: ops.len() + 1, own, holds: 0 });
                }
                Op::Pop => {
                    let Some(mut layer) = open.pop() else {
                        continue;
                    };
                    if layer.own + layer.holds > self.at_once / 2 {
                        let mut picture = Picture::new();
                        ops.drain(layer.first..).for_each(|op| picture.record(op));
                        if let Some(pixels) = pixels(&picture, surface, &confines)
                            && let Some(name) = names.next()
                        {
                            ops.push(Op::Surface {
                                name: name.clone(),
                                width: pixels.width(),
                                height: pixels.height(),
                                transform: surface.inverse() * Affine::translate(pixels.origin().to_vec2()),
                                opacity: 1.0,
                            });
                            held.push(Held { name, picture, pixels });
                        }
                        layer.holds = 0;
                    }
                    surround.leave();
                    confines.leave();
                    if let Some(around) = open.last_mut() {
                        around.holds += layer.own + layer.holds;
                    }
                }
                Op::Instances(instances) if instances.blend().is_some() => {
                    if let Some(around) = open.last_mut() {
                        let instances = &instances.at(at);
                        let places: Vec<_> = instances.places().collect();
                        around.holds += blended(instances, &places, surface).count() * passes(true, None, surface);
                    }
                }
                _ => {}
            }
            ops.push(op.at(at));
        }
        let mut parted = Picture::new();
        ops.into_iter().for_each(|op| parted.record(op));
        (parted, held)
    }
}

/// The pixels of the target that what the innermost layer holds can leave ink
/// on and the layer shows or its filter reads, a whole number of groups of
/// them. `None` where there are none.
fn pixels(held: &Picture, surface: Affine, confines: &Confines<'_>) -> Option<Rect> {
    let shown = confines.innermost()?;
    let ink = surface.transform_rect_bbox(held.ink_bounds()?);
    let around = if ink.is_finite() { shown.intersect(ink) } else { shown };
    let around = around.inflate(1.0, 1.0);
    let whole = Rect::new(
        (around.x0 / GROUP).floor() * GROUP,
        (around.y0 / GROUP).floor() * GROUP,
        (around.x1 / GROUP).ceil() * GROUP,
        (around.y1 / GROUP).ceil() * GROUP,
    );
    (whole.is_finite() && whole.x0 < whole.x1 && whole.y0 < whole.y1).then_some(whole)
}
