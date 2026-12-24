//! A file the system reads and ffmpeg reads too is one video, whichever
//! reads it.

use std::path::Path;
use std::process::Command;
use std::sync::Arc;

use super::*;
use crate::coding::Plan;
use crate::deliver::Alpha;
use crate::{Settings, Writer};
use crate::common::{Clip, Coding, File as Written, Pixels, device_and_ffmpeg};

/// Reads the clip both ways: what they say of it agrees, every frame has
/// the same number, and the colours the same values but for what
/// converting them rounds.
fn both_read_the_same(gpu: &sigil_compositor::Gpu, path: &Path, name: &str) {
    reads_as(gpu, path, path, name);
}

/// As [`both_read_the_same`], with `path` for ffmpeg to read and `system`,
/// the same pictures, for the system.
fn reads_as(gpu: &sigil_compositor::Gpu, path: &Path, system: &Path, name: &str) {
    let closing = Arc::default();
    let (mut apple, theirs) = crate::apple::Reader::open(system, &gpu.device, &gpu.queue, &closing).unwrap();
    let (mut ffmpeg, ours) = Reader::open(Source::open(path).unwrap(), &gpu.device, &gpu.queue, &closing).unwrap();
    assert!((ours.info.duration - theirs.info.duration).abs() < 2e-3, "{name}: {ours:?}, {theirs:?}");
    assert!((ours.info.frame_rate - theirs.info.frame_rate).abs() < 1e-3, "{name}: {ours:?}, {theirs:?}");
    let (width, height) = (theirs.info.width, theirs.info.height);
    assert_eq!((ours.info.width, ours.info.height), (width, height), "{name}");
    assert_eq!((ours.info.has_alpha, ours.info.has_sound), (theirs.info.has_alpha, theirs.info.has_sound), "{name}");
    for time in [None, Some(0.21)] {
        if let Some(time) = time {
            apple.seek(time).unwrap();
            ffmpeg.seek(time).unwrap();
        }
        // Each may begin a frame or two before the time it is told.
        let (mut before, mut other) = (ffmpeg.next().unwrap(), apple.next().unwrap());
        while let (Some(ours), Some(theirs)) = (&before, &other)
            && (ours.time - theirs.time).abs() > 1e-3
        {
            if ours.time < theirs.time {
                before = ffmpeg.next().unwrap();
            } else {
                other = apple.next().unwrap();
            }
        }
        let mut read = 0;
        while let Some(theirs) = other {
            let ours = before.unwrap();
            assert!((ours.time - theirs.time).abs() < 1e-3, "{name}: {} and {}", ours.time, theirs.time);
            let ours = Pixels::read(gpu, &ours.texture);
            let theirs = Pixels::read(gpu, &theirs.texture);
            for at in 0..64 {
                let (across, down) = ((f64::from(at % 8) + 0.5) / 8.0, (f64::from(at / 8) + 0.5) / 8.0);
                let (ours, theirs) = (ours.at(across, down), theirs.at(across, down));
                let near = ours.iter().zip(theirs).all(|(one, other)| one.abs_diff(other) <= 4);
                assert!(near, "{name}: at {across}, {down} there is {ours:?} and {theirs:?}");
            }
            (before, other) = (ffmpeg.next().unwrap(), apple.next().unwrap());
            read += 1;
        }
        assert!(before.is_none() && read >= 5, "{name}");
    }
}

#[test]
fn a_file_is_one_video_whichever_reads_it() {
    let Some(gpu) = device_and_ffmpeg("a_file_is_one_video_whichever_reads_it") else { return };
    let plain = Clip::new(12, 1, 30);
    let mut turned = plain.clone();
    turned.transform = [0.0, 1.0, -1.0, 0.0, 96.0, 0.0];
    let mut mirrored = plain.clone();
    mirrored.transform = [-1.0, 0.0, 0.0, 1.0, 128.0, 0.0];
    let mut shaped = plain.clone();
    shaped.pixel = (2, 1);
    let mut shaped_and_turned = turned.clone();
    shaped_and_turned.pixel = (2, 1);
    let mut wide = plain.clone();
    wide.wide = true;
    let mut heard = plain.clone();
    heard.sound = true;
    let mut film = Clip::new(12, 1001, 24000);
    film.coding = Coding::ProRes4444;
    for (name, clip) in [
        ("plain", plain),
        ("turned", turned),
        ("mirrored", mirrored),
        ("shaped", shaped),
        ("shaped_and_turned", shaped_and_turned),
        ("wide", wide),
        ("heard", heard),
        ("film", film),
    ] {
        both_read_the_same(&gpu, clip.write(&format!("both_{name}")).path(), name);
    }
}

