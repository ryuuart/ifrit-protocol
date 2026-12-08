//! The table an engine exports, and how it answers.

use core::ffi::c_void;
use core::marker::{PhantomData, PhantomPinned};

use crate::bytes::Bytes;
use crate::sink::Sink;

/// The version of [`Engine`] this crate describes. A taker refuses a
/// library whose table carries any other number, and reads nothing past
/// `version` in it.
pub const VERSION: u32 = 1;

/// The one symbol an engine library exports: a function of type [`Entry`].
pub const ENTRY: &str = "sigil_page_engine";

/// [`ENTRY`] ending in a NUL byte, as a symbol lookup takes it.
pub const ENTRY_SYMBOL: &[u8] = b"sigil_page_engine\0";

/// The function behind [`ENTRY`]. It returns the engine's table, which
/// lives as long as the library stays loaded; the taker never frees it.
pub type Entry = unsafe extern "C" fn() -> *const Engine;

/// How an engine hands text and lists back without either side freeing
/// the other's memory: it calls the taker's functions with its own
/// borrowed memory, and the taker copies what it keeps.
///
/// Each function takes `context` first and is called only during the call
/// the reply was handed to, on that call's thread.
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct Reply {
    /// The taker's own state, passed back unchanged.
    pub context: *mut c_void,
    /// A value the taker asked for, or, when the call fails, the reason, a
    /// sentence a person can act on. UTF-8, borrowed for this call.
    pub text: unsafe extern "C" fn(context: *mut c_void, text: Bytes),
    /// Node numbers: `length` of them from `nodes`, borrowed for this call
    /// and never null.
    pub nodes: unsafe extern "C" fn(context: *mut c_void, nodes: *const u64, length: usize),
}

/// The fonts a page is set in, owned by the engine and only ever held by
/// the taker as a pointer.
#[repr(C)]
#[derive(Debug)]
pub struct Fonts {
    _private: [u8; 0],
    _marker: PhantomData<(*mut u8, PhantomPinned)>,
}

/// A document, owned by the engine and only ever held by the taker as a
/// pointer.
#[repr(C)]
#[derive(Debug)]
pub struct Page {
    _private: [u8; 0],
    _marker: PhantomData<(*mut u8, PhantomPinned)>,
}

