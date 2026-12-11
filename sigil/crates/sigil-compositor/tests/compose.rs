//! What a composition renders, read back from the device.
//!
//! These cases need a graphics adapter; a software one serves. On a machine
//! with none, setting `SIGIL_NO_GPU` skips them instead of failing them.

use std::collections::HashMap;

use kurbo::Affine;
use sigil_compositor::{
    Blend, Compositor, Draw, FORMAT, Frame, Gpu, Layer, Node, Shader, Surface, Uniform,
};
use sigil_core::Color;

struct Bench {
    gpu: Gpu,
    compositor: Compositor,
    surfaces: HashMap<String, Surface<'static>>,
    width: u32,
    height: u32,
}

impl Bench {
    fn new(width: u32, height: u32) -> Option<Self> {
        if std::env::var_os("SIGIL_NO_GPU").is_some() {
            eprintln!("skipped: SIGIL_NO_GPU is set");
            return None;
        }
        let gpu = Gpu::headless().expect("a graphics adapter, or SIGIL_NO_GPU set to skip");
        let compositor = Compositor::new(&gpu, FORMAT);
        Some(Self {
            gpu,
            compositor,
            surfaces: HashMap::new(),
            width,
            height,
        })
    }

    /// Supplies a source whose pixels are given by a function of position.
    fn source(&mut self, name: &str, pixel: impl Fn(u32, u32) -> [u8; 4]) {
        let mut rgba = Vec::new();
        for y in 0..self.height {
            for x in 0..self.width {
                rgba.extend_from_slice(&pixel(x, y));
            }
        }
        let texture = self.gpu.upload(self.width, self.height, &rgba).unwrap();
        let view = texture.create_view(&wgpu::TextureViewDescriptor::default());
        self.surfaces.insert(name.to_owned(), Surface::Texture(view));
    }

    /// Supplies a composition made at a size of its own.
    fn composed(&mut self, name: &str, node: Node, width: u32, height: u32) {
        self.surfaces
            .insert(name.to_owned(), Surface::Composed { node, width, height });
    }

    /// Supplies something drawn for the frame.
    fn drawn(&mut self, name: &str, drawing: impl Draw + 'static) {
        self.surfaces
            .insert(name.to_owned(), Surface::Drawn(Box::new(drawing)));
    }

    fn render_at(&mut self, node: &Node, time: f32) -> sigil_core::Result<Pixels> {
        let target = self.gpu.texture(self.width, self.height, "test target")?;
        let view = target.create_view(&wgpu::TextureViewDescriptor::default());
        let mut encoder = self.gpu.device.create_command_encoder(&Default::default());
        let mut frame = Frame {
            width: self.width,
            height: self.height,
            time,
            run: 0,
            surfaces: std::mem::take(&mut self.surfaces),
        };
        let rendered = self.compositor.render(node, &mut frame, &view, &mut encoder);
        self.surfaces = frame.surfaces;
        rendered?;
        self.gpu.queue.submit([encoder.finish()]);
        Ok(Pixels {
            width: self.width,
            rgba: self.gpu.read(&target)?,
        })
    }

    fn render(&mut self, node: &Node) -> Pixels {
        self.render_at(node, 0.0).unwrap()
    }
}

struct Pixels {
    width: u32,
    rgba: Vec<u8>,
}

impl Pixels {
    fn at(&self, x: u32, y: u32) -> [u8; 4] {
        let start = ((y * self.width + x) * 4) as usize;
        self.rgba[start..start + 4].try_into().unwrap()
    }
}

/// Whether two pixels agree to within one step a channel, which is what
/// rounding on the way through a device can cost.
fn close(left: [u8; 4], right: [u8; 4]) -> bool {
    left.iter().zip(right).all(|(a, b)| a.abs_diff(b) <= 1)
}

const RED: [u8; 4] = [255, 0, 0, 255];
const BLUE: [u8; 4] = [0, 0, 255, 255];
const WHITE: [u8; 4] = [255, 255, 255, 255];
const CLEAR: [u8; 4] = [0, 0, 0, 0];

