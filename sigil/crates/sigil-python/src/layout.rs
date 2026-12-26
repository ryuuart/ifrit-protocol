use std::rc::Rc;
use std::sync::Arc;

use pyo3::prelude::*;
use pyo3::pybacked::PyBackedStr;
use sigil_layout::Extent;

use crate::convert::refused;
use crate::own_thread::OwnThread;
use crate::text::{Fonts, Paragraph, busy};

/// A box's place after layout: `(x, y, width, height)` of its border box
/// relative to its parent's, then its padding and its border, each as
/// `(top, right, bottom, left)`.
type Placed = ((f32, f32, f32, f32), (f32, f32, f32, f32), (f32, f32, f32, f32));

/// What a layout answers: each box whose place is another, and each text
/// laid out in lines of another length, with that length.
type LaidOut = (Vec<(u64, Placed)>, Vec<(u64, f32)>);

/// A tree of boxes laid out by Taffy, and the texts in them. Boxes are the
/// numbers the tree hands out.
#[pyclass(module = "sigil._native")]
pub(crate) struct Boxes {
    inner: OwnThread<sigil_layout::Boxes>,
    texts: OwnThread<sigil_elements::Texts>,
}

#[pymethods]
impl Boxes {
    #[new]
    fn new() -> Self {
        const CALLED: &str = "a tree of elements";
        Self {
            inner: OwnThread::new(CALLED, sigil_layout::Boxes::new()),
            texts: OwnThread::new(CALLED, sigil_elements::Texts::new()),
        }
    }

    fn __len__(&self) -> PyResult<usize> {
        Ok(self.inner.get()?.len())
    }

    fn create(&mut self) -> PyResult<u64> {
        Ok(self.inner.get_mut()?.create().into())
    }

    fn remove(&mut self, node: u64) -> PyResult<()> {
        self.inner.get_mut()?.remove(node.into()).map_err(refused)
    }

    fn set_children(&mut self, parent: u64, children: Vec<u64>) -> PyResult<()> {
        let children: Vec<_> = children.into_iter().map(Into::into).collect();
        self.inner.get_mut()?.set_children(parent.into(), &children).map_err(refused)
    }

    /// Gives boxes their styles, all in one call: each is the boxes that take
    /// it and what it states, as names and CSS text, which is all that those
    /// boxes then have. One that is refused leaves every box as it was.
    fn give(&mut self, styles: Vec<(Vec<u64>, Vec<(PyBackedStr, PyBackedStr)>)>) -> PyResult<()> {
        let styles: Vec<_> = styles
            .iter()
            .map(|(nodes, declared)| {
                let nodes: Vec<_> = nodes.iter().map(|&node| node.into()).collect();
                let declared: Vec<(&str, &str)> = declared.iter().map(|(name, value)| (&**name, &**value)).collect();
                (nodes, declared)
            })
            .collect();
        self.inner.get_mut()?.give(&styles).map_err(refused)
    }

    /// Sets one property of a box's style from CSS text, and leaves the rest.
    fn set(&mut self, node: u64, name: &str, value: &str) -> PyResult<()> {
        self.inner.get_mut()?.set(node.into(), name, value).map_err(refused)
    }

    /// Names the content `measure` is asked about for a box, or takes it back.
    #[pyo3(signature = (node, content=None))]
    fn set_content(&mut self, node: u64, content: Option<u64>) -> PyResult<()> {
        self.inner.get_mut()?.set_content(node.into(), content).map_err(refused)
    }

    /// Has each content that is given a paragraph measured as that text,
    /// set in `fonts`, with no call of `measure`; one given `None` is
    /// `measure`'s to answer again. The boxes keep the sizes they were
    /// told until they are marked.
    fn set_texts(&mut self, texts: Vec<(u64, Option<PyRef<'_, Paragraph>>)>, fonts: &Fonts) -> PyResult<()> {
        let (held, fonts) = (self.texts.get_mut()?, fonts.inner.get()?);
        for (content, paragraph) in texts {
            match paragraph {
                Some(paragraph) => held.hold(content, Arc::clone(&paragraph.inner), Rc::clone(fonts)),
                None => held.let_go(content),
            }
        }
        Ok(())
    }

    /// Says that what a box's content measures has changed.
    fn mark(&mut self, node: u64) -> PyResult<()> {
        self.inner.get_mut()?.mark(node.into()).map_err(refused)
    }

    /// Lays out `root` and everything under it, and answers every box in it
    /// whose place is not the one the last answer gave it, or that no
    /// answer gave one, as `(box, place)`, a box before what it holds; and
    /// beside them every content whose text was laid out in lines of
    /// another length than the last answer said, as `(content, length)`,
    /// the length being the width of the room it was laid out in, or for
    /// vertical text the height, before the leaf's edges are rounded.
    ///
    /// `measure(content, known_width, known_height, width, height)` returns
    /// the `(width, height)` of the content of a leaf that was given no
    /// text. A known length is one already decided for the content, inside
    /// the leaf's padding and border, or `None`; the room along an axis is
    /// a length, zero for the least the content can take, or infinity for
    /// all it wants. The last call for a leaf a layout lays out knows both lengths: the room the
    /// content is laid out in, before the leaf's edges are rounded.
    /// When `measure` raises, nothing is answered, and the next answer holds
    /// what this layout changed too. Every content Taffy asks about after
    /// that is given no size, and Taffy keeps that until its box is marked,
    /// so a caller marks the boxes whose content is measured, and gives
    /// their texts again, before it lays them out again.
    #[pyo3(signature = (root, width=None, height=None, measure=None))]
    fn compute(
        &mut self,
        root: u64,
        width: Option<f32>,
        height: Option<f32>,
        measure: Option<Bound<'_, PyAny>>,
    ) -> PyResult<LaidOut> {
        let mut raised: Option<PyErr> = None;
        let room = |extent: Extent| match extent {
            Extent::Within(length) => length,
            Extent::Least => 0.0,
            Extent::Most => f32::INFINITY,
        };
        let laid_out = self
            .texts
            .get_mut()?
            .compute(self.inner.get_mut()?, root, width, height, |content, known, offered| {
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
            });
        // What `measure` raised is told before any refusal: it is the sketch's own.
        if let Some(problem) = raised {
            return Err(problem);
        }
        let held = self.texts.get()?;
        let texts = laid_out.map_err(|problem| if held.busy() { busy() } else { refused(problem) })?;
        let changed = self.inner.get_mut()?.changed(root.into()).map_err(refused)?;
        let changed =
            changed.into_iter().map(|node| Ok((node.into(), self.placed(node.into())?))).collect::<PyResult<_>>()?;
        Ok((changed, texts))
    }

    /// Where the last layout put a box.
    fn placed(&self, node: u64) -> PyResult<Placed> {
        let layout = self.inner.get()?.layout(node.into()).map_err(refused)?;
        let (padding, border) = (layout.padding, layout.border);
        Ok((
            (layout.location.x, layout.location.y, layout.size.width, layout.size.height),
            (padding.top, padding.right, padding.bottom, padding.left),
            (border.top, border.right, border.bottom, border.left),
        ))
    }

    /// The properties `give` and `set` take.
    #[staticmethod]
    fn properties() -> Vec<&'static str> {
        sigil_layout::PROPERTIES.to_vec()
    }
}
