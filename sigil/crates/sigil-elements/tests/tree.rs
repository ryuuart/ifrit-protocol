//! What a tree keeps is what a tree made anew would draw, a change costs by
//! where it is, and what a caller gets wrong is refused.

use std::collections::HashMap;

use kurbo::{Affine, BezPath, Rect, Shape};
use peniko::{BlendMode, Compose, Mix};
use sigil_elements::{Counts, Drawing, Draws, Error, NodeId, Part, Parts, Placing, Tree};
use sigil_picture::{Layer, Paint, Picture};

/// A mark told apart from every other by where it is.
fn dot(at: f64) -> Picture {
    let mut picture = Picture::new();
    picture.fill(&Rect::new(at, 0.0, at + 1.0, 1.0), Paint::Solid(sigil_core::Color::WHITE), Affine::IDENTITY);
    picture
}

fn at(x: f64, y: f64) -> Placing {
    Placing { transform: Affine::translate((x, y)), ..Placing::default() }
}

fn drawing(node: NodeId, part: Part, picture: Picture) -> Drawing {
    Drawing { node, part, picture, volatile: false }
}

fn since(tree: &Tree, before: Counts) -> Counts {
    let now = tree.counts();
    Counts {
        asked: now.asked - before.asked,
        unchanged: now.unchanged - before.unchanged,
        written: now.written - before.written,
        kept: now.kept - before.kept,
        visited: now.visited - before.visited,
    }
}

/// An element that draws a box and nothing else.
fn boxed(tree: &mut Tree, parent: Option<NodeId>) -> NodeId {
    let node = tree.mount(parent).unwrap();
    tree.draws(&[(node, Draws { parts: Parts::BOX, ..Draws::default() })]).unwrap();
    node
}

/// Draws whatever is asked for as a mark at `mark`, and answers the whole.
fn paint(tree: &mut Tree, mark: impl Fn(NodeId) -> f64) -> Picture {
    let asks = tree.asks(None, false).unwrap();
    let drawn = asks.into_iter().map(|(node, part)| drawing(node, part, dot(mark(node)))).collect();
    tree.drawn(drawn).unwrap();
    tree.picture().unwrap()
}

// -- a kept tree and a new one --------------------------------------------

/// How the effect of an element is made.
#[derive(Clone, Copy, PartialEq)]
enum Effect {
    None,
    /// Of what the element draws.
    Filter,
    /// Of what is beneath it as well.
    Backdrop,
}

/// An element as a tree would be told of it.
#[derive(Clone)]
struct Described {
    children: Vec<usize>,
    parent: Option<usize>,
    draws: Draws,
    effect: Effect,
    placing: Placing,
    /// What each part draws: another number is another drawing.
    versions: [u64; 6],
}

/// Elements by a name that outlives any tree they are mounted in.
struct Model {
    elements: HashMap<usize, Described>,
    next: usize,
    chance: fastrand::Rng,
}

impl Model {
    fn new(seed: u64) -> Self {
        let mut model = Self { elements: HashMap::new(), next: 0, chance: fastrand::Rng::with_seed(seed) };
        model.describe(None);
        model
    }

    fn describe(&mut self, parent: Option<usize>) -> usize {
        let name = self.next;
        self.next += 1;
        let (draws, effect) = self.any_draws();
        let placing = if parent.is_some() { self.any_placing() } else { at(3.0, 2.0) };
        self.elements.insert(name, Described { children: vec![], parent, draws, effect, placing, versions: [0; 6] });
        if let Some(parent) = parent {
            self.elements.get_mut(&parent).unwrap().children.push(name);
        }
        name
    }

    fn any_draws(&mut self) -> (Draws, Effect) {
        let chance = &mut self.chance;
        let mut parts = Parts::empty();
        let steps = chance.u8(..8) == 0;
        for (part, one_in) in [(Parts::CUT, 4), (Parts::OVER, 4), (Parts::BOX, 2), (Parts::CONTENT, 2)] {
            if chance.u8(..one_in) == 0 && !(steps && part.intersects(Parts::BOX | Parts::CONTENT)) {
                parts |= part;
            }
        }
        if steps {
            parts |= Parts::STEPS;
        }
        let effect = match chance.u8(..12) {
            0 => Effect::Filter,
            1 => Effect::Backdrop,
            _ => Effect::None,
        };
        if effect != Effect::None {
            parts |= Parts::EFFECT;
        }
        let always = if chance.u8(..6) == 0 { parts & Parts::from_bits_truncate(chance.u8(..)) } else { Parts::empty() };
        (Draws { parts, always, paints_children: steps && chance.bool() }, effect)
    }

    fn any_placing(&mut self) -> Placing {
        let chance = &mut self.chance;
        let across = f64::from(chance.u8(..40));
        let transform = Affine::translate((across, f64::from(chance.u8(..40))));
        Placing {
            transform: if chance.u8(..4) == 0 { transform * Affine::rotate(0.1 * across) * Affine::scale(1.1) } else { transform },
            depth: if chance.u8(..5) == 0 { f64::from(chance.i8(-1..2)) } else { 0.0 },
            opacity: *chance.choice(&[1.0, 1.0, 1.0, 1.0, 0.5, 0.0]).unwrap(),
            blend: match chance.u8(..12) {
                0 => BlendMode::new(Mix::Multiply, Compose::SrcOver),
                1 => BlendMode::new(Mix::Normal, Compose::DestIn),
                _ => BlendMode::default(),
            },
            blur: if chance.u8(..10) == 0 { 2.0 } else { 0.0 },
            hidden: chance.u8(..12) == 0,
        }
    }

    fn any(&mut self) -> usize {
        let mut names: Vec<usize> = self.elements.keys().copied().collect();
        names.sort_unstable();
        *self.chance.choice(&names).unwrap()
    }

    /// An element and all in it, before what holds it.
    fn within(&self, name: usize) -> Vec<usize> {
        let mut found = vec![name];
        let mut next = 0;
        while let Some(name) = found.get(next) {
            found.extend(&self.elements[name].children);
            next += 1;
        }
        found
    }

