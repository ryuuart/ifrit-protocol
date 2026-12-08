//! The engine driven through its exported table, as a taker drives it,
//! with a sink and a reply that record what they are handed.

#![allow(unsafe_code)]

use std::ffi::c_void;

use sigil_page_interface::{
    BlurredRectangle, Bytes, ENTRY, Engine, Fonts, GlyphRun, Layer, Page, Paint, Path, Reply, Sink,
    Stroke, Transform, VERSION,
};

/// What a reply was handed during one call.
#[derive(Debug, Default)]
struct Answers {
    texts: Vec<String>,
    nodes: Vec<Vec<u64>>,
}

unsafe extern "C" fn record_text(context: *mut c_void, text: Bytes) {
    // SAFETY: the context is the `Answers` the test handed with this reply,
    // and `text` is borrowed UTF-8 for this call.
    let (answers, text) = unsafe {
        (
            &mut *context.cast::<Answers>(),
            std::slice::from_raw_parts(text.pointer, text.length),
        )
    };
    answers
        .texts
        .push(String::from_utf8(text.to_vec()).expect("the engine replies in UTF-8"));
}

unsafe extern "C" fn record_nodes(context: *mut c_void, nodes: *const u64, length: usize) {
    // SAFETY: as in `record_text`, with `length` nodes borrowed for this call.
    let (answers, nodes) = unsafe {
        (
            &mut *context.cast::<Answers>(),
            std::slice::from_raw_parts(nodes, length),
        )
    };
    answers.nodes.push(nodes.to_vec());
}

/// What a sink was told during one paint.
#[derive(Debug, Default)]
struct Drawn {
    glyph_runs: Vec<u64>,
    canvases: Vec<u64>,
    reports: Vec<String>,
}

fn drawn<'a>(context: *mut c_void) -> &'a mut Drawn {
    // SAFETY: the context is the `Drawn` the test handed with this sink.
    unsafe { &mut *context.cast::<Drawn>() }
}

unsafe extern "C" fn ignore(_: *mut c_void) {}
unsafe extern "C" fn ignore_fill(
    _: *mut c_void,
    _: *const Path,
    _: u32,
    _: *const Paint,
    _: *const Transform,
    _: *const Transform,
) {
}
unsafe extern "C" fn ignore_stroke(
    _: *mut c_void,
    _: *const Path,
    _: *const Stroke,
    _: *const Paint,
    _: *const Transform,
    _: *const Transform,
) {
}
unsafe extern "C" fn ignore_blurred(_: *mut c_void, _: *const BlurredRectangle) {}
unsafe extern "C" fn ignore_layer(_: *mut c_void, _: *const Layer) {}

unsafe extern "C" fn record_glyphs(context: *mut c_void, run: *const GlyphRun) {
    // SAFETY: the run is borrowed for this call.
    let run = unsafe { &*run };
    drawn(context).glyph_runs.push(run.font.identity);
}

unsafe extern "C" fn record_canvas(context: *mut c_void, node: u64, _: *const Transform) {
    drawn(context).canvases.push(node);
}

unsafe extern "C" fn record_report(context: *mut c_void, message: Bytes) {
    // SAFETY: the message is borrowed UTF-8 for this call.
    let message = unsafe { std::slice::from_raw_parts(message.pointer, message.length) };
    drawn(context)
        .reports
        .push(String::from_utf8_lossy(message).into_owned());
}

/// The taker's side: the table, and a fresh reply for every call.
struct Taker {
    engine: &'static Engine,
}

impl Taker {
    fn new() -> Self {
        let engine = crate::sigil_page_engine();
        // SAFETY: the export returns a table that lives as long as the library.
        let engine = unsafe { &*engine };
        assert_eq!(engine.version, VERSION);
        Self { engine }
    }

