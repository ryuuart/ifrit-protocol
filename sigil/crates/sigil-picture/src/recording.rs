//! What a picture's operations are kept in, so that one picture can hold
//! another by reference, and how they are read whatever holds them.

use std::cmp::Ordering;
use std::collections::HashSet;
use std::sync::{Arc, OnceLock};

use kurbo::{Affine, Rect};

use crate::Op;
use crate::contents::Contents;
use crate::ink::{self, Ink, Seen};

/// How many recordings deep one is held at most. An operation is placed by
/// the transform of every recording it is in, one after another, so a drawing
/// that holds the one before it, and that the one before, would take the
/// square of how many there are to read.
pub(crate) const DEEPEST: usize = 64;

/// How many operations a recording may be written out to however few it
/// holds. One that holds the same few over and over can stand for more than
/// there is room for.
const FEW: usize = 1 << 18;

/// The operations of a picture and what its readers ask of them.
///
/// A picture appended to another is not copied into it: the other holds
/// these, shared, under a transform. What was found before writing that:
/// `peniko` has brushes and styles and no drawing made of them; `vello`'s
/// `Scene::append` copies the streams a scene is encoded in onto the end of
/// the other's, which costs what the scene holds each time it is appended;
/// and the recordings of the sparse strip renderers these executors are hold
/// strips, already made at one transform. None of them holds a drawing under
/// a transform by reference, as Skia's `drawPicture` does.
///
/// What is worked out of the operations is kept with them. It is known by
/// the operations alone, wherever and however often they are appended, so it
/// stands until one of them changes and is let go with them. A picture drawn
/// into again while another holds its operations takes a copy of its own
/// first, so what was appended never changes.
#[derive(Clone, Default)]
pub(crate) struct Recording {
    items: Vec<Item>,
    /// How many operations there are, those of what is held among them.
    count: usize,
    /// How many layers its own operations leave open.
    open_layers: usize,
    /// How many recordings lie one in another below this one.
    depth: usize,
    ink: OnceLock<Arc<Ink>>,
    bounds: OnceLock<Option<Rect>>,
    contents: OnceLock<Arc<Contents>>,
    flat: OnceLock<Arc<Recording>>,
}

/// What a recording lists, in order: an operation, or another recording.
// An operation in a box of its own would be one more thing to allocate for
// each that is recorded, and most of what is listed is operations.
#[allow(clippy::large_enum_variant)]
#[derive(Clone)]
pub(crate) enum Item {
    Op(Op),
    Held(Held),
}

/// A recording as another holds it, drawn under `transform`. The layers it
/// leaves open are closed at its end.
#[derive(Clone)]
pub(crate) struct Held {
    pub(crate) recording: Arc<Recording>,
    pub(crate) transform: Affine,
}

impl Held {
    /// `recording` to be drawn under `transform`: itself, or once it is as
    /// deep as one may be held, the same operations written out.
    pub(crate) fn new(recording: &Arc<Recording>, transform: Affine) -> Self {
        let held = if recording.depth < DEEPEST || recording.repeats() { recording } else { recording.flat() };
        Self { recording: Arc::clone(held), transform }
    }

    /// How many operations it stands for, the pops that close it among them.
    fn count(&self) -> usize {
        self.recording.count.saturating_add(self.recording.open_layers)
    }

    /// The same drawn under `outer` as well: held by a recording of nothing
    /// else, since two transforms multiplied together first do not place a
    /// point quite where one after the other does.
    pub(crate) fn under(self, outer: Affine) -> Self {
        let mut recording = Recording::default();
        recording.add(Item::Held(self));
        Self { recording: Arc::new(recording), transform: outer }
    }
}

impl Item {
    /// How many operations it stands for.
    pub(crate) fn count(&self) -> usize {
        match self {
            Item::Op(_) => 1,
            Item::Held(held) => held.count(),
        }
    }
}

impl Recording {
    pub(crate) fn items(&self) -> &[Item] {
        &self.items
    }

    pub(crate) fn count(&self) -> usize {
        self.count
    }

