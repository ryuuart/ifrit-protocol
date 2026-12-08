//! The engine's table and the guarded functions it holds.
//!
//! Each function reads what it is handed through the handles in
//! `boundary`, runs its body under the guard, and on failure hands the
//! reason to `reply.text` once and returns false or null. A `Fonts` crosses
//! as a boxed `crate::fonts::Fonts`, a `Page` as a boxed, guarded
//! `crate::document::Document`.

#![allow(unsafe_code)]

use sigil_page_interface::{Bytes, Engine, Fonts, Page, Reply, Sink, VERSION};

use crate::boundary::{Answer, Surface, borrowed, output};
use crate::declaration::check_declaration;
use crate::document::Document;
use crate::fonts;
use crate::guard::{Guarded, catching};

pub(crate) static ENGINE: Engine = Engine {
    version: VERSION,
    fonts_create,
    fonts_release,
    fonts_register,
    fonts_set_default,
    page_create,
    page_release,
    page_resize,
    page_root,
    page_create_element,
    page_create_text,
    page_append,
    page_insert_before,
    page_remove,
    page_set_text,
    page_set_attribute,
    page_remove_attribute,
    page_set_style,
    page_remove_style,
    page_set_inner_html,
    page_add_stylesheet,
    page_set_canvas,
    page_query,
    page_query_all,
    page_update,
    page_is_animating,
    page_bounds,
    page_style,
    page_paint,
    check_declaration: check,
};

type Slot = Guarded<Document>;

/// Hands a failure's reason back, and the value on success.
fn finish<R>(answer: &Answer<'_>, outcome: Result<R, String>) -> Option<R> {
    outcome.map_err(|reason| answer.text(&reason)).ok()
}

/// Reads borrowed bytes as UTF-8 text.
fn utf8<'call>(bytes: Result<&'call [u8], String>, what: &str) -> Result<&'call str, String> {
    std::str::from_utf8(bytes?).map_err(|_| format!("the {what} is not UTF-8 text"))
}

/// The fonts behind a pointer `fonts_create` returned.
///
/// # Safety
///
/// `fonts` is null or a pointer `fonts_create` returned and that has not
/// been released, used by one thread at a time, as the interface's `Engine`
/// promises.
unsafe fn fonts<'call>(fonts: *mut Fonts) -> Result<&'call mut fonts::Fonts, String> {
    // SAFETY: the caller promises a non-null pointer is a live box made by
    // `fonts_create`, and that no other call uses it meanwhile.
    unsafe { fonts.cast::<fonts::Fonts>().as_mut() }
        .ok_or_else(|| "the fonts handed to the page engine are a null pointer".to_owned())
}

/// The guarded document behind a pointer `page_create` returned.
///
/// # Safety
///
/// `page` is null or a pointer `page_create` returned and that has not been
/// released, used by one thread at a time, as the interface's `Engine`
/// promises.
unsafe fn slot<'call>(page: *mut Page) -> Result<&'call mut Slot, String> {
    // SAFETY: the caller promises a non-null pointer is a live box made by
    // `page_create`, and that no other call uses it meanwhile.
    unsafe { page.cast::<Slot>().as_mut() }
        .ok_or_else(|| "the page handed to the page engine is a null pointer".to_owned())
}

/// Runs `body` on the document behind `page` under the page's guard.
fn on_page<R>(
    answer: &Answer<'_>,
    page: Result<&mut Slot, String>,
    body: impl FnOnce(&mut Document) -> Result<R, String>,
) -> Option<R> {
    finish(answer, page.and_then(|slot| slot.run(body)))
}

unsafe extern "C" fn fonts_create(system: bool, reply: *const Reply) -> *mut Fonts {
    // SAFETY: the interface hands `reply` non-null and callable for the
    // length of this call.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return std::ptr::null_mut();
    };
    match finish(&answer, catching(|| Ok(fonts::Fonts::new(system)))) {
        Some(made) => Box::into_raw(Box::new(made)).cast::<Fonts>(),
        None => std::ptr::null_mut(),
    }
}

