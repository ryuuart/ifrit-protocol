//! A clip, which is an animated WebP or a GIF: read back, small, and as
//! small as it is told to be.

mod common;

use std::fs;
use std::ops::ControlFlow;
use std::path::Path;

use common::{Clip, Coding, File, Pixels, device_and_ffmpeg, near};
use sigil_video::{Error, Settings, Video, Writer, Written};
use webp_animation::Decoder;

const SIZE: (usize, usize) = (128, 96);

/// The settings of a clip of the size that is painted here.
fn settings(frames_a_second: u32) -> Settings {
    Settings::new(SIZE.0 as u32, SIZE.1 as u32, (frames_a_second, 1))
}

fn write(path: &Path, settings: &Settings, frames: impl IntoIterator<Item = Vec<u8>>) -> Result<Written, Error> {
    let mut writer = Writer::create(path, settings)?;
    frames.into_iter().try_for_each(|frame| writer.write_pixels(&frame))?;
    writer.finish()
}

/// Frames that carry their number, the left half of each seen through by a
/// half.
fn numbered(count: usize) -> impl Iterator<Item = Vec<u8>> {
    let mut clip = Clip::new(count as i64, 1, 30);
    clip.coding = Coding::Vp9WithAlpha;
    (0..count).map(move |frame| {
        let mut pixels = vec![0; SIZE.0 * SIZE.1 * 4];
        clip.paint(frame, &mut pixels);
        pixels
    })
}

/// A number after another, each as good as chance.
fn chance(state: &mut u32) -> u8 {
    *state = state.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
    (*state >> 24) as u8
}

/// A ground of noise that stands still where `still`, and otherwise is new
/// in each frame, under a white block that moves.
fn noisy(count: usize, still: bool) -> impl Iterator<Item = Vec<u8>> {
    let mut state = 1;
    let mut ground = Vec::new();
    (0..count).map(move |frame| {
        if ground.is_empty() || !still {
            ground = (0..SIZE.0 * SIZE.1).flat_map(|_| [chance(&mut state), chance(&mut state), chance(&mut state), 255]).collect();
        }
        let mut pixels = ground.clone();
        for row in 40..48 {
            let at = (row * SIZE.0 + frame * 4) * 4;
            pixels[at..at + 32].fill(255);
        }
        pixels
    })
}

/// What a WebP file holds: each frame's pixels and when it is over, in
/// thousandths of a second.
fn read(path: &Path) -> Vec<(Vec<u8>, i32)> {
    let frames = read_any(path);
    assert!(frames.iter().all(|(pixels, _)| pixels.len() == SIZE.0 * SIZE.1 * 4));
    frames
}

/// As [`read`], of a file of any size.
fn read_any(path: &Path) -> Vec<(Vec<u8>, i32)> {
    let file = fs::read(path).unwrap();
    let decoder = Decoder::new(&file).unwrap();
    decoder.into_iter().map(|frame| (frame.data().to_vec(), frame.timestamp())).collect()
}

fn at(pixels: &[u8], x: usize, y: usize) -> [u8; 4] {
    pixels[(y * SIZE.0 + x) * 4..][..4].try_into().unwrap()
}

/// The bytes that follow `mark` in a file.
fn after(path: &Path, mark: &[u8], count: usize) -> Vec<u8> {
    let file = fs::read(path).unwrap();
    let start = file.windows(mark.len()).position(|bytes| bytes == mark).expect("the mark is in the file") + mark.len();
    file[start..start + count].to_vec()
}

fn files_beside(path: &Path) -> usize {
    fs::read_dir(path.parent().unwrap()).unwrap().count()
}