    pub(crate) fn open_layers(&self) -> usize {
        self.open_layers
    }

    /// Adds to the end, and lets go what was worked out.
    pub(crate) fn add(&mut self, item: Item) {
        self.count = self.count.saturating_add(item.count());
        match &item {
            Item::Op(Op::Push(_)) => self.open_layers += 1,
            Item::Op(Op::Pop) => self.open_layers = self.open_layers.saturating_sub(1),
            Item::Held(held) => self.depth = self.depth.max(held.recording.depth.saturating_add(1)),
            _ => {}
        }
        self.items.push(item);
        (self.ink, self.bounds, self.contents, self.flat) = Default::default();
    }

    /// The items, to have their surfaces named otherwise. Where they can
    /// leave ink is the same after.
    pub(crate) fn rename(&mut self) -> &mut [Item] {
        (self.contents, self.flat) = Default::default();
        &mut self.items
    }

    /// The items, to have their paints laid otherwise. What is worked out of
    /// them does not say how a paint lies, so it still holds, but for the
    /// same operations written out.
    pub(crate) fn relay(&mut self) -> &mut [Item] {
        self.flat = OnceLock::new();
        &mut self.items
    }

    /// The same operations in a recording that holds none, each under the
    /// transform it is drawn by here, written out once.
    fn flat(&self) -> &Arc<Recording> {
        self.flat.get_or_init(|| {
            let mut flat = Recording::default();
            flat.items.reserve_exact(self.count);
            for (op, at) in Reading::of(self) {
                flat.add(Item::Op(op.at(at)));
            }
            Arc::new(flat)
        })
    }

    /// Whether the same recordings are held in it so often that written out
    /// they would come to many times what it holds.
    fn repeats(&self) -> bool {
        if self.count <= FEW {
            return false;
        }
        let mut listed = 0;
        let mut met: HashSet<*const Recording> = HashSet::new();
        let mut waiting = vec![self];
        while let Some(recording) = waiting.pop() {
            listed += recording.items.len();
            for item in &recording.items {
                if let Item::Held(held) = item
                    && met.insert(Arc::as_ptr(&held.recording))
                {
                    waiting.push(&held.recording);
                }
            }
        }
        self.count / 4 > listed
    }

    /// Where each item can leave ink, worked out once.
    pub(crate) fn ink(&self) -> &Ink {
        self.settle(|recording| recording.ink.get().is_some(), |recording| {
            recording.ink.get_or_init(|| Arc::new(Ink::of(&recording.items)));
        });
        self.ink.get_or_init(|| Arc::new(Ink::of(&self.items)))
    }

    /// What the operations are and name, worked out once.
    pub(crate) fn contents(&self) -> &Contents {
        self.settle(|recording| recording.contents.get().is_some(), |recording| {
            recording.contents.get_or_init(|| Arc::new(Contents::of(&recording.items)));
        });
        self.contents.get_or_init(|| Arc::new(Contents::of(&self.items)))
    }

    /// The rectangle round where every operation can leave ink, each under
    /// the transform it is drawn by, worked out once.
    ///
    /// It is read from every operation, those of the recordings held too: the
    /// rectangle round a rectangle that was turned is larger than the one
    /// round what turned in it.
    pub(crate) fn bounds(&self) -> Option<Rect> {
        *self.bounds.get_or_init(|| {
            if self.items.iter().any(|item| matches!(item, Item::Held(_))) {
                ink::bounds(Reading::of(self))
            } else {
                self.ink().whole()
            }
        })
    }

    /// Works something out of this recording and of every one it holds that
    /// has it yet to be, a held one before what holds it, so that what is
    /// worked out of one asks no more of those it holds than what they know.
    /// Recordings that repeat hold one another to any depth, so the way down
    /// is a list and not a call inside a call.
    fn settle(&self, settled: impl Fn(&Recording) -> bool, work_out: impl Fn(&Recording)) {
        if settled(self) {
            return;
        }
        let mut waiting = vec![(self, self.items.iter())];
        while let Some((recording, items)) = waiting.last_mut() {
            let unsettled = items.find_map(|item| match item {
                Item::Held(held) if !settled(&held.recording) => Some(&*held.recording),
                _ => None,
            });
            match unsettled {
                Some(inner) => waiting.push((inner, inner.items.iter())),
                None => {
                    work_out(recording);
                    waiting.pop();
                }
            }
        }
    }
}