    /// Whether an element and all it is in are painted, so that each of
    /// their parts was drawn.
    fn is_shown(&self, name: usize) -> bool {
        std::iter::successors(Some(name), |name| self.elements[name].parent)
            .all(|name| !self.elements[&name].placing.hidden && self.elements[&name].placing.opacity > 0.0)
    }

    /// What a part draws by itself: from nothing at all to more operations
    /// than are copied out, some with a layer left open and some holding
    /// another picture.
    fn own(&self, name: usize, part: Part) -> Picture {
        let version = self.elements[&name].versions[part as usize];
        let of = name as u64 * 31 + part as u64 * 7 + version;
        let mut picture = Picture::new();
        if of.is_multiple_of(7) {
            picture.push(Layer { opacity: 0.5, ..Layer::default() });
        }
        for index in 0..of % 5 {
            let mark = dot((of * 10 + index) as f64);
            if of.is_multiple_of(3) {
                picture.append(&mark, Affine::rotate(0.3));
            } else {
                picture.fill(&Rect::new(index as f64, 0.0, of as f64, 1.0), Paint::Solid(sigil_core::Color::WHITE), Affine::IDENTITY);
            }
        }
        picture
    }

    fn edge(&self, name: usize) -> BezPath {
        let version = self.elements[&name].versions[Part::Cut as usize];
        Rect::new(0.0, 0.0, 10.0 + name as f64, 10.0 + version as f64).to_path(0.1)
    }
}

/// A tree painted from a model, with the names the two go by.
#[derive(Default)]
struct Painted {
    tree: Tree,
    nodes: HashMap<usize, NodeId>,
    names: HashMap<NodeId, usize>,
}

/// What goes on while a tree is painted.
struct Interruption {
    /// How many more parts are handed over before drawing one fails.
    fails_after: Option<usize>,
    /// Whether what is drawn changes other elements as it is drawn.
    disturbs: bool,
}

impl Painted {
    fn mount(&mut self, model: &Model, name: usize) {
        for name in model.within(name) {
            let described = &model.elements[&name];
            let node = self.tree.mount(described.parent.map(|parent| self.nodes[&parent])).unwrap();
            self.nodes.insert(name, node);
            self.names.insert(node, name);
            self.tree.draws(&[(node, described.draws)]).unwrap();
            self.tree.place(&[(node, described.placing)]).unwrap();
        }
    }

    /// Draws what is asked for, or says that drawing failed.
    fn serve(&mut self, model: &mut Model, within: Option<NodeId>, during: &mut Interruption) -> Result<(), ()> {
        for (node, part) in self.tree.asks(within, false).unwrap() {
            if let Some(left) = &mut during.fails_after {
                if *left == 0 {
                    return Err(());
                }
                *left -= 1;
            }
            let name = self.names[&node];
            if during.disturbs && model.chance.u8(..4) == 0 {
                self.change_one(model, true);
            }
            if part == Part::Cut {
                self.tree.cut(node, model.edge(name)).unwrap();
                continue;
            }
            let (picture, volatile) = self.draw(model, node, part, during)?;
            self.tree.drawn(vec![Drawing { node, part, picture, volatile }]).unwrap();
        }
        Ok(())
    }

    fn draw(&mut self, model: &mut Model, node: NodeId, part: Part, during: &mut Interruption) -> Result<(Picture, bool), ()> {
        let name = self.names[&node];
        let described = &model.elements[&name];
        let (effect, paints_children) = (described.effect, described.draws.paints_children);
        let own = model.own(name, part);
        let mut picture = Picture::new();
        match part {
            Part::Effect => {
                let mut volatile = false;
                if effect == Effect::Backdrop {
                    // From the nearest element whose steps paint it, if it is in one.
                    let mut within = self.parent(model, node);
                    while let Some(holds) = within
                        && !model.elements[&self.names[&holds]].draws.paints_children
                    {
                        within = self.parent(model, holds);
                    }
                    picture.append(&self.tree.beneath(node, within, None).unwrap(), Affine::scale(0.5));
                    volatile = true;
                }
                picture.push(Layer { opacity: 0.7, ..Layer::default() });
                picture.append(&self.tree.inside(node).unwrap(), Affine::IDENTITY);
                picture.pop();
                picture.append(&own, Affine::IDENTITY);
                Ok((picture, volatile))
            }
            Part::Steps if paints_children => {
                picture.append(&own, Affine::IDENTITY);
                for turn in 0..name % 3 {
                    self.serve(model, Some(node), during)?;
                    picture.append(&self.tree.children(node).unwrap(), Affine::rotate(turn as f64));
                }
                Ok((picture, false))
            }
            _ => Ok((own, false)),
        }
    }

    fn parent(&self, model: &Model, node: NodeId) -> Option<NodeId> {
        model.elements[&self.names[&node]].parent.map(|parent| self.nodes[&parent])
    }

    fn picture(&mut self, model: &mut Model) -> Picture {
        self.serve(model, None, &mut Interruption { fails_after: None, disturbs: false }).unwrap();
        self.tree.picture().unwrap()
    }

    /// Changes what one element draws or where it stands, as a write heard
    /// `while_painted` does: that shows nothing that was not drawn, and
    /// leaves what is drawn after what as it is.
    fn change_one(&mut self, model: &mut Model, while_painted: bool) {
        let name = model.any();
        if model.chance.bool() {
            let part = *model.chance.choice(&Part::ALL).unwrap();
            model.elements.get_mut(&name).unwrap().versions[part as usize] += 1;
            self.tree.mark(&[(self.nodes[&name], part.into())]).unwrap();
        } else if model.elements[&name].parent.is_some() {
            let mut placing = model.any_placing();
            if while_painted {
                let Placing { depth, opacity, hidden, .. } = model.elements[&name].placing;
                placing = Placing { depth, opacity, hidden, ..placing };
            }
            model.elements.get_mut(&name).unwrap().placing = placing;
            self.tree.place(&[(self.nodes[&name], placing)]).unwrap();
        }
    }

