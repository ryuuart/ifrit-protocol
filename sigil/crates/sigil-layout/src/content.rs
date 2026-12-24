use taffy::{
    AvailableSpace, BoxSizing, LayoutInput, LayoutOutput, MaybeResolve, RequestedAxis, ResolveOrZero, RunMode, Size, Style,
};

/// How much room a leaf is offered along one axis when it is asked its size.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Extent {
    /// This much and no more.
    Within(f32),
    /// As little as the content can take: text breaks wherever it may.
    Least,
    /// As much as the content wants: text breaks only where it must.
    Most,
}

impl From<AvailableSpace> for Extent {
    fn from(space: AvailableSpace) -> Self {
        match space {
            AvailableSpace::Definite(length) => Self::Within(length),
            AvailableSpace::MinContent => Self::Least,
            AvailableSpace::MaxContent => Self::Most,
        }
    }
}

/// Lays out a box that holds no other: its own edges round the size
/// `measure` answers for its content, or round nothing when it has none.
///
/// A content whose width nothing had decided answers a height for the room
/// it was offered. Where its box comes to another width, because the content
/// is wider than that room or the style bounds it, the height is asked for
/// again with that width decided; and a width goes with a height in the same
/// way. So a box is as tall as what is laid out in it.
///
/// Laid out rather than only measured, the last `measure` is asked gives
/// both lengths as decided.
pub(crate) fn lay_out_leaf(
    inputs: LayoutInput,
    style: &Style,
    content: Option<u64>,
    mut measure: impl FnMut(u64, (Option<f32>, Option<f32>), (Extent, Extent)) -> (f32, f32),
) -> LayoutOutput {
    let laying_out = inputs.run_mode == RunMode::PerformLayout;
    let (mut output, asked) = lay_out_in(inputs, style, content, &mut measure);
    let (Some(content), Some(asked)) = (content, asked) else {
        return output;
    };
    let across = inputs.parent_size.width;
    let edges = style.padding.resolve_or_zero(across, |_, _| 0.0) + style.border.resolve_or_zero(across, |_, _| 0.0);

    if asked.known == Size::NONE {
        let Size { width, height } = bounded(output.size, style, &inputs);
        if inputs.axis != RequestedAxis::Horizontal
            && comes_to_another(asked.answered.width, asked.offered.width, width, edges.horizontal_axis_sum())
        {
            let known_dimensions = Size { width: Some(width), height: None };
            let decided = LayoutInput { known_dimensions, ..inputs };
            output.size.height = lay_out_in(decided, style, Some(content), &mut measure).0.size.height;
        }
        // A stated ratio has made the height of the width already.
        if inputs.axis != RequestedAxis::Vertical
            && style.aspect_ratio.is_none()
            && comes_to_another(asked.answered.height, asked.offered.height, height, edges.vertical_axis_sum())
        {
            let known_dimensions = Size { width: None, height: Some(height) };
            let decided = LayoutInput { known_dimensions, ..inputs };
            output.size.width = lay_out_in(decided, style, Some(content), &mut measure).0.size.width;
        }
    }

    if laying_out && (asked.known.width.is_none() || asked.known.height.is_none()) {
        // The parent took a length from the content, as a block takes its
        // children's heights, and the content has not been told what that
        // came to.
        let width = (output.size.width - edges.horizontal_axis_sum()).max(0.0);
        let height = (output.size.height - edges.vertical_axis_sum()).max(0.0);
        measure(content, (Some(width), Some(height)), (Extent::Within(width), Extent::Within(height)));
    }
    output
}

/// Whether a box, `length` long along an axis with `edges` of its own, is of
/// another length there than its content answered for the room on offer.
fn comes_to_another(answered: f32, offered: AvailableSpace, length: f32, edges: f32) -> bool {
    overfills(answered, offered) || length != answered + edges
}

/// Whether what is `length` long along an axis is longer than the room on
/// offer there.
pub(crate) fn overfills(length: f32, offered: AvailableSpace) -> bool {
    match offered {
        AvailableSpace::Definite(room) => length > room,
        AvailableSpace::MinContent => length > 0.0,
        AvailableSpace::MaxContent => false,
    }
}

/// The size of a box held to the bounds its style states: a flex box asks
/// the size of an item with those left out, and holds it to them once it is
/// answered.
pub(crate) fn bounded(size: Size<f32>, style: &Style, inputs: &LayoutInput) -> Size<f32> {
    let edges = if style.box_sizing == BoxSizing::ContentBox {
        let across = inputs.parent_size.width;
        (style.padding.resolve_or_zero(across, |_, _| 0.0) + style.border.resolve_or_zero(across, |_, _| 0.0))
            .sum_axes()
    } else {
        Size::ZERO
    };
    let least = style.min_size.maybe_resolve(inputs.parent_size, |_, _| 0.0);
    let most = style.max_size.maybe_resolve(inputs.parent_size, |_, _| 0.0);
    let bound = |length: f32, least: Option<f32>, most: Option<f32>, edges: f32| {
        let within = most.map_or(length, |most| length.min(most + edges));
        least.map_or(within, |least| within.max(least + edges))
    };
    Size {
        width: bound(size.width, least.width, most.width, edges.width),
        height: bound(size.height, least.height, most.height, edges.height),
    }
}

/// What a content was asked, and its answer.
struct Asked {
    known: Size<Option<f32>>,
    offered: Size<AvailableSpace>,
    answered: Size<f32>,
}

/// Lays out a box that holds no other by the one question Taffy has of its
/// content, and says what that was, or `None` where nothing was asked.
fn lay_out_in(
    inputs: LayoutInput,
    style: &Style,
    content: Option<u64>,
    measure: &mut impl FnMut(u64, (Option<f32>, Option<f32>), (Extent, Extent)) -> (f32, f32),
) -> (LayoutOutput, Option<Asked>) {
    let laying_out = inputs.run_mode == RunMode::PerformLayout;
    let mut asked = None;
    let output = taffy::compute_leaf_layout(
        inputs,
        style,
        |_, _| 0.0,
        |known, offered| {
            // Taffy gives the border box's lengths as known, and along an
            // axis whose length is known the room on offer is the content's
            // share of it, inside the padding and border. Laying a leaf out,
            // it gives no length as known and offers the content the room it
            // is laid out in, along each axis the parent decided.
            let content_box = |known: Option<f32>, offered: AvailableSpace| {
                if known.is_some() || laying_out { offered.into_option() } else { None }
            };
            let known = Size {
                width: content_box(known.width, offered.width),
                height: content_box(known.height, offered.height),
            };
            if let (Size { width: Some(width), height: Some(height) }, false) = (known, laying_out) {
                return Size { width, height };
            }
            let Some(content) = content else {
                return Size::ZERO;
            };
            let (width, height) =
                measure(content, (known.width, known.height), (offered.width.into(), offered.height.into()));
            let answered = Size { width, height };
            asked = Some(Asked { known, offered, answered });
            answered
        },
    );
    (output, asked)
}
