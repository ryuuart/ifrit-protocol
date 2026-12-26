//! Every frame given to a writer is in the file once, at its own time and
//! as it was given: written, and read back with a `Video`.

mod common;

use std::fs;
use std::path::Path;
use std::process::Command;

use common::{COLORS, Clip, File, Pixels, device_and_ffmpeg, near};
use sigil_compositor::Gpu;
use sigil_video::{Coding, Error, Settings, Video, Writer, Written};

/// The names of the files that are written by themselves and what is asked
/// for beside: every coding in every kind of file, with alpha and without.
const KINDS: [(&str, Option<Coding>, bool); 11] = [
    ("h264.mp4", None, true),
    ("hevc.mp4", Some(Coding::Hevc), true),
    ("prores.mov", None, true),
    ("prores_flat.mov", Some(Coding::ProRes4444), false),
    ("hevc.mov", Some(Coding::Hevc), true),
    ("hevc_flat.mov", None, false),
    ("h264.mov", Some(Coding::H264), true),
    ("vp9.webm", None, true),
    ("vp9_flat.webm", None, false),
    ("animated.gif", None, true),
    ("animated_flat.gif", None, false),
];

/// Numbered frames, whose left half is seen through by a half where
/// `see_through`.
struct Frames {
    clip: Clip,
    settings: Settings,
}

impl Frames {
    fn new(count: i64, frame_rate: (u32, u32), (width, height): (usize, usize), see_through: bool) -> Self {
        let mut clip = Clip::new(count, i64::from(frame_rate.1), frame_rate.0 as i32);
        (clip.width, clip.height) = (width, height);
        clip.coding = if see_through { common::Coding::Vp9WithAlpha } else { common::Coding::Vp9 };
        Self {
            clip,
            settings: Settings::new(width as u32, height as u32, frame_rate),
        }
    }

    /// A frame's bytes, its colour not multiplied by its alpha.
    fn pixels(&self, frame: usize) -> Vec<u8> {
        let mut pixels = vec![0; self.clip.width * self.clip.height * 4];
        self.clip.paint(frame, &mut pixels);
        pixels
    }

    /// Writes them all as one texture that is drawn over as soon as each has
    /// been given.
    fn write(&self, gpu: &Gpu, path: &Path) -> Written {
        let mut writer = Writer::create(path, &self.settings).unwrap();
        let texture = gpu.texture(self.settings.width as u32, self.settings.height as u32, "written").unwrap();
        for frame in 0..self.clip.frames() {
            let mut pixels = self.pixels(frame);
            for pixel in pixels.as_chunks_mut::<4>().0 {
                let alpha = u32::from(pixel[3]);
                for channel in &mut pixel[..3] {
                    *channel = ((u32::from(*channel) * alpha + 127) / 255) as u8;
                }
            }
            fill(gpu, &texture, &pixels);
            writer.write_frame(&gpu.device, &gpu.queue, &texture).unwrap();
            fill(gpu, &texture, &vec![77; pixels.len()]);
        }
        writer.finish().unwrap()
    }
}

fn fill(gpu: &Gpu, texture: &wgpu::Texture, pixels: &[u8]) {
    let layout = wgpu::TexelCopyBufferLayout {
        offset: 0,
        bytes_per_row: Some(texture.width() * 4),
        rows_per_image: None,
    };
    gpu.queue.write_texture(texture.as_image_copy(), pixels, layout, texture.size());
    gpu.queue.submit([]);
}

/// What a frame of the clip looks like once it has been through the coding.
fn seen(color: [u8; 3], alpha: u8, written: &Written) -> [u8; 4] {
    let [red, green, blue] = color.map(|channel| (u32::from(channel) * u32::from(alpha) / 255) as u8);
    match written.coding {
        // Half and more is seen whole.
        Coding::Gif if written.has_alpha => [color[0], color[1], color[2], 255],
        _ => [red, green, blue, if written.has_alpha { alpha } else { 255 }],
    }
}