/// A file that marks a part of its pictures to be seen shows that part.
#[test]
fn only_what_is_meant_to_be_seen_is_shown() {
    let Some(gpu) = device_and_ffmpeg("only_what_is_meant_to_be_seen_is_shown") else { return };
    let mut part = Clip::new(12, 1, 30);
    part.seen = Some((64, 96));
    let part = part.write("part");
    let file = Written::new("part.mkv");
    let made = Command::new("ffmpeg")
        .args(["-nostdin", "-loglevel", "error", "-y", "-i"])
        .arg(part.path())
        // The shape of a pixel is said again, because ffmpeg takes it from
        // the whole of a picture and the size of what is seen.
        .args(["-c", "copy", "-aspect", "4:3"])
        .arg(file.path())
        .status()
        .unwrap();
    assert!(made.success());
    reads_as(&gpu, file.path(), part.path(), "part");
}

/// Pictures that are large or small and of which the file says nothing, and
/// those of which it says something else, are taken as the system takes
/// them.
#[test]
fn colour_is_read_as_the_system_reads_it() {
    let Some(gpu) = device_and_ffmpeg("colour_is_read_as_the_system_reads_it") else { return };
    let mut plain = Clip::new(12, 1, 30);
    (plain.width, plain.height) = (1920, 1080);
    let plain = plain.write("plain");
    for (name, size, pixels, tags) in [
        ("untagged", "640:480", "yuv420p", ""),
        ("untagged_high", "1280:720", "yuv420p", ""),
        ("untagged_tall", "720:1280", "yuv420p", ""),
        ("television", "640:480", "yuv420p", ",setparams=color_primaries=smpte170m:color_trc=smpte170m:colorspace=smpte170m"),
        ("broad", "640:480", "yuv420p", ",setparams=color_primaries=bt2020:color_trc=bt709:colorspace=bt2020nc"),
        ("full", "640:480", "yuvj420p", ""),
    ] {
        let file = Written::new(&format!("{name}.mp4"));
        let made = Command::new("ffmpeg")
            .args(["-nostdin", "-loglevel", "error", "-y", "-i"])
            .arg(plain.path())
            .args(["-vf", &format!("scale={size},format={pixels},setparams=color_primaries=unknown:color_trc=unknown:colorspace=unknown{tags}")])
            .args(["-c:v", "h264_videotoolbox", "-b:v", "8M"])
            .arg(file.path())
            .status()
            .unwrap();
        assert!(made.success());
        both_read_the_same(&gpu, file.path(), name);
    }
}

/// What the Mac's own writer writes here is written by ffmpeg where there is
/// none, to files that hold the same.
#[test]
fn ffmpeg_writes_what_the_system_does() {
    let Some(gpu) = device_and_ffmpeg("ffmpeg_writes_what_the_system_does") else { return };
    let encoders = Command::new("ffmpeg").args(["-hide_banner", "-encoders"]).output().unwrap();
    let encoders = String::from_utf8_lossy(&encoders.stdout).into_owned();
    for (name, coding, encoder, alpha) in [
        ("h264.mp4", crate::Coding::H264, "libx264", Alpha::Flattened),
        ("hevc.mov", crate::Coding::Hevc, "libx265", Alpha::Flattened),
        ("prores.mov", crate::Coding::ProRes4444, "prores_ks", Alpha::Straight),
    ] {
        if !encoders.contains(encoder) {
            use std::io::Write as _;
            let _ = writeln!(std::io::stderr(), "skipped: ffmpeg_writes_what_the_system_does: ffmpeg has no {encoder}");
            continue;
        }
        let mut clip = Clip::new(70, 1001, 24000);
        clip.coding = Coding::ProRes4444;
        let mut settings = Settings::new(128, 96, (24000, 1001));
        settings.coding = Some(coding);
        let file = Written::new(name);
        let mut plan = Plan::of(file.path(), &settings).unwrap();
        (plan.by_the_system, plan.alpha) = (false, alpha);
        let mut writer = Writer::begin(file.path().to_owned(), plan).unwrap();
        let mut pixels = vec![0; 128 * 96 * 4];
        for frame in 0..70 {
            clip.paint(frame, &mut pixels);
            writer.write_pixels(&pixels).unwrap();
        }
        assert_eq!(writer.finish().unwrap().frames, 70);
        both_read_the_same(&gpu, file.path(), name);
        let mut video = crate::Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
        assert!((video.info().duration - clip.time(70)).abs() < 1e-3, "{name}: {:?}", video.info());
        for wanted in 0..70 {
            let frame = video.frame(clip.time(wanted)).unwrap();
            let pixels = Pixels::read(&gpu, &frame.texture);
            assert_eq!(pixels.number(), wanted, "{name}");
            let found = pixels.at(6.5 / 8.0, 0.75);
            assert!(crate::common::near(found, [200, 90, 30, 255]), "{name}: {found:?}");
        }
    }
}
