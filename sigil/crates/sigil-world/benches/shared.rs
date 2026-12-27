//! What a frame costs of a page with many small scenes drawn by one renderer that
//! looks through a camera for each, beside one with a renderer for each.
//!
//! A [`World`] is a renderer of its own. Here is one that has every scene of the
//! page, each in a layer that its own camera alone sees, made of the crate's own
//! material and the order it draws in. What each camera draws is first held against
//! what a world draws of the same scene, byte by byte, and a frame that differs
//! ends the bench.
//!
//! `cargo bench -p sigil-world --bench shared` prints the middle of many frames,
//! a row for each way. A number tells something only on a machine that does nothing
//! else.

mod common;

/// The parts of the crate that say how a sheet is drawn, by the names they have for each other there.
#[path = "../src"]
#[allow(dead_code, unused_imports, unreachable_pub)]
mod source {
    pub(crate) mod exchange;
}
#[path = "../src/world"]
#[allow(dead_code, unused_imports, unreachable_pub)]
mod world {
    mod finish;
    mod materials;
    mod steps;
    mod turns;

    #[path = "../../benches/shared/renderer.rs"]
    pub(crate) mod renderer;

    mod textures {
        pub(super) struct Worn {
            pub(super) handle: bevy::prelude::Handle<bevy::prelude::Image>,
        }
    }

    mod view {
        pub(super) fn color(color: sigil_core::Color) -> bevy::prelude::Color {
            bevy::prelude::Color::srgba(color.r, color.g, color.b, color.a)
        }
    }

    pub(crate) fn on_a_device() {}
}
mod scene {
    pub(crate) use sigil_world::*;
}
use source::exchange;

use std::time::Instant;

use common::{HIGH, Opened, Shown, WIDE, told};
use sigil_world::{Light, Material, Mesh, Object, Scene, Shadows, Texel, World};
use world::renderer::Renderer;

/// How many scenes the page has.
const SCENES: usize = 40;
const COLUMNS: usize = 8;

/// The scenes as a page has them today: a world for each.
struct Apart(Vec<(World, Shown)>);

impl Apart {
    fn new(opened: &Opened) -> Self {
        let made = (0..SCENES).map(|scene| {
            let shown = Shown::new(scene..scene + 1, 1);
            let mut world = opened.world(WIDE, HIGH);
            shown.dress(&mut world);
            (world, shown)
        });
        Self(made.collect())
    }

    fn draw(&mut self, moving: std::ops::Range<usize>, frame: usize, into: &[wgpu::TextureView]) {
        for ((world, shown), into) in self.0[moving.clone()].iter_mut().zip(&into[moving]) {
            shown.turn(frame);
            world.render_kept_into(&mut shown.scene, into).expect("a frame");
        }
    }
}

/// Ends the bench where a scene is not the same in both, and tells how it differs.
fn held(opened: &Opened, frame: usize, apart: &[wgpu::Texture], shared: &[wgpu::Texture]) {
    for (scene, (apart, shared)) in apart.iter().zip(shared).enumerate() {
        let (apart, shared) = (opened.read(apart), opened.read(shared));
        assert!(apart.iter().any(|byte| *byte > 0), "nothing is seen of scene {scene} in frame {frame}");
        let differing = apart.iter().zip(&shared).filter(|(one, other)| one != other);
        let most = differing.clone().map(|(one, other)| one.abs_diff(*other)).max().unwrap_or(0);
        assert!(apart == shared, "scene {scene} differs in {} bytes of frame {frame}, by {most} at the most", differing.count());
    }
}

fn main() {
    let Some(opened) = Opened::new() else {
        println!("no graphics adapter, so nothing was measured");
        return;
    };
    let frames = || (0..SCENES).map(|_| opened.frame(WIDE, HIGH)).collect::<Vec<_>>();
    let views = |frames: &[wgpu::Texture]| -> Vec<_> {
        frames.iter().map(|frame| frame.create_view(&wgpu::TextureViewDescriptor::default())).collect()
    };
    let (own, one, many) = (frames(), frames(), frames());
    let into = views(&own);

    // The device makes what it draws with for the first that draw, and keeps it for the rest.
    let shown = Shown::new(0..1, 1);
    let mut first = opened.world(WIDE, HIGH);
    shown.dress(&mut first);
    let _ = first.render_kept(&mut { shown }.scene).expect("a frame");

    let timed = |start: &mut dyn FnMut()| {
        let begun = Instant::now();
        start();
        opened.wait();
        begun.elapsed()
    };
    let (mut apart, mut shared, mut threaded) = (None, None, None);
    let started = [
        timed(&mut || apart.insert(Apart::new(&opened)).draw(0..SCENES, 0, &into)),
        timed(&mut || shared.insert(Renderer::new(&opened, &one, false)).draw(0..SCENES, 0)),
        timed(&mut || threaded.insert(Renderer::new(&opened, &many, true)).draw(0..SCENES, 0)),
    ];
    let (Some(mut apart), Some(mut shared), Some(mut threaded)) = (apart, shared, threaded) else { unreachable!() };
    for frame in 0..5 {
        apart.draw(0..SCENES, frame, &into);
        shared.draw(0..SCENES, frame);
        threaded.draw(0..SCENES, frame);
        held(&opened, frame, &own, &one);
        held(&opened, frame, &own, &many);
    }
    println!("{SCENES} scenes are the same drawn by one renderer as by one each");

    let mut all = opened.world(WIDE * COLUMNS as u32, HIGH * SCENES.div_ceil(COLUMNS) as u32);
    let mut sheets = Shown::new(0..SCENES, COLUMNS);
    sheets.dress(&mut all);
    let (wide, high) = all.size();
    let page = opened.frame(wide, high).create_view(&wgpu::TextureViewDescriptor::default());

    println!("{:<46}{:>12}{:>12}{:>12}{:>12}", "one frame", "handed over", "drawn", "quickest", "the first");
    let row = |name: &str, first: Option<std::time::Duration>, taken: [std::time::Duration; 3]| {
        println!("{name:<46}{}{}", taken.map(told).concat(), first.map(told).unwrap_or_default());
    };
    let [apart_first, shared_first, threaded_first] = started.map(Some);
    // Gone through twice, for what else the machine does comes and goes.
    for _ in 0..2 {
        row("a world each, all moving", apart_first, opened.taken(|frame| apart.draw(0..SCENES, frame, &into)));
        row("a camera each, all moving", shared_first, opened.taken(|frame| shared.draw(0..SCENES, frame)));
        row("the same on many threads", threaded_first, opened.taken(|frame| threaded.draw(0..SCENES, frame)));
        row("one camera over all the sheets", None, opened.taken(|frame| {
            sheets.turn(frame);
            all.render_kept_into(&mut sheets.scene, &page).expect("a frame");
        }));
        row("a world each, one moving, the rest not asked", None, opened.taken(|frame| apart.draw(0..1, frame, &into)));
        row("a camera each, one moving, the rest drawn", None, opened.taken(|frame| shared.draw(0..1, frame)));
        shared.wake(1..SCENES, false);
        row("a camera each, one moving, the rest asleep", None, opened.taken(|frame| shared.draw(0..1, frame)));
        shared.wake(1..SCENES, true);
    }
    apart.draw(0..SCENES, 7, &into);
    shared.draw(0..SCENES, 7);
    held(&opened, 7, &own, &one);
    println!("and those that slept are the same once they are woken");
}
