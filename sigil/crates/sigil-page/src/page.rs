use std::collections::HashMap;
use std::fmt;
use std::sync::Arc;

use anyrender::{AntiAliasing, PaintScene, Scene};
use blitz_dom::node::ComputedStyles;
use blitz_dom::{
    Attribute, BaseDocument, DocumentConfig, LocalName, NodeId, QualName, UserAgentStylesheet,
    Widget, ns,
};
use blitz_html::{HtmlDocument, HtmlProvider};
use blitz_traits::shell::{ColorScheme, Viewport};
use parley::FontContext;
use parley::fontique::{Collection, CollectionOptions, SourceCache};
use sigil_core::{Error, Result};
use sigil_picture::Picture;
use sigil_picture::kurbo::{Affine, Rect};
use sigil_picture::peniko::{Blob, Fill, ImageAlphaType, ImageBrush, ImageData, ImageFormat};

use crate::css::check_declaration;
use crate::recorder::{Images, Recorder};

/// What a page adds beneath an author's styles: the document fills the page
/// edge to edge, where a browser would leave a margin around the body.
const PAGE_STYLES: &str = "html, body { margin: 0; height: 100%; }";

thread_local! {
    /// The fonts installed on this machine, searched once for every page
    /// made on this thread. Documents that each opened a collection of
    /// their own would load a face once a document, and the same text on
    /// two pages would paint as pictures that do not compare equal.
    static FONTS: FontContext = installed_fonts();
}

fn installed_fonts() -> FontContext {
    let mut fonts = FontContext {
        collection: Collection::new(CollectionOptions {
            shared: true,
            system_fonts: true,
        }),
        source_cache: SourceCache::new_shared(),
    };
    // The face list markers are drawn in, which a document adds only to a
    // collection it opens for itself.
    fonts
        .collection
        .register_fonts(Blob::new(Arc::new(blitz_dom::BULLET_FONT) as _), None);
    fonts
}

/// One node of a page: an element or a run of text. A node is a handle; it
/// stays valid until it is removed.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct Node(NodeId);

impl Node {
    /// The number the page knows the node by.
    pub fn id(self) -> u64 {
        self.0.as_u64()
    }

    /// The node a page gave this number to. A number no page gave out is a
    /// node no page knows, and every verb refuses it.
    pub fn from_id(id: u64) -> Self {
        Self(NodeId::from_u64(id))
    }
}

/// A document of a fixed size.
///
/// A page is changed through its node verbs, brought up to date with
/// [`update`], and turned into a drawing with [`paint`]. Styles are CSS:
/// properties set on a node are that node's inline style, and style sheets
/// added to the page select nodes by tag, class, id and state as CSS does.
/// Transitions and animations declared in CSS advance with the time given
/// to `update`, which is the caller's clock and never the wall's.
///
/// [`update`]: Page::update
/// [`paint`]: Page::paint
pub struct Page {
    document: BaseDocument,
    width: u32,
    height: u32,
    images: Images,
    /// The picture each canvas box shows, by the identity of its marker.
    canvases: HashMap<u64, Arc<Picture>>,
    /// The marker of each node that is a canvas.
    markers: HashMap<NodeId, u64>,
}

impl Page {
    /// An empty page: a body with nothing in it.
    pub fn new(width: u32, height: u32) -> Self {
        Self::from_html("<!DOCTYPE html><html><head></head><body></body></html>", width, height)
    }

    /// A page parsed from HTML, `<style>` elements included. Anything the
    /// markup names by URL is not fetched. A family the styles name is
    /// found among the fonts installed on this machine.
    pub fn from_html(html: &str, width: u32, height: u32) -> Self {
        let config = DocumentConfig {
            viewport: Some(Viewport::new(width, height, 1.0, ColorScheme::Light)),
            font_ctx: Some(FONTS.with(FontContext::clone)),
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
            images: Images::default(),
            canvases: HashMap::new(),
            markers: HashMap::new(),
        }
    }

    pub fn size(&self) -> (u32, u32) {
        (self.width, self.height)
    }

    /// Changes the size the document is laid out to.
    pub fn resize(&mut self, width: u32, height: u32) {
        self.width = width;
        self.height = height;
        self.document.set_viewport(Viewport::new(width, height, 1.0, ColorScheme::Light));
    }

