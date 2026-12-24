use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::PyDict;
use sigil_elements::{Drawing, Draws, Error, NodeId, Part, Parts, Placing, Redrawn};

use crate::convert::affine;
use crate::outline::Path;
use crate::picture::{Picture, blend};

/// A placing as it crosses: the element, its transform, its depth, its
/// opacity, its blend, its blur and whether it is hidden.
type Placed = (u64, [f64; 6], f64, f32, String, f32, bool);

/// Parts drawn otherwise for one reading: the element, the part, the picture.
type Given<'py> = Vec<(u64, u8, PyRef<'py, Picture>)>;

fn refused(error: Error) -> PyErr {
    PyValueError::new_err(error.to_string())
}

/// One part by its number, which is that of the set holding it alone.
fn part(number: u8) -> PyResult<Part> {
    Part::ALL
        .into_iter()
        .find(|part| Parts::from(*part).bits() == number)
        .ok_or_else(|| PyValueError::new_err(format!("{number} is no part of an element: use Tree.CUT to Tree.EFFECT")))
}

fn parts(number: u8) -> PyResult<Parts> {
    Parts::from_bits(number)
        .ok_or_else(|| PyValueError::new_err(format!("{number} names parts no element has: use Tree.CUT to Tree.EFFECT")))
}

fn picture(picture: sigil_picture::Picture) -> Picture {
    Picture { inner: picture.into() }
}

/// What is painted for each element of a tree, kept from one paint to the
/// next. Elements are the numbers the tree hands out.
#[pyclass(module = "sigil._native")]
pub(crate) struct Tree {
    inner: sigil_elements::Tree,
}

impl Tree {
    fn redrawn(&self, drawn: Given<'_>) -> PyResult<Redrawn<'_>> {
        let given = drawn.into_iter().map(|(node, number, picture)| Ok((node.into(), part(number)?, (*picture.inner).clone())));
        self.inner.redrawn(given.collect::<PyResult<_>>()?).map_err(refused)
    }
}

#[pymethods]
impl Tree {
    #[classattr]
    const CUT: u8 = Parts::CUT.bits();
    #[classattr]
    const BOX: u8 = Parts::BOX.bits();
    #[classattr]
    const CONTENT: u8 = Parts::CONTENT.bits();
    #[classattr]
    const STEPS: u8 = Parts::STEPS.bits();
    #[classattr]
    const OVER: u8 = Parts::OVER.bits();
    #[classattr]
    const EFFECT: u8 = Parts::EFFECT.bits();

    #[new]
    fn new() -> Self {
        Self { inner: sigil_elements::Tree::new() }
    }

    fn __len__(&self) -> usize {
        self.inner.len()
    }

    /// Adds an element that draws nothing, the last of those `parent` holds,
    /// or the root of a tree that has none.
    #[pyo3(signature = (parent=None))]
    fn mount(&mut self, parent: Option<u64>) -> PyResult<u64> {
        self.inner.mount(parent.map(Into::into)).map(Into::into).map_err(refused)
    }

    /// States the whole of what an element holds, in order. One that another
    /// element held goes over to this one. None that this one held may be
    /// left out: let go of it first.
    fn order(&mut self, node: u64, children: Vec<u64>) -> PyResult<()> {
        let children: Vec<NodeId> = children.into_iter().map(Into::into).collect();
        self.inner.order(node.into(), &children).map_err(refused)
    }

    /// Lets go of elements, each with all it holds.
    fn release(&mut self, nodes: Vec<u64>) -> PyResult<()> {
        let nodes: Vec<NodeId> = nodes.into_iter().map(Into::into).collect();
        self.inner.release(&nodes).map_err(refused)
    }

    /// Says what is drawn for elements, each as `(node, parts, always,
    /// paints_children)`: the parts it draws, those of them asked for at
    /// every paint, and whether its steps paint what it holds.
    fn draws(&mut self, draws: Vec<(u64, u8, u8, bool)>) -> PyResult<()> {
        let draws = draws.into_iter().map(|(node, drawn, always, paints_children)| {
            Ok((node.into(), Draws { parts: parts(drawn)?, always: parts(always)?, paints_children }))
        });
        self.inner.draws(&draws.collect::<PyResult<Vec<_>>>()?).map_err(refused)
    }