/// Asks for every frame at the time it was written for and tells its number,
/// so that one that is missing, doubled or out of its place is found.
#[test]
fn every_frame_is_in_the_file_once_at_its_own_time() {
    let Some(gpu) = device_and_ffmpeg("every_frame_is_in_the_file_once_at_its_own_time") else { return };
    for (name, coding, keep_alpha) in KINDS {
        // The rate of film brought to television, and one that a GIF, which
        // tells time in hundredths of a second, has to round.
        for rate in [(24000, 1001), (30, 1)] {
            let mut frames = Frames::new(75, rate, (128, 96), true);
            (frames.settings.coding, frames.settings.keep_alpha) = (coding, keep_alpha);
            let file = File::new(name);
            let written = frames.write(&gpu, file.path());
            assert_eq!(written.frames, 75);
            assert_eq!(written.bytes, fs::metadata(file.path()).unwrap().len());
            assert_eq!(fs::read_dir(file.path().parent().unwrap()).unwrap().count(), 1, "{name}: more than the file is left");

            let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
            let (info, exact) = (video.info().clone(), f64::from(rate.0) / f64::from(rate.1));
            assert_eq!((info.width, info.height), (128, 96), "{name}");
            // Whether a GIF has clear pixels is not known before all are read.
            assert_eq!(info.has_alpha, written.has_alpha || written.coding == Coding::Gif, "{name}");
            assert!((info.frame_rate - exact).abs() < 1e-3, "{name}: {info:?}");
            let tick = if written.coding == Coding::Gif { 0.01 } else { 0.001 };
            assert!((written.duration - 75.0 / exact).abs() < 1e-9);
            assert!((info.duration - written.duration).abs() <= tick, "{name}: {info:?} of {written:?}");
            for wanted in 0..75 {
                let time = wanted as f64 / exact;
                let frame = video.frame(time).unwrap();
                assert!((frame.time - time).abs() <= tick / 2.0 + 1e-6, "{name}: frame {wanted} is at {}", frame.time);
                let pixels = Pixels::read(&gpu, &frame.texture);
                // Its left half is dark enough where it is half seen that
                // half of white is still told from black.
                assert_eq!(pixels.number(), wanted, "{name} at {exact} a second");
                let after = video.frame(time + 0.4 / exact).unwrap();
                assert_eq!(after, frame, "{name}: frame {wanted} stands until the next");
            }
            for (block, color) in COLORS.into_iter().enumerate() {
                let pixels = Pixels::read(&gpu, &video.frame(1.0).unwrap().texture);
                let (found, given) = (pixels.at((block as f64 + 0.5) / 8.0, 0.75), if block < 4 { 128 } else { 255 });
                let wanted = seen(color, given, &written);
                assert!(near(found, wanted), "{name}, colour {block}: {found:?} for {wanted:?}");
            }
        }
    }
}

/// Which coding a name stands for, and whether alpha comes with it.
#[test]
fn a_name_says_how_a_video_is_coded() {
    let Some(gpu) = device_and_ffmpeg("a_name_says_how_a_video_is_coded") else { return };
    for (name, keep_alpha, coding, has_alpha) in [
        ("a.mp4", true, Coding::H264, false),
        ("a.MOV", true, Coding::ProRes4444, true),
        ("a.mov", false, Coding::Hevc, false),
        ("a.webm", true, Coding::Vp9, true),
        ("a.gif", true, Coding::Gif, true),
    ] {
        let mut frames = Frames::new(3, (30, 1), (128, 96), true);
        frames.settings.keep_alpha = keep_alpha;
        let file = File::new(name);
        let written = frames.write(&gpu, file.path());
        assert_eq!((written.coding, written.has_alpha), (coding, has_alpha), "{name}");
    }
}