/// The table an engine returns from [`ENTRY`].
///
/// Every function that returns `bool` returns false on failure, after
/// calling `reply.text` once with the reason; one that returns a pointer
/// returns null the same way. On success a function calls `reply` only as
/// its own description says. Every `reply` and `sink` argument is non-null,
/// as is every output pointer, which the engine writes only on success.
///
/// A node is a number the engine gives an element or text in one page;
/// it names that node for as long as the node is in the page, and is
/// meaningless to any other page.
///
/// A page whose function panicked is not used again: the engine fails
/// every later call on it with the first reason, and honours only
/// `page_release`.
///
/// The taker calls one page's functions, and those of the fonts it was
/// made with, from one thread at a time. It releases a [`Fonts`] only
/// after every page made with it is released, and releases each pointer
/// once, through the function that names it.
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct Engine {
    /// [`VERSION`], for the table this engine was built against.
    pub version: u32,
    /// Makes an empty set of fonts. When `system` is true it also finds
    /// the machine's installed fonts.
    pub fonts_create: unsafe extern "C" fn(system: bool, reply: *const Reply) -> *mut Fonts,
    /// Releases fonts made by `fonts_create`.
    pub fonts_release: unsafe extern "C" fn(fonts: *mut Fonts),
    /// Adds the faces in a font file. The engine copies the bytes.
    /// `identity` is the taker's number for these bytes, the same on every
    /// call for the same bytes and with its top bit clear; a glyph run set
    /// in one of these faces carries it back as its font's identity.
    pub fonts_register: unsafe extern "C" fn(
        fonts: *mut Fonts,
        identity: u64,
        file: Bytes,
        reply: *const Reply,
    ) -> bool,
    /// Names the family every generic family name (`serif`, `sans-serif`
    /// and the rest) resolves to.
    pub fonts_set_default:
        unsafe extern "C" fn(fonts: *mut Fonts, family: Bytes, reply: *const Reply) -> bool,
    /// Makes a page from a document's HTML, laid out at `width` by
    /// `height` pixels and set in `fonts`.
    pub page_create: unsafe extern "C" fn(
        html: Bytes,
        width: u32,
        height: u32,
        fonts: *mut Fonts,
        reply: *const Reply,
    ) -> *mut Page,
    /// Releases a page made by `page_create`.
    pub page_release: unsafe extern "C" fn(page: *mut Page),
    /// Lays the page out at a new size.
    pub page_resize:
        unsafe extern "C" fn(page: *mut Page, width: u32, height: u32, reply: *const Reply) -> bool,
    /// Writes to `node` the node content is appended to: the document's
    /// body, or its root element when it has no body.
    pub page_root:
        unsafe extern "C" fn(page: *mut Page, node: *mut u64, reply: *const Reply) -> bool,
    /// Makes an element with tag `tag`, not yet in the document, and
    /// writes its node to `node`.
    pub page_create_element: unsafe extern "C" fn(
        page: *mut Page,
        tag: Bytes,
        node: *mut u64,
        reply: *const Reply,
    ) -> bool,
    /// Makes a text node, not yet in the document, and writes its node to
    /// `node`.
    pub page_create_text: unsafe extern "C" fn(
        page: *mut Page,
        text: Bytes,
        node: *mut u64,
        reply: *const Reply,
    ) -> bool,
    /// Moves `child` to be the last child of `parent`.
    pub page_append:
        unsafe extern "C" fn(page: *mut Page, parent: u64, child: u64, reply: *const Reply) -> bool,
    /// Moves `node` to sit just before `sibling`.
    pub page_insert_before:
        unsafe extern "C" fn(page: *mut Page, sibling: u64, node: u64, reply: *const Reply) -> bool,
    /// Removes `node` and everything beneath it. On success it calls
    /// `reply.nodes` once with the canvases that went with it, so the
    /// taker drops their pictures.
    pub page_remove: unsafe extern "C" fn(page: *mut Page, node: u64, reply: *const Reply) -> bool,
    /// Sets the text of a text node.
    pub page_set_text:
        unsafe extern "C" fn(page: *mut Page, node: u64, text: Bytes, reply: *const Reply) -> bool,
    /// Sets an attribute of an element.
    pub page_set_attribute: unsafe extern "C" fn(
        page: *mut Page,
        node: u64,
        name: Bytes,
        value: Bytes,
        reply: *const Reply,
    ) -> bool,
    /// Removes an attribute of an element.
    pub page_remove_attribute:
        unsafe extern "C" fn(page: *mut Page, node: u64, name: Bytes, reply: *const Reply) -> bool,
    /// Sets one declaration of an element's inline style.
    pub page_set_style: unsafe extern "C" fn(
        page: *mut Page,
        node: u64,
        property: Bytes,
        value: Bytes,
        reply: *const Reply,
    ) -> bool,
    /// Removes one declaration of an element's inline style.
    pub page_remove_style: unsafe extern "C" fn(
        page: *mut Page,
        node: u64,
        property: Bytes,
        reply: *const Reply,
    ) -> bool,
    /// Replaces an element's children with those parsed from `html`.
    pub page_set_inner_html:
        unsafe extern "C" fn(page: *mut Page, node: u64, html: Bytes, reply: *const Reply) -> bool,
    /// Adds a style sheet to the document and writes the node that holds
    /// it to `node`, so the taker can remove it later.
    pub page_add_stylesheet: unsafe extern "C" fn(
        page: *mut Page,
        css: Bytes,
        node: *mut u64,
        reply: *const Reply,
    ) -> bool,
    /// Makes an element a canvas: the engine lays out its box and, when
    /// painting, calls [`Sink::canvas`] for it; its picture stays with the
    /// taker.
    pub page_set_canvas:
        unsafe extern "C" fn(page: *mut Page, node: u64, reply: *const Reply) -> bool,
    /// Finds the first element matching a CSS selector. Writes true to
    /// `found` and the element to `node` when there is one, and false to
    /// `found` when there is none, which is not a failure.
    pub page_query: unsafe extern "C" fn(
        page: *mut Page,
        selector: Bytes,
        node: *mut u64,
        found: *mut bool,
        reply: *const Reply,
    ) -> bool,
    /// Finds every element matching a CSS selector, in document order. On
    /// success it calls `reply.nodes` once with them.
    pub page_query_all:
        unsafe extern "C" fn(page: *mut Page, selector: Bytes, reply: *const Reply) -> bool,
    /// Advances the page's clock to `seconds` and brings style and layout
    /// up to date.
    pub page_update:
        unsafe extern "C" fn(page: *mut Page, seconds: f64, reply: *const Reply) -> bool,
    /// Writes to `animating` whether anything in the page still moves.
    pub page_is_animating:
        unsafe extern "C" fn(page: *mut Page, animating: *mut bool, reply: *const Reply) -> bool,
    /// Writes a node's border box in page coordinates to `rectangle` as
    /// x0, y0, x1, y1, and true to `found`; writes false to `found` when
    /// the node has no box, which is not a failure.
    pub page_bounds: unsafe extern "C" fn(
        page: *mut Page,
        node: u64,
        rectangle: *mut [f64; 4],
        found: *mut bool,
        reply: *const Reply,
    ) -> bool,
    /// The computed value of one property of an element. On success it
    /// calls `reply.text` once with the value.
    pub page_style: unsafe extern "C" fn(
        page: *mut Page,
        node: u64,
        property: Bytes,
        reply: *const Reply,
    ) -> bool,
    /// Paints the page into `sink`, as of its last update.
    pub page_paint:
        unsafe extern "C" fn(page: *mut Page, sink: *const Sink, reply: *const Reply) -> bool,
    /// Judges one CSS declaration with the parser that cascades a page's
    /// styles: true when it parses, false with the reason when it does
    /// not.
    pub check_declaration:
        unsafe extern "C" fn(property: Bytes, value: Bytes, reply: *const Reply) -> bool,
}
