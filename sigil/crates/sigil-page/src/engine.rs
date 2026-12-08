//! The engine's table behind safe calls: each function of it as a method
//! that returns what the engine answered, or the reason it gave.

use std::ptr::NonNull;
use std::rc::Rc;

use sigil_core::{Error, Result};
use sigil_page_interface::{self as interface, Bytes, Reply, Sink};

use crate::loader;
use crate::reply::Answer;

/// The loaded engine.
#[derive(Clone, Copy, Debug)]
pub(crate) struct Engine {
    table: &'static interface::Engine,
}

impl Engine {
    /// The engine, loaded the first time it is asked for.
    pub(crate) fn get() -> Result<Self> {
        Ok(Self {
            table: loader::engine()?,
        })
    }

    /// Makes one call with a fresh reply, and returns what it answered when
    /// `succeeded` judges the call's result a success, or else the reason.
    fn call<T>(
        self,
        call: impl FnOnce(&Reply) -> T,
        succeeded: impl FnOnce(&T) -> bool,
    ) -> Result<(T, Answer)> {
        let mut answer = Answer::default();
        let reply = answer.reply();
        let result = call(&reply);
        if let Some(failure) = answer.failure.take() {
            return Err(failure);
        }
        if !succeeded(&result) {
            return Err(Error::new(
                answer.text.take().unwrap_or_else(|| "the page engine failed and gave no reason".to_owned()),
            ));
        }
        Ok((result, answer))
    }

    /// Makes one call of a function that returns whether it succeeded.
    fn check(self, call: impl FnOnce(&Reply) -> bool) -> Result<Answer> {
        self.call(call, |succeeded| *succeeded).map(|(_, answer)| answer)
    }

    /// Judges one CSS declaration with the parser that cascades a page.
    pub(crate) fn check_declaration(self, property: &str, value: &str) -> Result<()> {
        let check = self.table.check_declaration;
        self.check(|reply| {
            // SAFETY: the borrowing rule: the text and the reply outlive the
            // call they are handed to.
            unsafe { check(Bytes::from_text(property), Bytes::from_text(value), reply) }
        })?;
        Ok(())
    }

    /// A new set of fonts, finding the installed ones when `system` is true.
    pub(crate) fn create_fonts(self, system: bool) -> Result<Fonts> {
        let create = self.table.fonts_create;
        // SAFETY: the reply outlives the call it is handed to.
        let (pointer, _) = self.call(|reply| unsafe { create(system, reply) }, |pointer| !pointer.is_null())?;
        let pointer = NonNull::new(pointer).expect("a pointer judged non-null");
        Ok(Fonts {
            engine: self,
            pointer,
        })
    }

    /// A new page from HTML, set in `fonts`.
    pub(crate) fn create_page(self, html: &str, width: u32, height: u32, fonts: Rc<Fonts>) -> Result<Page> {
        let create = self.table.page_create;
        let (pointer, _) = self.call(
            // SAFETY: the borrowing rule for the text and the reply; the
            // fonts are this engine's own and alive, as `Fonts` owns them.
            |reply| unsafe { create(Bytes::from_text(html), width, height, fonts.pointer.as_ptr(), reply) },
            |pointer| !pointer.is_null(),
        )?;
        let pointer = NonNull::new(pointer).expect("a pointer judged non-null");
        Ok(Page {
            engine: self,
            pointer,
            _fonts: fonts,
        })
    }
}

/// A set of fonts the engine owns, released when this is dropped.
#[derive(Debug)]
pub(crate) struct Fonts {
    engine: Engine,
    pointer: NonNull<interface::Fonts>,
}

impl Fonts {
    /// Adds the faces of a font file under the collection's identity for it.
    pub(crate) fn register(&self, identity: u64, file: &[u8]) -> Result<()> {
        let register = self.engine.table.fonts_register;
        self.engine.check(|reply| {
            // SAFETY: the fonts are alive, as this owns them; the bytes and
            // the reply outlive the call; the engine copies what it keeps.
            unsafe { register(self.pointer.as_ptr(), identity, Bytes::from_slice(file), reply) }
        })?;
        Ok(())
    }

