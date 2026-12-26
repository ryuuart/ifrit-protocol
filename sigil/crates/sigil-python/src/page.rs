use pyo3::prelude::*;
use sigil_page::Node;

use std::path::PathBuf;

use crate::convert::{failed, refused};
use crate::own_thread::OwnThread;
use crate::picture::Picture;

/// A document styled by CSS. Nodes are the numbers the page hands out.
#[pyclass(module = "sigil._native")]
pub(crate) struct Page {
    inner: OwnThread<sigil_page::Page>,
}

#[pymethods]
impl Page {
    /// An empty page. Raises when the page engine cannot be loaded.
    #[new]
    fn new(width: u32, height: u32) -> PyResult<Self> {
        let inner = sigil_page::Page::new(width, height).map_err(failed)?;
        Ok(Self { inner: OwnThread::new("a Page", inner) })
    }

    /// A page parsed from HTML. Raises when the page engine cannot be loaded.
    #[staticmethod]
    fn from_html(html: &str, width: u32, height: u32) -> PyResult<Self> {
        let inner = sigil_page::Page::from_html(html, width, height).map_err(failed)?;
        Ok(Self { inner: OwnThread::new("a Page", inner) })
    }

    #[getter]
    fn size(&self) -> PyResult<(u32, u32)> {
        Ok(self.inner.get()?.size())
    }

    fn resize(&mut self, width: u32, height: u32) -> PyResult<()> {
        self.inner.get_mut()?.resize(width, height);
        Ok(())
    }

    fn root(&self) -> PyResult<u64> {
        Ok(self.inner.get()?.root().id())
    }

    fn create_element(&mut self, tag: &str) -> PyResult<u64> {
        Ok(self.inner.get_mut()?.create_element(tag).id())
    }

    fn create_text(&mut self, text: &str) -> PyResult<u64> {
        Ok(self.inner.get_mut()?.create_text(text).id())
    }

    fn append(&mut self, parent: u64, child: u64) -> PyResult<()> {
        self.inner.get_mut()?.append(Node::from_id(parent), Node::from_id(child)).map_err(refused)
    }

    fn insert_before(&mut self, sibling: u64, node: u64) -> PyResult<()> {
        self.inner
            .get_mut()?
            .insert_before(Node::from_id(sibling), Node::from_id(node))
            .map_err(refused)
    }

    fn remove(&mut self, node: u64) -> PyResult<()> {
        self.inner.get_mut()?.remove(Node::from_id(node)).map_err(refused)
    }

    fn set_text(&mut self, node: u64, text: &str) -> PyResult<()> {
        self.inner.get_mut()?.set_text(Node::from_id(node), text).map_err(refused)
    }

    fn set_attribute(&mut self, node: u64, name: &str, value: &str) -> PyResult<()> {
        self.inner.get_mut()?.set_attribute(Node::from_id(node), name, value).map_err(refused)
    }

    fn remove_attribute(&mut self, node: u64, name: &str) -> PyResult<()> {
        self.inner.get_mut()?.remove_attribute(Node::from_id(node), name).map_err(refused)
    }

    fn set_style(&mut self, node: u64, property: &str, value: &str) -> PyResult<()> {
        self.inner.get_mut()?.set_style(Node::from_id(node), property, value).map_err(refused)
    }

    fn remove_style(&mut self, node: u64, property: &str) -> PyResult<()> {
        self.inner.get_mut()?.remove_style(Node::from_id(node), property).map_err(refused)
    }

    fn set_inner_html(&mut self, node: u64, html: &str) -> PyResult<()> {
        self.inner.get_mut()?.set_inner_html(Node::from_id(node), html).map_err(refused)
    }

    fn add_stylesheet(&mut self, css: &str) -> PyResult<u64> {
        self.inner.get_mut()?.add_stylesheet(css).map(Node::id).map_err(refused)
    }

    fn set_canvas(&mut self, node: u64, picture: &Picture) -> PyResult<()> {
        self.inner
            .get_mut()?
            .set_canvas(Node::from_id(node), (*picture.inner).clone())
            .map_err(refused)
    }

    fn query(&self, selector: &str) -> PyResult<Option<u64>> {
        self.inner.get()?.query(selector).map(|found| found.map(Node::id)).map_err(refused)
    }

    fn query_all(&self, selector: &str) -> PyResult<Vec<u64>> {
        self.inner
            .get()?
            .query_all(selector)
            .map(|found| found.into_iter().map(Node::id).collect())
            .map_err(refused)
    }

    /// Resolves styles and layout as of `time`, in seconds on the caller's clock.
    fn update(&mut self, time: f64) -> PyResult<()> {
        self.inner.get_mut()?.update(time);
        Ok(())
    }

    fn is_animating(&self) -> PyResult<bool> {
        Ok(self.inner.get()?.is_animating())
    }

    /// An element's border box as `(x, y, width, height)`.
    fn bounds(&self, node: u64) -> PyResult<Option<(f64, f64, f64, f64)>> {
        let bounds = self.inner.get()?.bounds(Node::from_id(node));
        Ok(bounds.map(|bounds| (bounds.x0, bounds.y0, bounds.width(), bounds.height())))
    }

    /// The value a property resolved to on an element, as CSS text.
    fn style(&self, node: u64, property: &str) -> PyResult<String> {
        self.inner.get()?.style(Node::from_id(node), property).map_err(refused)
    }

    /// The page as a picture, as of the last `update`.
    fn paint(&mut self) -> PyResult<Picture> {
        Ok(Picture {
            inner: self.inner.get_mut()?.paint().into(),
        })
    }
}

/// Checks one CSS declaration with the parser that cascades a page's styles.
/// Raises too when the page engine cannot be loaded.
#[pyfunction]
pub(crate) fn check_declaration(property: &str, value: &str) -> PyResult<()> {
    sigil_page::check_declaration(property, value).map_err(refused)
}

/// Whether the page engine library can be found and loaded.
#[pyfunction]
pub(crate) fn has_page_engine() -> bool {
    sigil_page::available()
}

/// Names a directory the page engine library may be found in, after the
/// file `SIGIL_PAGE_ENGINE` names.
#[pyfunction]
pub(crate) fn set_page_engine_directory(directory: PathBuf) {
    sigil_page::set_engine_directory(directory);
}