    /// Says where and how elements are laid down in what holds them, each as
    /// `(node, transform, depth, opacity, blend, blur, hidden)`. One given
    /// the placing it has changes nothing.
    fn place(&mut self, placings: Vec<Placed>) -> PyResult<()> {
        let placings = placings.into_iter().map(|(node, transform, depth, opacity, name, blur, hidden)| {
            let transform = affine(Some(transform));
            Ok((node.into(), Placing { transform, depth, opacity, blend: blend(&name)?, blur, hidden }))
        });
        self.inner.place(&placings.collect::<PyResult<Vec<_>>>()?).map_err(refused)
    }

    /// Marks parts that would now be drawn otherwise, each element as
    /// `(node, parts)`. One made while the tree is painted is of the next
    /// paint.
    fn mark(&mut self, marks: Vec<(u64, u8)>) -> PyResult<()> {
        let marks = marks.into_iter().map(|(node, marked)| Ok((node.into(), parts(marked)?)));
        self.inner.mark(&marks.collect::<PyResult<Vec<_>>>()?).map_err(refused)
    }

    /// The parts to draw, as `(node, part)` in the order they are painted,
    /// in the whole tree or in what the element `within` holds, and with
    /// `itself` in that element too.
    #[pyo3(signature = (within=None, itself=false))]
    fn asks(&mut self, within: Option<u64>, itself: bool) -> PyResult<Vec<(u64, u8)>> {
        let asks = self.inner.asks(within.map(Into::into), itself).map_err(refused)?;
        Ok(asks.into_iter().map(|(node, part)| (node.into(), Parts::from(part).bits())).collect())
    }

    /// Every part of what the element `within` holds, and with `itself` of
    /// that element too, good or not, for a reading of the tree with any of
    /// them drawn otherwise.
    #[pyo3(signature = (within, itself=false))]
    fn every(&mut self, within: u64, itself: bool) -> PyResult<Vec<(u64, u8)>> {
        let every = self.inner.every(within.into(), itself).map_err(refused)?;
        Ok(every.into_iter().map(|(node, part)| (node.into(), Parts::from(part).bits())).collect())
    }

