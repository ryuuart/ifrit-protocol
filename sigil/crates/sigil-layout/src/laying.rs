use taffy::{
    AvailableSpace, BlockContext, CacheTree, CalcHandle, DetailedGridInfo, DetailedLayoutInfo, Display, Layout,
    LayoutBlockContainer, LayoutContainingBlock, LayoutFlexboxContainer, LayoutGridContainer, LayoutInput,
    LayoutOutput, LayoutPartialTree, LengthPercentageAuto, NodeId, RequestedAxis, RunMode, Size, Style,
    TraversePartialTree, TraverseTree, compute_block_layout, compute_cached_layout, compute_flexbox_layout, compute_grid_layout, compute_hidden_layout,
    compute_oof_layout, compute_root_layout,
};

use crate::content::{Extent, bounded, lay_out_leaf, overfills};
use crate::tree::{Due, Tree};

/// Lays out `root` and everything under it by Taffy's algorithms, asking
/// `measure` the size of each content, and says of every box laid out
/// otherwise than before that it is to be rounded.
///
/// A box that is not the outermost is left to be laid out again with the box
/// it is in: here it stood in a room of its own.
pub(crate) fn lay_out(
    tree: &mut Tree,
    root: NodeId,
    room: Size<AvailableSpace>,
    measure: impl FnMut(u64, (Option<f32>, Option<f32>), (Extent, Extent)) -> (f32, f32),
) {
    compute_root_layout(&mut Laying { tree, measure, laid_out: 0 }, root, room);
    if tree[root].parent.is_some() {
        tree.mark(root);
    }
}

/// A tree being laid out: what Taffy's algorithms read and write of it.
///
/// Taffy's own `TaffyTree` is driven through the same traits, and is not
/// used because it says neither which boxes a layout wrote nor lets the
/// rounding after it pass over the others.
struct Laying<'a, Measure> {
    tree: &'a mut Tree,
    measure: Measure,
    /// How many boxes were laid out whole so far, and not answered as kept.
    laid_out: usize,
}