unsafe extern "C" fn fonts_release(fonts: *mut Fonts) {
    if fonts.is_null() {
        return;
    }
    // SAFETY: the interface has the taker release each pointer
    // `fonts_create` returned once, after every page made with it.
    let made = unsafe { Box::from_raw(fonts.cast::<fonts::Fonts>()) };
    // A panic while dropping has no reply to go to, and must not unwind
    // across the boundary.
    let _ = catching(|| {
        drop(made);
        Ok(())
    });
}

unsafe extern "C" fn fonts_register(
    fonts: *mut Fonts,
    identity: u64,
    file: Bytes,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: the interface hands `fonts` as made by `fonts_create` and
    // `file` borrowed for the length of this call.
    let (fonts, file) = unsafe { (self::fonts(fonts), borrowed(file, "font file")) };
    let outcome = catching(|| {
        if identity & (1 << 63) != 0 {
            return Err(format!(
                "font number {identity} has its top bit set, which marks a font the engine found itself"
            ));
        }
        fonts?.register(identity, file?)
    });
    finish(&answer, outcome).is_some()
}

unsafe extern "C" fn fonts_set_default(
    fonts: *mut Fonts,
    family: Bytes,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `fonts_register`.
    let (fonts, family) = unsafe { (self::fonts(fonts), borrowed(family, "family")) };
    let outcome = catching(|| fonts?.set_default(utf8(family, "family")?));
    finish(&answer, outcome).is_some()
}

unsafe extern "C" fn page_create(
    html: Bytes,
    width: u32,
    height: u32,
    fonts: *mut Fonts,
    reply: *const Reply,
) -> *mut Page {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return std::ptr::null_mut();
    };
    // SAFETY: as in `fonts_register`.
    let (fonts, html) = unsafe { (self::fonts(fonts), borrowed(html, "HTML")) };
    let outcome = catching(|| {
        Ok(Document::from_html(
            utf8(html, "HTML")?,
            width,
            height,
            fonts?,
        ))
    });
    match finish(&answer, outcome) {
        Some(document) => Box::into_raw(Box::new(Guarded::new(document))).cast::<Page>(),
        None => std::ptr::null_mut(),
    }
}

unsafe extern "C" fn page_release(page: *mut Page) {
    if page.is_null() {
        return;
    }
    // SAFETY: the interface has the taker release each pointer
    // `page_create` returned once.
    let made = unsafe { Box::from_raw(page.cast::<Slot>()) };
    // As in `fonts_release`; a page that panicked is dropped the same way.
    let _ = catching(|| {
        drop(made);
        Ok(())
    });
}

unsafe extern "C" fn page_resize(
    page: *mut Page,
    width: u32,
    height: u32,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: the interface hands `page` as made by `page_create`.
    let page = unsafe { slot(page) };
    on_page(&answer, page, |document| {
        document.resize(width, height);
        Ok(())
    })
    .is_some()
}

unsafe extern "C" fn page_root(page: *mut Page, node: *mut u64, reply: *const Reply) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_resize`; `node` is an output the interface hands
    // writable for the length of this call.
    let (page, node) = unsafe { (slot(page), output(node, "node")) };
    on_page(&answer, page, |document| {
        let node = node?;
        *node = document.root();
        Ok(())
    })
    .is_some()
}

unsafe extern "C" fn page_create_element(
    page: *mut Page,
    tag: Bytes,
    node: *mut u64,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_root`; `tag` is borrowed for this call.
    let (page, tag, node) = unsafe { (slot(page), borrowed(tag, "tag"), output(node, "node")) };
    on_page(&answer, page, |document| {
        let (tag, node) = (utf8(tag, "tag")?, node?);
        *node = document.create_element(tag);
        Ok(())
    })
    .is_some()
}

