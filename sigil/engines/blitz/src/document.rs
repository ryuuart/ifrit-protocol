//! A document of a fixed size and the verbs that change and question it.

use std::collections::HashMap;
use std::sync::Arc;

use blitz_dom::{
    Attribute, BaseDocument, DocumentConfig, LocalName, NodeId, QualName, UserAgentStylesheet, ns,
};
use blitz_html::{HtmlDocument, HtmlProvider};
use blitz_traits::shell::{ColorScheme, Viewport};

use crate::boundary::Surface;
use crate::canvas::Canvas;
use crate::declaration::check_declaration;
use crate::fonts::{Fonts, Identities};
use crate::recorder::Recorder;

/// What a page adds beneath an author's styles: the document fills the page
/// edge to edge, where a browser would leave a margin around the body.
const PAGE_STYLES: &str = "html, body { margin: 0; height: 100%; }";

/// A document laid out at a fixed size, changed node by node.
///
/// A node crosses as its number in the document's tree. Styles are CSS:
/// properties set on a node are its inline style, and style sheets added
/// to the page select nodes as CSS does. Transitions and animations advance
/// with the time given to `update`, which is the taker's clock and never
/// the wall's.
pub(crate) struct Document {
    document: BaseDocument,
    width: u32,
    height: u32,
    identities: Identities,
    /// The marker of each node that is a canvas.
    markers: HashMap<NodeId, u64>,
    /// The node, as it crosses, that each canvas marker stands for.
    canvases: HashMap<u64, u64>,
}

impl Document {
    /// A page parsed from HTML, `<style>` elements included. Anything the
    /// markup names by URL is not fetched.
    pub(crate) fn from_html(html: &str, width: u32, height: u32, fonts: &Fonts) -> Self {
        let config = DocumentConfig {
            viewport: Some(Viewport::new(width, height, 1.0, ColorScheme::Light)),
            font_ctx: Some(fonts.context()),
            html_parser_provider: Some(Arc::new(HtmlProvider)),
            ua_stylesheets: vec![
                UserAgentStylesheet::default_sheet(),
                UserAgentStylesheet::parse(PAGE_STYLES),
            ],
            ..DocumentConfig::default()
        };
        Self {
            document: HtmlDocument::from_html(html, config).into_inner(),
            width,
            height,
            identities: fonts.identities(),
            markers: HashMap::new(),
            canvases: HashMap::new(),
        }
    }

    pub(crate) fn resize(&mut self, width: u32, height: u32) {
        self.width = width;
        self.height = height;
        self.document
            .set_viewport(Viewport::new(width, height, 1.0, ColorScheme::Light));
    }

    /// The node content is appended to: the body, or the root element when
    /// there is no body.
    pub(crate) fn root(&self) -> u64 {
        let body = self.document.query_selector("body").ok().flatten();
        body.unwrap_or_else(|| self.document.root_element().id)
            .as_u64()
    }

    pub(crate) fn create_element(&mut self, tag: &str) -> u64 {
        let name = QualName::new(None, ns!(html), LocalName::from(tag));
        self.document
            .mutate()
            .create_element(name, Vec::<Attribute>::new())
            .as_u64()
    }

    pub(crate) fn create_text(&mut self, text: &str) -> u64 {
        self.document.mutate().create_text_node(text).as_u64()
    }

    pub(crate) fn append(&mut self, parent: u64, child: u64) -> Result<(), String> {
        let parent = self.known(parent)?;
        let child = self.known(child)?;
        self.document.mutate().append_children(parent, &[child]);
        Ok(())
    }

    pub(crate) fn insert_before(&mut self, sibling: u64, node: u64) -> Result<(), String> {
        let sibling = self.known(sibling)?;
        let node = self.known(node)?;
        self.document.mutate().insert_nodes_before(sibling, &[node]);
        Ok(())
    }

    /// Takes a node and everything under it out of the document for good,
    /// and returns the canvases that went with it.
    pub(crate) fn remove(&mut self, node: u64) -> Result<Vec<u64>, String> {
        let node = self.known(node)?;
        let mut gone = Vec::new();
        let mut stack = vec![node];
        while let Some(id) = stack.pop() {
            if let Some(marker) = self.markers.remove(&id) {
                self.canvases.remove(&marker);
                gone.push(id.as_u64());
            }
            if let Some(found) = self.document.get_node(id) {
                stack.extend(found.children.iter().copied());
            }
        }
        self.document.mutate().remove_and_drop_node(node);
        Ok(gone)
    }

    pub(crate) fn set_text(&mut self, node: u64, text: &str) -> Result<(), String> {
        let node = self.known(node)?;
        self.document.mutate().set_node_text(node, text);
        Ok(())
    }

    pub(crate) fn set_attribute(
        &mut self,
        node: u64,
        name: &str,
        value: &str,
    ) -> Result<(), String> {
        let node = self.element(node)?;
        self.document
            .mutate()
            .set_attribute(node, attribute(name), value);
        Ok(())
    }