#[test]
fn layers_stack_bottom_to_top_each_under_its_opacity() {
    let Some(mut bench) = Bench::new(4, 4) else { return };
    bench.source("blue", |_, _| BLUE);
    let node = Node::Stack(vec![
        Layer::new(Node::Solid(Color::rgb(1.0, 0.0, 0.0))),
        Layer {
            opacity: 0.5,
            ..Layer::new(Node::source("blue"))
        },
    ]);
    let pixel = bench.render(&node).at(1, 2);
    assert!(close(pixel, [128, 0, 128, 255]), "{pixel:?}");
}

#[test]
fn a_layer_sits_where_its_transform_puts_it_and_is_clear_beyond_itself() {
    let Some(mut bench) = Bench::new(8, 8) else { return };
    bench.source("white", |_, _| WHITE);
    let node = Node::Stack(vec![Layer {
        transform: Affine::translate((4.0, 0.0)),
        ..Layer::new(Node::source("white"))
    }]);
    let pixels = bench.render(&node);
    assert_eq!(pixels.at(1, 3), CLEAR);
    assert_eq!(pixels.at(3, 3), CLEAR);
    assert_eq!(pixels.at(4, 3), WHITE);
    assert_eq!(pixels.at(7, 3), WHITE);
}

#[test]
fn a_blend_mode_combines_a_layer_with_what_is_beneath_it() {
    let Some(mut bench) = Bench::new(4, 4) else { return };
    bench.source("blue", |_, _| BLUE);
    bench.source("grey", |_, _| [128, 128, 128, 255]);
    let over_red = |name: &str, blend| {
        Node::Stack(vec![
            Layer::new(Node::Solid(Color::rgb(1.0, 0.0, 0.0))),
            Layer {
                blend,
                ..Layer::new(Node::source(name))
            },
        ])
    };
    for (name, blend, expected) in [
        ("blue", Blend::Normal, BLUE),
        ("blue", Blend::Add, [255, 0, 255, 255]),
        ("grey", Blend::Multiply, [128, 0, 0, 255]),
        ("grey", Blend::Screen, [255, 128, 128, 255]),
    ] {
        let pixel = bench.render(&over_red(name, blend)).at(2, 2);
        assert!(close(pixel, expected), "{blend:?} gave {pixel:?}");
    }
}

#[test]
fn a_shader_pass_reads_its_inputs_its_uniforms_and_the_clock() {
    let Some(mut bench) = Bench::new(4, 4) else { return };
    bench.source("ink", |_, _| [51, 102, 153, 255]);
    let node = Node::Shader(Shader {
        wgsl: "fn shade(uv: vec2<f32>) -> vec4<f32> {
                   let ink = sample(input0, uv);
                   return vec4<f32>(1.0 - ink.r, ink.g * params.gain, frame.time, 1.0) * params.tint;
               }"
        .to_owned(),
        inputs: vec![Node::source("ink")],
        uniforms: vec![
            ("gain".to_owned(), Uniform::Float(2.0)),
            ("tint".to_owned(), Uniform::from(Color::WHITE)),
        ],
    });
    let pixel = bench.render_at(&node, 0.25).unwrap().at(0, 0);
    assert!(close(pixel, [204, 204, 64, 255]), "{pixel:?}");
}

#[test]
fn a_shader_the_device_refuses_is_an_error_and_the_next_pass_still_runs() {
    let Some(mut bench) = Bench::new(4, 4) else { return };
    let broken = Shader {
        wgsl: "fn shade(uv: vec2<f32>) -> vec4<f32> { return nothing; }".to_owned(),
        inputs: vec![],
        uniforms: vec![],
    };
    let refused = bench.compositor.check(&broken).unwrap_err();
    assert!(refused.message().starts_with("the device refused a shader pass:"), "{refused}");
    assert!(bench.render_at(&Node::Shader(broken), 0.0).is_err());

    let sound = Node::Shader(Shader {
        wgsl: "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(0.0, 0.0, 1.0, 1.0); }"
            .to_owned(),
        inputs: vec![],
        uniforms: vec![],
    });
    assert_eq!(bench.render(&sound).at(3, 3), BLUE);
}