unsafe extern "C" fn page_create_text(
    page: *mut Page,
    text: Bytes,
    node: *mut u64,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_create_element`.
    let (page, text, node) = unsafe { (slot(page), borrowed(text, "text"), output(node, "node")) };
    on_page(&answer, page, |document| {
        let (text, node) = (utf8(text, "text")?, node?);
        *node = document.create_text(text);
        Ok(())
    })
    .is_some()
}

unsafe extern "C" fn page_append(
    page: *mut Page,
    parent: u64,
    child: u64,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_resize`.
    let page = unsafe { slot(page) };
    on_page(&answer, page, |document| document.append(parent, child)).is_some()
}

unsafe extern "C" fn page_insert_before(
    page: *mut Page,
    sibling: u64,
    node: u64,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_resize`.
    let page = unsafe { slot(page) };
    on_page(&answer, page, |document| {
        document.insert_before(sibling, node)
    })
    .is_some()
}

unsafe extern "C" fn page_remove(page: *mut Page, node: u64, reply: *const Reply) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_resize`.
    let page = unsafe { slot(page) };
    match on_page(&answer, page, |document| document.remove(node)) {
        Some(canvases) => {
            answer.nodes(&canvases);
            true
        }
        None => false,
    }
}

unsafe extern "C" fn page_set_text(
    page: *mut Page,
    node: u64,
    text: Bytes,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_create_element`.
    let (page, text) = unsafe { (slot(page), borrowed(text, "text")) };
    on_page(&answer, page, |document| {
        document.set_text(node, utf8(text, "text")?)
    })
    .is_some()
}

unsafe extern "C" fn page_set_attribute(
    page: *mut Page,
    node: u64,
    name: Bytes,
    value: Bytes,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_create_element`.
    let (page, name, value) = unsafe {
        (
            slot(page),
            borrowed(name, "attribute name"),
            borrowed(value, "attribute value"),
        )
    };
    on_page(&answer, page, |document| {
        let (name, value) = (
            utf8(name, "attribute name")?,
            utf8(value, "attribute value")?,
        );
        document.set_attribute(node, name, value)
    })
    .is_some()
}

unsafe extern "C" fn page_remove_attribute(
    page: *mut Page,
    node: u64,
    name: Bytes,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_create_element`.
    let (page, name) = unsafe { (slot(page), borrowed(name, "attribute name")) };
    on_page(&answer, page, |document| {
        document.remove_attribute(node, utf8(name, "attribute name")?)
    })
    .is_some()
}

unsafe extern "C" fn page_set_style(
    page: *mut Page,
    node: u64,
    property: Bytes,
    value: Bytes,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_create_element`.
    let (page, property, value) = unsafe {
        (
            slot(page),
            borrowed(property, "property"),
            borrowed(value, "value"),
        )
    };
    on_page(&answer, page, |document| {
        let (property, value) = (utf8(property, "property")?, utf8(value, "value")?);
        document.set_style(node, property, value)
    })
    .is_some()
}

unsafe extern "C" fn page_remove_style(
    page: *mut Page,
    node: u64,
    property: Bytes,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_create_element`.
    let (page, property) = unsafe { (slot(page), borrowed(property, "property")) };
    on_page(&answer, page, |document| {
        document.remove_style(node, utf8(property, "property")?)
    })
    .is_some()
}

unsafe extern "C" fn page_set_inner_html(
    page: *mut Page,
    node: u64,
    html: Bytes,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_create_element`.
    let (page, html) = unsafe { (slot(page), borrowed(html, "HTML")) };
    on_page(&answer, page, |document| {
        document.set_inner_html(node, utf8(html, "HTML")?)
    })
    .is_some()
}

unsafe extern "C" fn page_add_stylesheet(
    page: *mut Page,
    css: Bytes,
    node: *mut u64,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_create_element`.
    let (page, css, node) = unsafe { (slot(page), borrowed(css, "CSS"), output(node, "node")) };
    on_page(&answer, page, |document| {
        let (css, node) = (utf8(css, "CSS")?, node?);
        *node = document.add_stylesheet(css)?;
        Ok(())
    })
    .is_some()
}

unsafe extern "C" fn page_set_canvas(page: *mut Page, node: u64, reply: *const Reply) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_resize`.
    let page = unsafe { slot(page) };
    on_page(&answer, page, |document| document.set_canvas(node)).is_some()
}