impl<Measure> Laying<'_, Measure>
where
    Measure: FnMut(u64, (Option<f32>, Option<f32>), (Extent, Extent)) -> (f32, f32),
{
    fn lay_out(&mut self, node: NodeId, inputs: LayoutInput, block: Option<&mut BlockContext<'_>>) -> LayoutOutput {
        if inputs.run_mode == RunMode::PerformHiddenLayout {
            return self.hide(node);
        }
        self.tree[node].hidden = false;
        compute_cached_layout(self, node, inputs, |laying, node, inputs| {
            let laid_out = laying.laid_out;
            let output = laying.work_out(node, inputs, block);
            if inputs.run_mode == RunMode::PerformLayout {
                laying.laid_out += 1;
                laying.tree[node].overlaid = false;
            } else if laying.laid_out != laid_out {
                // workaround: to find the baselines of what is in a box, Taffy
                // lays each out whole even where the box is only being
                // measured, over the layout it was last given.
                laying.tree[node].overlaid = true;
            }
            output
        })
    }

    /// Lays out or measures a box for which nothing is kept.
    fn work_out(&mut self, node: NodeId, inputs: LayoutInput, block: Option<&mut BlockContext<'_>>) -> LayoutOutput {
        if let Some(output) = self.as_wide_as_it_comes_to(node, inputs) {
            return output;
        }
        let laying_out = inputs.run_mode == RunMode::PerformLayout;
        if laying_out {
            // Whatever the box holds is given a place in it, or was
            // placed against another box until now. A box that holds
            // nothing writes no list of what is placed against it, and
            // one that is no grid no tracks, though what is placed
            // against it reads them: what it had before goes here.
            self.tree.due_beneath(node, |held| &mut held.to_round);
            self.tree[node].hoisted.clear();
            self.tree[node].tracks = DetailedLayoutInfo::None;
        }
        let held = &self.tree[node];
        let mut output = match (held.style.display, held.children.is_empty()) {
            (Display::None, _) => compute_hidden_layout(self, node),
            // A grid has the tracks it states whether or not it holds anything.
            (Display::Grid, true) if held.content.is_none() => compute_grid_layout(self, node, inputs),
            (_, true) => lay_out_leaf(inputs, &held.style, held.content, &mut self.measure),
            (Display::Block, false) => compute_block_layout(self, node, inputs, block),
            (Display::FlowRoot, false) => compute_block_layout(self, node, inputs, None),
            (Display::Flex, false) => compute_flexbox_layout(self, node, inputs),
            (Display::Grid, false) => compute_grid_layout(self, node, inputs),
        };
        // Only a whole layout places what is out of the flow: what a
        // measure wrote would stand where the layout after it is one
        // that was kept.
        if laying_out {
            compute_oof_layout(self, node, &mut output);
        }
        output
    }

    /// The size of a box whose width nothing has decided, as tall as what it
    /// holds is in the width the box comes to, where that is not the room on
    /// offer; `None` for any other, which Taffy sizes as it is asked.
    ///
    /// Taffy has what stretches across such a box take the room on offer,
    /// and answers its height there, also where the box is wider than the
    /// room by a word that does not break, or is bounded by its style.
    fn as_wide_as_it_comes_to(&mut self, node: NodeId, inputs: LayoutInput) -> Option<LayoutOutput> {
        let held = &self.tree[node];
        let offered = inputs.available_space.width;
        let bounds = (held.style.min_size.width, held.style.max_size.width);
        let unbounded = LengthPercentageAuto::auto();
        if inputs.run_mode != RunMode::ComputeSize
            || inputs.axis == RequestedAxis::Horizontal
            || inputs.known_dimensions != Size::NONE
            || held.children.is_empty()
            || held.style.display == Display::None
            || (offered == AvailableSpace::MaxContent && bounds == (unbounded, unbounded))
        {
            return None;
        }
        let across = self.lay_out(node, LayoutInput { axis: RequestedAxis::Horizontal, ..inputs }, None).size;
        let width = bounded(across, &self.tree[node].style, &inputs).width;
        if width == across.width && !overfills(width, offered) {
            return None;
        }
        #[cfg(test)]
        {
            self.tree.overfull += 1;
        }
        let known_dimensions = Size { width: Some(width), height: None };
        let output = self.lay_out(node, LayoutInput { known_dimensions, ..inputs }, None);
        Some(LayoutOutput { size: Size { width: across.width, ..output.size }, ..output })
    }

    /// Gives a box inside one that is not displayed no size, and so all it
    /// holds. Its rounded layout is written here, since one out of the flow
    /// is in no box's list and rounding would not come to it, and with that
    /// nothing in it is left to round.
    fn hide(&mut self, node: NodeId) -> LayoutOutput {
        let output = compute_hidden_layout(self, node);
        self.tree.round_to(node, Layout::with_order(0));
        let held = &mut self.tree[node];
        held.hidden = true;
        held.to_round = Due::default();
        output
    }
}

impl<Measure> TraversePartialTree for Laying<'_, Measure> {
    type ChildIter<'a>
        = std::iter::Copied<std::slice::Iter<'a, NodeId>>
    where
        Self: 'a;

    fn child_ids(&self, node: NodeId) -> Self::ChildIter<'_> {
        self.tree[node].children.iter().copied()
    }

    fn child_count(&self, node: NodeId) -> usize {
        self.tree[node].children.len()
    }

    fn get_child_id(&self, node: NodeId, index: usize) -> NodeId {
        self.tree[node].children[index]
    }
}

impl<Measure> TraverseTree for Laying<'_, Measure> {}

impl<Measure> CacheTree for Laying<'_, Measure> {
    /// The whole layout of a box is kept as long as what it holds was given
    /// no other since.
    fn cache_get(&self, node: NodeId, input: &LayoutInput) -> Option<LayoutOutput> {
        let held = &self.tree[node];
        if held.overlaid && input.run_mode == RunMode::PerformLayout { None } else { held.cache.get(input) }
    }

    fn cache_store(&mut self, node: NodeId, input: &LayoutInput, output: LayoutOutput) {
        self.tree[node].cache.store(input, output);
    }

    fn cache_clear(&mut self, node: NodeId) {
        self.tree[node].cache.clear();
    }
}