#[test]
fn a_blur_spreads_a_layer_past_its_edge_and_keeps_its_light() {
    let Some(mut bench) = Bench::new(32, 32) else { return };
    bench.source("square", |x, y| {
        if (12..20).contains(&x) && (12..20).contains(&y) { WHITE } else { CLEAR }
    });
    let sharp = bench.render(&Node::source("square"));
    let soft = bench.render(&Node::source("square").blurred(2.0));
    assert_eq!(sharp.at(10, 16), CLEAR);
    assert!(soft.at(10, 16)[3] > 0, "the blur left the edge sharp");
    assert!(soft.at(16, 16)[3] > 200, "the blur emptied the middle");

    let light = |pixels: &Pixels| -> u32 { pixels.rgba.chunks_exact(4).map(|p| u32::from(p[3])).sum() };
    let (before, after) = (light(&sharp), light(&soft));
    assert!(before.abs_diff(after) < before / 50, "{before} became {after}");
}

#[test]
fn the_frame_before_is_there_to_be_read_by_the_next() {
    let Some(mut bench) = Bench::new(8, 8) else { return };
    let trail = Node::Stack(vec![Layer::new(Node::Previous), Layer::new(Node::source("dot"))]);

    bench.source("dot", |x, y| if (x, y) == (1, 1) { RED } else { CLEAR });
    let first = bench.render(&trail);
    assert_eq!(first.at(1, 1), RED);
    assert_eq!(first.at(6, 6), CLEAR);

    bench.source("dot", |x, y| if (x, y) == (6, 6) { BLUE } else { CLEAR });
    let second = bench.render(&trail);
    assert_eq!(second.at(1, 1), RED);
    assert_eq!(second.at(6, 6), BLUE);
}

#[test]
fn a_source_the_frame_does_not_supply_is_refused_by_name() {
    let Some(mut bench) = Bench::new(4, 4) else { return };
    let refused = bench.render_at(&Node::source("page"), 0.0).err().unwrap();
    assert_eq!(
        refused.message(),
        "the composition reads a source named 'page' and the frame supplies none by that name"
    );
}

/// Fills its target with one colour and counts how often it was asked to,
/// and at what sizes.
struct Flood {
    color: wgpu::Color,
    reads: Vec<String>,
    drawn: std::rc::Rc<std::cell::RefCell<Vec<(u32, u32)>>>,
}

impl Draw for Flood {
    fn reads(&self) -> Vec<String> {
        self.reads.clone()
    }

    fn draw(
        &mut self,
        target: &wgpu::TextureView,
        surfaces: &HashMap<String, wgpu::TextureView>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> sigil_core::Result<()> {
        assert!(self.reads.iter().all(|name| surfaces.contains_key(name)));
        let texture = target.texture();
        self.drawn.borrow_mut().push((texture.width(), texture.height()));
        encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
            label: Some("flood"),
            color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                view: target,
                depth_slice: None,
                resolve_target: None,
                ops: wgpu::Operations {
                    load: wgpu::LoadOp::Clear(self.color),
                    store: wgpu::StoreOp::Store,
                },
            })],
            depth_stencil_attachment: None,
            timestamp_writes: None,
            occlusion_query_set: None,
            multiview_mask: None,
        });
        Ok(())
    }
}

/// A shader that paints the left half of whatever it fills red and the
/// right half blue, so its own size shows in what reads it.
fn halves() -> Node {
    Node::Shader(Shader {
        wgsl: "fn shade(uv: vec2<f32>) -> vec4<f32> {
                   let left = frame.resolution.x * uv.x < frame.resolution.x * 0.5;
                   return select(vec4<f32>(0.0, 0.0, 1.0, 1.0), vec4<f32>(1.0, 0.0, 0.0, 1.0), left);
               }"
        .to_owned(),
        inputs: vec![],
        uniforms: vec![],
    })
}