impl Drop for Recording {
    /// Lets go of the recordings held one after another, since each let go
    /// by the one that holds it would be a call inside a call as deep as
    /// they are held.
    fn drop(&mut self) {
        let mut last = Vec::new();
        let release = |items: &mut Vec<Item>, last: &mut Vec<Recording>| {
            for item in items.drain(..) {
                if let Item::Held(held) = item {
                    last.extend(Arc::into_inner(held.recording));
                }
            }
        };
        release(&mut self.items, &mut last);
        while let Some(mut recording) = last.pop() {
            release(&mut recording.items, &mut last);
        }
    }
}

impl PartialEq for Recording {
    /// Whether the two are the same written out flat. A recording both hold
    /// in the same place is the same without being read, one that holds
    /// something not a number too.
    fn eq(&self, other: &Self) -> bool {
        if std::ptr::eq(self, other) {
            return true;
        }
        if self.open_layers != other.open_layers || self.count != other.count {
            return false;
        }
        let (mut one, mut two) = (Reading::of(self), Reading::of(other));
        let (mut left, mut right) = (one.step(), two.step());
        loop {
            match (left, right) {
                (Some(Item::Held(first)), Some(Item::Held(second))) => {
                    let shared = Arc::ptr_eq(&first.recording, &second.recording);
                    if !(shared && first.transform == second.transform && one.stands_as(&two)) {
                        // Only the larger is gone into, since it may hold
                        // the other among what it adds.
                        match first.count().cmp(&second.count()) {
                            Ordering::Greater => {
                                one.enter(first);
                                left = one.step();
                                continue;
                            }
                            Ordering::Less => {
                                two.enter(second);
                                right = two.step();
                                continue;
                            }
                            Ordering::Equal => {
                                one.enter(first);
                                two.enter(second);
                            }
                        }
                    }
                }
                (Some(Item::Held(first)), _) => {
                    one.enter(first);
                    left = one.step();
                    continue;
                }
                (_, Some(Item::Held(second))) => {
                    two.enter(second);
                    right = two.step();
                    continue;
                }
                (Some(Item::Op(first)), Some(Item::Op(second))) => {
                    if !first.drawn_as(one.placed(first), second, two.placed(second)) {
                        return false;
                    }
                }
                (None, None) => return true,
                _ => return false,
            }
            (left, right) = (one.step(), two.step());
        }
    }
}

/// The pop of a layer a recording left open.
static CLOSED: Item = Item::Op(Op::Pop);

/// A reading of a recording's operations in order, at one place among them.
///
/// Taken as an iterator it answers every operation there is, those of the
/// recordings held each where it is held, with the transform it is drawn
/// under. What the operations inside a recording may be passed over for is
/// read a [`step`](Self::step) at a time, and gone into with
/// [`enter`](Self::enter) or not.
#[derive(Clone)]
pub(crate) struct Reading<'a> {
    /// The recordings the place is in, outermost first, one inside another.
    /// The first is what is read.
    levels: Vec<Level<'a>>,
}

#[derive(Clone)]
struct Level<'a> {
    items: &'a [Item],
    /// The index of the item after the one last read.
    next: usize,
    /// How many layers are left to be closed after the items.
    open: usize,
    transform: Affine,
    /// What of it can leave ink in what is drawn, when that is asked.
    seen: Option<Seen<'a>>,
}

impl<'a> Reading<'a> {
    /// Every operation of `recording`. A layer it leaves open is left open.
    pub(crate) fn of(recording: &'a Recording) -> Self {
        Self::at(&recording.items, None)
    }