    /// Takes parts that were drawn, each as `(node, part, picture,
    /// volatile)` with the picture drawn from the element's own corner, and
    /// whether something was read in drawing it that the tree is not told
    /// the changes of, so that it is asked for at every paint. The whole
    /// batch is taken or none of it.
    fn drawn(&mut self, drawings: Vec<(u64, u8, PyRef<'_, Picture>, bool)>) -> PyResult<()> {
        let drawings = drawings.into_iter().map(|(node, number, picture, volatile)| {
            Ok(Drawing { node: node.into(), part: part(number)?, picture: (*picture.inner).clone(), volatile })
        });
        self.inner.drawn(drawings.collect::<PyResult<_>>()?).map_err(refused)
    }

    /// Takes the edge what an element holds is cut to, from its own corner.
    fn cut(&mut self, node: u64, edge: &Path) -> PyResult<()> {
        self.inner.cut(node.into(), edge.inner.clone()).map_err(refused)
    }

    /// The whole tree as it stands on the surface, which ends the paint.
    fn picture(&mut self, py: Python<'_>) -> PyResult<Picture> {
        py.detach(|| self.inner.picture()).map(picture).map_err(refused)
    }

    /// The whole as `picture` last answered it, with other pictures in place
    /// of what some elements and all they hold draw, each as `(node,
    /// picture)` from the element's own corner. Nothing of it is kept.
    fn picture_with(&self, pictures: Vec<(u64, PyRef<'_, Picture>)>) -> PyResult<Picture> {
        let pictures = pictures.into_iter().map(|(node, picture)| (node.into(), (*picture.inner).clone()));
        self.inner.picture_with(pictures.collect()).map(picture).map_err(refused)
    }

    /// All an element and what it holds draw, from its own corner: what an
    /// effect of it is made of. `drawn` gives parts, each as `(node, part,
    /// picture)`, that stand in place of the kept ones for this reading.
    #[pyo3(signature = (node, drawn=None))]
    fn inside(&mut self, node: u64, drawn: Option<Given<'_>>) -> PyResult<Picture> {
        let node = node.into();
        let drawing = match drawn {
            Some(drawn) => self.redrawn(drawn)?.inside(node),
            None => self.inner.inside(node),
        };
        drawing.map(picture).map_err(refused)
    }

    /// What is laid down for an element, from its own corner: all that it and
    /// what it holds draw, or what its effect makes of that. `drawn` is as
    /// for `inside`.
    #[pyo3(signature = (node, drawn=None))]
    fn whole_of(&mut self, node: u64, drawn: Option<Given<'_>>) -> PyResult<Picture> {
        let node = node.into();
        let drawing = match drawn {
            Some(drawn) => self.redrawn(drawn)?.whole_of(node),
            None => self.inner.whole_of(node),
        };
        drawing.map(picture).map_err(refused)
    }

    /// What was last handed over for a part of an element, or `None`.
    fn part(&self, node: u64, number: u8) -> PyResult<Option<Picture>> {
        Ok(self.inner.part(node.into(), part(number)?).map_err(refused)?.map(picture))
    }

    /// What an element holds, cut as the element cuts it, from its own
    /// corner: what steps that paint it lay down. `drawn` is as for
    /// `inside`.
    #[pyo3(signature = (node, drawn=None))]
    fn children(&mut self, node: u64, drawn: Option<Given<'_>>) -> PyResult<Picture> {
        let node = node.into();
        let drawing = match drawn {
            Some(drawn) => self.redrawn(drawn)?.children(node),
            None => self.inner.children(node),
        };
        drawing.map(picture).map_err(refused)
    }

    /// All that is painted before an element, every layer it stands in
    /// closed: of the whole surface, or of the element `within`, from that
    /// one's corner. `drawn` is as for `inside`, and `over` is what the
    /// element itself drew so far, painted over the rest.
    #[pyo3(signature = (node, within=None, drawn=None, over=None))]
    fn beneath(
        &mut self,
        node: u64,
        within: Option<u64>,
        drawn: Option<Given<'_>>,
        over: Option<&Picture>,
    ) -> PyResult<Picture> {
        let (node, within) = (node.into(), within.map(Into::into));
        let over = over.map(|over| &*over.inner);
        let drawing = match drawn {
            Some(drawn) => self.redrawn(drawn)?.beneath(node, within, over),
            None => self.inner.beneath(node, within, over),
        };
        drawing.map(picture).map_err(refused)
    }

    /// The transform an element is drawn under on the surface, or from the
    /// corner of the element `within`.
    #[pyo3(signature = (node, within=None))]
    fn placement(&self, node: u64, within: Option<u64>) -> PyResult<(f64, f64, f64, f64, f64, f64)> {
        let placement = self.inner.placement(node.into(), within.map(Into::into)).map_err(refused)?;
        Ok(placement.as_coeffs().into())
    }

    /// The numbers of the paints in which what each of some elements draws,
    /// and its placing, were last another, as `(drawing, placing)`.
    fn changes(&self, nodes: Vec<u64>) -> PyResult<Vec<(u64, u64)>> {
        let changes = nodes.into_iter().map(|node| self.inner.changes(node.into()).map_err(refused));
        changes.map(|changes| changes.map(|each| (each.drawing, each.placing))).collect()
    }

    /// The number of the paint to come, or under way.
    #[getter]
    fn paint(&self) -> u64 {
        self.inner.paint()
    }

    /// What the tree did since it was made: how many parts it asked for, how
    /// many came out unchanged, how many lists it wrote, how many elements
    /// it kept in them and how many it visited.
    fn counts<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyDict>> {
        let sigil_elements::Counts { asked, unchanged, written, kept, visited } = self.inner.counts();
        let counts = PyDict::new(py);
        for (name, count) in
            [("asked", asked), ("unchanged", unchanged), ("written", written), ("kept", kept), ("visited", visited)]
        {
            counts.set_item(name, count)?;
        }
        Ok(counts)
    }
}