    /// Runs one call with a recording reply; its result, or the one reason.
    fn call<R>(
        &self,
        body: impl FnOnce(*const Reply) -> R,
        succeeded: impl Fn(&R) -> bool,
    ) -> (R, Answers) {
        let mut answers = Answers::default();
        let reply = Reply {
            context: (&raw mut answers).cast(),
            text: record_text,
            nodes: record_nodes,
        };
        let result = body(&reply);
        if !succeeded(&result) {
            assert_eq!(
                answers.texts.len(),
                1,
                "a failure gives one reason: {answers:?}"
            );
        }
        (result, answers)
    }

    fn checked(&self, body: impl FnOnce(*const Reply) -> bool) -> Result<Answers, String> {
        let (ok, mut answers) = self.call(body, |ok| *ok);
        if ok {
            Ok(answers)
        } else {
            Err(answers.texts.remove(0))
        }
    }

    fn fonts(&self) -> *mut Fonts {
        let engine = self.engine;
        // SAFETY: the reply is live for the call.
        let (fonts, _) = self.call(
            |reply| unsafe { (engine.fonts_create)(false, reply) },
            |f| !f.is_null(),
        );
        assert!(!fonts.is_null());
        let sans = include_bytes!("../../../assets/fonts/Sans.ttf");
        // SAFETY: the fonts are live and the bytes outlive the call.
        self.checked(|reply| unsafe {
            (engine.fonts_register)(fonts, 7, Bytes::from_slice(sans), reply)
        })
        .unwrap();
        // SAFETY: as above.
        self.checked(|reply| unsafe {
            (engine.fonts_set_default)(fonts, Bytes::from_text("Sigil Instrument Sans"), reply)
        })
        .unwrap();
        fonts
    }

    fn page(&self, html: &str, fonts: *mut Fonts) -> *mut Page {
        let engine = self.engine;
        // SAFETY: the fonts are live and the HTML outlives the call.
        let (page, answers) = self.call(
            |reply| unsafe { (engine.page_create)(Bytes::from_text(html), 200, 100, fonts, reply) },
            |page| !page.is_null(),
        );
        assert!(!page.is_null(), "{answers:?}");
        page
    }

    fn paint(&self, page: *mut Page) -> Drawn {
        let engine = self.engine;
        // SAFETY: the page is live.
        self.checked(|reply| unsafe { (engine.page_update)(page, 0.0, reply) })
            .unwrap();
        let mut drawn = Drawn::default();
        let sink = Sink {
            context: (&raw mut drawn).cast(),
            reset: ignore,
            fill: ignore_fill,
            stroke: ignore_stroke,
            glyphs: record_glyphs,
            blurred_rectangle: ignore_blurred,
            push_layer: ignore_layer,
            pop_layer: ignore,
            canvas: record_canvas,
            report: record_report,
        };
        // SAFETY: the page and the sink are live for the call.
        self.checked(|reply| unsafe { (engine.page_paint)(page, &sink, reply) })
            .unwrap();
        drawn
    }

    fn query(&self, page: *mut Page, selector: &[u8]) -> Result<Option<u64>, String> {
        let engine = self.engine;
        let (mut node, mut found) = (0, false);
        // SAFETY: the page, the selector and the outputs are live for the call.
        self.checked(|reply| unsafe {
            (engine.page_query)(
                page,
                Bytes::from_slice(selector),
                &mut node,
                &mut found,
                reply,
            )
        })?;
        Ok(found.then_some(node))
    }

    fn release(&self, page: *mut Page, fonts: *mut Fonts) {
        // SAFETY: each is released once, the page before its fonts.
        unsafe {
            (self.engine.page_release)(page);
            (self.engine.fonts_release)(fonts);
        }
    }
}

#[test]
fn the_export_is_the_entry_the_interface_names() {
    assert_eq!(ENTRY, "sigil_page_engine");
    assert_eq!(Taker::new().engine.version, VERSION);
}