#[test]
fn a_composition_is_a_surface_made_at_a_size_of_its_own() {
    let Some(mut bench) = Bench::new(8, 8) else { return };
    // Two pixels wide in a frame of eight: each of its pixels covers four.
    bench.composed("halves", halves(), 2, 1);
    let pixels = bench.render(&Node::source("halves"));
    assert_eq!(pixels.at(0, 4), RED);
    assert_eq!(pixels.at(7, 4), BLUE);

    // A shader inside it is told the composition's size, not the frame's.
    let sized = Node::Shader(Shader {
        wgsl: "fn shade(uv: vec2<f32>) -> vec4<f32> {
                   return vec4<f32>(frame.resolution.x / 255.0, frame.resolution.y / 255.0, 0.0, 1.0);
               }"
        .to_owned(),
        inputs: vec![],
        uniforms: vec![],
    });
    bench.composed("sized", sized, 3, 5);
    assert_eq!(bench.render(&Node::source("sized")).at(2, 2), [3, 5, 0, 255]);
}

#[test]
fn a_drawing_is_drawn_once_a_frame_at_the_size_of_what_reads_it() {
    let Some(mut bench) = Bench::new(8, 8) else { return };
    let drawn = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    bench.drawn(
        "flood",
        Flood {
            color: wgpu::Color::GREEN,
            reads: vec![],
            drawn: drawn.clone(),
        },
    );
    // The frame reads it twice and a composition of another size once.
    bench.composed("small", Node::source("flood"), 2, 2);
    let node = Node::Stack(vec![
        Layer::new(Node::source("flood")),
        Layer::new(Node::source("flood")),
        Layer::new(Node::source("small")),
    ]);
    assert_eq!(bench.render(&node).at(3, 3), [0, 255, 0, 255]);
    assert_eq!(*drawn.borrow(), [(8, 8), (2, 2)]);
}

#[test]
fn what_a_drawing_reads_is_made_before_it_and_a_circle_is_refused() {
    let Some(mut bench) = Bench::new(4, 4) else { return };
    let drawn = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    let flood = |reads: &[&str]| Flood {
        color: wgpu::Color::RED,
        reads: reads.iter().map(|name| (*name).to_owned()).collect(),
        drawn: drawn.clone(),
    };
    bench.composed("halves", halves(), 2, 1);
    bench.drawn("over", flood(&["halves"]));
    assert_eq!(bench.render(&Node::source("over")).at(0, 0), RED);

    bench.drawn("one", flood(&["other"]));
    bench.composed("other", Node::source("one"), 4, 4);
    let refused = bench.render_at(&Node::source("one"), 0.0).err().unwrap();
    assert_eq!(
        refused.message(),
        "the surface named 'one' is shown inside itself, through the surfaces it reads"
    );
    // The frame still holds every surface, and renders what does not circle.
    assert_eq!(bench.render(&Node::source("halves")).at(0, 0), RED);
}

#[test]
fn each_composition_that_reads_the_frame_before_reads_its_own() {
    let Some(mut bench) = Bench::new(8, 8) else { return };
    bench.source("dot", |x, y| if (x, y) == (1, 1) { RED } else { CLEAR });
    bench.source("other", |x, y| if (x, y) == (6, 6) { BLUE } else { CLEAR });
    let trail = |name: &str| Node::Stack(vec![Layer::new(Node::Previous), Layer::new(Node::source(name))]);
    bench.composed("left", trail("dot"), 8, 8);
    bench.composed("right", trail("other"), 8, 8);

    assert_eq!(bench.render(&Node::source("left")).at(1, 1), RED);
    // The second trail starts clear: the first one's frame is not its own.
    let right = bench.render(&Node::source("right"));
    assert_eq!(right.at(1, 1), CLEAR);
    assert_eq!(right.at(6, 6), BLUE);
    // A frame went by that did not make the first trail, so it starts over.
    bench.source("dot", |_, _| CLEAR);
    assert_eq!(bench.render(&Node::source("left")).at(1, 1), CLEAR);
}