#[test]
fn a_webp_holds_every_frame_at_its_time_and_loops() {
    for quality in [None, Some(1.0)] {
        let file = File::new("numbered.webp");
        let written = write(file.path(), &Settings { quality, ..settings(30) }, numbered(20)).unwrap();
        assert_eq!((written.width, written.height, written.frame_rate, written.frames), (128, 96, (30, 1), 20));
        assert_eq!((written.quality, written.has_alpha), (Some(quality.unwrap_or(0.75)), true));
        assert_eq!(written.bytes, fs::metadata(file.path()).unwrap().len());
        let frames = read(file.path());
        assert_eq!(frames.iter().map(|(_, end)| *end).collect::<Vec<_>>(), (1..=20).map(|frame| (frame as f64 * 1000.0 / 30.0).round() as i32).collect::<Vec<_>>());
        for ((pixels, end), given) in frames.iter().zip(numbered(20)) {
            // The upper half carries the number, white or black, and the
            // blocks are far apart enough to be told.
            for block in 0..8 {
                let (found, wanted) = (at(pixels, block * 16 + 8, 24), at(&given, block * 16 + 8, 24));
                assert!(found[1].abs_diff(wanted[1]) < 60 && found[3] == wanted[3], "{end}, block {block}: {found:?} for {wanted:?}");
            }
            assert!(quality != Some(1.0) || *pixels == given, "nothing is lost at the best there is");
        }
        // The colour behind it, then how often it is played: 0 is for ever.
        assert_eq!(after(file.path(), b"ANIM", 10)[8..], [0, 0]);
    }
}

#[test]
fn a_webp_of_frames_that_are_the_same_is_one_that_stands_as_long() {
    let file = File::new("still.webp");
    let written = write(file.path(), &settings(25), std::iter::repeat_n(numbered(1).next().unwrap(), 40)).unwrap();
    assert_eq!((written.frames, written.duration), (40, 1.6));
    assert!(read(file.path()).len() <= 2, "each is there but in name");
}

/// A picture that grows lighter by next to nothing from one frame to the
/// next has done so all the same by the end.
#[test]
fn a_slow_change_is_not_lost() {
    let file = File::new("slow.webp");
    // It is one that takes bytes to draw again, so that leaving it is worth
    // more than coding it, between two corners that blink, for which every
    // frame is coded.
    let mut state = 1;
    let ground: Vec<u8> = (0..SIZE.0 * SIZE.1).map(|_| chance(&mut state) / 4).collect();
    let lit = |frame: usize| -> Vec<u8> {
        let mut shades: Vec<u8> = ground.iter().map(|shade| shade + 3 * frame as u8).collect();
        let last = shades.len() - 9;
        for corner in [0, last] {
            shades[corner..corner + 9].fill(if frame.is_multiple_of(2) { 255 } else { 0 });
        }
        shades.into_iter().flat_map(|shade| [shade, shade, shade, 255]).collect()
    };
    let middle = |pixels: &[u8]| pixels.iter().step_by(4).map(|value| f64::from(*value)).sum::<f64>() / (SIZE.0 * SIZE.1) as f64;
    for quality in [None, Some(0.3)] {
        write(file.path(), &Settings { quality, ..settings(30) }, (0..60).map(lit)).unwrap();
        let (last, _) = read(file.path()).pop().unwrap();
        let (found, given) = (middle(&last), middle(&lit(59)));
        assert!((found - given).abs() < 16.0, "{found} for {given} at {quality:?}");
    }
}

/// A soft light that passes over a smooth ground leaves nothing behind: each
/// part of the ground is as light as it was given once the light has gone by.
#[test]
fn a_light_that_passes_leaves_no_stain() {
    let Some(gpu) = device_and_ffmpeg("a_light_that_passes_leaves_no_stain") else { return };
    // It is as wide as the frame, falls off to nothing at both sides, and has
    // left the frame at the last.
    let lit = |frame: usize| -> Vec<u8> {
        let middle = frame as f64 * 5.0 - 60.0;
        let light = |x: usize, y: usize| 40.0 * (-((x as f64 - middle).powi(2) + (y as f64 - 48.0).powi(2)) / 1800.0).exp();
        let places = (0..SIZE.1).flat_map(|y| (0..SIZE.0).map(move |x| (x, y)));
        places.flat_map(|(x, y)| [(150.0 + light(x, y)) as u8, 140 + x as u8 / 8, 115, 255]).collect()
    };
    for (name, most) in [("light.webp", 1.6), ("light.gif", 0.9)] {
        let file = File::new(name);
        write(file.path(), &settings(30), (0..60).map(lit)).unwrap();
        let last = if name.ends_with(".webp") {
            read(file.path()).pop().unwrap().0
        } else {
            let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
            let pixels = Pixels::read(&gpu, &video.frame(59.0 / 30.0).unwrap().texture);
            let places = (0..SIZE.1).flat_map(|y| (0..SIZE.0).map(move |x| (x, y)));
            places.flat_map(|(x, y)| pixels.at((x as f64 + 0.5) / SIZE.0 as f64, (y as f64 + 0.5) / SIZE.1 as f64)).collect()
        };
        let given = lit(59);
        let red = |pixels: &[u8], left: usize, top: usize| {
            (0..64).map(|place| f64::from(at(pixels, left + place % 8, top + place / 8)[0])).sum::<f64>() / 64.0
        };
        let blocks = (0..SIZE.1 / 8).flat_map(|y| (0..SIZE.0 / 8).map(move |x| (x * 8, y * 8)));
        let off = blocks.map(|(x, y)| (red(&last, x, y) - red(&given, x, y)).abs()).sum::<f64>() / (16.0 * 12.0);
        assert!(off < most, "{name}: the ground is off by {off}");
    }
}

