//! What is given back once a video is let go, which only its own fields
//! tell.

use std::collections::HashSet;
use std::sync::atomic::AtomicBool;
use std::time::{Duration, Instant};

use super::*;

#[path = "../../tests/common/mod.rs"]
mod common;

use common::{Clip, device};

/// Dropped while it decodes, waits or has only just been opened, a video
/// is not waited for, and its thread ends of itself.
#[test]
fn a_dropped_video_leaves_no_thread() {
    let Some(gpu) = device("a_dropped_video_leaves_no_thread") else { return };
    let mut clip = Clip::new(120, 1, 30);
    (clip.width, clip.height, clip.apart) = (1280, 720, 1000);
    let file = clip.write("dropped");
    for before in ["opened", "decoding", "waiting"] {
        let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
        match before {
            "decoding" => drop(video.try_frame(clip.time(110)).unwrap()),
            "waiting" => {
                video.frame(clip.time(3)).unwrap();
                std::thread::sleep(Duration::from_millis(200));
            }
            _ => {}
        }
        // The thread holds the only other share of what they have between
        // them, and lets it go as it ends.
        let shared = Arc::downgrade(&video.shared);
        assert_eq!(shared.strong_count(), 2);
        drop(video);
        let began = Instant::now();
        while shared.strong_count() > 0 {
            assert!(began.elapsed() < Duration::from_secs(20), "dropped while {before}, its thread went on");
            std::thread::sleep(Duration::from_millis(1));
        }
    }
}

/// Every surface a frame was read from goes back to the decoder once the
/// frame is let go, so a whole clip is read through a handful of them, and
/// a frame that is held keeps its own to itself.
#[test]
fn a_frame_let_go_gives_its_surface_back() {
    let Some(gpu) = device("a_frame_let_go_gives_its_surface_back") else { return };
    let clip = Clip::new(150, 1, 30);
    let file = clip.write("surfaces");
    let (mut reader, _) = Reader::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    let held = reader.next().unwrap().unwrap();
    let kept = surface(&held);
    let mut seen = HashSet::new();
    let mut frames = 1;
    while let Some(frame) = reader.next().unwrap() {
        assert_ne!(surface(&frame), kept, "a surface that is held was drawn over");
        seen.insert(surface(&frame));
        frames += 1;
        // Work submitted is what makes the device look for what is over.
        gpu.queue.submit([]);
    }
    assert_eq!(frames, 150);
    assert!(seen.len() < 50, "{} surfaces were used for {frames} frames", seen.len());
    // A stretch given up in the middle gives back what it held too.
    for _ in 0..200 {
        reader.seek(2.0, &AtomicBool::new(false)).unwrap();
        reader.next().unwrap().unwrap();
    }
}

/// The number the system knows a frame's surface by.
#[allow(unsafe_code)]
fn surface(frame: &Frame) -> u32 {
    use objc2_metal::MTLTexture;
    // SAFETY: the Metal texture is only asked for its surface.
    let texture = unsafe { frame.texture.as_hal::<wgpu::hal::api::Metal>() }.unwrap();
    texture.raw_handle().iosurface().expect("a frame lies on a surface").id()
}