    fn change(&mut self, model: &mut Model) {
        let name = model.any();
        match model.chance.u8(..12) {
            0..=4 => self.change_one(model, false),
            5 => {
                let (draws, effect) = model.any_draws();
                let described = model.elements.get_mut(&name).unwrap();
                // An effect made otherwise is marked by whoever makes it.
                (described.draws, described.effect) = (draws, effect);
                self.tree.draws(&[(self.nodes[&name], draws)]).unwrap();
                self.tree.mark(&[(self.nodes[&name], Parts::EFFECT)]).unwrap();
            }
            6..=7 => {
                let mounted = model.describe(Some(name));
                for _ in 0..model.chance.usize(..3) {
                    model.describe(Some(mounted));
                }
                self.mount(model, mounted);
            }
            8 if model.elements[&name].parent.is_some() => {
                let gone = model.within(name);
                let parent = model.elements[&name].parent.unwrap();
                model.elements.get_mut(&parent).unwrap().children.retain(|child| *child != name);
                self.tree.release(&[self.nodes[&name]]).unwrap();
                for name in gone {
                    model.elements.remove(&name);
                    self.names.remove(&self.nodes.remove(&name).unwrap());
                }
            }
            9 => {
                // Another order, and one from elsewhere among them.
                let coming = model.any();
                let mut children = model.elements[&name].children.clone();
                if model.elements[&coming].parent.is_some_and(|parent| parent != name) && !model.within(coming).contains(&name) {
                    let parent = model.elements[&coming].parent.unwrap();
                    model.elements.get_mut(&parent).unwrap().children.retain(|child| *child != coming);
                    model.elements.get_mut(&coming).unwrap().parent = Some(name);
                    children.push(coming);
                }
                model.chance.shuffle(&mut children);
                let nodes: Vec<NodeId> = children.iter().map(|child| self.nodes[child]).collect();
                self.tree.order(self.nodes[&name], &nodes).unwrap();
                model.elements.get_mut(&name).unwrap().children = children;
            }
            _ => self.change_one(model, false),
        }
    }
}

#[test]
fn a_tree_that_was_changed_draws_what_one_made_anew_does() {
    let mut painted_from_what_was_kept = 0;
    for seed in 0..60 {
        let mut model = Model::new(seed);
        let mut kept = Painted::default();
        for _ in 0..12 {
            let parent = model.any();
            model.describe(Some(parent));
        }
        kept.mount(&model, 0);
        for step in 0..60 {
            for _ in 0..model.chance.usize(1..4) {
                kept.change(&mut model);
            }
            if model.chance.u8(..3) == 0 {
                // A paint that something changes under, or that fails, leaves the next one right.
                let fails_after = model.chance.bool().then(|| model.chance.usize(..6));
                if kept.serve(&mut model, None, &mut Interruption { fails_after, disturbs: true }).is_ok() {
                    kept.tree.picture().unwrap();
                }
            }
            let before = kept.tree.counts();
            let drawn = kept.picture(&mut model);
            painted_from_what_was_kept += since(&kept.tree, before).kept;

            let mut fresh = Painted::default();
            fresh.mount(&model, 0);
            let anew = fresh.picture(&mut model);
            assert_eq!(drawn.transcript(), anew.transcript(), "seed {seed}, step {step}");
            assert_eq!(drawn, anew, "seed {seed}, step {step}");
            assert_eq!(kept.tree.len(), model.elements.len());

            // With nothing changed, what is asked for all the same writes nothing.
            let before = kept.tree.counts();
            assert_eq!(kept.picture(&mut model), anew, "seed {seed}, step {step}");
            assert_eq!(since(&kept.tree, before).written, 0, "seed {seed}, step {step}");

            for name in model.elements.keys().filter(|name| model.is_shown(**name)) {
                let (one, other) = (kept.nodes[name], fresh.nodes[name]);
                assert_eq!(kept.tree.placement(one, None).unwrap(), fresh.tree.placement(other, None).unwrap());
                match (kept.tree.beneath(one, None, None), fresh.tree.beneath(other, None, None)) {
                    (Ok(one), Ok(other)) => assert_eq!(one, other, "seed {seed}, step {step}: beneath {name}"),
                    (one, other) => assert_eq!(one.is_err(), other.is_err(), "seed {seed}, step {step}: beneath {name}"),
                }
            }
        }
    }
    assert!(painted_from_what_was_kept > 1000, "{painted_from_what_was_kept}");
}

#[test]
fn a_reading_with_parts_drawn_otherwise_is_a_tree_whose_parts_are() {
    for seed in 0..40 {
        let mut model = Model::new(seed);
        for _ in 0..14 {
            let parent = model.any();
            model.describe(Some(parent));
        }
        // Effects and steps draw what they are made of, which the test of whole paints covers.
        for described in model.elements.values_mut() {
            described.effect = Effect::None;
            described.draws = Draws { parts: described.draws.parts - Parts::EFFECT, ..Draws::default() };
        }
        let mut kept = Painted::default();
        kept.mount(&model, 0);
        let whole = kept.picture(&mut model);
        let root = kept.nodes[&0];
        let before = kept.tree.inside(root).unwrap();

        // Only some parts are drawn otherwise, and the rest are as they are kept.
        let every = kept.tree.every(root, true).unwrap();
        let mut given = Vec::new();
        for (node, part) in every {
            let name = kept.names[&node];
            if model.chance.bool() {
                model.elements.get_mut(&name).unwrap().versions[part as usize] += 1;
                given.push((node, part, model.own(name, part)));
            }
        }
        let nodes: Vec<NodeId> = 
            kept.nodes.iter().filter(|(name, _)| **name != 0 && model.is_shown(**name)).map(|(_, node)| *node).collect();
        let mut redrawn = kept.tree.redrawn(given).unwrap();
        let children = redrawn.children(root).unwrap();
        let inside = redrawn.inside(root).unwrap();
        assert_eq!(redrawn.whole_of(root).unwrap(), inside, "seed {seed}");
        let beneath: Vec<Picture> = nodes.iter().map(|node| redrawn.beneath(*node, Some(root), None).unwrap()).collect();
        assert_eq!(kept.tree.inside(root).unwrap(), before);
        assert_eq!(kept.picture(&mut model), whole);

        let mut fresh = Painted::default();
        fresh.mount(&model, 0);
        fresh.picture(&mut model);
        assert_eq!(children, fresh.tree.children(fresh.nodes[&0]).unwrap(), "seed {seed}");
        assert_eq!(inside, fresh.tree.inside(fresh.nodes[&0]).unwrap(), "seed {seed}");
        for (node, beneath) in nodes.iter().zip(beneath) {
            let other = fresh.nodes[&kept.names[node]];
            assert_eq!(beneath, fresh.tree.beneath(other, Some(fresh.nodes[&0]), None).unwrap(), "seed {seed}");
        }
    }
}

