//! A tree driven through random edits stands as one made afresh does, and says exactly which boxes moved.

use std::collections::{BTreeMap, HashMap};

use sigil_layout::{Boxes, Extent};
use taffy::NodeId;

/// The properties the edits state, each with the values they give it.
const DECLARATIONS: &[(&str, &[&str])] = &[
    ("display", &["flex", "flex", "grid", "block", "none"]),
    ("position", &["static", "relative", "absolute", "absolute", "fixed"]),
    ("flex-direction", &["row", "column", "row-reverse"]),
    ("flex-wrap", &["wrap", "nowrap"]),
    ("flex-grow", &["1", "0.5"]),
    ("flex-shrink", &["0"]),
    ("width", &["40px", "33.3px", "50%", "10.5px"]),
    ("height", &["20px", "12.4px", "50%"]),
    ("min-width", &["15px"]),
    ("max-height", &["30px"]),
    ("inset", &["3.3px", "10% auto auto 5px", "auto 0px 0px auto"]),
    ("padding", &["2.5px", "1px 4.2px"]),
    ("border-width", &["1px", "0.6px 2px"]),
    ("margin", &["1.7px", "auto", "-3px 2px"]),
    ("gap", &["3.4px", "10%"]),
    ("align-items", &["start", "center", "end", "stretch", "baseline"]),
    ("align-self", &["center", "baseline"]),
    ("justify-content", &["center", "space-between", "end"]),
    ("grid-template-columns", &["1fr 1fr", "20px repeat(2, 1fr)"]),
    ("grid-column", &["1 / span 2", "2"]),
    ("overflow", &["hidden"]),
    ("aspect-ratio", &["1.5"]),
];

type Four = (f32, f32, f32, f32);

/// A box's place, its padding and its border.
type Stands = (Four, Four, Four);

/// A box as the test describes it.
#[derive(Clone, Default)]
struct Described {
    /// What it states, by which of the declarations it is.
    declared: BTreeMap<usize, &'static str>,
    content: Option<u64>,
    children: Vec<usize>,
}

/// Each property stated with its value.
fn stated(declared: &BTreeMap<usize, &'static str>) -> Vec<(&'static str, &'static str)> {
    declared.iter().map(|(&property, &value)| (DECLARATIONS[property].0, value)).collect()
}

/// Words 20.3 wide and 10 tall, 5 apart, as many as `words` says of the content, in the lines the room gives them.
fn measured(words: &[u64], content: u64, known: (Option<f32>, Option<f32>), room: (Extent, Extent)) -> (f32, f32) {
    let count = words[content as usize] as f32;
    let fitting = |width: f32| ((width + 5.0) / 25.3).floor().clamp(1.0, count);
    let line = |count: f32| count * 25.3 - 5.0;
    let width = known.0.unwrap_or(match room.0 {
        Extent::Within(width) => line(fitting(width)),
        Extent::Least => line(1.0),
        Extent::Most => line(count),
    });
    // A length already decided may be less than none, where the edges round it take more than there is.
    (width.max(0.0), known.1.unwrap_or((count / fitting(width)).ceil() * 10.0).max(0.0))
}

fn stands(boxes: &Boxes, node: NodeId) -> Stands {
    let layout = boxes.layout(node).unwrap();
    let (padding, border) = (layout.padding, layout.border);
    (
        (layout.location.x, layout.location.y, layout.size.width, layout.size.height),
        (padding.top, padding.right, padding.bottom, padding.left),
        (border.top, border.right, border.bottom, border.left),
    )
}

const ROOT: usize = 0;

/// Boxes as they are described, and the one tree of them that is kept through every edit.
struct Page {
    chance: fastrand::Rng,
    described: BTreeMap<usize, Described>,
    /// How many words each content has.
    words: Vec<u64>,
    room: (Option<f32>, Option<f32>),
    kept: Boxes,
    nodes: HashMap<usize, NodeId>,
    /// How each box stood when it was last answered, but for one given another parent since.
    answered: HashMap<usize, Stands>,
}

