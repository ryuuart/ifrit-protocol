use std::cell::RefCell;
use std::collections::HashMap;
use std::fmt;
use std::rc::Rc;
use std::sync::Arc;

use sigil_core::{Error, Result};
use sigil_picture::Picture;
use sigil_picture::kurbo::Rect;
use sigil_text::{FontSources, Fonts};

use crate::engine::{self, Engine};
use crate::fonts::Mirror;
use crate::images::Images;
use crate::recorder::Recorder;
use crate::sink;

/// One node of a page: an element or a run of text. A node is a handle; it
/// stays valid until it is removed.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct Node(u64);

impl Node {
    /// The number the page knows the node by.
    pub fn id(self) -> u64 {
        self.0
    }

    /// The node a page gave this number to. A number no page gave out is a
    /// node no page knows, and every verb refuses it.
    pub fn from_id(id: u64) -> Self {
        Self(id)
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
/// The document lives in the page engine, a library loaded once per
/// process. A page is used on the thread that made it.
///
/// [`update`]: Page::update
/// [`paint`]: Page::paint
pub struct Page {
    document: engine::Page,
    width: u32,
    height: u32,
    images: Images,
    /// The picture each canvas box shows, by its node.
    canvases: HashMap<u64, Arc<Picture>>,
    /// The collection the page is set in, and the engine's copy of it.
    sources: FontSources,
    fonts: Rc<RefCell<Mirror>>,
}

impl Page {
    /// An empty page: a body with nothing in it. Fails when the page engine
    /// cannot be loaded.
    pub fn new(width: u32, height: u32, fonts: &Fonts) -> Result<Self> {
        Self::from_html("<!DOCTYPE html><html><head></head><body></body></html>", width, height, fonts)
    }

    /// A page parsed from HTML, `<style>` elements included. Anything the
    /// markup names by URL is not fetched. Fails when the page engine cannot
    /// be loaded.
    pub fn from_html(html: &str, width: u32, height: u32, fonts: &Fonts) -> Result<Self> {
        let engine = Engine::get()?;
        let sources = fonts.sources();
        let mirror = Mirror::shared(engine, &sources)?;
        mirror.borrow_mut().sync(&sources)?;
        let engine_fonts = mirror.borrow().fonts();
        Ok(Self {
            document: engine.create_page(html, width, height, engine_fonts)?,
            width,
            height,
            images: Images::default(),
            canvases: HashMap::new(),
            sources,
            fonts: mirror,
        })
    }

    pub fn size(&self) -> (u32, u32) {
        (self.width, self.height)
    }

    /// Changes the size the document is laid out to.
    pub fn resize(&mut self, width: u32, height: u32) {
        sound(self.document.resize(width, height));
        self.width = width;
        self.height = height;
    }

    /// The node content is appended to: the document's body.
    pub fn root(&self) -> Node {
        Node(sound(self.document.root()))
    }

    /// A new element, not yet in the document.
    pub fn create_element(&mut self, tag: &str) -> Node {
        Node(sound(self.document.create_element(tag)))
    }

    /// A new run of text, not yet in the document.
    pub fn create_text(&mut self, text: &str) -> Node {
        Node(sound(self.document.create_text(text)))
    }

    /// Makes `child` the last child of `parent`, moving it if it is
    /// elsewhere in the document.
    pub fn append(&mut self, parent: Node, child: Node) -> Result<()> {
        self.document.append(parent.0, child.0).map(drop)
    }

    /// Puts `node` immediately before `sibling`, moving it if it is
    /// elsewhere in the document.
    pub fn insert_before(&mut self, sibling: Node, node: Node) -> Result<()> {
        self.document.insert_before(sibling.0, node.0).map(drop)
    }

    /// Takes a node and everything under it out of the document for good.
    pub fn remove(&mut self, node: Node) -> Result<()> {
        let answer = self.document.remove(node.0)?;
        for canvas in answer.nodes {
            self.canvases.remove(&canvas);
        }
        Ok(())
    }

    /// Replaces the text of a text node.
    pub fn set_text(&mut self, node: Node, text: &str) -> Result<()> {
        self.document.set_text(node.0, text).map(drop)
    }

    /// Sets an attribute, such as `class`, `id` or an image's `src`.
    pub fn set_attribute(&mut self, node: Node, name: &str, value: &str) -> Result<()> {
        self.document.set_attribute(node.0, name, value).map(drop)
    }

    pub fn remove_attribute(&mut self, node: Node, name: &str) -> Result<()> {
        self.document.remove_attribute(node.0, name).map(drop)
    }

    /// Sets one property of an element's inline style. A property that does
    /// not exist, or a value it cannot take, is refused and changes nothing.
    pub fn set_style(&mut self, node: Node, property: &str, value: &str) -> Result<()> {
        self.document.set_style(node.0, property, value).map(drop)
    }

    pub fn remove_style(&mut self, node: Node, property: &str) -> Result<()> {
        self.document.remove_style(node.0, property).map(drop)
    }

    /// Replaces an element's content with parsed HTML.
    pub fn set_inner_html(&mut self, node: Node, html: &str) -> Result<()> {
        self.document.set_inner_html(node.0, html).map(drop)
    }

    /// Adds a style sheet to the document and returns the node that holds
    /// it; removing that node takes the sheet's rules away again.
    pub fn add_stylesheet(&mut self, css: &str) -> Result<Node> {
        self.document.add_stylesheet(css).map(Node)
    }

    /// Makes an element a canvas: `picture` is drawn in its content box,
    /// in that box's coordinates, in the element's place in the paint
    /// order, and replaces whatever picture the canvas showed before.
    pub fn set_canvas(&mut self, node: Node, picture: Picture) -> Result<()> {
        self.document.set_canvas(node.0)?;
        self.canvases.insert(node.0, Arc::new(picture));
        Ok(())
    }

    /// The first node a CSS selector matches, in document order.
    pub fn query(&self, selector: &str) -> Result<Option<Node>> {
        self.document.query(selector).map(|found| found.map(Node))
    }

    /// Every node a CSS selector matches, in document order.
    pub fn query_all(&self, selector: &str) -> Result<Vec<Node>> {
        let answer = self.document.query_all(selector)?;
        Ok(answer.nodes.into_iter().map(Node).collect())
    }

    /// Resolves styles and layout as of `seconds` on the caller's clock.
    /// Time only matters to transitions and animations; a page without
    /// them resolves the same at any time.
    pub fn update(&mut self, seconds: f64) {
        sound(self.sync_fonts());
        sound(self.document.update(seconds));
    }

    /// Whether a transition or animation is under way, so that the page
    /// will look different at a later time with no change made to it.
    pub fn is_animating(&self) -> bool {
        sound(self.document.is_animating())
    }

    /// Where an element's border box sits on the page, as of the last
    /// [`update`](Page::update).
    pub fn bounds(&self, node: Node) -> Option<Rect> {
        sound(self.document.bounds(node.0)).map(|[x0, y0, x1, y1]| Rect::new(x0, y0, x1, y1))
    }

    /// The value a property resolved to on an element, as CSS text, as of
    /// the last [`update`](Page::update).
    pub fn style(&self, node: Node, property: &str) -> Result<String> {
        let answer = self.document.style(node.0, property)?;
        Ok(answer.text.unwrap_or_default())
    }

    /// The page as a drawing, as of the last [`update`](Page::update).
    pub fn paint(&mut self) -> Picture {
        sound(self.sync_fonts());
        let mut fonts = self.fonts.borrow_mut();
        let mut recorder = Recorder::new(&mut self.images, &self.canvases, &mut fonts);
        let document = &self.document;
        sound(sink::paint_into(&mut recorder, |sink| document.paint(sink)));
        recorder.finish()
    }

    /// Sends the engine the fonts registered since the page last looked.
    fn sync_fonts(&self) -> Result<()> {
        self.fonts.borrow_mut().sync(&self.sources)
    }
}

/// What an engine call that cannot be refused returned. Such a call fails
/// only when the engine is defective, so its reason is raised as a panic.
fn sound<T>(outcome: Result<T>) -> T {
    outcome.unwrap_or_else(|error: Error| panic!("the page engine failed: {error}"))
}

impl fmt::Debug for Page {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Page")
            .field("width", &self.width)
            .field("height", &self.height)
            .finish_non_exhaustive()
    }
}

#[cfg(test)]
mod tests {
    use sigil_core::Color;
    use sigil_picture::kurbo::Affine;

