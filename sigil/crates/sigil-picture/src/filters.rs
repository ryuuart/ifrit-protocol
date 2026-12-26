//! A layer's filter as the rasterisers can draw it.
//!
//! workaround: a rasteriser draws a filtered layer on a surface of its own,
//! as much larger than the target as the filter reaches past it, and
//! addresses that surface in sixteen bits: a filter that reaches further
//! than those hold panics, and so does one whose deviation is negative or
//! not a number. A filter is therefore made to fit before it is handed
//! over. One that fits already is handed over as it is.

use kurbo::{Affine, Rect};
use vello_common::filter::PreparedFilter;
use vello_common::filter_effects::{EdgeMode, Filter as RendererFilter, FilterPrimitive};

use crate::Filter;

/// The largest deviation of a blur, in pixels of the target. A wider one is
/// drawn with this one: the surface it needs grows with it on every side.
const WIDEST_BLUR: f64 = 2048.0;

/// How many pixels larger than its target, across or down, the filters of
/// the layers inside one another may make a surface, where the rasteriser
/// can address that many.
const WIDEST_SURROUND: f64 = 14_336.0;

/// What a surface grows by past a filter's reach: each edge is moved out to
/// a whole tile of four pixels.
const TILES: f64 = 8.0;

/// The largest number a filter is given in, past which its square is no
/// longer one the rasterisers can hold.
const LARGEST: f64 = 1e15;

/// How much larger than the target the surface of the next filtered layer
/// may be, given the layers it stands in.
pub(crate) struct Surround {
    left: (f64, f64),
    /// What was left outside each open layer.
    around: Vec<(f64, f64)>,
}

impl Surround {
    /// For a target of `width` by `height` where the rasteriser addresses
    /// `largest` pixels a side.
    pub(crate) fn new(width: u16, height: u16, largest: f64) -> Self {
        let past = |side: u16| (largest - f64::from(side)).clamp(0.0, WIDEST_SURROUND);
        Self {
            left: (past(width), past(height)),
            around: Vec::new(),
        }
    }

    /// Opens a layer drawn under `placed`, its transform onto the target,
    /// and answers its filter as the rasteriser is to be given it.
    pub(crate) fn enter(&mut self, filter: Option<Filter>, placed: Affine) -> Option<RendererFilter> {
        self.around.push(self.left);
        let (filter, taken) = fitted(filter?, placed, self.left)?;
        self.left = (self.left.0 - taken.0, self.left.1 - taken.1);
        Some(renderer_filter(filter))
    }

    /// Closes the innermost layer.
    pub(crate) fn leave(&mut self) {
        if let Some(left) = self.around.pop() {
            self.left = left;
        }
    }
}

/// `filter` reaching no further than `room` allows, across and down, and
/// how much of that it takes. `None` where the layer's transform is not one
/// a filter can be drawn under.
///
/// A deviation is brought down to the widest blur, and further where the
/// room is less. An offset is brought down to what is left: a shadow cast
/// that far from anything on the target misses the target either way.
fn fitted(filter: Filter, placed: Affine, room: (f64, f64)) -> Option<(Filter, (f64, f64))> {
    let [a, b, c, d, _, _] = placed.as_coeffs();
    if ![a, b, c, d].iter().all(|each| each.abs() <= LARGEST) {
        return None;
    }
    let linear = Affine::new([a, b, c, d, 0.0, 0.0]);
    let held = |value: f32| if value.is_nan() { 0.0 } else { f64::from(value).clamp(-LARGEST, LARGEST) };
    let (dx, dy, sigma) = match filter {
        Filter::Blur { sigma } => (0.0, 0.0, sigma),
        Filter::DropShadow { dx, dy, sigma, color: _ } => (held(dx), held(dy), sigma),
    };
    let given = held(sigma).max(0.0);

    let taken = |dx: f64, dy: f64, sigma: f64| {
        let radius = 3.0 * sigma;
        let reach = Rect::new((dx - radius).min(0.0), (dy - radius).min(0.0), (dx + radius).max(0.0), (dy + radius).max(0.0));
        let reach = linear.transform_rect_bbox(reach);
        let grown = |side: f64| if side > 0.0 { side + TILES } else { 0.0 };
        (grown(reach.width()), grown(reach.height()))
    };
    // How much of the way from the reach `from` to the reach `to` fits.
    let part = |from: (f64, f64), to: (f64, f64)| {
        let along = |room: f64, from: f64, to: f64| if to <= room { 1.0 } else { ((room - from) / (to - from)).clamp(0.0, 1.0) };
        along(room.0, from.0, to.0).min(along(room.1, from.1, to.1))
    };

    let widest = given * a.hypot(c).max(b.hypot(d));
    let mut deviation = given;
    if widest > WIDEST_BLUR {
        sigil_core::report_once(
            "picture",
            &format!("a blur of a deviation of more than {WIDEST_BLUR} pixels of the target is drawn as one of that many"),
        );
        deviation *= WIDEST_BLUR / widest;
    }
    deviation *= part((TILES, TILES), taken(0.0, 0.0, deviation));
    let still = taken(0.0, 0.0, deviation);
    let kept = part(still, taken(dx, dy, deviation));

    let sigma = if deviation == given { given as f32 } else { deviation as f32 };
    let fitted = match filter {
        Filter::Blur { sigma: _ } => Filter::Blur { sigma },
        Filter::DropShadow {
            dx: _,
            dy: _,
            sigma: _,
            color,
        } => Filter::DropShadow {
            dx: (dx * kept) as f32,
            dy: (dy * kept) as f32,
            sigma,
            color,
        },
    };
    Some((fitted, taken(dx * kept, dy * kept, deviation)))
}

/// How many passes over a texture a filter drawn under `placed` takes on a
/// device, at most.
///
/// A blur is worked out on its layer halved as often as its deviation in
/// pixels asks for, and each halving is a pass and so is each doubling back,
/// so a wide one takes many more than a narrow one.
pub(crate) fn passes(filter: &RendererFilter, placed: Affine) -> usize {
    // Along either axis, and what comes out in the wrong one of two textures
    // copied to the other.
    let blur = |halvings: usize| 2 * halvings + 2;
    let taken = PreparedFilter::chain(filter, &placed).map(|prepared| match prepared {
        PreparedFilter::GaussianBlur(of) => blur(of.n_decimations_x.max(of.n_decimations_y)),
        // It is moved, coloured, and laid under a copy of what casts it.
        PreparedFilter::DropShadow(of) => blur(of.n_decimations) + 3,
        PreparedFilter::Offset(_) | PreparedFilter::Flood(_) => 1,
    });
    taken.sum::<usize>() + 1
}

fn renderer_filter(filter: Filter) -> RendererFilter {
    RendererFilter::from_primitive(match filter {
        Filter::Blur { sigma } => FilterPrimitive::GaussianBlur {
            std_deviation_x: sigma,
            std_deviation_y: sigma,
            edge_mode: EdgeMode::default(),
        },
        Filter::DropShadow {
            dx,
            dy,
            sigma,
            color,
        } => FilterPrimitive::DropShadow {
            dx,
            dy,
            std_deviation: sigma,
            color: color.into(),
            edge_mode: EdgeMode::default(),
        },
    })
}