    /// The node content is appended to: the document's body.
    pub fn root(&self) -> Node {
        let body = self.document.query_selector("body").ok().flatten();
        Node(body.unwrap_or_else(|| self.document.root_element().id))
    }

    /// A new element, not yet in the document.
    pub fn create_element(&mut self, tag: &str) -> Node {
        let name = QualName::new(None, ns!(html), LocalName::from(tag));
        Node(self.document.mutate().create_element(name, Vec::<Attribute>::new()))
    }

    /// A new run of text, not yet in the document.
    pub fn create_text(&mut self, text: &str) -> Node {
        Node(self.document.mutate().create_text_node(text))
    }

    /// Makes `child` the last child of `parent`, moving it if it is
    /// elsewhere in the document.
    pub fn append(&mut self, parent: Node, child: Node) -> Result<()> {
        self.known(parent)?;
        self.known(child)?;
        self.document.mutate().append_children(parent.0, &[child.0]);
        Ok(())
    }

    /// Puts `node` immediately before `sibling`, moving it if it is
    /// elsewhere in the document.
    pub fn insert_before(&mut self, sibling: Node, node: Node) -> Result<()> {
        self.known(sibling)?;
        self.known(node)?;
        self.document.mutate().insert_nodes_before(sibling.0, &[node.0]);
        Ok(())
    }

    /// Takes a node and everything under it out of the document for good.
    pub fn remove(&mut self, node: Node) -> Result<()> {
        self.known(node)?;
        let mut stack = vec![node.0];
        while let Some(id) = stack.pop() {
            if let Some(marker) = self.markers.remove(&id) {
                self.canvases.remove(&marker);
            }
            if let Some(node) = self.document.get_node(id) {
                stack.extend(node.children.iter().copied());
            }
        }
        self.document.mutate().remove_and_drop_node(node.0);
        Ok(())
    }

    /// Replaces the text of a text node.
    pub fn set_text(&mut self, node: Node, text: &str) -> Result<()> {
        self.known(node)?;
        self.document.mutate().set_node_text(node.0, text);
        Ok(())
    }

    /// Sets an attribute, such as `class`, `id` or an image's `src`.
    pub fn set_attribute(&mut self, node: Node, name: &str, value: &str) -> Result<()> {
        self.element(node)?;
        self.document.mutate().set_attribute(node.0, attribute(name), value);
        Ok(())
    }

    pub fn remove_attribute(&mut self, node: Node, name: &str) -> Result<()> {
        self.element(node)?;
        self.document.mutate().clear_attribute(node.0, attribute(name));
        Ok(())
    }

    /// Sets one property of an element's inline style. A property that does
    /// not exist, or a value it cannot take, is refused and changes nothing.
    pub fn set_style(&mut self, node: Node, property: &str, value: &str) -> Result<()> {
        self.element(node)?;
        check_declaration(property, value)?;
        self.document.mutate().set_style_property(node.0, property, value);
        Ok(())
    }

    pub fn remove_style(&mut self, node: Node, property: &str) -> Result<()> {
        self.element(node)?;
        self.document.mutate().remove_style_property(node.0, property);
        Ok(())
    }

    /// Replaces an element's content with parsed HTML.
    pub fn set_inner_html(&mut self, node: Node, html: &str) -> Result<()> {
        self.element(node)?;
        self.document.mutate().set_inner_html(node.0, html);
        Ok(())
    }

    /// Adds a style sheet to the document and returns the node that holds
    /// it; removing that node takes the sheet's rules away again.
    pub fn add_stylesheet(&mut self, css: &str) -> Result<Node> {
        let head = self
            .document
            .query_selector("head")
            .ok()
            .flatten()
            .ok_or_else(|| Error::new("the document has no head to hold a style sheet"))?;
        let mut mutator = self.document.mutate();
        let style = mutator.create_element(
            QualName::new(None, ns!(html), LocalName::from("style")),
            Vec::<Attribute>::new(),
        );
        let text = mutator.create_text_node(css);
        mutator.append_children(style, &[text]);
        mutator.append_children(head, &[style]);
        Ok(Node(style))
    }