/// Frames that are one and the same are each in the file all the same.
#[test]
fn a_still_picture_is_as_many_frames_as_were_given() {
    let Some(gpu) = device_and_ffmpeg("a_still_picture_is_as_many_frames_as_were_given") else { return };
    for (name, coding, keep_alpha) in KINDS {
        let mut frames = Frames::new(1, (25, 1), (128, 96), true);
        (frames.settings.coding, frames.settings.keep_alpha) = (coding, keep_alpha);
        let file = File::new(name);
        let mut writer = Writer::create(file.path(), &frames.settings).unwrap();
        for _ in 0..40 {
            writer.write_pixels(&frames.pixels(0)).unwrap();
        }
        writer.finish().unwrap();
        let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
        assert!((video.info().duration - 1.6).abs() < 1e-2, "{name}: {:?}", video.info());
        let times: Vec<_> = (0..40).map(|frame| video.frame(f64::from(frame) / 25.0).unwrap().time).collect();
        for (frame, time) in times.iter().enumerate() {
            assert!((time - frame as f64 / 25.0).abs() < 1e-3, "{name}: {times:?}");
        }
    }
}

/// A file of one frame says the rate it was written at, and that it is one
/// frame of that long.
#[test]
fn a_file_of_one_frame_says_its_rate() {
    let Some(gpu) = device_and_ffmpeg("a_file_of_one_frame_says_its_rate") else { return };
    for (name, coding, keep_alpha) in KINDS {
        for rate in [(25, 1), (50, 1), (24000, 1001)] {
            if name.ends_with(".gif") && rate.1 != 1 {
                continue;
            }
            let mut frames = Frames::new(1, rate, (128, 96), true);
            (frames.settings.coding, frames.settings.keep_alpha) = (coding, keep_alpha);
            let file = File::new(name);
            frames.write(&gpu, file.path());
            let video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
            let (info, exact) = (video.info(), f64::from(rate.0) / f64::from(rate.1));
            assert!((info.frame_rate - exact).abs() < 1e-3, "{name} at {exact}: {info:?}");
            assert!((info.duration * exact - 1.0).abs() < 1e-3, "{name} at {exact}: {info:?}");
        }
    }
}

/// A frame given as bytes comes out as the same frame given as a texture
/// does.
#[test]
fn bytes_and_textures_make_one_file() {
    let Some(gpu) = device_and_ffmpeg("bytes_and_textures_make_one_file") else { return };
    for (name, coding, keep_alpha) in KINDS {
        let mut frames = Frames::new(4, (30, 1), (128, 96), true);
        (frames.settings.coding, frames.settings.keep_alpha) = (coding, keep_alpha);
        let (drawn, told) = (File::new(name), File::new(&format!("told_{name}")));
        frames.write(&gpu, drawn.path());
        let mut writer = Writer::create(told.path(), &frames.settings).unwrap();
        for frame in 0..4 {
            writer.write_pixels(&frames.pixels(frame)).unwrap();
        }
        writer.finish().unwrap();
        let [drawn, told] = [drawn, told].map(|file| {
            let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
            Pixels::read(&gpu, &video.frame(0.1).unwrap().texture)
        });
        assert_eq!((drawn.number(), told.number()), (3, 3), "{name}");
        for block in 0..8 {
            let at = |pixels: &Pixels| pixels.at((f64::from(block) + 0.5) / 8.0, 0.75);
            assert!(near(at(&drawn), at(&told)), "{name}, colour {block}: {:?} and {:?}", at(&drawn), at(&told));
        }
    }
}

/// What a decoder gives, which is in another order of colours than what is
/// drawn here, is written as well.
#[test]
fn a_frame_of_a_video_is_written_as_it_is() {
    let Some(gpu) = device_and_ffmpeg("a_frame_of_a_video_is_written_as_it_is") else { return };
    let mut frames = Frames::new(5, (30, 1), (128, 96), true);
    frames.settings.keep_alpha = true;
    let (from, to) = (File::new("from.webm"), File::new("to.webm"));
    frames.write(&gpu, from.path());
    let mut video = Video::open(from.path(), &gpu.device, &gpu.queue).unwrap();
    let mut writer = Writer::create(to.path(), &frames.settings).unwrap();
    for frame in 0..5 {
        let frame = video.frame(f64::from(frame) / 30.0).unwrap();
        writer.write_frame(&gpu.device, &gpu.queue, &frame.texture).unwrap();
    }
    writer.finish().unwrap();
    let mut again = Video::open(to.path(), &gpu.device, &gpu.queue).unwrap();
    let pixels = Pixels::read(&gpu, &again.frame(0.1).unwrap().texture);
    assert_eq!(pixels.number(), 3);
    assert!(near(pixels.at(6.5 / 8.0, 0.75), [200, 90, 30, 255]), "{:?}", pixels.at(6.5 / 8.0, 0.75));
}