/// What a texture holds is written, what is clear in it too: a hole that
/// moves is a hole where it is and filled where it was.
#[test]
fn a_clip_is_written_from_textures_and_is_clear_where_they_are() {
    let Some(gpu) = device_and_ffmpeg("a_clip_is_written_from_textures_and_is_clear_where_they_are") else { return };
    for name in ["drawn.webp", "drawn.gif"] {
        let file = File::new(name);
        let mut writer = Writer::create(file.path(), &Settings { quality: Some(1.0), ..settings(10) }).unwrap();
        let texture = gpu.texture(128, 96, "written").unwrap();
        let color = |frame: usize| [40 + 50 * frame as u8, 20, 200, 255];
        for frame in 0..4 {
            let pixels: Vec<u8> = (0..128 * 96).flat_map(|at| if at % 128 / 32 == frame { [0; 4] } else { color(frame) }).collect();
            let layout = wgpu::TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(128 * 4), rows_per_image: None };
            gpu.queue.write_texture(texture.as_image_copy(), &pixels, layout, texture.size());
            gpu.queue.submit([]);
            writer.write_frame(&gpu.device, &gpu.queue, &texture).unwrap();
        }
        writer.finish().unwrap();
        let found: Vec<[[u8; 4]; 4]> = if name.ends_with(".webp") {
            let frames = read(file.path());
            frames.iter().map(|(pixels, _)| [0, 1, 2, 3].map(|part| at(pixels, part * 32 + 16, 50))).collect()
        } else {
            let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
            let mut seen = |frame: usize| {
                let pixels = Pixels::read(&gpu, &video.frame(frame as f64 / 10.0).unwrap().texture);
                [0, 1, 2, 3].map(|part| pixels.at(part as f64 / 4.0 + 0.125, 0.5))
            };
            (0..4).map(&mut seen).collect()
        };
        assert_eq!(found.len(), 4);
        for (frame, parts) in found.into_iter().enumerate() {
            for (part, found) in parts.into_iter().enumerate() {
                let right = if part == frame { found[3] == 0 } else { near(found, color(frame)) };
                assert!(right, "{name}, frame {frame}, part {part}: {found:?}");
            }
        }
    }
}

/// A picture that does not come out at a whole number of pixels covers the
/// last row of its frames in part. The file has the rows that it fills, and
/// none that would be seen through.
#[test]
fn a_row_that_the_picture_covers_in_part_is_not_in_the_file() {
    let Some(gpu) = device_and_ffmpeg("a_row_that_the_picture_covers_in_part_is_not_in_the_file") else { return };
    let in_part = |frame: Vec<u8>| -> Vec<u8> {
        let (last, mut frame) = ((SIZE.1 - 1) * SIZE.0 * 4, frame);
        frame[last..].as_chunks_mut::<4>().0.iter_mut().for_each(|pixel| pixel[3] = 51);
        frame
    };
    for name in ["part.webp", "part.gif"] {
        let file = File::new(name);
        let whole = write(file.path(), &settings(20), noisy(20, true)).unwrap();
        for written_width in [None, Some(128), Some(100)] {
            let asked = Settings { height: 95.2, written_width, ..settings(20) };
            let written = write(file.path(), &asked, noisy(20, true).map(in_part)).unwrap();
            let size = if written_width == Some(100) { (100, 74) } else { (128, 95) };
            assert_eq!((written.width, written.height), size, "{name}");
            assert!(written.bytes < whole.bytes * 11 / 10, "{name}: {written:?} for {whole:?}");
            if name.ends_with(".webp") {
                let decoder = fs::read(file.path()).unwrap();
                let first = Decoder::new(&decoder).unwrap().into_iter().next().unwrap();
                assert!(first.data().as_chunks::<4>().0.iter().all(|pixel| pixel[3] == 255), "{written_width:?}");
            } else {
                let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
                let pixels = Pixels::read(&gpu, &video.frame(0.0).unwrap().texture);
                assert_eq!(pixels.at(0.5, 0.999)[3], 255, "{written_width:?}");
            }
        }
    }
}