    /// Makes an element a canvas: `picture` is drawn in its content box,
    /// in that box's coordinates, in the element's place in the paint
    /// order, and replaces whatever picture the canvas showed before.
    pub fn set_canvas(&mut self, node: Node, picture: Picture) -> Result<()> {
        self.element(node)?;
        let marker = match self.markers.get(&node.0) {
            Some(marker) => *marker,
            None => {
                let canvas = Canvas::new();
                let marker = canvas.marker.data.id();
                self.document.mutate().set_custom_widget(node.0, Box::new(canvas));
                self.markers.insert(node.0, marker);
                marker
            }
        };
        self.canvases.insert(marker, Arc::new(picture));
        Ok(())
    }

    /// The first node a CSS selector matches, in document order.
    pub fn query(&self, selector: &str) -> Result<Option<Node>> {
        self.document
            .query_selector(selector)
            .map(|found| found.map(Node))
            .map_err(|_| Error::new(format!("'{selector}' is not a CSS selector")))
    }

    /// Every node a CSS selector matches, in document order.
    pub fn query_all(&self, selector: &str) -> Result<Vec<Node>> {
        self.document
            .query_selector_all(selector)
            .map(|found| found.into_iter().map(Node).collect())
            .map_err(|_| Error::new(format!("'{selector}' is not a CSS selector")))
    }

    /// Resolves styles and layout as of `seconds` on the caller's clock.
    /// Time only matters to transitions and animations; a page without
    /// them resolves the same at any time.
    pub fn update(&mut self, seconds: f64) {
        self.document.resolve(seconds);
    }

    /// Whether a transition or animation is under way, so that the page
    /// will look different at a later time with no change made to it.
    pub fn is_animating(&self) -> bool {
        self.document.is_animating()
    }

    /// Where an element's border box sits on the page, as of the last
    /// [`update`](Page::update).
    pub fn bounds(&self, node: Node) -> Option<Rect> {
        let rect = self.document.get_client_bounding_rect(node.0)?;
        Some(Rect::new(rect.x, rect.y, rect.x + rect.width, rect.y + rect.height))
    }

    /// The value a property resolved to on an element, as CSS text, as of
    /// the last [`update`](Page::update).
    pub fn style(&self, node: Node, property: &str) -> Result<String> {
        self.element(node)?;
        Ok(self.document.resolved_style_value(node.0, property))
    }

    /// The page as a drawing, as of the last [`update`](Page::update).
    pub fn paint(&mut self) -> Picture {
        let mut picture = Picture::new();
        self.images.begin();
        let mut recorder = Recorder {
            picture: &mut picture,
            images: &mut self.images,
            canvases: &self.canvases,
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
        picture
    }

    fn known(&self, node: Node) -> Result<()> {
        match self.document.get_node(node.0) {
            Some(_) => Ok(()),
            None => Err(Error::new(format!("node {} is not in this page", node.id()))),
        }
    }

    fn element(&self, node: Node) -> Result<()> {
        match self.document.get_node(node.0) {
            Some(found) if found.is_element() => Ok(()),
            Some(_) => Err(Error::new(format!("node {} is text, not an element", node.id()))),
            None => Err(Error::new(format!("node {} is not in this page", node.id()))),
        }
    }
}

impl fmt::Debug for Page {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Page")
            .field("width", &self.width)
            .field("height", &self.height)
            .finish_non_exhaustive()
    }
}

fn attribute(name: &str) -> QualName {
    QualName::new(None, ns!(), LocalName::from(name))
}

/// The widget behind a canvas box.
///
/// workaround: a widget paints into a recorded scene, and a recorded scene
/// keeps no paint of a kind its own renderers do not know, so the canvas
/// cannot hand its picture across as one. It paints a marker image instead,
/// one pixel that nothing else can hold, and the recorder puts the picture
/// where it finds the marker.
struct Canvas {
    marker: ImageData,
}

impl Canvas {
    fn new() -> Self {
        Self {
            marker: ImageData {
                data: Blob::new(Arc::new([0u8; 4])),
                format: ImageFormat::Rgba8,
                alpha_type: ImageAlphaType::Alpha,
                width: 1,
                height: 1,
            },
        }
    }
}