/// Sizes that divide by nothing are written by the codings that can, whole
/// to the last row and column, and refused in words by those that cannot.
#[test]
fn a_size_of_odd_sides_is_written_or_refused() {
    let Some(gpu) = device_and_ffmpeg("a_size_of_odd_sides_is_written_or_refused") else { return };
    for (name, coding, keep_alpha) in KINDS {
        let mut frames = Frames::new(6, (30, 1), (161, 121), false);
        (frames.settings.coding, frames.settings.keep_alpha) = (coding, keep_alpha);
        let file = File::new(name);
        if name.starts_with('h') {
            let problem = Writer::create(file.path(), &frames.settings).unwrap_err();
            assert!(matches!(problem, Error::Unfit { .. }), "{problem:?}");
            assert!(problem.to_string().contains("162 by 122"), "{problem}");
            assert!(!file.path().exists());
            continue;
        }
        frames.write(&gpu, file.path());
        let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
        assert_eq!((video.info().width, video.info().height), (161, 121), "{name}");
        let pixels = Pixels::read(&gpu, &video.frame(5.0 / 30.0).unwrap().texture);
        assert_eq!(pixels.number(), 5, "{name}");
        assert!(near(pixels.at(0.999, 0.999), [30, 90, 200, 255]), "{name}: {:?}", pixels.at(0.999, 0.999));
    }
}

/// A file told how wide it is holds each frame made smaller, as a texture
/// and as bytes alike, whole but for what is over at the bottom.
#[test]
fn a_file_is_as_wide_as_it_is_told() {
    let Some(gpu) = device_and_ffmpeg("a_file_is_as_wide_as_it_is_told") else { return };
    for (name, coding, keep_alpha) in KINDS {
        let mut frames = Frames::new(4, (30, 1), (240, 163), false);
        (frames.settings.coding, frames.settings.keep_alpha) = (coding, keep_alpha);
        let (drawn, told) = (File::new(name), File::new(&format!("told_{name}")));
        // The same width with an even height, and one that is no whole part.
        for (across, down, even) in [(240, 163, 162), (150, 101, 100)] {
            frames.settings.written_width = Some(across);
            let down = if name.starts_with('h') { even } else { down };
            let written = frames.write(&gpu, drawn.path());
            assert_eq!(written.frames, 4);
            let mut writer = Writer::create(told.path(), &frames.settings).unwrap();
            (0..4).for_each(|frame| writer.write_pixels(&frames.pixels(frame)).unwrap());
            writer.finish().unwrap();
            for file in [&drawn, &told] {
                let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
                assert_eq!((video.info().width, video.info().height), (across, down), "{name}");
                let pixels = Pixels::read(&gpu, &video.frame(0.1).unwrap().texture);
                assert_eq!(pixels.number(), 3, "{name}");
                for (block, color) in COLORS.into_iter().enumerate() {
                    let (found, wanted) = (pixels.at((block as f64 + 0.5) / 8.0, 0.75), seen(color, 255, &written));
                    assert!(near(found, wanted), "{name}, colour {block}: {found:?} for {wanted:?}");
                }
                assert!(near(pixels.at(0.999, 0.999), [30, 90, 200, 255]), "{name}: {:?}", pixels.at(0.999, 0.999));
            }
        }
    }
}

/// Widths whose rows a device lays apart from one another, as large as
/// what is made here.
#[test]
fn a_large_frame_is_written_whole() {
    let Some(gpu) = device_and_ffmpeg("a_large_frame_is_written_whole") else { return };
    for name in ["large.mp4", "large.mov", "large.webm"] {
        let frames = Frames::new(12, (60, 1), (1082, 1920), false);
        let file = File::new(name);
        frames.write(&gpu, file.path());
        let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
        for wanted in [0, 11, 6] {
            let pixels = Pixels::read(&gpu, &video.frame(f64::from(wanted) / 60.0).unwrap().texture);
            assert_eq!(pixels.number(), wanted as usize, "{name}");
            assert!(near(pixels.at(0.999, 0.999), [30, 90, 200, 255]), "{name}: {:?}", pixels.at(0.999, 0.999));
        }
    }
}