    use super::*;
    use crate::testing::fonts;

    fn painted(page: &mut Page) -> String {
        page.update(0.0);
        page.paint().transcript()
    }

    #[test]
    fn a_document_paints_as_a_picture_that_says_what_its_css_asked_for() {
        let Some(fonts) = fonts() else { return };
        let mut page = Page::from_html(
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
            &fonts,
        )
        .unwrap();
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
        let Some(fonts) = fonts() else { return };
        let mut parsed = Page::from_html(
            r#"<div id="box" style="margin: 10px; width: 60px; font-size: 10px">ab</div>"#,
            100,
            50,
            &fonts,
        )
        .unwrap();

        let mut built = Page::new(100, 50, &fonts).unwrap();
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
        let Some(fonts) = fonts() else { return };
        let mut page = Page::new(100, 50, &fonts).unwrap();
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
        let Some(fonts) = fonts() else { return };
        let mut page = Page::from_html(
            r#"<div class="dot" style="width: 10px; height: 10px"></div>"#,
            100,
            50,
            &fonts,
        )
        .unwrap();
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
        let Some(fonts) = fonts() else { return };
        let mut page = Page::from_html(
            r#"<div id="fade" style="width: 10px; height: 10px; transition: opacity 2s linear"></div>"#,
            100,
            50,
            &fonts,
        )
        .unwrap();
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
        let Some(fonts) = fonts() else { return };
        let mut page = Page::from_html(
            r#"<div id="canvas" style="margin: 10px; width: 40px; height: 20px"></div>
               <div style="width: 5px; height: 5px; background: #204060"></div>"#,
            100,
            50,
            &fonts,
        )
        .unwrap();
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
        let Some(fonts) = fonts() else { return };
        let mut page = Page::from_html(
            r#"<div style="width: 40px; font-size: 10px; line-height: 12px">aaa bbb ccc</div>"#,
            100,
            50,
            &fonts,
        )
        .unwrap();
        let transcript = painted(&mut page);
        let runs: Vec<&str> = transcript.lines().filter(|line| line.starts_with("glyphs")).collect();
        assert_eq!(runs.len(), 2, "{transcript}");
        assert!(runs[0].starts_with("glyphs 8 size 10 from (0, "), "{transcript}");
        assert!(runs[1].starts_with("glyphs 3 size 10 from (0, "), "{transcript}");
    }
}