impl Page {
    fn new(seed: u64) -> Self {
        let mut page = Self {
            chance: fastrand::Rng::with_seed(seed),
            described: BTreeMap::new(),
            words: Vec::new(),
            room: (Some(200.0), Some(120.0)),
            kept: Boxes::new(),
            nodes: HashMap::new(),
            answered: HashMap::new(),
        };
        page.make();
        for _ in 0..page.chance.usize(3..40) {
            page.add();
        }
        page
    }

    fn make(&mut self) -> usize {
        let made = self.described.last_key_value().map_or(ROOT, |(last, _)| last + 1);
        self.described.insert(made, Described::default());
        self.nodes.insert(made, self.kept.create());
        for _ in 0..self.chance.usize(0..5) {
            self.declare(made);
        }
        made
    }

    fn any(&mut self) -> usize {
        let at = self.chance.usize(..self.described.len());
        *self.described.keys().nth(at).unwrap()
    }

    fn parent(&self, of: usize) -> Option<usize> {
        self.described.iter().find(|(_, described)| described.children.contains(&of)).map(|(&parent, _)| parent)
    }

    /// A box and all it holds, each before what it holds.
    fn listed(&self, from: usize) -> Vec<usize> {
        let mut listed = vec![from];
        for &child in &self.described[&from].children {
            listed.extend(self.listed(child));
        }
        listed
    }

    fn give_children(&mut self, parent: usize, children: Vec<usize>) {
        for &child in &children {
            if self.parent(child) != Some(parent) {
                self.answered.remove(&child);
            }
        }
        for described in self.described.values_mut() {
            described.children.retain(|child| !children.contains(child));
        }
        let nodes: Vec<NodeId> = children.iter().map(|child| self.nodes[child]).collect();
        self.kept.set_children(self.nodes[&parent], &nodes).unwrap();
        self.described.get_mut(&parent).unwrap().children = children;
    }

    /// Puts a box somewhere among those another holds.
    fn insert(&mut self, parent: usize, child: usize) {
        let mut children = self.described[&parent].children.clone();
        children.retain(|&held| held != child);
        children.insert(self.chance.usize(..=children.len()), child);
        self.give_children(parent, children);
    }

    fn add(&mut self) {
        let parent = self.any();
        let made = self.make();
        if self.chance.bool() {
            let content = self.words.len() as u64;
            self.words.push(self.chance.u64(1..7));
            self.described.get_mut(&made).unwrap().content = Some(content);
            self.kept.set_content(self.nodes[&made], Some(content)).unwrap();
        }
        self.insert(parent, made);
    }

    fn remove(&mut self, gone: usize) {
        for described in self.described.values_mut() {
            described.children.retain(|&child| child != gone);
        }
        self.described.remove(&gone);
        self.answered.remove(&gone);
        self.kept.remove(self.nodes.remove(&gone).unwrap()).unwrap();
    }

    /// Has a box state a property otherwise, or no longer.
    fn declare(&mut self, of: usize) {
        let property = self.chance.usize(..DECLARATIONS.len());
        let (name, values) = DECLARATIONS[property];
        let declared = &mut self.described.get_mut(&of).unwrap().declared;
        let node = self.nodes[&of];
        if self.chance.usize(..3) == 0 {
            declared.remove(&property);
            self.kept.give(&[(vec![node], stated(declared))]).unwrap();
        } else {
            let value = values[self.chance.usize(..values.len())];
            declared.insert(property, value);
            if self.chance.bool() {
                self.kept.set(node, name, value).unwrap();
            } else {
                self.kept.give(&[(vec![node], stated(declared))]).unwrap();
            }
        }
    }