// -- what a change costs --------------------------------------------------

/// A tree of `across` elements in each of `across` rows, under a root.
fn rows(across: usize) -> (Tree, Vec<Vec<NodeId>>) {
    let mut tree = Tree::new();
    let root = boxed(&mut tree, None);
    let rows = (0..across)
        .map(|_| {
            let row = boxed(&mut tree, Some(root));
            (0..across).map(|_| boxed(&mut tree, Some(row))).collect()
        })
        .collect();
    paint(&mut tree, |node| (u64::from(node) & 0xffff) as f64);
    (tree, rows)
}

#[test]
fn a_change_draws_one_part_and_writes_the_lists_it_is_in() {
    let (mut tree, rows) = rows(30);
    let mark = |node: NodeId| (u64::from(node) & 0xffff) as f64;
    let one = rows[4][7];

    let before = tree.counts();
    tree.mark(&[(one, Parts::BOX)]).unwrap();
    let first = paint(&mut tree, |_| 5000.0);
    // The element, its row and the root: 29 others beside it, and 29 beside its row.
    assert_eq!(since(&tree, before), Counts { asked: 1, unchanged: 0, written: 3, kept: 58, visited: 6 });

    let before = tree.counts();
    tree.place(&[(one, at(3.0, 4.0))]).unwrap();
    let moved = paint(&mut tree, mark);
    // The element itself is not written, and is laid down as it was.
    assert_eq!(since(&tree, before), Counts { asked: 0, unchanged: 0, written: 2, kept: 59, visited: 4 });
    assert_ne!(moved, first);

    let before = tree.counts();
    tree.place(&[(one, at(3.0, 4.0))]).unwrap();
    tree.mark(&[(one, Parts::BOX)]).unwrap();
    assert_eq!(paint(&mut tree, |_| 5000.0), moved);
    // Drawn as it was, it writes nothing.
    let Counts { asked, unchanged, written, kept, .. } = since(&tree, before);
    assert_eq!((asked, unchanged, written, kept), (1, 1, 0, 0));

    let before = tree.counts();
    assert_eq!(paint(&mut tree, mark), moved);
    assert_eq!(since(&tree, before), Counts { visited: 2, ..Counts::default() });
}

#[test]
fn a_part_asked_for_at_every_paint_writes_nothing_while_it_draws_the_same() {
    let (mut tree, rows) = rows(20);
    let mark = |node: NodeId| (u64::from(node) & 0xffff) as f64;
    let restless = rows[3][3];
    tree.draws(&[(restless, Draws { parts: Parts::BOX, always: Parts::BOX, paints_children: false })]).unwrap();
    let still = paint(&mut tree, mark);
    let drawn_in = tree.changes(restless).unwrap().drawing;
    for _ in 0..3 {
        let before = tree.counts();
        assert_eq!(paint(&mut tree, mark), still);
        let Counts { asked, unchanged, written, visited, .. } = since(&tree, before);
        assert_eq!((asked, unchanged, written), (1, 1, 0));
        assert!(visited <= 6, "{visited}");
        assert_eq!(tree.changes(restless).unwrap().drawing, drawn_in);
    }
    paint(&mut tree, |_| 9000.0);
    assert_eq!(tree.changes(restless).unwrap().drawing, tree.paint() - 1);
    // Told to stand, it is asked for no more.
    tree.draws(&[(restless, Draws { parts: Parts::BOX, ..Draws::default() })]).unwrap();
    assert_eq!(tree.asks(None, false).unwrap(), []);
}

#[test]
fn a_change_at_the_end_of_a_long_chain_is_written_once_at_each_level() {
    let mut tree = Tree::new();
    let mut last = boxed(&mut tree, None);
    for _ in 1..200 {
        last = boxed(&mut tree, Some(last));
    }
    paint(&mut tree, |_| 1.0);
    let before = tree.counts();
    tree.mark(&[(last, Parts::BOX)]).unwrap();
    assert_eq!(paint(&mut tree, |_| 2.0).len(), 200);
    assert_eq!(since(&tree, before), Counts { asked: 1, unchanged: 0, written: 200, kept: 0, visited: 400 });
}

#[test]
fn a_tree_thousands_deep_is_painted_without_a_call_inside_a_call() {
    let mut tree = Tree::new();
    let root = tree.mount(None).unwrap();
    let mut last = root;
    for level in 0..10_000 {
        last = if level % 100 == 0 { boxed(&mut tree, Some(last)) } else { tree.mount(Some(last)).unwrap() };
        tree.place(&[(last, at(1.0, 0.0))]).unwrap();
    }
    let leaf = boxed(&mut tree, Some(last));
    // A stack far smaller than ten thousand calls would take.
    let whole = std::thread::Builder::new()
        .stack_size(256 * 1024)
        .spawn(move || {
            assert_eq!(paint(&mut tree, |_| 1.0).len(), 101);
            tree.mark(&[(leaf, Parts::BOX)]).unwrap();
            let whole = paint(&mut tree, |_| 2.0);
            assert_eq!(tree.placement(leaf, None).unwrap(), Affine::translate((10_000.0, 0.0)));
            assert_eq!(tree.beneath(leaf, None, None).unwrap().len(), 100);
            tree.release(&[root]).unwrap();
            assert!(tree.is_empty());
            whole
        })
        .unwrap()
        .join()
        .unwrap();
    assert_eq!(whole.len(), 101);
}

// -- what is painted, and in what order -----------------------------------

