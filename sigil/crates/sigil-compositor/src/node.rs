use kurbo::Affine;
use sigil_core::{Color, Error, Result};

/// How a composition is put together. A node is a value: it compares, and
/// the same node renders the same frame from the same textures.
#[derive(Clone, Debug, PartialEq)]
pub enum Node {
    /// The surface the frame holds under this name, stretched over the
    /// composition whatever its own size.
    Source(String),
    /// The whole composition in one colour.
    Solid(Color),
    /// Layers drawn bottom to top over a transparent frame.
    Stack(Vec<Layer>),
    /// A fragment shader run once for every pixel of the frame.
    Shader(Shader),
    /// A Gaussian blur of standard deviation `sigma`, in units.
    Blur { input: Box<Node>, sigma: f32 },
    /// This composition as it was finished the frame before, so that it can
    /// leave trails or accumulate. Transparent the first time, after it
    /// changes size, and after a frame that did not make it.
    Previous,
}

impl Node {
    pub fn source(name: impl Into<String>) -> Node {
        Node::Source(name.into())
    }

    pub fn blurred(self, sigma: f32) -> Node {
        Node::Blur {
            input: Box::new(self),
            sigma,
        }
    }

    /// The names of the sources this node and everything under it read,
    /// each once, in the order they are first read.
    pub fn sources(&self) -> Vec<String> {
        fn collect(node: &Node, names: &mut Vec<String>) {
            match node {
                Node::Source(name) => {
                    if !names.contains(name) {
                        names.push(name.clone());
                    }
                }
                Node::Solid(_) | Node::Previous => {}
                Node::Stack(layers) => layers.iter().for_each(|layer| collect(&layer.node, names)),
                Node::Shader(shader) => shader.inputs.iter().for_each(|input| collect(input, names)),
                Node::Blur { input, .. } => collect(input, names),
            }
        }
        let mut names = Vec::new();
        collect(self, &mut names);
        names
    }

    /// A number that stays the same only while what the node makes of the
    /// same sources at the same size does; `None` for a node that reads
    /// the frame before, which no description settles.
    ///
    /// `clocked` says whether a shader reads the clock: the time is part
    /// of what such a node makes, and of no other.
    pub(crate) fn version(&self, time: f32, clocked: &mut dyn FnMut(&Shader) -> bool) -> Option<u64> {
        use std::hash::{Hash, Hasher};

        fn walk(
            node: &Node,
            time: f32,
            clocked: &mut dyn FnMut(&Shader) -> bool,
            into: &mut impl Hasher,
        ) -> bool {
            match node {
                Node::Source(name) => (0_u8, name).hash(into),
                Node::Solid(color) => (1_u8, [color.r, color.g, color.b, color.a].map(f32::to_bits)).hash(into),
                Node::Stack(layers) => {
                    (2_u8, layers.len()).hash(into);
                    for layer in layers {
                        (layer.opacity.to_bits(), layer.blend, layer.transform.as_coeffs().map(f64::to_bits)).hash(into);
                        if !walk(&layer.node, time, clocked, into) {
                            return false;
                        }
                    }
                }
                Node::Shader(shader) => {
                    (3_u8, &shader.wgsl, shader.inputs.len()).hash(into);
                    if clocked(shader) {
                        time.to_bits().hash(into);
                    }
                    for (name, uniform) in &shader.uniforms {
                        name.hash(into);
                        match uniform {
                            Uniform::Float(value) => [value.to_bits()].hash(into),
                            Uniform::Vec2(values) => values.map(f32::to_bits).hash(into),
                            Uniform::Vec3(values) => values.map(f32::to_bits).hash(into),
                            Uniform::Vec4(values) => values.map(f32::to_bits).hash(into),
                            Uniform::List(rows) => {
                                rows.len().hash(into);
                                for row in rows {
                                    row.map(f32::to_bits).hash(into);
                                }
                            }
                        }
                    }
                    return shader.inputs.iter().all(|input| walk(input, time, clocked, into));
                }
                Node::Blur { input, sigma } => {
                    (4_u8, sigma.to_bits()).hash(into);
                    return walk(input, time, clocked, into);
                }
                Node::Previous => return false,
            }
            true
        }
        let mut hasher = std::collections::hash_map::DefaultHasher::new();
        walk(self, time, clocked, &mut hasher).then(|| hasher.finish())
    }

    /// Whether this node or anything under it reads the previous frame.
    pub(crate) fn reads_previous(&self) -> bool {
        match self {
            Node::Previous => true,
            Node::Source(_) | Node::Solid(_) => false,
            Node::Stack(layers) => layers.iter().any(|layer| layer.node.reads_previous()),
            Node::Shader(shader) => shader.inputs.iter().any(Node::reads_previous),
            Node::Blur { input, .. } => input.reads_previous(),
        }
    }
}