    fn edit(&mut self) {
        let of = self.any();
        match self.chance.usize(..13) {
            0..5 => self.declare(of),
            5 | 6 => self.add(),
            // A box goes with all it holds, or leaves what it held to the root.
            7 if of != ROOT => self.listed(of).into_iter().rev().for_each(|gone| self.remove(gone)),
            8 if of != ROOT => {
                let left = self.described[&of].children.clone();
                self.remove(of);
                left.into_iter().for_each(|child| self.insert(ROOT, child));
            }
            9 => {
                let mut children = self.described[&of].children.clone();
                self.chance.shuffle(&mut children);
                self.give_children(of, children);
            }
            10 if of != ROOT => {
                let parent = self.any();
                if !self.listed(of).contains(&parent) {
                    self.insert(parent, of);
                }
            }
            11 => {
                if let Some(content) = self.described[&of].content {
                    self.words[content as usize] = self.chance.u64(1..7);
                    self.kept.mark(self.nodes[&of]).unwrap();
                }
            }
            12 => {
                let (width, height) = (Some(200.0), Some(120.0));
                self.room = [(width, height), (Some(150.7), height), (width, None), (None, None)][self.chance.usize(..4)];
            }
            _ => {}
        }
    }

    /// The root's tree made anew as it is described, with the node each box has in it.
    fn fresh(&self) -> (Boxes, HashMap<usize, NodeId>) {
        let mut boxes = Boxes::new();
        let nodes: HashMap<usize, NodeId> = self.listed(ROOT).into_iter().map(|of| (of, boxes.create())).collect();
        for (of, &node) in &nodes {
            let described = &self.described[of];
            boxes.give(&[(vec![node], stated(&described.declared))]).unwrap();
            boxes.set_content(node, described.content).unwrap();
            let children: Vec<NodeId> = described.children.iter().map(|child| nodes[child]).collect();
            boxes.set_children(node, &children).unwrap();
        }
        (boxes, nodes)
    }

    fn lay_out(&self, boxes: &mut Boxes, from: NodeId) {
        let measure = |content, known, room| measured(&self.words, content, known, room);
        boxes.compute(from, self.room.0, self.room.1, measure).unwrap();
    }

    fn lay_out_kept(&mut self, from: usize) {
        let mut kept = std::mem::take(&mut self.kept);
        self.lay_out(&mut kept, self.nodes[&from]);
        self.kept = kept;
    }

    /// Lays the kept tree out and holds it against one made anew, and what it answers against every box's place.
    fn check(&mut self, told: &str) {
        if self.chance.usize(..10) == 0 {
            // A part of the tree is laid out by itself first, in a room of its own.
            let part = self.any();
            self.lay_out_kept(part);
        }
        self.lay_out_kept(ROOT);
        let (mut fresh, nodes) = self.fresh();
        self.lay_out(&mut fresh, nodes[&ROOT]);
        let listed = self.listed(ROOT);
        for of in &listed {
            let (kept, new) = (stands(&self.kept, self.nodes[of]), stands(&fresh, nodes[of]));
            assert_eq!(kept, new, "{told}: box {of} does not stand as a new one does");
        }
        if self.chance.usize(..5) == 0 {
            // As whoever drew nothing of this layout: the next answer tells of what it moved too.
            return;
        }
        let mut moved = Vec::new();
        for of in listed {
            let now = stands(&self.kept, self.nodes[&of]);
            if self.answered.insert(of, now) != Some(now) {
                moved.push(self.nodes[&of]);
            }
        }
        assert_eq!(self.kept.changed(self.nodes[&ROOT]).unwrap(), moved, "{told}");
    }
}

#[test]
fn a_tree_after_any_edits_stands_as_a_new_one_and_answers_the_boxes_that_moved() {
    for seed in 0..300 {
        let mut page = Page::new(seed);
        for step in 0..30 {
            page.check(&format!("seed {seed}, step {step}"));
            for _ in 0..page.chance.usize(0..4) {
                page.edit();
            }
        }
    }
}