    pub(crate) fn remove_attribute(&mut self, node: u64, name: &str) -> Result<(), String> {
        let node = self.element(node)?;
        self.document
            .mutate()
            .clear_attribute(node, attribute(name));
        Ok(())
    }

    /// Sets one property of an element's inline style. A property that does
    /// not exist, or a value it cannot take, is refused and changes nothing.
    pub(crate) fn set_style(
        &mut self,
        node: u64,
        property: &str,
        value: &str,
    ) -> Result<(), String> {
        let node = self.element(node)?;
        check_declaration(property, value)?;
        self.document
            .mutate()
            .set_style_property(node, property, value);
        Ok(())
    }

    pub(crate) fn remove_style(&mut self, node: u64, property: &str) -> Result<(), String> {
        let node = self.element(node)?;
        self.document.mutate().remove_style_property(node, property);
        Ok(())
    }

    pub(crate) fn set_inner_html(&mut self, node: u64, html: &str) -> Result<(), String> {
        let node = self.element(node)?;
        self.document.mutate().set_inner_html(node, html);
        Ok(())
    }

    /// Adds a style sheet to the document and returns the node that holds
    /// it; removing that node takes the sheet's rules away again.
    pub(crate) fn add_stylesheet(&mut self, css: &str) -> Result<u64, String> {
        let head = self
            .document
            .query_selector("head")
            .ok()
            .flatten()
            .ok_or_else(|| "the document has no head to hold a style sheet".to_owned())?;
        let mut mutator = self.document.mutate();
        let style = mutator.create_element(
            QualName::new(None, ns!(html), LocalName::from("style")),
            Vec::<Attribute>::new(),
        );
        let text = mutator.create_text_node(css);
        mutator.append_children(style, &[text]);
        mutator.append_children(head, &[style]);
        Ok(style.as_u64())
    }

    /// Makes an element a canvas: its box is laid out as any element's, and
    /// painting it tells the taker where the canvas's own picture goes.
    pub(crate) fn set_canvas(&mut self, node: u64) -> Result<(), String> {
        let id = self.element(node)?;
        if !self.markers.contains_key(&id) {
            let canvas = Canvas::new();
            let marker = canvas.marker();
            self.document
                .mutate()
                .set_custom_widget(id, Box::new(canvas));
            self.markers.insert(id, marker);
            self.canvases.insert(marker, node);
        }
        Ok(())
    }

    /// The first node a CSS selector matches, in document order.
    pub(crate) fn query(&self, selector: &str) -> Result<Option<u64>, String> {
        self.document
            .query_selector(selector)
            .map(|found| found.map(NodeId::as_u64))
            .map_err(|_| format!("'{selector}' is not a CSS selector"))
    }

    /// Every node a CSS selector matches, in document order.
    pub(crate) fn query_all(&self, selector: &str) -> Result<Vec<u64>, String> {
        self.document
            .query_selector_all(selector)
            .map(|found| found.into_iter().map(NodeId::as_u64).collect())
            .map_err(|_| format!("'{selector}' is not a CSS selector"))
    }

    /// Resolves styles and layout as of `seconds` on the taker's clock.
    pub(crate) fn update(&mut self, seconds: f64) {
        self.document.resolve(seconds);
    }

    pub(crate) fn is_animating(&self) -> bool {
        self.document.is_animating()
    }

    /// Where a node's border box sits on the page as x0, y0, x1, y1, as of
    /// the last update.
    pub(crate) fn bounds(&self, node: u64) -> Option<[f64; 4]> {
        let rect = self
            .document
            .get_client_bounding_rect(NodeId::from_u64(node))?;
        Some([rect.x, rect.y, rect.x + rect.width, rect.y + rect.height])
    }

    /// The value a property resolved to on an element, as CSS text, as of
    /// the last update.
    pub(crate) fn style(&self, node: u64, property: &str) -> Result<String, String> {
        let node = self.element(node)?;
        Ok(self.document.resolved_style_value(node, property))
    }

    /// Paints the page into `surface`, as of the last update.
    pub(crate) fn paint(&mut self, surface: &Surface<'_>) {
        let mut recorder = Recorder {
            surface,
            canvases: &self.canvases,
            identities: &self.identities,
            open: Vec::new(),
        };
        blitz_paint::paint_scene(
            &mut recorder,
            &mut self.document,
            1.0,
            self.width,
            self.height,
            0,
            0,
        );
    }

    fn known(&self, node: u64) -> Result<NodeId, String> {
        let id = NodeId::from_u64(node);
        match self.document.get_node(id) {
            Some(_) => Ok(id),
            None => Err(format!("node {node} is not in this page")),
        }
    }

    fn element(&self, node: u64) -> Result<NodeId, String> {
        let id = NodeId::from_u64(node);
        match self.document.get_node(id) {
            Some(found) if found.is_element() => Ok(id),
            Some(_) => Err(format!("node {node} is text, not an element")),
            None => Err(format!("node {node} is not in this page")),
        }
    }
}

fn attribute(name: &str) -> QualName {
    QualName::new(None, ns!(), LocalName::from(name))
}