/// What stands still takes no bytes after the first frame.
#[test]
fn a_gif_holds_only_what_changed_and_loops() {
    let Some(gpu) = device_and_ffmpeg("a_gif_holds_only_what_changed_and_loops") else { return };
    let [one, many, new] = [(1, true), (20, true), (20, false)].map(|(count, still)| {
        let file = File::new("still.gif");
        let written = write(file.path(), &settings(20), noisy(count, still)).unwrap();
        assert_eq!((written.frames, written.quality), (count as u64, Some(0.75)));
        // How often it is played once more: 0 is for ever.
        assert_eq!(after(file.path(), b"NETSCAPE2.0", 4), [3, 1, 0, 0]);
        let video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
        assert!((video.info().duration - count as f64 / 20.0).abs() < 1e-6, "{:?}", video.info());
        written.bytes
    });
    assert!(many < one * 2, "twenty frames take {many} bytes and one takes {one}");
    assert!(new > one * 10, "noise that is new in every frame takes {new} bytes and one frame {one}");
}

#[test]
fn a_clip_keeps_to_the_bytes_it_may_have() {
    let Some(gpu) = device_and_ffmpeg("a_clip_keeps_to_the_bytes_it_may_have") else { return };
    for name in ["small.webp", "small.gif"] {
        let file = File::new(name);
        let whole = write(file.path(), &settings(30), noisy(30, false)).unwrap();
        let unasked = write(file.path(), &Settings { most_bytes: Some(whole.bytes), ..settings(30) }, noisy(30, false)).unwrap();
        assert_eq!(unasked, whole, "{name}: one that is small enough is left as it is");

        for (part, frames, narrower) in [(0.85, 30, false), (0.02, 10, true)] {
            let most = (whole.bytes as f64 * part) as u64;
            let written = write(file.path(), &Settings { most_bytes: Some(most), ..settings(30) }, noisy(30, false)).unwrap();
            assert!(written.bytes <= most && written.bytes > most / 2, "{name}: {written:?} of {most}");
            assert_eq!(written.bytes, fs::metadata(file.path()).unwrap().len());
            assert!(written.quality < whole.quality, "{name}: {written:?}");
            assert_eq!((written.frames, written.width < 128), (frames, narrower), "{name}: {written:?}");
            assert!((written.duration - 1.0).abs() < 1e-9, "{name}: {written:?}");
            assert_eq!(files_beside(file.path()), 1, "{name}: more than the file is left");
            // It is what it says.
            let video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
            assert_eq!((video.info().width, video.info().height), (written.width, written.height), "{name}");
        }
    }
}

/// A clip lasts as long as what it was made of, also where the frames it
/// keeps, one of every few, do not come out even.
#[test]
fn a_clip_that_gives_up_frames_lasts_as_long() {
    let Some(gpu) = device_and_ffmpeg("a_clip_that_gives_up_frames_lasts_as_long") else { return };
    for name in ["odd.webp", "odd.gif"] {
        let file = File::new(name);
        let written = write(file.path(), &Settings { most_bytes: Some(60_000), ..settings(30) }, noisy(31, false)).unwrap();
        assert_eq!((written.frames, written.frame_rate), (11, (30, 3)), "{name}");
        assert!((written.duration - 31.0 / 30.0).abs() < 1e-9, "{name}: {written:?}");
        let lasts = if name.ends_with(".webp") {
            f64::from(read_any(file.path()).last().unwrap().1) / 1000.0
        } else {
            Video::open(file.path(), &gpu.device, &gpu.queue).unwrap().info().duration
        };
        assert!((lasts - 31.0 / 30.0).abs() < 0.006, "{name} lasts {lasts}");
    }
}

