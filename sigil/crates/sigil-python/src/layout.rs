use pyo3::prelude::*;
use sigil_layout::Extent;

use crate::convert::refused;

/// A box's place after layout: `(x, y, width, height)` of its border box
/// relative to its parent's, then its padding and its border, each as
/// `(top, right, bottom, left)`.
type Placed = ((f32, f32, f32, f32), (f32, f32, f32, f32), (f32, f32, f32, f32));

/// A tree of boxes laid out by Taffy. Boxes are the numbers the tree hands
/// out.
#[pyclass(module = "sigil._native", unsendable)]
pub(crate) struct Boxes {
    inner: sigil_layout::Boxes,
}

#[pymethods]
impl Boxes {
    #[new]
    fn new() -> Self {
        Self { inner: sigil_layout::Boxes::new() }
    }

    fn __len__(&self) -> usize {
        self.inner.len()
    }

    fn create(&mut self) -> u64 {
        self.inner.create().into()
    }

    fn remove(&mut self, node: u64) -> PyResult<()> {
        self.inner.remove(node.into()).map_err(refused)
    }

    fn set_children(&mut self, parent: u64, children: Vec<u64>) -> PyResult<()> {
        let children: Vec<_> = children.into_iter().map(Into::into).collect();
        self.inner.set_children(parent.into(), &children).map_err(refused)
    }

    /// Sets one property of a box's style from CSS text.
    fn set(&mut self, node: u64, name: &str, value: &str) -> PyResult<()> {
        self.inner.set(node.into(), name, value).map_err(refused)
    }

    /// Puts one property of a box's style back to its default.
    fn reset(&mut self, node: u64, name: &str) -> PyResult<()> {
        self.inner.reset(node.into(), name).map_err(refused)
    }

    /// Names the content `measure` is asked about for a box, or takes it back.
    #[pyo3(signature = (node, content=None))]
    fn set_content(&mut self, node: u64, content: Option<u64>) -> PyResult<()> {
        self.inner.set_content(node.into(), content).map_err(refused)
    }

    /// Says that what a box's content measures has changed.
    fn mark(&mut self, node: u64) -> PyResult<()> {
        self.inner.mark(node.into()).map_err(refused)
    }

    /// Lays out `root` and everything under it, and answers every box in it
    /// whose place is not the one the last answer gave it, or that no
    /// answer gave one, as `(box, place)`, a box before what it holds.
    ///
    /// `measure(content, known_width, known_height, width, height)` returns
    /// the `(width, height)` of a leaf's content. A known length is one
    /// already decided for the content, inside the leaf's padding and
    /// border, or `None`; the room along an axis is a length, zero for the
    /// least the content can take, or infinity for all it wants. The last
    /// call for a leaf a layout lays out knows both lengths: the room the
    /// content is laid out in, before the leaf's edges are rounded.
    /// When `measure` raises, nothing is answered, and the next answer holds
    /// what this layout changed too. Every content Taffy asks about after
    /// that is given no size, and Taffy keeps that until its box is marked,
    /// so a caller marks the boxes whose content is measured before it
    /// lays them out again.
    #[pyo3(signature = (root, width=None, height=None, measure=None))]
    fn compute(
        &mut self,
        root: u64,
        width: Option<f32>,
        height: Option<f32>,
        measure: Option<Bound<'_, PyAny>>,
    ) -> PyResult<Vec<(u64, Placed)>> {
        let mut raised: Option<PyErr> = None;
        let room = |extent: Extent| match extent {
            Extent::Within(length) => length,
            Extent::Least => 0.0,
            Extent::Most => f32::INFINITY,
        };
        self.inner
            .compute(root.into(), width, height, |content, known, offered| {
                let Some(measure) = measure.as_ref().filter(|_| raised.is_none()) else {
                    return (0.0, 0.0);
                };
                let answer = measure
                    .call1((content, known.0, known.1, room(offered.0), room(offered.1)))
                    .and_then(|answer| answer.extract::<(f32, f32)>());
                answer.unwrap_or_else(|problem| {
                    raised = Some(problem);
                    (0.0, 0.0)
                })
            })
            .map_err(refused)?;
        if let Some(problem) = raised {
            return Err(problem);
        }
        let changed = self.inner.changed(root.into()).map_err(refused)?;
        changed.into_iter().map(|node| Ok((node.into(), self.placed(node.into())?))).collect()
    }

    /// Where the last layout put a box.
    fn placed(&self, node: u64) -> PyResult<Placed> {
        let layout = self.inner.layout(node.into()).map_err(refused)?;
        let (padding, border) = (layout.padding, layout.border);
        Ok((
            (layout.location.x, layout.location.y, layout.size.width, layout.size.height),
            (padding.top, padding.right, padding.bottom, padding.left),
            (border.top, border.right, border.bottom, border.left),
        ))
    }

    /// The properties `set` takes.
    #[staticmethod]
    fn properties() -> Vec<&'static str> {
        sigil_layout::PROPERTIES.to_vec()
    }
}
