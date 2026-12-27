//! What a frame costs of a page with many small scenes: a world for each with
//! all of them moving, with one moving while the others stand and are not asked
//! for, and one world that has the sheets of them all.
//!
//! `cargo bench -p sigil-world --bench worlds` prints the middle of many frames,
//! a row for each, and how long the worlds take to start and draw their first. A
//! number tells something only on a machine that does nothing else.

mod common;

use std::time::Instant;

use common::{HIGH, Opened, Shown, WIDE, told};
use sigil_world::World;

/// A world, what it shows and where.
struct Page {
    world: World,
    shown: Shown,
    target: wgpu::TextureView,
}

impl Page {
    fn draw(&mut self, frame: usize) {
        self.shown.turn(frame);
        self.world.render_kept_into(&mut self.shown.scene, &self.target).expect("a frame");
    }
}

fn main() {
    let Some(opened) = Opened::new() else {
        println!("no graphics adapter, so nothing was measured");
        return;
    };
    // The device makes what it draws with for the first that draw, and keeps it for the rest.
    let page = |scenes: std::ops::Range<usize>, columns: usize| {
        let (width, height) = (WIDE * columns as u32, HIGH * scenes.len().div_ceil(columns) as u32);
        let shown = Shown::new(scenes, columns);
        let mut world = opened.world(width, height);
        shown.dress(&mut world);
        let target = opened.frame(width, height).create_view(&wgpu::TextureViewDescriptor::default());
        Page { world, shown, target }
    };
    page(0..1, 1).draw(0);
    println!("{:<40}{:>12}{:>12}{:>12}{:>12}", "one frame", "handed over", "drawn", "quickest", "the first");
    for (scenes, columns) in [(1, 1), (10, 5), (40, 8)] {
        let measured = |row: String, moving: usize, start: &dyn Fn() -> Vec<Page>| {
            let begun = Instant::now();
            let mut pages = start();
            for page in &mut pages {
                page.draw(0);
            }
            opened.wait();
            let first = begun.elapsed();
            let taken = opened.taken(|frame| pages[..moving].iter_mut().for_each(|page| page.draw(frame)));
            println!("{row:<40}{}{}", taken.map(told).concat(), told(first));
        };
        let each = || (0..scenes).map(|scene| page(scene..scene + 1, 1)).collect();
        measured(if scenes == 1 { "one world".to_owned() } else { format!("{scenes} worlds, all moving") }, scenes, &each);
        if scenes > 1 {
            measured(format!("{scenes} worlds, one moving"), 1, &each);
            measured(format!("one world of the sheets of {scenes}"), 1, &|| vec![page(0..scenes, columns)]);
        }
    }
}