#[test]
fn a_clip_that_cannot_be_so_small_is_refused_and_leaves_what_was_there() {
    let file = File::new("tiny.webp");
    fs::write(file.path(), "what was there").unwrap();
    let problem = write(file.path(), &Settings { most_bytes: Some(200), ..settings(30) }, noisy(6, false)).unwrap_err();
    let Error::TooLarge { most: 200, smallest, .. } = problem else { panic!("{problem:?}") };
    let said = problem.to_string();
    assert!(smallest > 200 && said.contains(&format!("{smallest} bytes")) && said.contains("32 pixels wide"), "{said}");
    assert_eq!(fs::read(file.path()).unwrap(), b"what was there");
    assert_eq!(files_beside(file.path()), 1);
}

/// The frames of a clip that are kept until it is made are never to fill the
/// disk, and one that says how many are to come is told so before the first.
#[test]
fn a_clip_whose_frames_find_no_room_is_refused_before_the_first() {
    let expected_frames = Some(1 << 40);
    let file = File::new("long.webp");
    let problem = Writer::create(file.path(), &Settings { expected_frames, most_bytes: Some(9000), ..settings(30) }).unwrap_err();
    assert!(matches!(problem, Error::Unfit { .. }) && problem.to_string().contains("GB that are free there"), "{problem}");
    assert_eq!(files_beside(&file.path().with_file_name("any")), 0);
    // One that keeps none takes no room.
    drop(Writer::create(file.path(), &Settings { expected_frames, ..settings(30) }).unwrap());
}

#[test]
fn a_clip_given_up_leaves_nothing() {
    for (name, most_bytes) in [("gone.webp", None), ("gone.webp", Some(9000))] {
        let file = File::new(name);
        let mut writer = Writer::create(file.path(), &Settings { most_bytes, ..settings(30) }).unwrap();
        noisy(5, false).for_each(|frame| writer.write_pixels(&frame).unwrap());
        drop(writer);
        assert_eq!(files_beside(&file.path().with_file_name("any")), 0);
    }
}

/// A clip that is made over and over says each time, and is given up, with
/// nothing left, where it is told to be.
#[test]
fn every_attempt_at_a_small_clip_is_told() {
    let file = File::new("told.webp");
    let attempts = |most_bytes, last| {
        let mut writer = Writer::create(file.path(), &Settings { most_bytes, ..settings(30) }).unwrap();
        noisy(5, false).for_each(|frame| writer.write_pixels(&frame).unwrap());
        let mut told = Vec::new();
        let written = writer.finish_with(|attempt| {
            told.push(attempt);
            if attempt == last { ControlFlow::Break(()) } else { ControlFlow::Continue(()) }
        });
        (told, written)
    };
    let (told, problem) = attempts(Some(9000), 2);
    assert_eq!(told, [1, 2]);
    assert!(problem.unwrap_err().to_string().contains("it was given up"));
    assert_eq!(files_beside(&file.path().with_file_name("any")), 0);
    let (told, written) = attempts(Some(9000), 0);
    assert!(told.len() > 4 && told.iter().copied().eq(1..=told.len() as u32), "{told:?}");
    assert!(written.unwrap().bytes <= 9000);
    assert_eq!(attempts(None, 0).0, []);
}

/// A clip of a sketch that runs at sixty frames a second has every other
/// one, is no wider than it is shown and has an end, and a video has it all.
#[test]
fn a_clip_has_no_more_than_it_needs() {
    for (name, rate, step) in [
        ("a.webp", (60, 1), 2),
        ("a.gif", (60, 1), 2),
        ("a.gif", (30, 1), 1),
        ("a.gif", (60_000, 1001), 2),
        ("a.webp", (120, 1), 4),
        ("a.webp", (12, 1), 1),
        ("a.mp4", (120, 1), 1),
    ] {
        assert_eq!(Writer::usual(name, rate).unwrap().step, step, "{name} at {rate:?}");
    }
    let [clip, video] = ["a.gif", "a.mov"].map(|name| Writer::usual(name, (60, 1)).unwrap());
    assert_eq!((clip.most_width, clip.duration), (Some(640), Some(4.0)));
    assert_eq!((video.most_width, video.duration), (None, None));
    for (name, even) in [("a.mp4", true), ("a.mov", false), ("a.webm", false), ("a.gif", false), ("a.webp", false)] {
        assert_eq!(Writer::usual(name, (60, 1)).unwrap().even, even, "{name}");
    }
    assert!(matches!(Writer::usual("a.png", (60, 1)), Err(Error::UnknownExtension { .. })));
}