    /// The operations of `recording` that can leave ink inside `within`, as
    /// [`shown`](Self::shown) answers them.
    pub(crate) fn within(recording: &'a Recording, within: Rect) -> Self {
        Self::at(&recording.items, Some(Seen::new(recording.ink(), within)))
    }

    /// The operations of one recording as it is held.
    pub(crate) fn held(held: &'a Held) -> Self {
        let mut reading = Self::at(&[], None);
        reading.enter(held);
        reading
    }

    fn at(items: &'a [Item], seen: Option<Seen<'a>>) -> Self {
        Self {
            levels: vec![Level { items, next: 0, open: 0, transform: Affine::IDENTITY, seen }],
        }
    }

    /// The next item: an operation, or a recording that is held, which the
    /// step after it passes over unless it is entered.
    pub(crate) fn step(&mut self) -> Option<&'a Item> {
        loop {
            let level = self.levels.last_mut()?;
            if let Some(item) = level.items.get(level.next) {
                level.next += 1;
                return Some(item);
            }
            if level.open > 0 {
                level.open -= 1;
                return Some(&CLOSED);
            }
            // The outermost stays, to answer that nothing is left.
            if self.levels.len() == 1 {
                return None;
            }
            self.levels.pop();
        }
    }

    /// Goes into the recording just read.
    pub(crate) fn enter(&mut self, held: &'a Held) {
        let seen = self.levels.last().and_then(|level| Some(level.seen.as_ref()?.inside(level.next - 1, held)));
        self.levels.push(Level {
            items: &held.recording.items,
            next: 0,
            open: held.recording.open_layers,
            transform: held.transform,
            seen,
        });
    }

    /// The next item that can leave ink inside what the reading is within,
    /// or whatever is next when it is within nothing. A layer that can leave
    /// none is passed over with all it holds.
    pub(crate) fn shown(&mut self) -> Option<&'a Item> {
        loop {
            let item = self.step()?;
            let Some(Level { seen: Some(seen), next, .. }) = self.levels.last() else {
                return Some(item);
            };
            // A pop is read only where its push was.
            if matches!(item, Item::Op(Op::Pop)) || !seen.misses(next - 1) {
                return Some(item);
            }
            if matches!(item, Item::Op(Op::Push(_))) {
                self.leave_layer();
            }
        }
    }

    /// Passes over what is left of the layer whose push was just read, its
    /// pop among it.
    pub(crate) fn leave_layer(&mut self) {
        let Some(level) = self.levels.last_mut() else {
            return;
        };
        let mut inside = 1;
        while let Some(item) = level.items.get(level.next) {
            level.next += 1;
            match item {
                Item::Op(Op::Push(_)) => inside += 1,
                Item::Op(Op::Pop) => inside -= 1,
                _ => {}
            }
            if inside == 0 {
                return;
            }
        }
        // It was left open, and so was every one still open inside it.
        level.open = level.open.saturating_sub(inside);
    }

    /// The transform `op`, just read, is drawn under: its own, and then
    /// that of each recording it is in from the innermost out, which is what
    /// it is given when every picture is copied into the next.
    pub(crate) fn placed(&self, op: &Op) -> Affine {
        if matches!(op, Op::Pop) {
            return Affine::IDENTITY;
        }
        self.outwards().fold(op.transform(), |placed, outer| outer * placed)
    }

    /// The transforms of the recordings the place is in, innermost first.
    pub(crate) fn outwards(&self) -> impl Iterator<Item = Affine> {
        self.levels[1..].iter().rev().map(|level| level.transform)
    }

    /// Whether what is read here and there is drawn under the same
    /// transforms.
    fn stands_as(&self, other: &Self) -> bool {
        self.levels.len() == other.levels.len() && self.outwards().eq(other.outwards())
    }
}

impl<'a> Iterator for Reading<'a> {
    type Item = (&'a Op, Affine);

    fn next(&mut self) -> Option<Self::Item> {
        loop {
            match self.step()? {
                Item::Op(op) => return Some((op, self.placed(op))),
                Item::Held(held) => self.enter(held),
            }
        }
    }
}