#[test]
fn what_is_held_is_painted_by_depth_and_then_in_order_between_what_lies_under_and_over_it() {
    let mut tree = Tree::new();
    let root = tree.mount(None).unwrap();
    let parts = Parts::CUT | Parts::BOX | Parts::OVER;
    tree.draws(&[(root, Draws { parts, ..Draws::default() })]).unwrap();
    let children: Vec<NodeId> = (0..3).map(|_| boxed(&mut tree, Some(root))).collect();
    tree.place(&[(children[0], Placing { depth: 1.0, ..at(1.0, 0.0) }), (children[2], Placing { opacity: 0.5, ..at(2.0, 0.0) })])
        .unwrap();
    let asks = tree.asks(None, false).unwrap();
    assert_eq!(
        asks,
        [
            (root, Part::Cut),
            (root, Part::Box),
            (children[1], Part::Box),
            (children[2], Part::Box),
            (children[0], Part::Box),
            (root, Part::Over),
        ]
    );
    tree.cut(root, Rect::new(0.0, 0.0, 9.0, 9.0).to_path(0.1)).unwrap();
    let drawn = [(root, Part::Box, 10.0), (children[1], Part::Box, 11.0), (children[2], Part::Box, 12.0), (children[0], Part::Box, 13.0)];
    tree.drawn(drawn.map(|(node, part, mark)| drawing(node, part, dot(mark))).to_vec()).unwrap();
    assert_eq!(tree.picture(), Err(Error::Undrawn { node: root, part: Part::Over }));
    tree.drawn(vec![drawing(root, Part::Over, dot(14.0))]).unwrap();
    assert_eq!(
        tree.picture().unwrap().transcript(),
        "fill rect (10, 0, 11, 1) #ffffff\n\
         layer clip rect (0, 0, 9, 9)\n\
         \x20 fill rect (11, 0, 12, 1) #ffffff\n\
         \x20 layer opacity 0.5 at (2, 0)\n\
         \x20   fill rect (12, 0, 13, 1) #ffffff at (2, 0)\n\
         \x20 end\n\
         \x20 fill rect (13, 0, 14, 1) #ffffff at (1, 0)\n\
         end\n\
         fill rect (14, 0, 15, 1) #ffffff\n"
    );

    // What lies beneath the last of them is what was painted before it, in the layers it stands in, closed.
    assert_eq!(
        tree.beneath(children[0], None, None).unwrap().transcript(),
        "fill rect (10, 0, 11, 1) #ffffff\n\
         layer clip rect (0, 0, 9, 9)\n\
         \x20 fill rect (11, 0, 12, 1) #ffffff\n\
         \x20 layer opacity 0.5 at (2, 0)\n\
         \x20   fill rect (12, 0, 13, 1) #ffffff at (2, 0)\n\
         \x20 end\n\
         end\n"
    );
    // The layer it stands in is there though nothing is in it yet.
    assert_eq!(
        tree.beneath(children[1], None, None).unwrap().transcript(),
        "fill rect (10, 0, 11, 1) #ffffff\nlayer clip rect (0, 0, 9, 9)\nend\n"
    );
    assert!(tree.beneath(root, None, None).unwrap().is_empty());
}

#[test]
fn what_is_not_shown_is_not_asked_for_until_it_is() {
    let mut tree = Tree::new();
    let root = boxed(&mut tree, None);
    let card = boxed(&mut tree, Some(root));
    let text = boxed(&mut tree, Some(card));
    for placing in [Placing { hidden: true, ..Placing::default() }, Placing { opacity: 0.0, ..Placing::default() }] {
        tree.place(&[(card, placing)]).unwrap();
        tree.mark(&[(text, Parts::BOX), (card, Parts::BOX), (root, Parts::BOX)]).unwrap();
        assert_eq!(tree.asks(None, false).unwrap(), [(root, Part::Box)]);
        // Told to, it answers for what one that is not shown holds.
        assert_eq!(tree.asks(Some(card), false).unwrap(), [(text, Part::Box)]);
        tree.drawn(vec![drawing(root, Part::Box, dot(1.0))]).unwrap();
        assert_eq!(tree.picture().unwrap(), dot(1.0));
        assert_eq!(tree.asks(None, false).unwrap(), []);
        tree.place(&[(card, Placing::default())]).unwrap();
        assert_eq!(tree.asks(None, false).unwrap(), [(card, Part::Box), (text, Part::Box)]);
        tree.drawn(vec![drawing(card, Part::Box, dot(2.0)), drawing(text, Part::Box, dot(3.0))]).unwrap();
        assert_eq!(tree.picture().unwrap().len(), 3);
    }
}

#[test]
fn what_is_told_while_a_tree_is_painted_is_of_the_next_paint() {
    let mut tree = Tree::new();
    let node = boxed(&mut tree, None);
    let asks = [(node, Part::Box)];
    assert_eq!(tree.asks(None, false).unwrap(), asks);
    tree.mark(&[(node, Parts::BOX)]).unwrap();
    tree.drawn(vec![drawing(node, Part::Box, dot(1.0))]).unwrap();
    assert_eq!(tree.picture().unwrap(), dot(1.0));
    assert_eq!(tree.asks(None, false).unwrap(), asks);
    // Not handed over, it is asked for again.
    assert_eq!(tree.asks(None, false).unwrap(), asks);
    assert_eq!(tree.picture(), Err(Error::Undrawn { node, part: Part::Box }));
    tree.drawn(vec![drawing(node, Part::Box, dot(1.0))]).unwrap();
    assert_eq!(tree.picture().unwrap(), dot(1.0));
}

#[test]
fn an_effect_is_made_again_when_something_moves_after_it_was() {
    let mut tree = Tree::new();
    let root = tree.mount(None).unwrap();
    let glowing = tree.mount(Some(root)).unwrap();
    tree.draws(&[(glowing, Draws { parts: Parts::EFFECT, ..Draws::default() })]).unwrap();
    let held = boxed(&mut tree, Some(glowing));
    assert_eq!(tree.asks(None, false).unwrap(), [(held, Part::Box), (glowing, Part::Effect)]);
    tree.drawn(vec![drawing(held, Part::Box, dot(1.0))]).unwrap();
    let made = tree.inside(glowing).unwrap();
    tree.drawn(vec![drawing(glowing, Part::Effect, made)]).unwrap();
    tree.place(&[(held, at(5.0, 0.0))]).unwrap();
    assert_eq!(tree.picture().unwrap(), dot(1.0));
    assert_eq!(tree.asks(None, false).unwrap(), [(glowing, Part::Effect)]);
    let made = tree.inside(glowing).unwrap();
    assert_eq!(made.transcript(), "fill rect (1, 0, 2, 1) #ffffff at (5, 0)\n");
    tree.drawn(vec![drawing(glowing, Part::Effect, made.clone())]).unwrap();
    assert_eq!(tree.picture().unwrap(), made);
    assert_eq!(tree.asks(None, false).unwrap(), []);
}

