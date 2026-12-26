//! What a composition renders, read back from the device.
//!
//! These cases need a graphics adapter; a software one serves. On a machine
//! with none, setting `SIGIL_NO_GPU` skips them instead of failing them.

use std::collections::HashMap;

use kurbo::Affine;
use sigil_compositor::{
    Blend, Compositor, Draw, FORMAT, Frame, Gpu, Layer, Node, Pass, Region, Shader, Surface, Uniform, Version,
};
use sigil_core::{Color, Part};

struct Bench {
    gpu: Gpu,
    compositor: Compositor,
    surfaces: HashMap<String, Surface<'static>>,
    width: u32,
    height: u32,
    /// The part of the frames that is rendered.
    part: Option<Part>,
    /// The pixels a unit of the frames rendered.
    scale: f64,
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
            part: None,
            scale: 1.0,
        })
    }

    /// Supplies a source whose pixels are given by a function of position.
    fn source(&mut self, name: &str, pixel: impl Fn(u32, u32) -> [u8; 4]) {
        self.source_told(name, pixel, None);
    }

    /// Supplies a source that says what it holds, or cannot.
    fn source_told(&mut self, name: &str, pixel: impl Fn(u32, u32) -> [u8; 4], version: Option<Version>) {
        let mut rgba = Vec::new();
        for y in 0..self.height {
            for x in 0..self.width {
                rgba.extend_from_slice(&pixel(x, y));
            }
        }
        let texture = self.gpu.upload(self.width, self.height, &rgba).unwrap();
        let view = texture.create_view(&wgpu::TextureViewDescriptor::default());
        self.surfaces
            .insert(name.to_owned(), Surface::Texture { view, version });
    }

    /// Supplies a composition made at a size of its own, in units.
    fn composed(&mut self, name: &str, node: Node, width: u32, height: u32) {
        self.composed_at(name, node, width, height, 1.0);
    }

    /// Supplies a composition made at a size of its own, `density` times
    /// as fine as whatever reads it.
    fn composed_at(&mut self, name: &str, node: Node, width: u32, height: u32, density: f64) {
        let composed = Surface::Composed {
            node,
            width: f64::from(width),
            height: f64::from(height),
            density,
        };
        self.surfaces.insert(name.to_owned(), composed);
    }

    /// Supplies something drawn for the frame.
    fn drawn(&mut self, name: &str, drawing: impl Draw + 'static) {
        self.surfaces
            .insert(name.to_owned(), Surface::Drawn(Box::new(drawing)));
    }

    fn render_at(&mut self, node: &Node, time: f32) -> sigil_core::Result<Pixels> {
        let (width, height) = self.part.map_or((self.width, self.height), |part| (part.width, part.height));
        let target = self.gpu.texture(width, height, "test target")?;
        let view = target.create_view(&wgpu::TextureViewDescriptor::default());
        let mut encoder = self.gpu.device.create_command_encoder(&Default::default());
        let mut frame = Frame {
            width: self.width,
            height: self.height,
            part: self.part,
            scale: self.scale,
            time,
            run: 0,
            surfaces: std::mem::take(&mut self.surfaces),
        };
        let rendered = self.compositor.render(node, &mut frame, &view, &mut encoder);
        self.surfaces = frame.surfaces;
        self.gpu.queue.submit([encoder.finish()]);
        rendered?;
        Ok(Pixels {
            width,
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
fn a_program_reads_the_rows_of_a_list_by_their_index_and_how_many_there_are() {
    let Some(mut bench) = Bench::new(4, 1) else { return };
    // Each pixel is the row of its own place, and green beyond the last.
    let rows = |bench: &mut Bench, rows: Uniform| {
        let node = Node::Shader(Shader {
            wgsl: "fn shade(uv: vec2<f32>) -> vec4<f32> {
                       let index = u32(uv.x * 4.0);
                       if index >= params.inks_count { return vec4<f32>(0.0, 1.0, 0.0, 1.0); }
                       return vec4<f32>(params.inks[index].rgb, params.alpha);
                   }"
            .to_owned(),
            inputs: vec![],
            uniforms: vec![("inks".to_owned(), rows), ("alpha".to_owned(), Uniform::Float(1.0))],
        });
        let pixels = bench.render(&node);
        [0, 1, 2, 3].map(|x| pixels.at(x, 0))
    };
    const GREEN: [u8; 4] = [0, 255, 0, 255];
    let three = Uniform::list(&[[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [1.0, 1.0, 1.0]]).unwrap();
    assert_eq!(rows(&mut bench, three), [RED, BLUE, WHITE, GREEN]);
    assert_eq!(rows(&mut bench, Uniform::list(&[[1.0]]).unwrap()), [RED, GREEN, GREEN, GREEN]);
    assert_eq!(rows(&mut bench, Uniform::List(vec![])), [GREEN; 4]);
}

#[test]
fn a_list_longer_than_the_device_hands_a_program_is_refused_with_what_to_give_instead() {
    let Some(mut bench) = Bench::new(4, 1) else { return };
    let rows = bench.gpu.device.limits().max_uniform_buffer_binding_size as usize / 16;
    let long = Shader {
        wgsl: "fn shade(uv: vec2<f32>) -> vec4<f32> { return params.rows[0]; }".to_owned(),
        inputs: vec![],
        uniforms: vec![("rows".to_owned(), Uniform::List(vec![[0.0; 4]; rows]))],
    };
    let refused = bench.render_at(&Node::Shader(long), 0.0).err().expect("one row too many, with the count");
    assert!(refused.message().contains("give a list as long as that as an input"), "{refused}");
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

    let light = |pixels: &Pixels| -> u32 { pixels.rgba.as_chunks::<4>().0.iter().map(|p| u32::from(p[3])).sum() };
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

/// What a drawing was told when it was asked to draw: its target's
/// pixels, the pixels a unit, and the clock.
type Asked = (u32, u32, f64, f32);

/// Fills its target with one colour and keeps what it was told each time
/// it was asked to.
struct Flood {
    color: wgpu::Color,
    reads: Vec<String>,
    size: Option<(u32, u32)>,
    extent: Option<(f64, f64)>,
    version: Option<Version>,
    /// Whether what it reads can tell what it was made from, when the case
    /// says which it expects.
    reads_told: Option<bool>,
    asked: std::rc::Rc<std::cell::RefCell<Vec<Asked>>>,
}

impl Flood {
    fn new(color: wgpu::Color, asked: &std::rc::Rc<std::cell::RefCell<Vec<Asked>>>) -> Self {
        Self {
            color,
            reads: vec![],
            size: None,
            extent: None,
            version: None,
            reads_told: None,
            asked: asked.clone(),
        }
    }
}

impl Draw for Flood {
    fn reads(&self) -> Vec<String> {
        self.reads.clone()
    }

    fn size(&self) -> Option<(u32, u32)> {
        self.size
    }

    fn extent(&self) -> Option<(f64, f64)> {
        self.extent
    }

    fn version(&self) -> Option<Version> {
        self.version
    }

    fn draw(&mut self, pass: &mut Pass<'_>) -> sigil_core::Result<()> {
        assert!(self.reads.iter().all(|name| pass.surfaces.contains_key(name)));
        if let Some(told) = self.reads_told {
            assert!(self.reads.iter().all(|name| pass.version(name).is_some() == told));
        }
        let texture = pass.target.texture();
        assert_eq!((texture.width(), texture.height()), (pass.width, pass.height));
        self.asked
            .borrow_mut()
            .push((pass.width, pass.height, pass.scale, pass.time));
        let target = pass.target;
        pass.encoder().begin_render_pass(&wgpu::RenderPassDescriptor {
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

/// A flood that is refused while it says so, after it has drawn.
struct Refused {
    flood: Flood,
    refuses: std::rc::Rc<std::cell::Cell<bool>>,
}

impl Draw for Refused {
    fn extent(&self) -> Option<(f64, f64)> {
        self.flood.extent
    }

    fn version(&self) -> Option<Version> {
        self.flood.version
    }

    fn draw(&mut self, pass: &mut Pass<'_>) -> sigil_core::Result<()> {
        self.flood.draw(pass)?;
        if self.refuses.get() { Err(sigil_core::Error::new("refused")) } else { Ok(()) }
    }
}

/// Copies the surface it reads over its target with commands of its own,
/// handed to the device before the frame's are: a renderer that does not
/// record into the frame.
struct Copies(&'static str);

impl Draw for Copies {
    fn reads(&self) -> Vec<String> {
        vec![self.0.to_owned()]
    }

    fn draw(&mut self, pass: &mut Pass<'_>) -> sigil_core::Result<()> {
        pass.submit();
        let gpu = pass.gpu();
        let mut own = gpu.device.create_command_encoder(&Default::default());
        own.copy_texture_to_texture(
            pass.surfaces[self.0].view.texture().as_image_copy(),
            pass.target.texture().as_image_copy(),
            wgpu::Extent3d {
                width: pass.width,
                height: pass.height,
                depth_or_array_layers: 1,
            },
        );
        let _ = gpu.queue.submit([own.finish()]);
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
    bench.composed("sized", sized.clone(), 3, 5);
    assert_eq!(bench.render(&Node::source("sized")).at(2, 2), [3, 5, 0, 255]);

    // Its size is in units: it is made as fine as whatever reads it, and
    // finer by its own density. The frame reads this one at two pixels a
    // unit, and a composition half as fine again reads it at three.
    bench.scale = 2.0;
    bench.composed_at("fine", sized, 3, 5, 1.5);
    assert_eq!(bench.render(&Node::source("fine")).at(2, 2), [9, 15, 0, 255]);
    bench.composed_at("finer", Node::source("fine"), 8, 8, 1.5);
    assert_eq!(bench.render(&Node::source("finer")).at(2, 2), [14, 23, 0, 255]);
}

#[test]
fn a_length_in_a_composition_is_in_units_however_many_pixels_a_unit_is() {
    let Some(mut bench) = Bench::new(8, 8) else { return };
    bench.scale = 2.0;
    bench.source("red", |_, _| RED);
    // Two units to the right is four pixels at two pixels a unit.
    let moved = Layer {
        transform: Affine::translate((2.0, 0.0)),
        ..Layer::new(Node::source("red"))
    };
    let pixels = bench.render(&Node::Stack(vec![moved]));
    assert_eq!(pixels.at(3, 4), CLEAR);
    assert_eq!(pixels.at(4, 4), RED);

    // A blur of one unit reaches as far as one of two pixels does at one
    // pixel a unit.
    bench.source("dot", |x, y| if (x, y) == (4, 4) { RED } else { CLEAR });
    let soft = bench.render(&Node::source("dot").blurred(1.0));
    bench.scale = 1.0;
    let same = bench.render(&Node::source("dot").blurred(2.0));
    assert_eq!(soft.rgba, same.rgba);
}

#[test]
fn a_drawing_is_drawn_once_a_frame_for_each_room_it_is_read_in_and_told_the_room() {
    let Some(mut bench) = Bench::new(8, 8) else { return };
    let asked = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    bench.drawn("flood", Flood::new(wgpu::Color::GREEN, &asked));
    // The frame reads it twice and a composition of another size, three
    // times as fine, once.
    bench.composed_at("small", Node::source("flood"), 2, 2, 3.0);
    let node = Node::Stack(vec![
        Layer::new(Node::source("flood")),
        Layer::new(Node::source("flood")),
        Layer::new(Node::source("small")),
    ]);
    assert_eq!(bench.render_at(&node, 0.5).unwrap().at(3, 3), [0, 255, 0, 255]);
    assert_eq!(*asked.borrow(), [(8, 8, 1.0, 0.5), (6, 6, 3.0, 0.5)]);
}

#[test]
fn a_drawing_with_a_size_of_its_own_is_drawn_once_at_it_and_stretched() {
    let Some(mut bench) = Bench::new(8, 8) else { return };
    let asked = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    let mut flood = Flood::new(wgpu::Color::GREEN, &asked);
    flood.size = Some((3, 2));
    bench.drawn("flood", flood);
    bench.composed("small", Node::source("flood"), 2, 2);
    let node = Node::Stack(vec![
        Layer::new(Node::source("flood")),
        Layer::new(Node::source("small")),
    ]);
    assert_eq!(bench.render(&node).at(7, 7), [0, 255, 0, 255]);
    assert_eq!(*asked.borrow(), [(3, 2, 1.0, 0.0)]);

    let mut none = Flood::new(wgpu::Color::GREEN, &asked);
    none.size = Some((0, 4));
    bench.drawn("none", none);
    let refused = bench.render_at(&Node::source("none"), 0.0).err().unwrap();
    assert_eq!(refused.message(), "the surface named 'none' is a drawing with no pixels");
}

#[test]
fn a_drawing_with_a_size_in_units_is_drawn_as_fine_as_whatever_reads_it() {
    let Some(mut bench) = Bench::new(8, 8) else { return };
    let asked = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    let mut flood = Flood::new(wgpu::Color::GREEN, &asked);
    flood.extent = Some((2.5, 1.0));
    bench.drawn("flood", flood);
    // The frame reads it twice at two pixels a unit, and a composition
    // three times as fine once: it is drawn once for each scale.
    bench.scale = 2.0;
    bench.composed_at("fine", Node::source("flood"), 2, 2, 3.0);
    let node = Node::Stack(vec![
        Layer::new(Node::source("flood")),
        Layer::new(Node::source("flood")),
        Layer::new(Node::source("fine")),
    ]);
    assert_eq!(bench.render(&node).at(7, 7), [0, 255, 0, 255]);
    assert_eq!(*asked.borrow(), [(5, 2, 2.0, 0.0), (15, 6, 6.0, 0.0)]);

    let mut none = Flood::new(wgpu::Color::GREEN, &asked);
    none.extent = Some((0.0, 4.0));
    bench.drawn("none", none);
    let refused = bench.render_at(&Node::source("none"), 0.0).err().unwrap();
    assert_eq!(refused.message(), "the surface named 'none' is a drawing with no pixels");
}

#[test]
fn what_a_drawing_reads_is_made_before_it_and_a_circle_is_refused() {
    let Some(mut bench) = Bench::new(4, 4) else { return };
    let asked = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    let flood = |reads: &[&str]| Flood {
        reads: reads.iter().map(|name| (*name).to_owned()).collect(),
        ..Flood::new(wgpu::Color::RED, &asked)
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
fn a_renderer_that_submits_for_itself_finds_what_it_reads_drawn_and_is_read_after() {
    let Some(mut bench) = Bench::new(4, 4) else { return };
    // What it reads is recorded by the frame; it copies that with commands
    // of its own; the frame then reads the copy through a shader pass.
    bench.composed("halves", halves(), 4, 4);
    bench.drawn("copy", Copies("halves"));
    let swapped = Node::Shader(Shader {
        wgsl: "fn shade(uv: vec2<f32>) -> vec4<f32> { return sample(input0, uv).bgra; }".to_owned(),
        inputs: vec![Node::source("copy")],
        uniforms: vec![],
    });
    let pixels = bench.render(&swapped);
    assert_eq!(pixels.at(0, 2), BLUE);
    assert_eq!(pixels.at(3, 2), RED);
}

#[test]
fn a_surface_that_can_tell_it_has_not_changed_keeps_its_texture() {
    let Some(mut bench) = Bench::new(4, 4) else { return };
    let counter = || std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    let (flooded, read) = (counter(), counter());
    let flood = |color, version: Option<u64>| Flood {
        version: version.map(|number| Version::of("flood", number)),
        ..Flood::new(color, &flooded)
    };
    // A drawing that says what it draws, a composition of it, and a
    // drawing that reads the composition and says what it draws too.
    let reader = |told| Flood {
        reads: vec!["through".to_owned()],
        version: Some(Version::of("flood", 7)),
        reads_told: Some(told),
        ..Flood::new(wgpu::Color::RED, &read)
    };
    bench.drawn("flood", flood(wgpu::Color::GREEN, Some(1)));
    bench.composed("through", Node::source("flood"), 4, 4);
    bench.drawn("reader", reader(true));
    let node = Node::Stack(vec![
        Layer::new(Node::source("reader")),
        Layer::new(Node::source("through")),
    ]);
    let drawn = |counted: &std::rc::Rc<std::cell::RefCell<Vec<Asked>>>| counted.borrow().len();
    assert_eq!(bench.render(&node).at(2, 2), [0, 255, 0, 255]);
    assert_eq!((drawn(&flooded), drawn(&read)), (1, 1));
    // Nothing says it has changed, at a later time on the clock: nothing is
    // drawn again, and the textures kept still hold what they did.
    assert_eq!(bench.render_at(&node, 1.0).unwrap().at(2, 2), [0, 255, 0, 255]);
    assert_eq!((drawn(&flooded), drawn(&read)), (1, 1));
    // The drawing says it has changed: it is drawn again, and so is what
    // reads it, however far down.
    bench.drawn("flood", flood(wgpu::Color::BLUE, Some(2)));
    assert_eq!(bench.render(&node).at(2, 2), BLUE);
    assert_eq!((drawn(&flooded), drawn(&read)), (2, 2));
    // A drawing that cannot tell is drawn every frame, and so is what
    // reads it.
    bench.drawn("flood", flood(wgpu::Color::GREEN, None));
    bench.drawn("reader", reader(false));
    let _ = bench.render(&node);
    assert_eq!(bench.render(&node).at(2, 2), [0, 255, 0, 255]);
    assert_eq!((drawn(&flooded), drawn(&read)), (4, 4));

    // A texture that says what it holds keeps what reads it, and one that
    // cannot has it drawn every frame.
    let of_texture = counter();
    let shows = Flood {
        reads: vec!["image".to_owned()],
        version: Some(Version::of("flood", 1)),
        ..Flood::new(wgpu::Color::RED, &of_texture)
    };
    bench.drawn("shows", shows);
    bench.source_told("image", |_, _| BLUE, Some(Version::of("image", 3)));
    let node = Node::source("shows");
    let _ = bench.render(&node);
    let _ = bench.render(&node);
    assert_eq!(drawn(&of_texture), 1);
    bench.source_told("image", |_, _| BLUE, Some(Version::of("image", 4)));
    let _ = bench.render(&node);
    assert_eq!(drawn(&of_texture), 2);
    bench.source("image", |_, _| BLUE);
    let _ = bench.render(&node);
    let _ = bench.render(&node);
    assert_eq!(drawn(&of_texture), 4);

    // A shader pass moves with the clock only when its program reads the
    // clock, whatever words it spells.
    let (still, moving) = (counter(), counter());
    let reads = |name: &str, counted| Flood {
        reads: vec![name.to_owned()],
        version: Some(Version::of("flood", 1)),
        ..Flood::new(wgpu::Color::RED, counted)
    };
    let clock = Node::Shader(Shader {
        wgsl: "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(fract(frame.time), 0.0, 0.0, 1.0); }"
            .to_owned(),
        inputs: vec![],
        uniforms: vec![],
    });
    let timeless = Node::Shader(Shader {
        wgsl: "// time is not read here\nfn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(params.time_scale); }"
            .to_owned(),
        inputs: vec![],
        uniforms: vec![("time_scale".to_owned(), Uniform::Float(1.0))],
    });
    bench.composed("halves", timeless, 4, 4);
    bench.composed("clock", clock, 4, 4);
    bench.drawn("of halves", reads("halves", &still));
    bench.drawn("of clock", reads("clock", &moving));
    let node = Node::Stack(vec![
        Layer::new(Node::source("of halves")),
        Layer::new(Node::source("of clock")),
    ]);
    let _ = bench.render_at(&node, 0.0).unwrap();
    let _ = bench.render_at(&node, 0.5).unwrap();
    assert_eq!((drawn(&still), drawn(&moving)), (1, 2));
}

#[test]
fn one_number_from_two_kinds_of_maker_is_two_versions() {
    let Some(mut bench) = Bench::new(4, 4) else { return };
    let green = [0, 255, 0, 255];
    let asked = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    let node = Node::source("through");
    bench.composed("through", Node::source("shown"), 4, 4);
    // Textures of two makers, each the first its maker made, are read
    // through a composition that is kept while what it reads stands.
    bench.source_told("shown", |_, _| RED, Some(Version::of("image", 1)));
    assert_eq!(bench.render(&node).at(2, 2), RED);
    assert_eq!(bench.compositor.retained(), 1);
    bench.source_told("shown", |_, _| BLUE, Some(Version::of("frame", 1)));
    assert_eq!(bench.render(&node).at(2, 2), BLUE);
    // So are drawings of two makers, at one size and one scale.
    let flood = |color, maker| Flood {
        version: Some(Version::of(maker, 1)),
        ..Flood::new(color, &asked)
    };
    bench.drawn("shown", flood(wgpu::Color::GREEN, "picture"));
    assert_eq!(bench.render(&node).at(2, 2), green);
    bench.drawn("shown", flood(wgpu::Color::RED, "world"));
    assert_eq!(bench.render(&node).at(2, 2), RED);
    assert_eq!(asked.borrow().len(), 2);
}

#[test]
fn a_kept_texture_is_let_go_eight_renders_after_the_last_that_read_it() {
    let Some(mut bench) = Bench::new(4, 4) else { return };
    let asked = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    bench.drawn("flood", Flood {
        version: Some(Version::of("flood", 1)),
        ..Flood::new(wgpu::Color::GREEN, &asked)
    });
    let _ = bench.render(&Node::source("flood"));
    assert_eq!(bench.compositor.retained(), 1);
    let elsewhere = Node::Solid(Color::BLACK);
    for _ in 0..8 {
        let _ = bench.render(&elsewhere);
    }
    assert_eq!(bench.compositor.retained(), 1);
    let _ = bench.render(&elsewhere);
    assert_eq!(bench.compositor.retained(), 0);
}

/// Draws from a copy it makes of the surface it reads, another drawing in every frame.
struct Wears {
    copy: Option<(u64, wgpu::Texture)>,
    frames: u64,
    /// How often it was handed the surface.
    handed: std::rc::Rc<std::cell::Cell<usize>>,
}

impl Draw for Wears {
    fn reads(&self) -> Vec<String> {
        vec!["through".to_owned()]
    }

    fn copies(&self) -> HashMap<String, u64> {
        self.copy.iter().map(|(version, _)| ("through".to_owned(), *version)).collect()
    }

    fn version(&self) -> Option<Version> {
        Some(Version::of("wears", self.frames))
    }

    fn draw(&mut self, pass: &mut Pass<'_>) -> sigil_core::Result<()> {
        self.frames += 1;
        let version = pass.version("through").expect("what it reads can tell");
        if let Some(region) = pass.surfaces.get("through") {
            self.handed.set(self.handed.get() + 1);
            let from = region.view.texture();
            let copy = pass.gpu().texture(from.width(), from.height(), "a copy")?;
            pass.encoder().copy_texture_to_texture(from.as_image_copy(), copy.as_image_copy(), from.size());
            self.copy = Some((version, copy));
        }
        let (held, copy) = self.copy.as_ref().expect("it was handed the surface once");
        assert_eq!(*held, version);
        let target = pass.target.texture().as_image_copy();
        pass.encoder().copy_texture_to_texture(copy.as_image_copy(), target, copy.size());
        Ok(())
    }
}

#[test]
fn what_only_a_drawing_with_a_copy_of_it_reads_is_let_go_and_made_again_once_it_changes() {
    let Some(mut bench) = Bench::new(4, 4) else { return };
    let asked = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    let handed = std::rc::Rc::new(std::cell::Cell::new(0));
    let flood = |color, number| Flood { version: Some(Version::of("flood", number)), ..Flood::new(color, &asked) };
    bench.drawn("flood", flood(wgpu::Color::RED, 1));
    bench.composed("through", Node::source("flood"), 4, 4);
    bench.drawn("wears", Wears { copy: None, frames: 0, handed: handed.clone() });
    let node = Node::source("wears");
    for _ in 0..20 {
        assert_eq!(bench.render(&node).at(2, 2), RED);
    }
    // The composition it reads was made once, of a drawing that was drawn once, and neither is kept.
    assert_eq!((asked.borrow().len(), handed.get(), bench.compositor.retained()), (1, 1, 1));
    // What lies two surfaces under the copy has changed.
    bench.drawn("flood", flood(wgpu::Color::BLUE, 2));
    for _ in 0..3 {
        assert_eq!(bench.render(&node).at(2, 2), BLUE);
    }
    assert_eq!((asked.borrow().len(), handed.get()), (2, 2));
    // Another reader has no copy, so what it reads is made for it and kept.
    let both = Node::Stack(vec![Layer::new(node), Layer::new(Node::source("through"))]);
    for _ in 0..20 {
        assert_eq!(bench.render(&both).at(2, 2), BLUE);
    }
    assert_eq!((handed.get(), bench.compositor.retained()), (2, 3));
}

#[test]
fn a_copy_of_what_is_shown_inside_itself_or_is_not_there_does_not_hide_the_refusal() {
    let Some(mut bench) = Bench::new(4, 4) else { return };
    let node = Node::source("wears");
    let copy = bench.gpu.texture(4, 4, "a copy").unwrap();
    bench.drawn("wears", Wears { copy: Some((1, copy)), frames: 0, handed: Default::default() });
    let refusal = |bench: &mut Bench| bench.render_at(&node, 0.0).err().expect("it cannot be made").to_string();
    assert!(refusal(&mut bench).contains("a source named 'through'"));
    bench.composed("through", Node::source("wears"), 4, 4);
    assert!(refusal(&mut bench).contains("shown inside itself"));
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

    // A trail read at two finenesses in one frame is made at each, and
    // each has a history of its own.
    bench.source("dot", |x, y| if (x, y) == (1, 1) { RED } else { CLEAR });
    bench.composed_at("finer", Node::source("left"), 8, 8, 2.0);
    let beside = Layer {
        transform: Affine::translate((4.0, 0.0)),
        ..Layer::new(Node::source("finer"))
    };
    let both = Node::Stack(vec![Layer::new(Node::source("left")), beside]);
    let _ = bench.render(&both);
    bench.source("dot", |_, _| CLEAR);
    let after = bench.render(&both);
    assert_eq!(after.at(1, 1), RED);
    // The finer one's dot was stretched on its way in and on its way out,
    // so it is there, and soft.
    assert!(after.at(5, 1)[3] > 64, "{:?}", after.at(5, 1));
}

/// Copies the region of each surface it reads across its target, from the
/// left, and keeps where each was.
struct Tiles {
    reads: Vec<String>,
    regions: Vec<String>,
    was: std::rc::Rc<std::cell::RefCell<Vec<Region>>>,
}

impl Draw for Tiles {
    fn reads(&self) -> Vec<String> {
        self.reads.clone()
    }

    fn reads_regions(&self, _scale: f64) -> std::collections::HashSet<String> {
        self.regions.iter().cloned().collect()
    }

    fn draw(&mut self, pass: &mut Pass<'_>) -> sigil_core::Result<()> {
        let regions: Vec<Region> = self.reads.iter().map(|name| pass.surfaces[name].clone()).collect();
        let mut across = 0;
        for region in &regions {
            let mut from = region.view.texture().as_image_copy();
            from.origin = wgpu::Origin3d { x: region.left, y: region.top, z: 0 };
            let mut to = pass.target.texture().as_image_copy();
            to.origin.x = across;
            let size = wgpu::Extent3d {
                width: region.width,
                height: region.height,
                depth_or_array_layers: 1,
            };
            pass.encoder().copy_texture_to_texture(from, to, size);
            across += region.width;
        }
        *self.was.borrow_mut() = regions;
        Ok(())
    }
}

#[test]
fn small_surfaces_that_stand_lie_side_by_side_for_a_drawing_that_reads_only_their_regions() {
    let Some(mut bench) = Bench::new(8, 2) else { return };
    let asked = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    let was = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    let names = |names: &[&str]| names.iter().map(|name| (*name).to_owned()).collect::<Vec<_>>();
    let flood = |bench: &mut Bench, name: &str, color, version: Option<u64>| {
        bench.drawn(name, Flood {
            extent: Some((2.0, 2.0)),
            version: version.map(|number| Version::of("flood", number)),
            ..Flood::new(color, &asked)
        });
    };
    flood(&mut bench, "red", wgpu::Color::RED, Some(1));
    flood(&mut bench, "blue", wgpu::Color::BLUE, Some(1));
    flood(&mut bench, "whole", wgpu::Color::GREEN, Some(1));
    flood(&mut bench, "moving", wgpu::Color::WHITE, None);
    bench.drawn("tiles", Tiles {
        reads: names(&["red", "blue", "whole", "moving"]),
        regions: names(&["red", "blue", "moving"]),
        was: was.clone(),
    });
    let node = Node::source("tiles");
    let green = [0, 255, 0, 255];
    for _ in 0..2 {
        let pixels = bench.render(&node);
        assert_eq!([0, 2, 4, 6].map(|x| pixels.at(x, 1)), [RED, BLUE, green, [255; 4]]);
        let was = was.borrow();
        assert_eq!(was[0].view, was[1].view, "two that stand are in one texture");
        assert_ne!((was[0].left, was[0].top), (was[1].left, was[1].top));
        // One the drawing takes only whole, and one that is drawn every
        // frame, each have a texture of their own.
        for region in &was[2..] {
            assert_eq!((region.left, region.top), (0, 0));
            assert_eq!((region.view.texture().width(), region.view.texture().height()), (2, 2));
        }
    }
    // Those that stand were drawn once, the one that cannot tell twice.
    assert_eq!(asked.borrow().len(), 5);
    // One that changes is drawn again, and what lies beside it stands.
    flood(&mut bench, "red", wgpu::Color::BLACK, Some(2));
    let pixels = bench.render(&node);
    assert_eq!([0, 2].map(|x| pixels.at(x, 1)), [[0, 0, 0, 255], BLUE]);
    assert_eq!(asked.borrow().len(), 7);
    // Read by the composition too, which stretches it, it is whole there.
    let both = Node::Stack(vec![Layer::new(node), Layer::new(Node::source("blue"))]);
    assert_eq!(bench.render(&both).at(7, 1), BLUE);
}

#[test]
fn a_frame_after_one_refused_part_way_shows_what_that_one_made_and_draws_the_rest() {
    let Some(mut bench) = Bench::new(4, 2) else { return };
    let asked = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    let refuses = std::rc::Rc::new(std::cell::Cell::new(true));
    let flood = |color| Flood {
        extent: Some((2.0, 2.0)),
        version: Some(Version::of("flood", 1)),
        ..Flood::new(color, &asked)
    };
    bench.drawn("made", flood(wgpu::Color::RED));
    bench.drawn("refused", Refused { flood: flood(wgpu::Color::BLUE), refuses: refuses.clone() });
    bench.drawn("tiles", Tiles {
        reads: vec!["made".to_owned(), "refused".to_owned()],
        regions: vec!["made".to_owned(), "refused".to_owned()],
        was: Default::default(),
    });
    let node = Node::source("tiles");
    assert!(bench.render_at(&node, 0.0).is_err());
    refuses.set(false);
    let pixels = bench.render(&node);
    assert_eq!([0, 2].map(|x| pixels.at(x, 1)), [RED, BLUE]);
    // The one made before the refusal once, and the one refused each time.
    assert_eq!(asked.borrow().len(), 3);
}

#[test]
fn a_small_surface_that_keeps_changing_takes_no_more_room_on_its_page() {
    let Some(mut bench) = Bench::new(4, 2) else { return };
    let asked = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    let was = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    bench.drawn("tiles", Tiles {
        reads: vec!["changing".to_owned()],
        regions: vec!["changing".to_owned()],
        was: was.clone(),
    });
    // Each covers an eighth of a page, so a page would be full after eight.
    let (across, down) = (512.0, 512.0);
    bench.width = 512;
    bench.height = 512;
    let mut pages = Vec::new();
    for version in 0..20 {
        bench.drawn("changing", Flood {
            extent: Some((across, down)),
            version: Some(Version::of("flood", version)),
            ..Flood::new(wgpu::Color::RED, &asked)
        });
        bench.render(&Node::source("tiles"));
        let view = was.borrow()[0].view.clone();
        if !pages.contains(&view) {
            pages.push(view);
        }
    }
    assert_eq!(asked.borrow().len(), 20);
    assert_eq!(pages.len(), 1);
}

#[test]
fn a_texture_that_holds_blue_first_is_read_as_red_first() {
    let Some(bench) = Bench::new(1, 1) else { return };
    let texture = bench.gpu.device.create_texture(&wgpu::TextureDescriptor {
        label: Some("blue first"),
        size: wgpu::Extent3d {
            width: 2,
            height: 1,
            depth_or_array_layers: 1,
        },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format: wgpu::TextureFormat::Bgra8Unorm,
        usage: wgpu::TextureUsages::COPY_DST | wgpu::TextureUsages::COPY_SRC,
        view_formats: &[],
    });
    // An opaque orange, and the same half seen, its colour multiplied by its alpha.
    bench.gpu.queue.write_texture(
        texture.as_image_copy(),
        &[0, 128, 255, 255, 0, 64, 128, 128],
        wgpu::TexelCopyBufferLayout {
            offset: 0,
            bytes_per_row: Some(8),
            rows_per_image: None,
        },
        texture.size(),
    );
    assert_eq!(bench.gpu.read(&texture).unwrap(), [255, 128, 0, 255, 255, 128, 0, 128]);
}

#[test]
fn what_a_device_refuses_is_an_error_with_its_words_and_a_lost_device_says_so_ever_after() {
    let Some(bench) = Bench::new(4, 4) else { return };
    let gpu = &bench.gpu;
    let wide = |label| {
        let _ = gpu.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some(label),
            size: 3,
            usage: wgpu::BufferUsages::MAP_READ | wgpu::BufferUsages::STORAGE | wgpu::BufferUsages::MAP_WRITE,
            mapped_at_creation: true,
        });
    };
    let refusal = gpu.watched(|| {
        wide("the first");
        wide("the second");
        Ok(())
    });
    let said = refusal.unwrap_err().message().to_owned();
    assert!(said.starts_with("the graphics device refused what it was handed:") && said.contains("the first"), "{said}");
    // A texture nothing may be copied out of cannot be read, and the device goes on.
    let held = gpu.device.create_texture(&wgpu::TextureDescriptor {
        label: Some("held"),
        size: wgpu::Extent3d { width: 4, height: 4, depth_or_array_layers: 1 },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format: FORMAT,
        usage: wgpu::TextureUsages::TEXTURE_BINDING,
        view_formats: &[],
    });
    assert!(gpu.read(&held).unwrap_err().message().contains("held"));
    let kept = gpu.upload(1, 1, &[255, 0, 0, 255]).unwrap();
    assert_eq!(gpu.read(&kept).unwrap(), [255, 0, 0, 255]);

    gpu.device.destroy();
    for _ in 0..2 {
        let refusal = gpu.read(&kept).unwrap_err();
        assert!(refusal.message().contains("is lost and draws nothing more"), "{refusal:?}");
    }
}

/// A device is lost once it is handed too many passes at once.
#[test]
fn any_number_of_layers_and_of_surfaces_made_for_a_frame_are_drawn() {
    let Some(mut bench) = Bench::new(4, 4) else { return };
    let mut layers = vec![Layer::new(Node::Solid(Color::BLACK))];
    for index in 0..4000 {
        let name = format!("surface {index}");
        let red = Node::Solid(Color::rgb(1.0 / 255.0, 0.0, 0.0));
        bench.composed(&name, Node::Stack(vec![Layer::new(red)]), 4, 4);
        // One in forty adds the least red there is; the others change nothing.
        let blend = if index % 40 == 0 { Blend::Add } else { Blend::Multiply };
        let node = if blend == Blend::Add { Node::source(&name) } else { Node::Solid(Color::WHITE) };
        layers.push(Layer { blend, ..Layer::new(node) });
        if blend == Blend::Multiply {
            layers.push(Layer { opacity: 0.0, ..Layer::new(Node::source(&name)) });
        }
    }
    let pixels = bench.render(&Node::Stack(layers));
    assert_eq!(pixels.at(2, 2), [100, 0, 0, 255]);
}

#[test]
fn a_device_lost_while_it_is_drawn_on_is_an_error_whatever_became_of_the_drawing() {
    let Some(bench) = Bench::new(4, 4) else { return };
    let gpu = &bench.gpu;
    let refusal = gpu.watched(|| -> sigil_core::Result<()> {
        gpu.device.destroy();
        panic!("a buffer of a lost device was written into");
    });
    assert!(refusal.unwrap_err().message().contains("is lost and draws nothing more"));
}

/// Paints every pixel by where it is in the whole of what it is drawn on.
struct Places {
    parts: bool,
    version: Option<Version>,
    asked: std::rc::Rc<std::cell::RefCell<Vec<(u32, u32)>>>,
}

impl Draw for Places {
    fn draws_parts(&self) -> bool {
        self.parts
    }

    fn version(&self) -> Option<Version> {
        self.version
    }

    fn draw(&mut self, pass: &mut Pass<'_>) -> sigil_core::Result<()> {
        self.asked.borrow_mut().push((pass.width, pass.height));
        assert!(self.parts || pass.part.is_none());
        let part = pass.part.unwrap_or(Part::all(pass.width, pass.height));
        assert_eq!((part.width, part.height), (pass.width, pass.height));
        let pixels: Vec<u8> = (part.top..part.top + part.height)
            .flat_map(|y| (part.left..part.left + part.width).flat_map(move |x| [x as u8 * 20, y as u8 * 20, 0, 255]))
            .collect();
        let made = pass.gpu().upload(part.width, part.height, &pixels)?;
        let size = made.size();
        let target = pass.target.texture().as_image_copy();
        pass.encoder().copy_texture_to_texture(made.as_image_copy(), target, size);
        Ok(())
    }
}

/// What is rendered of a part of a frame, whatever the frame is made of, is
/// what the frame has there, and one drawing that can draws no more.
#[test]
fn a_part_of_a_frame_has_the_pixels_of_the_whole() {
    let Some(mut bench) = Bench::new(12, 9) else { return };
    let asked = std::rc::Rc::default();
    bench.drawn("part", Places { parts: true, version: None, asked: std::rc::Rc::clone(&asked) });
    bench.drawn("whole", Places { parts: false, version: None, asked: std::rc::Rc::clone(&asked) });
    bench.composed("composed", Node::source("part"), 6, 9);
    let gradient = Node::Shader(Shader {
        wgsl: "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(uv, frame.resolution.x / 24.0, 1.0); }".to_owned(),
        inputs: vec![],
        uniforms: vec![],
    });
    let part = Part { left: 5, top: 2, width: 4, height: 6, whole: (12, 9) };
    let stack = vec![Layer::new(Node::source("whole")), Layer { opacity: 0.5, ..Layer::new(Node::source("part").blurred(1.0)) }];
    for (node, drawn) in [
        (Node::source("part"), vec![(4, 6)]),
        (Node::source("whole"), vec![(12, 9)]),
        (Node::source("composed"), vec![(6, 9)]),
        (gradient, vec![]),
        (Node::Stack(stack), vec![(12, 9), (12, 9)]),
    ] {
        bench.part = None;
        let whole = bench.render(&node);
        asked.borrow_mut().clear();
        bench.part = Some(part);
        let cut = bench.render(&node);
        assert_eq!(*asked.borrow(), drawn, "{node:?}");
        for (x, y) in (0..6).flat_map(|y| (0..4).map(move |x| (x, y))) {
            assert_eq!(cut.at(x, y), whole.at(5 + x, 2 + y), "{node:?} at {x}, {y}");
        }
    }
}

/// A part is kept as a whole surface is while what it was made from stands,
/// and is not taken for another part.
#[test]
fn a_part_that_has_not_changed_is_not_drawn_again() {
    let Some(mut bench) = Bench::new(12, 9) else { return };
    let asked = std::rc::Rc::default();
    bench.drawn("part", Places { parts: true, version: Some(Version::of("places", 1)), asked: std::rc::Rc::clone(&asked) });
    let node = Node::source("part");
    for (left, times) in [(5, 1), (5, 1), (6, 2), (6, 2)] {
        bench.part = Some(Part { left, top: 2, width: 4, height: 6, whole: (12, 9) });
        assert_eq!(bench.render(&node).at(0, 0), [left as u8 * 20, 40, 0, 255]);
        assert_eq!(asked.borrow().len(), times);
    }
}

/// A frame that reads the one before it reads the whole of that one.
#[test]
fn a_part_of_a_frame_that_reads_the_one_before_goes_on_as_the_whole_does() {
    let Some(mut whole) = Bench::new(8, 8) else { return };
    let Some(mut cut) = Bench::new(8, 8) else { return };
    cut.part = Some(Part { left: 4, top: 0, width: 4, height: 8, whole: (8, 8) });
    let moved = Layer { transform: Affine::translate((2.0, 0.0)), ..Layer::new(Node::Previous) };
    let node = Node::Stack(vec![Layer::new(Node::source("mark")), moved]);
    for frame in 0..4 {
        let mark = move |x, _| if x == frame { RED } else { CLEAR };
        whole.source("mark", mark);
        cut.source("mark", mark);
        let (whole, cut) = (whole.render(&node), cut.render(&node));
        for x in 0..4 {
            assert_eq!(cut.at(x, 3), whole.at(4 + x, 3), "frame {frame} at {x}");
        }
    }
    assert_eq!(cut.render(&node).at(1, 3), RED, "a mark that was never in the part came into it");
}

#[test]
fn what_is_no_part_of_the_frame_is_refused() {
    let Some(mut bench) = Bench::new(8, 8) else { return };
    let node = Node::Solid(Color::rgb(1.0, 0.0, 0.0));
    for part in [
        Part { left: 5, top: 0, width: 4, height: 8, whole: (8, 8) },
        Part { left: 0, top: 0, width: 4, height: 8, whole: (9, 8) },
    ] {
        bench.part = Some(part);
        assert!(bench.render_at(&node, 0.0).is_err_and(|problem| problem.to_string().contains("no part of a frame of 8 by 8")));
    }
}

/// What is made whole for a part and is larger than a texture is refused with
/// what it is and the scale that made it so large.
#[test]
fn what_is_too_large_to_be_made_whole_says_at_which_scale() {
    let Some(mut bench) = Bench::new(100_000, 8) else { return };
    bench.scale = 12.5;
    bench.part = Some(Part { left: 0, top: 0, width: 4, height: 8, whole: (100_000, 8) });
    bench.composed("wide", Node::Solid(Color::rgb(1.0, 0.0, 0.0)), 8_000, 1);
    let size = "at 12.5 pixels a unit: a texture of 100000 by";
    let problem = bench.render_at(&Node::Solid(Color::rgb(1.0, 0.0, 0.0)), 0.0).err().expect("it is too large").to_string();
    assert!(problem.contains(&format!("the whole frame, which the part is cut from, {size} 8")), "{problem}");
    (bench.width, bench.part) = (8, None);
    let problem = bench.render_at(&Node::source("wide"), 0.0).err().expect("it is too large").to_string();
    assert!(problem.contains(&format!("the surface named 'wide' {size} 13")), "{problem}");
}