/// Every two seconds there is a frame that is decoded without another, its
/// alpha too, so that no seek has far to go.
#[test]
fn a_file_is_decoded_from_every_second_second() {
    let Some(gpu) = device_and_ffmpeg("a_file_is_decoded_from_every_second_second") else { return };
    let frames = Frames::new(75, (12, 1), (128, 96), true);
    let file = File::new("sought.webm");
    frames.write(&gpu, file.path());
    let told = Command::new("ffprobe")
        .args(["-v", "error", "-show_entries", "packet=flags", "-of", "csv=p=0"])
        .arg(file.path())
        .output()
        .unwrap();
    let told = String::from_utf8(told.stdout).unwrap();
    let alone: Vec<_> = told.lines().enumerate().filter(|(_, flags)| flags.starts_with('K')).map(|(at, _)| at).collect();
    assert_eq!(alone, [0, 24, 48, 72]);
    for start in ["2", "4", "6"] {
        let decoded = Command::new("ffmpeg")
            .args(["-nostdin", "-v", "error", "-c:v", "libvpx-vp9", "-noaccurate_seek", "-ss", start, "-i"])
            .arg(file.path())
            .args(["-f", "null", "-"])
            .output()
            .unwrap();
        assert!(decoded.status.success() && decoded.stderr.is_empty(), "{}", String::from_utf8_lossy(&decoded.stderr));
    }
    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    for wanted in [74, 3, 50, 24, 0] {
        let frame = video.frame(wanted as f64 / 12.0).unwrap();
        assert_eq!(Pixels::read(&gpu, &frame.texture).number(), wanted);
    }
}

/// What the numbers of a frame mean is written beside them, for a player
/// that asks.
#[test]
fn a_file_says_what_its_colours_are() {
    let Some(gpu) = device_and_ffmpeg("a_file_says_what_its_colours_are") else { return };
    for (name, coding, keep_alpha) in KINDS {
        let mut frames = Frames::new(3, (30, 1), (128, 96), false);
        (frames.settings.coding, frames.settings.keep_alpha) = (coding, keep_alpha);
        let file = File::new(name);
        if frames.write(&gpu, file.path()).coding == Coding::Gif {
            continue;
        }
        let told = Command::new("ffprobe")
            .args(["-v", "error", "-show_entries", "stream=color_space,color_primaries,color_transfer", "-of", "flat"])
            .arg(file.path())
            .output()
            .unwrap();
        let told = String::from_utf8(told.stdout).unwrap();
        for said in ["color_space=\"bt709\"", "color_primaries=\"bt709\"", "color_transfer=\"iec61966-2-1\""] {
            assert!(told.contains(said), "{name} says {told}");
        }
    }
}

/// A file takes the bits it is told to, about.
#[test]
fn a_bit_rate_is_kept_to() {
    let Some(gpu) = device_and_ffmpeg("a_bit_rate_is_kept_to") else { return };
    // Pictures that no coding makes small.
    let mut noise = vec![0_u8; 320 * 240 * 4];
    let mut state = 1_u32;
    for (name, coding) in [("noise.mp4", None), ("noise.mov", Some(Coding::Hevc)), ("noise.webm", None)] {
        let mut settings = Settings::new(320, 240, (30, 1));
        (settings.coding, settings.keep_alpha) = (coding, false);
        let [less, more] = [500_000, 4_000_000].map(|bits| {
            settings.bit_rate = Some(bits);
            let file = File::new(name);
            let mut writer = Writer::create(file.path(), &settings).unwrap();
            for _ in 0..60 {
                for byte in &mut noise {
                    state = state.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
                    *byte = (state >> 24) as u8;
                }
                writer.write_pixels(&noise).unwrap();
            }
            writer.finish().unwrap().bytes
        });
        assert!(more * 2 > less * 3, "{name}: {less} bytes and {more}");
    }
    drop(gpu);
}