#[test]
fn a_glyph_run_set_in_a_registered_font_carries_the_takers_number() {
    let taker = Taker::new();
    let fonts = taker.fonts();
    let page = taker.page("<p>Hi</p>", fonts);
    let drawn = taker.paint(page);
    assert!(!drawn.glyph_runs.is_empty(), "{drawn:?}");
    assert!(
        drawn.glyph_runs.iter().all(|identity| *identity == 7),
        "{drawn:?}"
    );
    taker.release(page, fonts);
}

#[test]
fn a_failure_is_refused_with_its_reason() {
    let taker = Taker::new();
    let engine = taker.engine;
    let fonts = taker.fonts();
    let page = taker.page("<div></div>", fonts);

    // SAFETY: the page and the text are live for the call.
    let unknown = taker.checked(|reply| unsafe {
        (engine.page_set_text)(page, 4_000_000, Bytes::from_text("x"), reply)
    });
    assert_eq!(unknown.unwrap_err(), "node 4000000 is not in this page");

    assert_eq!(
        taker.query(page, b"div[").unwrap_err(),
        "'div[' is not a CSS selector"
    );
    assert_eq!(
        taker.query(page, &[0x64, 0xff]).unwrap_err(),
        "the selector is not UTF-8 text"
    );
    assert!(taker.query(page, b"div").unwrap().is_some());

    let mut ignored = 0;
    // SAFETY: the bytes are live for the call.
    let empty = taker.checked(|reply| unsafe {
        (engine.fonts_register)(fonts, 8, Bytes::from_slice(b"not a font"), reply)
    });
    assert_eq!(
        empty.unwrap_err(),
        "the bytes hold no font face that can be read"
    );
    // SAFETY: as above.
    let family = taker.checked(|reply| unsafe {
        (engine.fonts_set_default)(fonts, Bytes::from_text("Nowhere"), reply)
    });
    assert_eq!(
        family.unwrap_err(),
        "no font family named 'Nowhere' is registered"
    );
    // SAFETY: a null page is refused before it is read; the output is live.
    let null = taker
        .checked(|reply| unsafe { (engine.page_root)(std::ptr::null_mut(), &mut ignored, reply) });
    assert_eq!(
        null.unwrap_err(),
        "the page handed to the page engine is a null pointer"
    );
    taker.release(page, fonts);
}

#[test]
fn a_canvas_is_painted_as_its_node_and_reported_when_its_subtree_goes() {
    let taker = Taker::new();
    let engine = taker.engine;
    let fonts = taker.fonts();
    let page = taker.page(
        r#"<div id="frame"><div id="canvas" style="width: 40px; height: 20px"></div></div>"#,
        fonts,
    );
    let canvas = taker.query(page, b"#canvas").unwrap().unwrap();
    let frame = taker.query(page, b"#frame").unwrap().unwrap();
    // SAFETY: the page is live for the call.
    taker
        .checked(|reply| unsafe { (engine.page_set_canvas)(page, canvas, reply) })
        .unwrap();

    assert_eq!(taker.paint(page).canvases, vec![canvas]);

    // SAFETY: as above.
    let removed = taker
        .checked(|reply| unsafe { (engine.page_remove)(page, frame, reply) })
        .unwrap();
    assert_eq!(removed.nodes, vec![vec![canvas]]);
    assert!(taker.paint(page).canvases.is_empty());
    taker.release(page, fonts);
}

#[test]
fn a_declaration_is_judged_by_the_parser_that_cascades_it() {
    let taker = Taker::new();
    let engine = taker.engine;
    let check = |property: &str, value: &str| {
        // SAFETY: the texts are live for the call.
        taker.checked(|reply| unsafe {
            (engine.check_declaration)(Bytes::from_text(property), Bytes::from_text(value), reply)
        })
    };
    assert!(check("color", "red").is_ok());
    assert_eq!(
        check("colour", "red").unwrap_err(),
        "'colour' is not a CSS property a page styles"
    );
    assert_eq!(
        check("width", "wide").unwrap_err(),
        "'wide' is not a value 'width' takes"
    );
}
