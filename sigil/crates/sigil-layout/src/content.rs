use taffy::{AvailableSpace, LayoutInput, LayoutOutput, ResolveOrZero, RunMode, Size, Style};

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
/// Laid out rather than only measured, the last `measure` is asked gives
/// both lengths as decided.
pub(crate) fn lay_out_leaf(
    inputs: LayoutInput,
    style: &Style,
    content: Option<u64>,
    mut measure: impl FnMut(u64, (Option<f32>, Option<f32>), (Extent, Extent)) -> (f32, f32),
) -> LayoutOutput {
    let laying_out = inputs.run_mode == RunMode::PerformLayout;
    let mut told = false;
    let output = taffy::compute_leaf_layout(
        inputs,
        style,
        |_, _| 0.0,
        |known, available| {
            // Taffy gives the border box's lengths as known, and along an
            // axis whose length is known the room on offer is the content's
            // share of it, inside the padding and border. Laying a leaf out,
            // it gives no length as known and offers the content the room it
            // is laid out in, along each axis the parent decided.
            let content_box = |known: Option<f32>, offered: AvailableSpace| {
                if known.is_some() || laying_out { offered.into_option() } else { None }
            };
            let known = Size {
                width: content_box(known.width, available.width),
                height: content_box(known.height, available.height),
            };
            if let (Size { width: Some(width), height: Some(height) }, false) = (known, laying_out) {
                return Size { width, height };
            }
            let Some(content) = content else {
                return Size::ZERO;
            };
            told = known.width.is_some() && known.height.is_some();
            let (width, height) =
                measure(content, (known.width, known.height), (available.width.into(), available.height.into()));
            Size { width, height }
        },
    );
    if let (Some(content), true, false) = (content, laying_out, told) {
        // The parent took a length from the content, as a block takes its
        // children's heights, and the content has not been told what that
        // came to.
        let across = inputs.parent_size.width;
        let edges =
            style.padding.resolve_or_zero(across, |_, _| 0.0) + style.border.resolve_or_zero(across, |_, _| 0.0);
        let width = (output.size.width - edges.horizontal_axis_sum()).max(0.0);
        let height = (output.size.height - edges.vertical_axis_sum()).max(0.0);
        measure(content, (Some(width), Some(height)), (Extent::Within(width), Extent::Within(height)));
    }
    output
}