/// A frame that is not one of the video's is refused, and the video goes on
/// without it.
#[test]
fn a_frame_of_another_size_is_refused_and_not_missed() {
    let Some(gpu) = device_and_ffmpeg("a_frame_of_another_size_is_refused_and_not_missed") else { return };
    for name in ["sizes.mp4", "sizes.webm"] {
        let frames = Frames::new(4, (30, 1), (128, 96), false);
        let file = File::new(name);
        let mut writer = Writer::create(file.path(), &frames.settings).unwrap();
        for frame in 0..4 {
            let other = gpu.texture(64, 96, "other").unwrap();
            let problem = writer.write_frame(&gpu.device, &gpu.queue, &other).unwrap_err();
            assert!(matches!(problem, Error::WrongFrame { .. }), "{problem:?}");
            let said = problem.to_string();
            assert!(said.contains("64 by 96") && said.contains("128 by 96") && said.contains(name), "{said}");
            let problem = writer.write_pixels(&[0; 12]).unwrap_err();
            assert!(matches!(problem, Error::WrongFrame { .. }), "{problem:?}");
            writer.write_pixels(&frames.pixels(frame)).unwrap();
        }
        let light = gpu.device.create_texture(&wgpu::TextureDescriptor {
            label: None,
            size: gpu.texture(128, 96, "size").unwrap().size(),
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: wgpu::TextureFormat::Rgba16Float,
            usage: wgpu::TextureUsages::TEXTURE_BINDING,
            view_formats: &[],
        });
        let problem = writer.write_frame(&gpu.device, &gpu.queue, &light).unwrap_err();
        assert!(problem.to_string().contains("Rgba16Float"), "{problem}");
        assert_eq!(writer.finish().unwrap().frames, 4);
        let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
        for wanted in 0..4 {
            let frame = video.frame(wanted as f64 / 30.0).unwrap();
            assert_eq!(Pixels::read(&gpu, &frame.texture).number(), wanted);
        }
    }
}

