use kurbo::Affine;
use sigil_core::Color;

/// How a composition is put together. A node is a value: it compares, and
/// the same node renders the same frame from the same textures.
#[derive(Clone, Debug, PartialEq)]
pub enum Node {
    /// A texture the caller supplies under this name for the frame,
    /// stretched to the frame whatever its own size.
    Source(String),
    /// The whole frame in one colour.
    Solid(Color),
    /// Layers drawn bottom to top over a transparent frame.
    Stack(Vec<Layer>),
    /// A fragment shader run once for every pixel of the frame.
    Shader(Shader),
    /// A Gaussian blur of standard deviation `sigma`, in pixels.
    Blur { input: Box<Node>, sigma: f32 },
    /// The finished frame before this one, so that a composition can leave
    /// trails or accumulate. Transparent on the first frame and after the
    /// frame changes size.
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
    /// Where the layer sits in the frame, in pixels: the identity lays it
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

/// How a layer's colour combines with what is beneath it.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum Blend {
    /// The layer covers what is beneath in proportion to its alpha.
    #[default]
    Normal,
    /// The layer's light is added to what is beneath.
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
/// - `frame.resolution`, the frame's size in pixels, and `frame.time`, the
///   caller's clock in seconds;
/// - `input0`, `input1`, … one texture for each of `inputs`, and
///   `sample(input0, uv)` to read one;
/// - `params.<name>` for each of `uniforms`.
#[derive(Clone, Debug, PartialEq)]
pub struct Shader {
    pub wgsl: String,
    pub inputs: Vec<Node>,
    pub uniforms: Vec<(String, Uniform)>,
}

/// A value handed to a shader pass.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Uniform {
    Float(f32),
    Vec2([f32; 2]),
    Vec3([f32; 3]),
    Vec4([f32; 4]),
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