impl Widget for Canvas {
    fn paint(
        &mut self,
        _render_ctx: &mut dyn anyrender::RenderContext,
        _styles: &ComputedStyles,
        _width: u32,
        _height: u32,
        scale: f64,
    ) -> Scene {
        let mut scene = Scene::new();
        let brush = ImageBrush::new(self.marker.clone());
        scene.fill(
            Fill::NonZero,
            Affine::scale(scale),
            brush.as_ref(),
            None,
            &Rect::new(0.0, 0.0, 1.0, 1.0),
            AntiAliasing::Enabled,
        );
        scene
    }
}

#[cfg(test)]
mod tests {
    use sigil_core::Color;

    use super::*;

    /// The instrument face: its letters advance 0.6 em and its space
    /// advances 0.3 em.
    const INSTRUMENT: &str = "Sigil Instrument Sans";

    /// Sets every page of these tests in the instrument face.
    fn instrumented(mut page: Page) -> Page {
        assert!(
            sigil_text::Fonts::new().has(INSTRUMENT),
            "the font '{INSTRUMENT}' is not installed: run `python assets/fonts/install.py`"
        );
        page.add_stylesheet(&format!("body {{ font-family: '{INSTRUMENT}'; }}")).unwrap();
        page
    }

    fn marked_up(html: &str, width: u32, height: u32) -> Page {
        instrumented(Page::from_html(html, width, height))
    }

    fn empty(width: u32, height: u32) -> Page {
        instrumented(Page::new(width, height))
    }

    fn painted(page: &mut Page) -> String {
        page.update(0.0);
        page.paint().transcript()
    }

