//! How far a program that hands over frames gets ahead of the device.
//!
//! These cases need a graphics adapter; a software one serves. On a machine
//! with none, setting `SIGIL_NO_GPU` skips them instead of failing them.

use std::collections::HashMap;
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};

use sigil_compositor::{Compositor, FORMAT, Frame, Gpu, Node, Shader, Uniform};

/// A program that adds up as many sines for each pixel as it is told.
const LABOUR: &str = "
fn shade(uv: vec2<f32>) -> vec4<f32> {
    var sum = uv.x;
    for (var step = 0.0; step < params.steps; step += 1.0) { sum = sin(sum + uv.y + step); }
    return vec4(vec3(abs(sum)), 1.0);
}
";
const LIGHT: f32 = 1.0;
const HEAVY: f32 = 100_000.0;

/// Frames handed to a device, and how many of them it said are done.
struct Frames {
    gpu: Gpu,
    compositor: Compositor,
    handed: usize,
    done: Arc<AtomicUsize>,
}

impl Frames {
    fn new() -> Option<Self> {
        if std::env::var_os("SIGIL_NO_GPU").is_some() {
            eprintln!("skipped: SIGIL_NO_GPU is set");
            return None;
        }
        let gpu = Gpu::headless().expect("a graphics adapter, or SIGIL_NO_GPU set to skip");
        let compositor = Compositor::new(&gpu, FORMAT);
        Some(Self { gpu, compositor, handed: 0, done: Arc::default() })
    }

    /// Hands over a frame whose program takes `steps`, and says that it ended.
    fn draw(&mut self, steps: f32) {
        let target = self.gpu.texture(128, 128, "a frame").unwrap();
        let view = target.create_view(&wgpu::TextureViewDescriptor::default());
        let mut encoder = self.gpu.device.create_command_encoder(&Default::default());
        let node = Node::Shader(Shader {
            wgsl: LABOUR.to_owned(),
            inputs: Vec::new(),
            uniforms: vec![("steps".to_owned(), Uniform::Float(steps))],
        });
        let mut frame =
            Frame { width: 128, height: 128, part: None, scale: 1.0, time: 0.0, run: 0, surfaces: HashMap::new() };
        self.compositor.render(&node, &mut frame, &view, &mut encoder).unwrap();
        let _ = self.gpu.queue.submit([encoder.finish()]);
        self.handed += 1;
        let done = self.done.clone();
        self.gpu.queue.on_submitted_work_done(move || {
            let _ = done.fetch_add(1, Ordering::Relaxed);
        });
    }

    /// How many frames were handed over and are not done, as far as the
    /// device has said.
    fn ahead(&self) -> usize {
        self.handed - self.done.load(Ordering::Relaxed)
    }
}

#[test]
fn a_hundred_heavy_frames_are_never_more_than_two_ahead_of_the_device() {
    let Some(mut frames) = Frames::new() else { return };
    let (mut handed, mut returned) = (0, 0);
    for _ in 0..100 {
        frames.draw(HEAVY);
        handed = handed.max(frames.ahead());
        frames.gpu.end_frame().unwrap();
        returned = returned.max(frames.ahead());
    }
    // One is still drawn while the next is described, so the device is not left idle.
    assert_eq!((handed, returned), (2, 1));
}

#[test]
fn a_frame_is_not_held_until_it_is_done_itself() {
    let Some(mut frames) = Frames::new() else { return };
    frames.draw(LIGHT);
    frames.gpu.end_frame().unwrap();
    let _ = frames.gpu.device.poll(wgpu::PollType::wait_indefinitely()).unwrap();
    assert_eq!(frames.ahead(), 0);

    // The one before is done, so nothing is waited for, however long this one takes.
    frames.draw(20.0 * HEAVY);
    frames.gpu.end_frame().unwrap();
    assert_eq!(frames.ahead(), 1);
}

#[test]
fn copies_of_a_device_count_its_frames_together() {
    let Some(mut frames) = Frames::new() else { return };
    for _ in 0..10 {
        frames.draw(HEAVY);
        frames.gpu.clone().end_frame().unwrap();
        assert!(frames.ahead() <= 1, "{} are ahead", frames.ahead());
    }
}