unsafe extern "C" fn page_query(
    page: *mut Page,
    selector: Bytes,
    node: *mut u64,
    found: *mut bool,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_create_element`.
    let (page, selector, node, found) = unsafe {
        (
            slot(page),
            borrowed(selector, "selector"),
            output(node, "node"),
            output(found, "found flag"),
        )
    };
    on_page(&answer, page, |document| {
        let (selector, node, found) = (utf8(selector, "selector")?, node?, found?);
        match document.query(selector)? {
            Some(first) => {
                *node = first;
                *found = true;
            }
            None => *found = false,
        }
        Ok(())
    })
    .is_some()
}

unsafe extern "C" fn page_query_all(page: *mut Page, selector: Bytes, reply: *const Reply) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_create_element`.
    let (page, selector) = unsafe { (slot(page), borrowed(selector, "selector")) };
    match on_page(&answer, page, |document| {
        document.query_all(utf8(selector, "selector")?)
    }) {
        Some(nodes) => {
            answer.nodes(&nodes);
            true
        }
        None => false,
    }
}

unsafe extern "C" fn page_update(page: *mut Page, seconds: f64, reply: *const Reply) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_resize`.
    let page = unsafe { slot(page) };
    on_page(&answer, page, |document| {
        document.update(seconds);
        Ok(())
    })
    .is_some()
}

unsafe extern "C" fn page_is_animating(
    page: *mut Page,
    animating: *mut bool,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_root`.
    let (page, animating) = unsafe { (slot(page), output(animating, "animating flag")) };
    on_page(&answer, page, |document| {
        *animating? = document.is_animating();
        Ok(())
    })
    .is_some()
}

unsafe extern "C" fn page_bounds(
    page: *mut Page,
    node: u64,
    rectangle: *mut [f64; 4],
    found: *mut bool,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_root`.
    let (page, rectangle, found) = unsafe {
        (
            slot(page),
            output(rectangle, "rectangle"),
            output(found, "found flag"),
        )
    };
    on_page(&answer, page, |document| {
        let (rectangle, found) = (rectangle?, found?);
        match document.bounds(node) {
            Some(bounds) => {
                *rectangle = bounds;
                *found = true;
            }
            None => *found = false,
        }
        Ok(())
    })
    .is_some()
}

unsafe extern "C" fn page_style(
    page: *mut Page,
    node: u64,
    property: Bytes,
    reply: *const Reply,
) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_create_element`.
    let (page, property) = unsafe { (slot(page), borrowed(property, "property")) };
    match on_page(&answer, page, |document| {
        document.style(node, utf8(property, "property")?)
    }) {
        Some(value) => {
            answer.text(&value);
            true
        }
        None => false,
    }
}

unsafe extern "C" fn page_paint(page: *mut Page, sink: *const Sink, reply: *const Reply) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: as in `page_resize`; the interface hands `sink` non-null and
    // callable for the length of this call.
    let (page, surface) = unsafe { (slot(page), Surface::from_pointer(sink)) };
    on_page(&answer, page, |document| {
        let surface = surface
            .ok_or_else(|| "the sink handed to the page engine is a null pointer".to_owned())?;
        document.paint(&surface);
        Ok(())
    })
    .is_some()
}

unsafe extern "C" fn check(property: Bytes, value: Bytes, reply: *const Reply) -> bool {
    // SAFETY: as in `fonts_create`.
    let Some(answer) = (unsafe { Answer::from_pointer(reply) }) else {
        return false;
    };
    // SAFETY: `property` and `value` are borrowed for this call.
    let (property, value) = unsafe { (borrowed(property, "property"), borrowed(value, "value")) };
    let outcome =
        catching(|| check_declaration(utf8(property, "property")?, utf8(value, "value")?));
    finish(&answer, outcome).is_some()
}