#[test]
fn steps_that_read_what_they_hold_on_both_sides_of_a_change_are_drawn_again() {
    let mut tree = Tree::new();
    let root = tree.mount(None).unwrap();
    tree.draws(&[(root, Draws { parts: Parts::STEPS, always: Parts::empty(), paints_children: true })]).unwrap();
    let held = boxed(&mut tree, Some(root));
    assert_eq!(tree.asks(None, false).unwrap(), [(root, Part::Steps)]);
    assert_eq!(tree.asks(Some(root), false).unwrap(), [(held, Part::Box)]);
    tree.drawn(vec![drawing(held, Part::Box, dot(1.0))]).unwrap();
    let mut twice = tree.children(root).unwrap();
    tree.place(&[(held, at(5.0, 0.0))]).unwrap();
    twice.append(&tree.children(root).unwrap(), Affine::IDENTITY);
    tree.drawn(vec![drawing(root, Part::Steps, twice)]).unwrap();
    tree.picture().unwrap();
    assert_eq!(tree.asks(None, false).unwrap(), [(root, Part::Steps)]);
    let once = tree.children(root).unwrap();
    tree.drawn(vec![drawing(root, Part::Steps, once)]).unwrap();
    tree.picture().unwrap();
    assert_eq!(tree.asks(None, false).unwrap(), []);

    // Read by anyone else, a change is still one the steps are to be drawn for.
    tree.place(&[(held, at(6.0, 0.0))]).unwrap();
    tree.children(root).unwrap();
    assert_eq!(tree.asks(None, false).unwrap(), [(root, Part::Steps)]);
}

#[test]
fn one_element_is_asked_for_and_answered_by_itself_with_nothing_beside_it_come_to() {
    let mut tree = Tree::new();
    let root = tree.mount(None).unwrap();
    tree.draws(&[(root, Draws { parts: Parts::STEPS, always: Parts::STEPS, paints_children: true })]).unwrap();
    let [first, other] = [(); 2].map(|()| boxed(&mut tree, Some(root)));
    let held = boxed(&mut tree, Some(first));
    tree.draws(&[(first, Draws { parts: Parts::BOX | Parts::EFFECT, ..Draws::default() })]).unwrap();
    tree.place(&[(first, at(9.0, 0.0)), (held, at(5.0, 0.0))]).unwrap();
    assert_eq!(tree.asks(None, false).unwrap(), [(root, Part::Steps)]);
    assert_eq!(tree.every(first, true).unwrap(), [(first, Part::Box), (held, Part::Box), (first, Part::Effect)]);
    assert_eq!(tree.asks(Some(first), true).unwrap(), [(first, Part::Box), (held, Part::Box), (first, Part::Effect)]);
    assert_eq!(tree.part(first, Part::Box).unwrap(), None);
    tree.drawn(vec![drawing(first, Part::Box, dot(1.0)), drawing(held, Part::Box, dot(2.0))]).unwrap();
    assert_eq!(tree.part(first, Part::Box).unwrap(), Some(dot(1.0)));
    assert_eq!(tree.whole_of(first), Err(Error::Undrawn { node: first, part: Part::Effect }));
    // An effect stands for the whole of its element, and where it is laid down is in none of it.
    tree.drawn(vec![drawing(first, Part::Effect, dot(3.0))]).unwrap();
    assert_eq!(tree.whole_of(first).unwrap(), dot(3.0));
    assert_eq!(tree.asks(Some(first), true).unwrap(), []);
    assert_eq!(tree.asks(Some(other), true).unwrap(), [(other, Part::Box)]);
    tree.draws(&[(first, Draws { parts: Parts::BOX, ..Draws::default() })]).unwrap();
    let whole = tree.whole_of(first).unwrap();
    assert_eq!(whole, tree.inside(first).unwrap());

    // What is good is not asked for again, and a part that is volatile is.
    tree.drawn(vec![Drawing { volatile: true, ..drawing(held, Part::Box, dot(2.0)) }]).unwrap();
    assert_eq!(tree.asks(Some(first), true).unwrap(), [(held, Part::Box)]);
    tree.drawn(vec![drawing(held, Part::Box, dot(2.0))]).unwrap();
    assert_eq!(tree.whole_of(first).unwrap(), whole);
    assert_eq!(tree.asks(Some(first), true).unwrap(), []);
}

#[test]
fn steps_told_to_paint_what_they_hold_no_more_are_drawn_again() {
    let mut tree = Tree::new();
    let root = tree.mount(None).unwrap();
    let steps = |paints_children| Draws { parts: Parts::STEPS, always: Parts::empty(), paints_children };
    for paints_children in [true, false, true] {
        tree.draws(&[(root, steps(paints_children))]).unwrap();
        assert_eq!(tree.asks(None, false).unwrap(), [(root, Part::Steps)]);
        tree.drawn(vec![drawing(root, Part::Steps, dot(1.0))]).unwrap();
        tree.picture().unwrap();
        assert_eq!(tree.asks(None, false).unwrap(), []);
    }
}

#[test]
fn what_lies_beneath_an_element_is_refused_while_some_of_it_is_still_to_be_drawn() {
    let mut tree = Tree::new();
    let root = boxed(&mut tree, None);
    let inner = boxed(&mut tree, Some(root));
    paint(&mut tree, |_| 1.0);
    tree.mark(&[(root, Parts::BOX)]).unwrap();
    tree.asks(None, false).unwrap();
    assert_eq!(tree.beneath(inner, None, None), Err(Error::Undrawn { node: root, part: Part::Box }));
    tree.drawn(vec![drawing(root, Part::Box, dot(2.0))]).unwrap();
    assert_eq!(tree.beneath(inner, None, None).unwrap(), dot(2.0));
}

