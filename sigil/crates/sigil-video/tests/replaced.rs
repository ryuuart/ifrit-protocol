//! A file that is replaced or removed while it is open goes on as it was, and
//! one written over where it lies is refused.
#![cfg(target_os = "macos")]

mod common;

use std::path::Path;

use common::{Clip, File, Pixels, device_and_ffmpeg};
use sigil_compositor::Gpu;
use sigil_video::{Error, Moments, Settings, Video, Writer};

const FRAMES: usize = 45;

/// Writes a clip whose frames are numbered from `first`, in place of what is
/// at the path.
fn write(path: &Path, first: usize, frames: usize) {
    let clip = Clip::new(FRAMES as i64, 1, 25);
    let mut writer = Writer::create(path, &Settings::new(128, 96, (25, 1))).unwrap();
    let mut pixels = vec![0; 128 * 96 * 4];
    for frame in first..first + frames {
        clip.paint(frame, &mut pixels);
        writer.write_pixels(&pixels).unwrap();
    }
    writer.finish().unwrap();
}

/// Every time of the file is that of the file first opened: alone, sought
/// back and forth, round and round, and several at once, of which some had
/// a reader of their own before and some have not.
fn it_goes_on(gpu: &Gpu, moments: &mut Moments, turn: &mut u64, said: &str) {
    let mut shows = |numbers: &[usize]| {
        *turn += 1;
        for &number in numbers {
            let frame = moments.frame(*turn, number as f64 / 25.0).unwrap_or_else(|problem| panic!("{said}: {problem}"));
            assert_eq!(Pixels::read(gpu, &frame.texture).number(), number, "{said}");
        }
        for &number in numbers {
            let given = moments.try_frame(*turn, number as f64 / 25.0);
            let frame = given.unwrap_or_else(|problem| panic!("{said}: {problem}")).unwrap();
            assert!(Pixels::read(gpu, &frame.texture).number() < FRAMES, "{said}");
        }
    };
    for number in [30, 5, 44, 0, 20] {
        shows(&[number]);
    }
    for number in (0..100).map(|step| step % FRAMES) {
        shows(&[number]);
    }
    shows(&[40, 0, 10, 20, 30]);
    shows(&[41, 1, 11, 21, 31]);
}

#[test]
fn a_file_replaced_or_removed_goes_on_as_it_was() {
    let Some(gpu) = device_and_ffmpeg("a_file_replaced_or_removed_goes_on_as_it_was") else { return };
    for name in ["replaced.mp4", "replaced.mov", "replaced.webm", "replaced.gif"] {
        for frames in [FRAMES, 20] {
            let file = File::new(name);
            write(file.path(), 0, FRAMES);
            let mut moments = Moments::open(file.path(), &gpu.device, &gpu.queue).unwrap();
            moments.set_looping(true);
            for number in [3, 12] {
                moments.frame(1, number as f64 / 25.0).unwrap();
            }
            write(file.path(), 100, frames);
            let mut turn = 1;
            it_goes_on(&gpu, &mut moments, &mut turn, &format!("{name} replaced by {frames} frames"));
            std::fs::remove_file(file.path()).unwrap();
            it_goes_on(&gpu, &mut moments, &mut turn, &format!("{name} removed"));
        }
        // One written over is said to be, and what is shown of it is never
        // what was written.
        let (file, other) = (File::new(name), File::new(name));
        write(file.path(), 0, FRAMES);
        write(other.path(), 100, FRAMES);
        let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
        video.frame(1.0).unwrap();
        std::fs::write(file.path(), std::fs::read(other.path()).unwrap()).unwrap();
        for time in [0.0, 1.6, 0.4] {
            let problem = video.frame(time).unwrap_err();
            assert!(matches!(problem, Error::Replaced { .. }), "{name}: {problem}");
        }
        // Opened afresh, it is the file that is there.
        let file = File::new(name);
        write(file.path(), 0, FRAMES);
        write(file.path(), 100, FRAMES);
        let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
        assert_eq!(Pixels::read(&gpu, &video.frame(0.2).unwrap().texture).number(), 105);
    }
}