    #[test]
    fn a_document_paints_as_a_picture_that_says_what_its_css_asked_for() {
        let mut page = marked_up(
            r#"<style>
                 .card { margin: 20px; padding: 10px; width: 120px; background: #204060;
                         border-radius: 8px; color: white; font-size: 10px;
                         box-shadow: 0 4px 6px rgba(0, 0, 0, 0.5); }
                 .row { display: flex; gap: 10px; }
                 .dot { width: 20px; height: 20px; background: #f5d66e; }
               </style>
               <div class="card">ab c<div class="row"><div class="dot"></div><div class="dot" style="filter: blur(2px)"></div></div></div>"#,
            200,
            120,
        );
        assert_eq!(
            painted(&mut page),
            "fill rect (0, 0, 200, 120) #00000000\n\
             blurred rect (0, 4, 140, 54) radius 8 blur 3 #00000080 at (20, 20)\n\
             fill path of 9 in (0, 0, 140, 50) #204060 at (20, 20)\n\
             glyphs 4 size 10 from (0, 8) #ffffff at (30, 30)\n\
             fill rect (0, 0, 20, 20) #f5d66e at (30, 40)\n\
             layer clip rect (-6, -6, 26, 26) blur 2 at (60, 40)\n\
             \x20 fill rect (0, 0, 20, 20) #f5d66e at (60, 40)\n\
             end\n"
        );
    }

    #[test]
    fn nodes_built_one_at_a_time_paint_what_the_same_markup_paints() {
        let mut parsed = marked_up(
            r#"<div id="box" style="margin: 10px; width: 60px; font-size: 10px">ab</div>"#,
            100,
            50,
        );

        let mut built = empty(100, 50);
        let element = built.create_element("div");
        let text = built.create_text("ab");
        built.set_attribute(element, "id", "box").unwrap();
        for (property, value) in [("margin", "10px"), ("width", "60px"), ("font-size", "10px")] {
            built.set_style(element, property, value).unwrap();
        }
        built.append(element, text).unwrap();
        built.append(built.root(), element).unwrap();

        parsed.update(0.0);
        built.update(0.0);
        assert_eq!(built.paint(), parsed.paint());
        assert_eq!(built.query("#box").unwrap(), Some(element));
        assert_eq!(built.bounds(element), Some(Rect::new(10.0, 10.0, 70.0, 20.0)));
    }

    #[test]
    fn a_declaration_css_refuses_is_refused_with_the_reason_and_changes_nothing() {
        let mut page = empty(100, 50);
        let element = page.create_element("div");
        page.append(page.root(), element).unwrap();
        page.set_style(element, "width", "40px").unwrap();
        page.set_style(element, "height", "10px").unwrap();
        page.set_style(element, "background", "#f5d66e").unwrap();
        let before = painted(&mut page);

        let refused = page.set_style(element, "width", "wide").unwrap_err();
        assert_eq!(refused.message(), "'wide' is not a value 'width' takes");
        assert_eq!(painted(&mut page), before);

        let text = page.create_text("ab");
        let wrong = page.set_style(text, "color", "red").unwrap_err();
        assert!(wrong.message().ends_with("is text, not an element"), "{wrong}");
        let stale = page.set_text(Node::from_id(u64::MAX), "x").unwrap_err();
        assert!(stale.message().ends_with("is not in this page"), "{stale}");
    }

    #[test]
    fn a_style_sheet_styles_what_it_selects_until_it_is_removed() {
        let mut page = marked_up(
            r#"<div class="dot" style="width: 10px; height: 10px"></div>"#,
            100,
            50,
        );
        let plain = painted(&mut page);
        let sheet = page.add_stylesheet(".dot { background: #f5d66e; }").unwrap();
        assert_eq!(
            painted(&mut page),
            "fill rect (0, 0, 100, 50) #00000000\nfill rect (0, 0, 10, 10) #f5d66e\n"
        );
        page.remove(sheet).unwrap();
        assert_eq!(painted(&mut page), plain);
    }

    #[test]
    fn a_transition_advances_with_the_time_update_is_given() {
        let mut page = marked_up(
            r#"<div id="fade" style="width: 10px; height: 10px; transition: opacity 2s linear"></div>"#,
            100,
            50,
        );
        let fade = page.query("#fade").unwrap().unwrap();
        page.update(10.0);
        assert!(!page.is_animating());

        page.set_style(fade, "opacity", "0").unwrap();
        page.update(10.0);
        assert!(page.is_animating());
        page.update(11.0);
        assert_eq!(page.style(fade, "opacity").unwrap(), "0.5");
        page.update(13.0);
        assert_eq!(page.style(fade, "opacity").unwrap(), "0");
        assert!(!page.is_animating());
    }

    #[test]
    fn a_canvas_draws_its_picture_in_its_box_and_in_its_turn() {
        let mut page = marked_up(
            r#"<div id="canvas" style="margin: 10px; width: 40px; height: 20px"></div>
               <div style="width: 5px; height: 5px; background: #204060"></div>"#,
            100,
            50,
        );
        let canvas = page.query("#canvas").unwrap().unwrap();
        let mut picture = Picture::new();
        picture.fill(&Rect::new(0.0, 0.0, 4.0, 4.0), Color::WHITE, Affine::translate((2.0, 3.0)));
        page.set_canvas(canvas, picture).unwrap();
        assert_eq!(
            painted(&mut page),
            "fill rect (0, 0, 100, 50) #00000000\n\
             fill rect (0, 0, 4, 4) #ffffff at (12, 13)\n\
             fill rect (0, 0, 5, 5) #204060 at (0, 40)\n"
        );

        let mut replaced = Picture::new();
        replaced.fill(&Rect::new(0.0, 0.0, 1.0, 1.0), Color::BLACK, Affine::IDENTITY);
        page.set_canvas(canvas, replaced).unwrap();
        assert!(painted(&mut page).contains("fill rect (0, 0, 1, 1) #000000 at (10, 10)\n"));
    }

    #[test]
    fn text_breaks_at_the_width_of_the_box_it_is_in() {
        let mut page = marked_up(
            r#"<div style="width: 40px; font-size: 10px; line-height: 12px">aaa bbb ccc</div>"#,
            100,
            50,
        );
        let transcript = painted(&mut page);
        let runs: Vec<&str> = transcript.lines().filter(|line| line.starts_with("glyphs")).collect();
        assert_eq!(runs.len(), 2, "{transcript}");
        assert!(runs[0].starts_with("glyphs 8 size 10 from (0, "), "{transcript}");
        assert!(runs[1].starts_with("glyphs 3 size 10 from (0, "), "{transcript}");
    }
}