#[test]
fn a_part_closes_the_layers_it_left_open_however_few_operations_it_is() {
    let mut open = Picture::new();
    open.push(Layer { opacity: 0.5, ..Layer::default() });
    open.fill(&Rect::new(0.0, 0.0, 1.0, 1.0), Paint::Solid(sigil_core::Color::WHITE), Affine::IDENTITY);
    let mut long = open.clone();
    long.append(&dot(1.0), Affine::IDENTITY);
    for part in [open, long] {
        let mut tree = Tree::new();
        let root = tree.mount(None).unwrap();
        tree.draws(&[(root, Draws { parts: Parts::BOX | Parts::OVER, ..Draws::default() })]).unwrap();
        tree.asks(None, false).unwrap();
        tree.drawn(vec![drawing(root, Part::Box, part.clone()), drawing(root, Part::Over, dot(7.0))]).unwrap();
        let mut both = Picture::new();
        both.append(&part, Affine::IDENTITY);
        both.append(&dot(7.0), Affine::IDENTITY);
        assert_eq!(tree.picture().unwrap(), both);
    }
}

#[test]
fn an_element_is_laid_down_under_its_placing_however_much_it_draws() {
    let square = Rect::new(0.0, 0.0, 3.0, 2.0);
    let mut open = Picture::new();
    open.push(Layer { opacity: 0.5, transform: Affine::rotate(0.2), ..Layer::default() });
    open.fill(&square, Paint::Solid(sigil_core::Color::WHITE), Affine::skew(0.1, 0.0));
    let mut long = Picture::new();
    let mut line = BezPath::new();
    line.move_to((0.0, 0.0));
    (0..40).for_each(|x| line.line_to((f64::from(x), 1.0)));
    long.fill(&line, Paint::Solid(sigil_core::Color::WHITE), Affine::translate((0.3, 0.0)));
    let mut many = dot(1.0);
    many.append(&open, Affine::translate((0.7, 0.1)));
    let turned = Affine::translate((5.0, 7.0)) * Affine::rotate(0.7) * Affine::scale(1.3);
    for part in [dot(1.0), open, long, many] {
        for opacity in [1.0, 0.5] {
            let mut tree = Tree::new();
            let root = tree.mount(None).unwrap();
            let held = [boxed(&mut tree, Some(root)), boxed(&mut tree, Some(root))];
            tree.place(&[(held[0], Placing { transform: turned, opacity, ..Placing::default() })]).unwrap();
            tree.asks(None, false).unwrap();
            tree.drawn(vec![drawing(held[0], Part::Box, part.clone()), drawing(held[1], Part::Box, dot(7.0))]).unwrap();
            let mut both = Picture::new();
            if opacity < 1.0 {
                both.push(Layer { opacity, transform: turned, ..Layer::default() });
            }
            both.append(&part, turned);
            if opacity < 1.0 {
                both.pop();
            }
            both.append(&dot(7.0), Affine::IDENTITY);
            assert_eq!(tree.picture().unwrap(), both);
        }
    }
}

#[test]
fn an_effect_asked_for_and_not_handed_over_is_not_painted_as_it_was() {
    let mut tree = Tree::new();
    let root = tree.mount(None).unwrap();
    tree.draws(&[(root, Draws { parts: Parts::BOX | Parts::EFFECT, ..Draws::default() })]).unwrap();
    assert_eq!(paint(&mut tree, |_| 1.0), dot(1.0));
    tree.mark(&[(root, Parts::EFFECT)]).unwrap();
    assert_eq!(tree.asks(None, false).unwrap(), [(root, Part::Effect)]);
    assert_eq!(tree.picture(), Err(Error::Undrawn { node: root, part: Part::Effect }));
}

#[test]
fn a_reading_with_parts_drawn_otherwise_sees_what_moved_since_the_last_paint() {
    let mut tree = Tree::new();
    let root = tree.mount(None).unwrap();
    let row = tree.mount(Some(root)).unwrap();
    let (one, other) = (boxed(&mut tree, Some(row)), boxed(&mut tree, Some(root)));
    paint(&mut tree, |_| 1.0);
    tree.place(&[(one, at(5.0, 0.0))]).unwrap();
    let read = tree.redrawn(vec![(other, Part::Box, dot(2.0))]).unwrap().children(root).unwrap();
    assert_eq!(read.transcript(), "fill rect (1, 0, 2, 1) #ffffff at (5, 0)\nfill rect (2, 0, 3, 1) #ffffff\n");
}

#[test]
fn what_an_element_drew_so_far_lies_over_what_is_beneath_it_in_the_layers_it_stands_in() {
    let mut tree = Tree::new();
    let root = boxed(&mut tree, None);
    let faded = boxed(&mut tree, Some(root));
    let last = boxed(&mut tree, Some(faded));
    tree.place(&[(faded, Placing { opacity: 0.5, ..at(4.0, 0.0) }), (last, at(5.0, 0.0))]).unwrap();
    paint(&mut tree, |node| if node == root { 1.0 } else { 2.0 });
    assert_eq!(
        tree.beneath(last, None, Some(&dot(3.0))).unwrap().transcript(),
        "fill rect (1, 0, 2, 1) #ffffff\nlayer opacity 0.5 at (4, 0)\n  fill rect (2, 0, 3, 1) #ffffff at (4, 0)\n  \
         fill rect (3, 0, 4, 1) #ffffff at (9, 0)\nend\n"
    );
    assert_eq!(tree.beneath(root, None, Some(&dot(3.0))).unwrap(), dot(3.0));
}