/// One layer of a stack.
#[derive(Clone, Debug, PartialEq)]
pub struct Layer {
    pub node: Node,
    /// Multiplies the layer's colour and alpha; 1 leaves it as it is.
    pub opacity: f32,
    pub blend: Blend,
    /// Where the layer sits in the frame, in units: the identity lays it
    /// edge to edge, and what a transform moves in from outside the layer
    /// is transparent.
    pub transform: Affine,
}

impl Layer {
    pub fn new(node: Node) -> Self {
        Self {
            node,
            opacity: 1.0,
            blend: Blend::Normal,
            transform: Affine::IDENTITY,
        }
    }
}

impl From<Node> for Layer {
    fn from(node: Node) -> Self {
        Self::new(node)
    }
}

/// How a layer's colour combines with what is beneath it, each as the
/// W3C compositing rules give it over premultiplied colour: the blend
/// applies where the layer and what is beneath are both present, and each
/// shows alone where the other is not.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum Blend {
    /// The layer covers what is beneath in proportion to its alpha.
    #[default]
    Normal,
    /// The layer's light is added to what is beneath, and so is its
    /// alpha: Porter-Duff lighter.
    Add,
    /// What is beneath is darkened by the layer's colour.
    Multiply,
    /// What is beneath is lightened by the layer's colour.
    Screen,
}

/// A fragment shader pass, in WGSL.
///
/// The source defines `fn shade(uv: vec2<f32>) -> vec4<f32>`, which is
/// called for every pixel with `uv` running from (0, 0) at the top-left of
/// the frame to (1, 1) at the bottom-right, and returns premultiplied
/// colour. Around it the compositor declares:
///
/// - `frame.resolution`, the size in pixels of what the pass is part of,
///   `frame.pixel_ratio`, the pixels a unit of it, for a measure given in
///   units, and `frame.time`, the caller's clock in seconds;
/// - `input0`, `input1`, … one texture for each of `inputs`, and
///   `sample(input0, uv)` to read one;
/// - `params.<name>` for each of `uniforms`, and for one that is a list
///   `params.<name>[index]`, a `vec4<f32>`, with `params.<name>_count`, a
///   `u32`, for how many rows were given.
///
/// It may also call these without writing them, each at a place, a
/// `vec2<f32>`:
///
/// - `chance(at)`, a number by chance from 0 up to but not 1, the same for the
///   same place and unlike that of any place beside it;
/// - `noise(at)`, from 0 to 1, which is `chance` at whole places and goes
///   smoothly from each to the next between them;
/// - `cloud(at, octaves)`, from 0 to 1, that many layers of `noise` added,
///   each finer than the one before and half as strong.
///
/// A program that writes a function of one of these names has its own, and
/// `noise` is laid over the program's own `chance` then, as `cloud` is over
/// its `noise`.
///
/// A program that does not read `frame.time` is taken not to move with
/// the clock, so what it makes of inputs that stand is kept between
/// frames.
#[derive(Clone, Debug, PartialEq)]
pub struct Shader {
    pub wgsl: String,
    pub inputs: Vec<Node>,
    pub uniforms: Vec<(String, Uniform)>,
}

/// A value handed to a shader pass.
#[derive(Clone, Debug, PartialEq)]
pub enum Uniform {
    Float(f32),
    Vec2([f32; 2]),
    Vec3([f32; 3]),
    Vec4([f32; 4]),
    /// Rows of four numbers, however many. A uniform buffer lays the
    /// items of an array sixteen bytes apart, which four numbers fill.
    List(Vec<[f32; 4]>),
}

impl Uniform {
    /// A list of rows of one to four numbers, each widened to four by
    /// zeros. Every row holds as many as the first, so that a number is
    /// never taken for one that was left out.
    pub fn list<R: AsRef<[f32]>>(rows: &[R]) -> Result<Uniform> {
        let first = rows.first().map_or(1, |row| row.as_ref().len());
        let mut widened = Vec::with_capacity(rows.len());
        for (index, row) in rows.iter().enumerate() {
            let row = row.as_ref();
            if !(1..=4).contains(&row.len()) {
                return Err(Error::new(format!(
                    "a row of a list is one to four numbers, and row {index} holds {}: give a longer \
                     one as two lists, read at one index",
                    row.len()
                )));
            }
            if row.len() != first {
                return Err(Error::new(format!(
                    "the rows of a list are alike, and row {index} holds {} numbers where the first \
                     holds {first}: give the shorter each number it lacks, a 1 for the alpha of a colour and a 0 for \
                     any other",
                    row.len()
                )));
            }
            let mut wide = [0.0; 4];
            wide[..row.len()].copy_from_slice(row);
            widened.push(wide);
        }
        Ok(Uniform::List(widened))
    }
}

impl From<f32> for Uniform {
    fn from(value: f32) -> Self {
        Uniform::Float(value)
    }
}

impl From<Color> for Uniform {
    /// A colour as a shader takes one: premultiplied, as `vec4<f32>`.
    fn from(color: Color) -> Self {
        Uniform::Vec4([color.r * color.a, color.g * color.a, color.b * color.a, color.a])
    }
}