    /// Names the family the generic family names resolve to.
    pub(crate) fn set_default(&self, family: &str) -> Result<()> {
        let set = self.engine.table.fonts_set_default;
        self.engine.check(|reply| {
            // SAFETY: as for `register`.
            unsafe { set(self.pointer.as_ptr(), Bytes::from_text(family), reply) }
        })?;
        Ok(())
    }
}

impl Drop for Fonts {
    fn drop(&mut self) {
        // SAFETY: the release rule: these fonts came from `fonts_create`,
        // are released once, here, and only after every page made with
        // them, since each such page holds this value until it is released.
        unsafe { (self.engine.table.fonts_release)(self.pointer.as_ptr()) };
    }
}

/// A document the engine owns, released when this is dropped. It keeps the
/// fonts it was made with alive until after it is released.
#[derive(Debug)]
pub(crate) struct Page {
    engine: Engine,
    pointer: NonNull<interface::Page>,
    /// Held, never read: the fonts outlive the page's release.
    _fonts: Rc<Fonts>,
}

/// Declares a method over a page function that returns `bool`, handing the
/// function the page, the given arguments and the reply.
macro_rules! checked {
    ($(#[$doc:meta])* $name:ident => $field:ident ( $($argument:ident : $kind:ty => $crossing:expr),* )) => {
        $(#[$doc])*
        pub(crate) fn $name(&self, $($argument: $kind),*) -> Result<Answer> {
            let function = self.engine.table.$field;
            let page = self.pointer.as_ptr();
            self.engine.check(|reply| {
                // SAFETY: the page is alive, as this owns it, and is used
                // from one thread, as this is not `Send`; every text and the
                // reply outlive the call they are handed to.
                unsafe { function(page, $($crossing,)* reply) }
            })
        }
    };
}

impl Page {
    checked!(
        /// Lays the page out at a new size.
        resize => page_resize(width: u32 => width, height: u32 => height)
    );
    checked!(
        /// Moves `child` to the end of `parent`.
        append => page_append(parent: u64 => parent, child: u64 => child)
    );
    checked!(
        /// Moves `node` before `sibling`.
        insert_before => page_insert_before(sibling: u64 => sibling, node: u64 => node)
    );
    checked!(
        /// Removes a subtree; the answer's nodes are the canvases it held.
        remove => page_remove(node: u64 => node)
    );
    checked!(
        /// Sets the text of a text node.
        set_text => page_set_text(node: u64 => node, text: &str => Bytes::from_text(text))
    );
    checked!(
        /// Sets an attribute.
        set_attribute => page_set_attribute(
            node: u64 => node,
            name: &str => Bytes::from_text(name),
            value: &str => Bytes::from_text(value)
        )
    );
    checked!(
        /// Removes an attribute.
        remove_attribute => page_remove_attribute(node: u64 => node, name: &str => Bytes::from_text(name))
    );
    checked!(
        /// Sets one declaration of the inline style.
        set_style => page_set_style(
            node: u64 => node,
            property: &str => Bytes::from_text(property),
            value: &str => Bytes::from_text(value)
        )
    );
    checked!(
        /// Removes one declaration of the inline style.
        remove_style => page_remove_style(node: u64 => node, property: &str => Bytes::from_text(property))
    );
    checked!(
        /// Replaces an element's children with parsed HTML.
        set_inner_html => page_set_inner_html(node: u64 => node, html: &str => Bytes::from_text(html))
    );
    checked!(
        /// Makes an element a canvas.
        set_canvas => page_set_canvas(node: u64 => node)
    );
    checked!(
        /// Every element a selector matches, as the answer's nodes.
        query_all => page_query_all(selector: &str => Bytes::from_text(selector))
    );
    checked!(
        /// Brings style and layout up to date at `seconds`.
        update => page_update(seconds: f64 => seconds)
    );
    checked!(
        /// The computed value of a property, as the answer's text.
        style => page_style(node: u64 => node, property: &str => Bytes::from_text(property))
    );

    /// Makes one call whose output the engine writes through `output`.
    fn written<T: Default>(&self, call: impl FnOnce(*mut interface::Page, *mut T, &Reply) -> bool) -> Result<T> {
        let mut output = T::default();
        let page = self.pointer.as_ptr();
        self.engine.check(|reply| call(page, &mut output, reply))?;
        Ok(output)
    }

    /// The node content is appended to.
    pub(crate) fn root(&self) -> Result<u64> {
        let root = self.engine.table.page_root;
        // SAFETY: the page is alive and used from one thread; the output and
        // the reply outlive the call.
        self.written(|page, node, reply| unsafe { root(page, node, reply) })
    }

    /// A new element.
    pub(crate) fn create_element(&self, tag: &str) -> Result<u64> {
        let create = self.engine.table.page_create_element;
        // SAFETY: as for `root`, and the tag outlives the call.
        self.written(|page, node, reply| unsafe { create(page, Bytes::from_text(tag), node, reply) })
    }

    /// A new text node.
    pub(crate) fn create_text(&self, text: &str) -> Result<u64> {
        let create = self.engine.table.page_create_text;
        // SAFETY: as for `create_element`.
        self.written(|page, node, reply| unsafe { create(page, Bytes::from_text(text), node, reply) })
    }

    /// A new style sheet, and the node that holds it.
    pub(crate) fn add_stylesheet(&self, css: &str) -> Result<u64> {
        let add = self.engine.table.page_add_stylesheet;
        // SAFETY: as for `create_element`.
        self.written(|page, node, reply| unsafe { add(page, Bytes::from_text(css), node, reply) })
    }

    /// Whether anything in the page still moves.
    pub(crate) fn is_animating(&self) -> Result<bool> {
        let animating = self.engine.table.page_is_animating;
        // SAFETY: as for `root`.
        self.written(|page, output, reply| unsafe { animating(page, output, reply) })
    }

    /// The first element a selector matches.
    pub(crate) fn query(&self, selector: &str) -> Result<Option<u64>> {
        let query = self.engine.table.page_query;
        let mut node = 0;
        let found: bool = self.written(|page, found, reply| {
            // SAFETY: as for `create_element`; `node` outlives the call.
            unsafe { query(page, Bytes::from_text(selector), &mut node, found, reply) }
        })?;
        Ok(found.then_some(node))
    }

    /// A node's border box as x0, y0, x1, y1.
    pub(crate) fn bounds(&self, node: u64) -> Result<Option<[f64; 4]>> {
        let bounds = self.engine.table.page_bounds;
        let mut rectangle = [0.0; 4];
        let found: bool = self.written(|page, found, reply| {
            // SAFETY: as for `root`; `rectangle` outlives the call.
            unsafe { bounds(page, node, &mut rectangle, found, reply) }
        })?;
        Ok(found.then_some(rectangle))
    }

    /// Paints the page into `sink`.
    pub(crate) fn paint(&self, sink: &Sink) -> Result<()> {
        let paint = self.engine.table.page_paint;
        let page = self.pointer.as_ptr();
        self.engine.check(|reply| {
            // SAFETY: as for `root`; the sink and its context outlive the
            // call, and its functions keep the sink's own rules.
            unsafe { paint(page, sink, reply) }
        })?;
        Ok(())
    }
}

impl Drop for Page {
    fn drop(&mut self) {
        // SAFETY: the release rule: the page came from `page_create` and is
        // released once, here, before the fonts it holds can be.
        unsafe { (self.engine.table.page_release)(self.pointer.as_ptr()) };
    }
}