#[test]
fn a_whole_with_other_pictures_in_it_is_the_whole_of_a_tree_that_draws_them() {
    let mut tree = Tree::new();
    let root = boxed(&mut tree, None);
    let row = boxed(&mut tree, Some(root));
    let (one, other) = (boxed(&mut tree, Some(row)), boxed(&mut tree, Some(row)));
    let inner = boxed(&mut tree, Some(one));
    // One asked for at every paint says nothing against what was painted last.
    tree.draws(&[(other, Draws { parts: Parts::BOX, always: Parts::BOX, paints_children: false })]).unwrap();
    tree.place(&[(one, Placing { opacity: 0.5, ..at(4.0, 0.0) }), (other, at(0.0, 7.0))]).unwrap();
    let whole = paint(&mut tree, |_| 1.0);
    assert_eq!(tree.picture_with(vec![]).unwrap(), whole);
    let with = tree.picture_with(vec![(one, dot(2.0))]).unwrap();
    tree.release(&[inner]).unwrap();
    tree.mark(&[(one, Parts::BOX)]).unwrap();
    assert_eq!(paint(&mut tree, |node| if node == one { 2.0 } else { 1.0 }), with);

    let effect = Draws { parts: Parts::BOX | Parts::EFFECT, ..Draws::default() };
    tree.draws(&[(row, effect)]).unwrap();
    paint(&mut tree, |_| 1.0);
    assert_eq!(tree.picture_with(vec![(one, dot(2.0))]), Err(Error::Undrawn { node: row, part: Part::Effect }));
    let steps = Draws { parts: Parts::STEPS, always: Parts::empty(), paints_children: true };
    tree.draws(&[(row, steps)]).unwrap();
    assert_eq!(tree.picture_with(vec![(one, dot(2.0))]), Err(Error::InSteps { node: one, steps: row }));
}

// -- what is refused ------------------------------------------------------

#[test]
fn an_element_let_go_is_refused_by_its_name_for_good() {
    let mut tree = Tree::new();
    let root = boxed(&mut tree, None);
    let gone = boxed(&mut tree, Some(root));
    let with_it = boxed(&mut tree, Some(gone));
    paint(&mut tree, |_| 1.0);
    tree.release(&[gone, with_it]).unwrap();
    let again = boxed(&mut tree, Some(root));
    let last = boxed(&mut tree, Some(root));
    for name in [gone, with_it] {
        assert!(![root, again, last].contains(&name));
        let unknown = Err(Error::Unknown(name));
        assert_eq!(tree.mount(Some(name)).map(drop), unknown);
        assert_eq!(tree.order(root, &[again, last, name]), unknown);
        assert_eq!(tree.release(&[last, name]), unknown);
        assert_eq!(tree.draws(&[(last, Draws { parts: Parts::OVER, ..Draws::default() }), (name, Draws::default())]), unknown);
        assert_eq!(tree.place(&[(last, at(9.0, 9.0)), (name, Placing::default())]), unknown);
        assert_eq!(tree.mark(&[(last, Parts::BOX), (name, Parts::BOX)]), unknown);
        assert_eq!(tree.asks(Some(name), false).map(drop), unknown);
        assert_eq!(tree.drawn(vec![drawing(name, Part::Box, dot(1.0))]), unknown);
        assert_eq!(tree.inside(name).map(drop), unknown);
        assert_eq!(tree.placement(again, Some(name)).map(drop), unknown);
        assert_eq!(NodeId::from(u64::from(name)), name);
    }
    // None of what was refused with them was done.
    assert_eq!((tree.len(), paint(&mut tree, |_| 1.0).len()), (3, 3));
    assert_eq!(tree.placement(last, None).unwrap(), Affine::IDENTITY);
}

#[test]
fn an_order_that_is_none_is_refused_and_changes_nothing() {
    let mut tree = Tree::new();
    let root = boxed(&mut tree, None);
    let (one, two) = (boxed(&mut tree, Some(root)), boxed(&mut tree, Some(root)));
    let inner = boxed(&mut tree, Some(one));
    let marks = |node: NodeId| (u64::from(node) & 0xffff) as f64;
    let before = paint(&mut tree, marks);
    assert_eq!(tree.mount(None), Err(Error::Rooted));
    assert_eq!(tree.order(root, &[one, two, one]), Err(Error::Twice(one)));
    assert_eq!(tree.order(root, &[two]), Err(Error::LeftOut { node: root, child: one }));
    assert_eq!(tree.order(inner, &[one]), Err(Error::Inside { node: one, holds: inner }));
    assert_eq!(tree.order(inner, &[root]), Err(Error::Inside { node: root, holds: inner }));
    assert_eq!(tree.order(inner, &[inner]), Err(Error::Inside { node: inner, holds: inner }));
    assert_eq!(paint(&mut tree, marks), before);
    tree.order(two, &[inner]).unwrap();
    assert_ne!(paint(&mut tree, marks), before);
}

#[test]
fn what_an_element_does_not_draw_and_what_no_placing_is_are_refused() {
    let mut tree = Tree::new();
    let root = boxed(&mut tree, None);
    let inner = boxed(&mut tree, Some(root));
    assert_eq!(tree.drawn(vec![drawing(root, Part::Over, dot(1.0))]), Err(Error::NoPart { node: root, part: Part::Over }));
    assert_eq!(tree.cut(root, BezPath::new()), Err(Error::NoPart { node: root, part: Part::Cut }));
    let always = Draws { parts: Parts::BOX, always: Parts::OVER, paints_children: false };
    assert_eq!(tree.draws(&[(root, always)]), Err(Error::NoPart { node: root, part: Part::Over }));
    let steps = Draws { parts: Parts::BOX, always: Parts::empty(), paints_children: true };
    assert_eq!(tree.draws(&[(root, steps)]), Err(Error::NoSteps(root)));
    for wrong in [
        Placing { depth: f64::NAN, ..Placing::default() },
        Placing { opacity: f32::NAN, ..Placing::default() },
        Placing { blur: -1.0, ..Placing::default() },
    ] {
        assert!(matches!(tree.place(&[(inner, at(1.0, 1.0)), (root, wrong)]), Err(Error::Placing { .. })));
    }
    assert_eq!(tree.placement(inner, None).unwrap(), Affine::IDENTITY);
    assert_eq!(tree.placement(root, Some(inner)), Err(Error::Apart { node: root, within: inner }));

    tree.draws(&[(root, Draws { parts: Parts::STEPS, always: Parts::empty(), paints_children: true })]).unwrap();
    assert_eq!(tree.beneath(inner, None, None), Err(Error::InSteps { node: inner, steps: root }));
    assert!(tree.beneath(inner, Some(root), None).unwrap().is_empty());
}

/// Work on a tree can leave the thread that made it.
#[test]
fn a_tree_goes_to_another_thread() {
    fn sent<T: Send + Sync>() {}
    sent::<Tree>();
}