impl<Measure> LayoutPartialTree for Laying<'_, Measure>
where
    Measure: FnMut(u64, (Option<f32>, Option<f32>), (Extent, Extent)) -> (f32, f32),
{
    type CoreContainerStyle<'a>
        = &'a Style
    where
        Self: 'a;

    type CustomIdent = String;

    fn get_core_container_style(&self, node: NodeId) -> &Style {
        &self.tree[node].style
    }

    fn resolve_calc_value(&self, _: CalcHandle, _: f32) -> f32 {
        0.0
    }

    /// Taffy may write a box's layout more than once in one pass, and the
    /// one written last may be the one there was: what is noted here is that
    /// the box is to be looked at, and rounding finds whether it moved.
    fn set_unrounded_layout(&mut self, node: NodeId, layout: &Layout) {
        let held = &mut self.tree[node];
        if held.unrounded != *layout {
            held.unrounded = *layout;
            self.tree.due(node, |held| &mut held.to_round);
        }
    }

    fn compute_child_layout(&mut self, node: NodeId, inputs: LayoutInput) -> LayoutOutput {
        self.lay_out(node, inputs, None)
    }
}

impl<Measure> LayoutContainingBlock for Laying<'_, Measure>
where
    Measure: FnMut(u64, (Option<f32>, Option<f32>), (Extent, Extent)) -> (f32, f32),
{
    type OofItemStyle<'a>
        = &'a Style
    where
        Self: 'a;

    fn get_oof_item_style(&self, node: NodeId) -> &Style {
        &self.tree[node].style
    }

    fn clear_hoisted_children(&mut self, node: NodeId) {
        self.tree[node].hoisted.clear();
    }

    fn add_hoisted_children(&mut self, node: NodeId, hoisted: &[NodeId]) {
        self.tree[node].hoisted.extend_from_slice(hoisted);
    }

    fn get_detailed_layout_info(&self, node: NodeId) -> &DetailedLayoutInfo {
        &self.tree[node].tracks
    }
}

impl<Measure> LayoutBlockContainer for Laying<'_, Measure>
where
    Measure: FnMut(u64, (Option<f32>, Option<f32>), (Extent, Extent)) -> (f32, f32),
{
    type BlockContainerStyle<'a>
        = &'a Style
    where
        Self: 'a;
    type BlockItemStyle<'a>
        = &'a Style
    where
        Self: 'a;

    fn get_block_container_style(&self, node: NodeId) -> &Style {
        &self.tree[node].style
    }

    fn get_block_child_style(&self, child: NodeId) -> &Style {
        &self.tree[child].style
    }

    fn compute_block_child_layout(
        &mut self,
        node: NodeId,
        inputs: LayoutInput,
        block: Option<&mut BlockContext<'_>>,
    ) -> LayoutOutput {
        self.lay_out(node, inputs, block)
    }
}

impl<Measure> LayoutFlexboxContainer for Laying<'_, Measure>
where
    Measure: FnMut(u64, (Option<f32>, Option<f32>), (Extent, Extent)) -> (f32, f32),
{
    type FlexboxContainerStyle<'a>
        = &'a Style
    where
        Self: 'a;
    type FlexboxItemStyle<'a>
        = &'a Style
    where
        Self: 'a;

    fn get_flexbox_container_style(&self, node: NodeId) -> &Style {
        &self.tree[node].style
    }

    fn get_flexbox_child_style(&self, child: NodeId) -> &Style {
        &self.tree[child].style
    }
}

impl<Measure> LayoutGridContainer for Laying<'_, Measure>
where
    Measure: FnMut(u64, (Option<f32>, Option<f32>), (Extent, Extent)) -> (f32, f32),
{
    type GridContainerStyle<'a>
        = &'a Style
    where
        Self: 'a;
    type GridItemStyle<'a>
        = &'a Style
    where
        Self: 'a;

    fn get_grid_container_style(&self, node: NodeId) -> &Style {
        &self.tree[node].style
    }

    fn get_grid_child_style(&self, child: NodeId) -> &Style {
        &self.tree[child].style
    }

    fn set_detailed_grid_info(&mut self, node: NodeId, tracks: DetailedGridInfo) {
        self.tree[node].tracks = DetailedLayoutInfo::Grid(Box::new(tracks));
    }
}