/// What cannot be written is refused before anything is, and nothing is
/// there afterwards.
#[test]
fn what_cannot_be_written_is_refused_at_once() {
    let folder = File::new("nothing");
    let folder = folder.path().parent().unwrap();
    let settings = Settings::new(128, 96, (30, 1));
    let refused = |name: &str, settings: &Settings| Writer::create(folder.join(name), settings).unwrap_err();

    for name in ["a.avi", "a", ".mp4"] {
        let problem = refused(name, &settings);
        assert!(matches!(problem, Error::UnknownExtension { .. }), "{problem:?}");
        assert!(problem.to_string().contains(".mp4, .mov, .webm, .gif, .webp"), "{problem}");
        assert!(!Writer::knows(name));
    }
    assert!(["a.mp4", "a.MOV", "no such folder/a.webm", "a.b.gif", "a.webp"].iter().all(Writer::knows));
    let problem = refused("no such folder/a.mp4", &settings);
    assert!(matches!(problem, Error::NotWritable { .. }) && problem.to_string().contains("no such folder"), "{problem}");
    fs::create_dir(folder.join("folder.mp4")).unwrap();
    let problem = refused("folder.mp4", &settings);
    assert!(matches!(problem, Error::NotWritable { .. }), "{problem:?}");
    fs::remove_dir(folder.join("folder.mp4")).unwrap();

    for (across, said) in [(0, "at least 1 pixel wide"), (129, "128 pixels wide, and are not made larger to be 129"), (63, "both sides are even")] {
        let problem = refused("a.mp4", &Settings { written_width: Some(across), ..settings.clone() });
        assert!(matches!(problem, Error::Unfit { .. }) && problem.to_string().contains(said), "{problem}");
    }

    for (name, quality, most_bytes, said) in [
        ("a.mp4", Some(0.5), None, "a .webp or a .gif, and not of a .mp4"),
        ("a.webm", None, Some(1000), "and not of a .webm"),
        ("a.gif", Some(1.5), None, "from 0, the smallest file, to 1, not 1.5"),
        ("a.gif", Some(f64::NAN), None, "not NaN"),
        ("a.gif", None, Some(0), "0 bytes"),
    ] {
        let problem = refused(name, &Settings { quality, most_bytes, ..settings.clone() });
        assert!(matches!(problem, Error::Unfit { .. }) && problem.to_string().contains(said), "{problem}");
    }

    let asked = |width, height, rate, coding, bit_rate| Settings {
        coding,
        bit_rate,
        ..Settings::new(width, height, rate)
    };
    for (name, settings, said) in [
        ("a.mp4", asked(0, 96, (30, 1), None, None), "0 by 96"),
        ("a.mp4", asked(127, 96, (30, 1), None, None), "128 by 96 is, or a width of 126 said of the file"),
        ("a.mp4", asked(128, 96, (0, 1), None, None), "0/1"),
        ("a.mp4", asked(128, 96, (30, 0), None, None), "30/0"),
        ("a.mp4", asked(8194, 96, (30, 1), None, None), "at most 8192"),
        ("a.mov", asked(128, 70_000, (30, 1), None, None), "at most 65535"),
        ("a.gif", asked(128, 96, (60, 1), None, None), "more than 50"),
        ("a.gif", asked(128, 96, (1, 1000), None, None), "at most 655 seconds"),
        ("a.webm", asked(128, 96, (2000, 1), None, None), "more than 1000"),
        ("a.webp", asked(128, 96, (100, 1), None, None), "more than 90"),
        ("a.webp", asked(16384, 96, (30, 1), None, None), "at most 16383"),
        ("a.webp", asked(128, 96, (1, 20_000), None, None), "at most 16777 seconds"),
        ("a.webp", asked(128, 96, (30, 1), None, Some(1_000_000)), "WebP takes the bits"),
        ("a.mp4", asked(128, 96, (30, 1), Some(Coding::Vp9), None), "a .mp4 file holds H.264 or HEVC, not VP9"),
        ("a.webm", asked(128, 96, (30, 1), Some(Coding::H264), None), "a .webm file holds VP9, not H.264"),
        ("a.mov", asked(128, 96, (30, 1), None, Some(1_000_000)), "ProRes 4444 takes the bits"),
        ("a.mp4", asked(128, 96, (30, 1), None, Some(0)), "0 bits"),
    ] {
        let problem = refused(name, &settings);
        assert!(matches!(problem, Error::Unfit { .. }), "{problem:?}");
        assert!(problem.to_string().contains(said), "{problem}");
    }
    assert_eq!(fs::read_dir(folder).unwrap().count(), 0, "something is left");
}

/// Until it is whole a video is not at its path, and what was there is.
#[test]
fn a_file_is_replaced_only_by_a_whole_one() {
    let Some(gpu) = device_and_ffmpeg("a_file_is_replaced_only_by_a_whole_one") else { return };
    for name in ["there.mp4", "there.webm"] {
        let frames = Frames::new(9, (30, 1), (128, 96), false);
        let file = File::new(name);
        let folder = file.path().parent().unwrap();
        fs::write(file.path(), "what was there").unwrap();
        for given in [0, 1, 9] {
            let mut writer = Writer::create(file.path(), &frames.settings).unwrap();
            for frame in 0..given {
                writer.write_pixels(&frames.pixels(frame)).unwrap();
            }
            drop(writer);
            assert_eq!(fs::read(file.path()).unwrap(), b"what was there");
            assert_eq!(fs::read_dir(folder).unwrap().count(), 1, "{name}: half a file is left after {given} frames");
        }
        // Of no frames there is no video.
        let problem = Writer::create(file.path(), &frames.settings).unwrap().finish().unwrap_err();
        assert!(matches!(problem, Error::Encode { .. }) && problem.to_string().contains("no frame"), "{problem}");
        assert_eq!(fs::read(file.path()).unwrap(), b"what was there");

        frames.write(&gpu, file.path());
        assert!(Video::open(file.path(), &gpu.device, &gpu.queue).is_ok());
        assert_eq!(fs::read_dir(folder).unwrap().count(), 1);
    }
}

/// A writer goes from the thread that made it to another, as a host that
/// waits for it elsewhere asks.
#[test]
fn a_writer_is_no_threads_own() {
    fn sent<T: Send>() {}
    sent::<Writer>();
}
