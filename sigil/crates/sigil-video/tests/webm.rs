//! A file the system does not open is read through ffmpeg, and the frame
//! asked for at a time is that frame there too, in whatever order it is
//! asked for.

mod common;

use std::process::Command;
use std::time::{Duration, Instant};

use common::{COLORS, Clip, Coding, File, Pixels, device_and_ffmpeg, near};
use sigil_compositor::Gpu;
use sigil_video::{Error, Frame, Playback, Settings, Video, Writer};

fn number(gpu: &Gpu, frame: &Frame) -> usize {
    Pixels::read(gpu, &frame.texture).number()
}

fn open(gpu: &Gpu, file: &File) -> Video {
    Video::open(file.path(), &gpu.device, &gpu.queue).unwrap()
}

fn clip(coding: Coding, frames: i64, ticks: i64, clock: i32) -> Clip {
    let mut clip = Clip::new(frames, ticks, clock);
    clip.coding = coding;
    clip
}

/// Writes `file` with ffmpeg told these words, `|` between them so that one
/// may hold spaces.
fn make(words: &str, file: &File) {
    let mut command = Command::new("ffmpeg");
    command.args(["-nostdin", "-hide_banner", "-loglevel", "error", "-y"]).args(words.split('|')).arg(file.path());
    let status = command.status().unwrap();
    assert!(status.success(), "ffmpeg wrote nothing: {words}");
}

/// Every whole number below `count` once, in an order that jumps about.
fn shuffled(count: usize) -> Vec<usize> {
    // A step that shares no factor with the count visits every one.
    (0..count).map(|at| (at * 37 + 11) % count).collect()
}

/// Asks for every frame of the clip at its own start, in order, backward
/// and jumping about, and between each two.
fn every_frame_is_the_one_asked_for(gpu: &Gpu, clip: &Clip, name: &str) {
    let file = clip.write(name);
    let count = clip.frames();
    for (order, asked) in [
        ("in order", (0..count).collect::<Vec<_>>()),
        ("backward", (0..count).rev().collect()),
        ("jumping about", shuffled(count)),
    ] {
        let mut video = open(gpu, &file);
        for wanted in asked {
            let frame = video.frame(clip.time(wanted)).unwrap();
            assert_eq!(number(gpu, &frame), wanted, "{name}, {order}, at the start of frame {wanted}");
            assert!((frame.time - clip.time(wanted)).abs() < 1e-3, "{name}: frame {wanted} is at {}", frame.time);
            let between = (clip.time(wanted) + clip.time(wanted + 1)) / 2.0;
            let same = video.frame(between).unwrap();
            assert_eq!(same, frame, "{name}, {order}, between frame {wanted} and the next");
        }
    }
}

#[test]
fn every_frame_of_a_vp9_clip_is_the_one_asked_for() {
    let Some(gpu) = device_and_ffmpeg("every_frame_of_a_vp9_clip_is_the_one_asked_for") else { return };
    every_frame_is_the_one_asked_for(&gpu, &clip(Coding::Vp9, 100, 1, 30), "vp9");
}

/// The rate of film brought to television, which no whole number of frames
/// divides a second into, in a file that rounds each time to a thousandth.
#[test]
fn every_frame_of_a_vp8_clip_at_the_rate_of_film_is_the_one_asked_for() {
    let Some(gpu) = device_and_ffmpeg("every_frame_of_a_vp8_clip_at_the_rate_of_film_is_the_one_asked_for") else {
        return;
    };
    let clip = clip(Coding::Vp8, 100, 1001, 24000);
    every_frame_is_the_one_asked_for(&gpu, &clip, "film");
    let file = clip.write("film_again");
    assert!((open(&gpu, &file).info().frame_rate - 24000.0 / 1001.0).abs() < 1e-9);
}

/// A frame that stands for seconds is found from any time it stands at,
/// opened there or come to.
#[test]
fn a_frame_that_stands_for_seconds_is_found_from_inside_it() {
    let Some(gpu) = device_and_ffmpeg("a_frame_that_stands_for_seconds_is_found_from_inside_it") else { return };
    let mut clip = clip(Coding::Vp9, 0, 0, 30);
    // Ten frames of a thirtieth, one of seven seconds, ten of a thirtieth.
    clip.times = (0..=10).chain(220..=230).collect();
    let file = clip.write("long");
    let moments = [(0.2, 6), (0.34, 10), (3.0, 10), (7.3, 10), (7.34, 11), (7.6, 19), (3.0, 10), (0.2, 6), (7.0, 10)];
    for (time, wanted) in moments {
        assert_eq!(number(&gpu, &open(&gpu, &file).frame(time).unwrap()), wanted, "opened at {time}");
    }
    let mut video = open(&gpu, &file);
    for (time, wanted) in moments {
        assert_eq!(number(&gpu, &video.frame(time).unwrap()), wanted, "come to at {time}");
    }
}

/// Before the first frame is the first and after the last the last, also
/// where the sound goes on after the picture.
#[test]
fn a_length_that_was_rounded_comes_round_at_its_last_frame() {
    let Some(gpu) = device_and_ffmpeg("a_length_that_was_rounded_comes_round_at_its_last_frame") else { return };
    for (name, frames, ticks, clock) in [
        ("sixty.webm", 100, 1, 60),
        ("sixty_and_one.webm", 61, 1, 60),
        ("film.webm", 49, 1, 24),
        ("television.webm", 50, 1001, 24000),
        ("thirty.webm", 31, 1, 30),
        ("fast.webm", 121, 1, 120),
        ("fifty.gif", 21, 1, 50),
        ("sixty.mp4", 100, 1, 60),
        // The system reads this one too, and its length is in thousandths.
        ("remade.mp4", 100, 1, 60),
    ] {
        let clip = Clip::new(frames, ticks, clock);
        let file = File::new(name);
        let written = File::new("written.mp4");
        let path = if name == "remade.mp4" { written.path() } else { file.path() };
        let mut writer = Writer::create(path, &Settings::new(128, 96, (clock as u32, ticks as u32))).unwrap();
        let mut pixels = vec![0; 128 * 96 * 4];
        for frame in 0..clip.frames() {
            clip.paint(frame, &mut pixels);
            writer.write_pixels(&pixels).unwrap();
        }
        writer.finish().unwrap();
        if name == "remade.mp4" {
            make(&format!("-i|{}|-c|copy", written.path().display()), &file);
        }
        let mut video = open(&gpu, &file);
        assert!((video.info().duration - clip.time(clip.frames())).abs() < 1e-9, "{name}: {:?}", video.info());
        let mut playback = Playback::new(video.info().duration).unwrap();
        playback.set_looping(0.0, true).unwrap();
        for shown in 0..clip.frames() * 4 {
            let time = playback.current_time(shown as f64 * ticks as f64 / f64::from(clock));
            let found = number(&gpu, &video.frame(time).unwrap());
            assert_eq!(found, shown % clip.frames(), "{name}: the frame shown at {shown}");
        }
    }
}

#[test]
fn both_ends_hold_their_frame() {
    let Some(gpu) = device_and_ffmpeg("both_ends_hold_their_frame") else { return };
    let mut clip = clip(Coding::Vp9, 60, 1, 30);
    clip.sound = true;
    let file = clip.write("ends");
    let longer = File::new("longer.webm");
    let sound = "-f|lavfi|-t|6|-i|anullsrc=r=48000:cl=mono|-map|0:v|-map|1:a|-c:v|copy|-c:a|libopus";
    make(&format!("-i|{}|{sound}", file.path().display()), &longer);
    for (file, duration) in [(&file, 2.0), (&longer, 6.0)] {
        let mut video = open(&gpu, file);
        assert!(video.info().has_sound);
        assert!((video.info().duration - duration).abs() < 0.03, "{:?}", video.info());
        for (time, wanted) in [(-5.0, 0), (1.99, 59), (900.0, 59), (0.0, 0), (5.0, 59), (2.0, 59), (-1e9, 0)] {
            assert_eq!(number(&gpu, &video.frame(time).unwrap()), wanted, "at {time} of {duration}");
        }
    }
}

#[test]
fn a_file_says_what_it_is() {
    let Some(gpu) = device_and_ffmpeg("a_file_says_what_it_is") else { return };
    for (coding, alpha) in
        [(Coding::Vp8, false), (Coding::Vp8WithAlpha, true), (Coding::Vp9, false), (Coding::Vp9WithAlpha, true)]
    {
        let mut clip = clip(coding, 24, 1, 30);
        // Pixels twice as wide as they are high, and an odd number of them.
        (clip.width, clip.height, clip.pixel) = (161, 121, (2, 1));
        let file = clip.write(&format!("info_{coding:?}"));
        let mut video = open(&gpu, &file);
        let info = video.info().clone();
        assert_eq!((info.width, info.height), (322, 121), "{coding:?}");
        assert!((info.duration - 0.8).abs() < 2e-3 && (info.frame_rate - 30.0).abs() < 1e-9, "{info:?}");
        assert!(info.has_alpha == alpha && !info.has_sound, "{info:?}");
        let frame = video.frame(clip.time(21)).unwrap();
        assert_eq!((frame.texture.width(), frame.texture.height()), (322, 121));
        assert_eq!(number(&gpu, &frame), 21);
    }
}

/// Colours come back as they were written, and alpha multiplied into them
/// once.
#[test]
fn colours_come_back_multiplied_by_their_alpha() {
    let Some(gpu) = device_and_ffmpeg("colours_come_back_multiplied_by_their_alpha") else { return };
    for coding in [Coding::Vp8, Coding::Vp9, Coding::Vp8WithAlpha, Coding::Vp9WithAlpha] {
        let clip = clip(coding, 40, 1, 30);
        let file = clip.write(&format!("colours_{coding:?}"));
        let mut video = open(&gpu, &file);
        let see_through = video.info().has_alpha;
        for wanted in [0, 39, 7] {
            let pixels = Pixels::read(&gpu, &video.frame(clip.time(wanted)).unwrap().texture);
            assert_eq!(pixels.number(), wanted, "{coding:?}");
            for (block, color) in COLORS.into_iter().enumerate() {
                let alpha: u8 = if see_through && block < 4 { 128 } else { 255 };
                let [red, green, blue] = color.map(|channel| (u32::from(channel) * u32::from(alpha) / 255) as u8);
                let found = pixels.at((block as f64 + 0.5) / 8.0, 0.75);
                assert!(near(found, [red, green, blue, alpha]), "{coding:?}, colour {block} came back as {found:?}");
            }
        }
    }
}

/// Alpha is coded as pictures of its own, which need not stand alone where
/// the pictures do: from such a place nothing can be decoded, and the frame
/// asked for is found all the same.
#[test]
fn a_frame_is_found_past_a_place_its_alpha_cannot_be_decoded_from() {
    let Some(gpu) = device_and_ffmpeg("a_frame_is_found_past_a_place_its_alpha_cannot_be_decoded_from") else { return };
    let clip = clip(Coding::Vp8WithAlpha, 90, 1, 30);
    let (from, file) = (clip.write("even"), File::new("uneven.webm"));
    // At frame 45 every colour turns into its opposite at once, so that the
    // coding begins afresh there, and the alpha does not.
    let coding = "-c:v|libvpx|-auto-alt-ref|0|-deadline|good|-cpu-used|2|-crf|4|-b:v|20M|-g|1000";
    make(&format!("-c:v|libvpx|-i|{}|-vf|negate=enable='gte(n,45)'|{coding}", from.path().display()), &file);
    let listed = Command::new("ffprobe")
        .args(["-v", "error", "-show_entries", "packet=flags", "-of", "csv=p=0"])
        .arg(file.path())
        .output()
        .unwrap();
    let alone = String::from_utf8(listed.stdout).unwrap().lines().filter(|flags| flags.starts_with('K')).count();
    assert_eq!(alone, 2, "the coding does not begin afresh, so nothing is tested");
    let mut video = open(&gpu, &file);
    for wanted in [89, 60, 44, 45, 3, 88] {
        let pixels = Pixels::read(&gpu, &video.frame(clip.time(wanted)).unwrap().texture);
        assert_eq!(pixels.number(), if wanted < 45 { wanted } else { 255 - wanted }, "frame {wanted}");
        assert!(pixels.at(0.2, 0.75)[3].abs_diff(128) <= 2 && pixels.at(0.8, 0.75)[3] == 255, "frame {wanted}");
    }
}

/// However a file keeps its pixels, they come to the same colours.
#[test]
fn every_order_of_pixels_comes_to_the_same_colours() {
    let Some(gpu) = device_and_ffmpeg("every_order_of_pixels_comes_to_the_same_colours") else { return };
    let mut clip = clip(Coding::Vp9, 6, 1, 30);
    // An odd size, so that halved colour does not end where the pixels do.
    (clip.width, clip.height) = (161, 121);
    let from = clip.write("orders");
    for (order, alpha) in [
        ("yuv420p10le", false),
        ("yuv422p", false),
        ("yuva422p10le", true),
        ("yuv411p", false),
        ("yuv444p", false),
        ("yuva444p", true),
        ("yuv444p12le", false),
        ("gbrp", false),
        ("gbrap", true),
        ("bgra", true),
    ] {
        let file = File::new(&format!("{order}.mkv"));
        make(&format!("-i|{}|-c:v|ffv1|-pix_fmt|{order}", from.path().display()), &file);
        let mut video = open(&gpu, &file);
        assert_eq!(video.info().has_alpha, alpha, "{order}");
        let pixels = Pixels::read(&gpu, &video.frame(clip.time(5)).unwrap().texture);
        assert_eq!(pixels.number(), 5, "{order}");
        for (block, [red, green, blue]) in COLORS.into_iter().enumerate() {
            let found = pixels.at((block as f64 + 0.5) / 8.0, 0.75);
            assert!(near(found, [red, green, blue, 255]), "{order}, colour {block} came back as {found:?}");
        }
    }
}

/// Light brighter than a screen's is brought into what is shown: greys stay
/// grey, in their order, and white is white.
#[test]
fn high_dynamic_range_is_brought_into_range() {
    let Some(gpu) = device_and_ffmpeg("high_dynamic_range_is_brought_into_range") else { return };
    let from = clip(Coding::Vp9, 6, 1, 30).write("range");
    for transfer in ["smpte2084", "arib-std-b67"] {
        let file = File::new(&format!("{transfer}.mkv"));
        let tags = format!("setparams=color_primaries=bt2020:color_trc={transfer}:colorspace=bt2020nc");
        make(&format!("-i|{}|-vf|format=yuv420p10le,{tags}|-c:v|ffv1", from.path().display()), &file);
        let pixels = Pixels::read(&gpu, &open(&gpu, &file).frame(0.0).unwrap().texture);
        let [grey, white, black] = [3, 4, 5].map(|block| pixels.at((f64::from(block) + 0.5) / 8.0, 0.75));
        assert!(near(white, [255; 4]) && near(black, [0, 0, 0, 255]), "{transfer}: {white:?}, {black:?}");
        assert!(grey[0].abs_diff(grey[2]) < 4 && (60..240).contains(&grey[0]), "{transfer}: {grey:?}");
    }
}

/// A file whose pictures change their size keeps to the size it began at.
#[test]
fn a_file_that_changes_its_size_is_shown_at_one() {
    let Some(gpu) = device_and_ffmpeg("a_file_that_changes_its_size_is_shown_at_one") else { return };
    let (first, mut second) = (clip(Coding::Vp8, 10, 1, 30), clip(Coding::Vp8, 10, 1, 30));
    (second.width, second.height) = (256, 192);
    let (first, second, list) = (first.write("small"), second.write("large"), File::new("list.txt"));
    let listed = format!("file 'file:{}'\nfile 'file:{}'\n", first.path().display(), second.path().display());
    std::fs::write(list.path(), listed).unwrap();
    let file = File::new("changing.webm");
    make(&format!("-f|concat|-safe|0|-i|{}|-c|copy", list.path().display()), &file);
    let mut video = open(&gpu, &file);
    for wanted in [3, 9, 10, 17, 2] {
        let frame = video.frame(wanted as f64 / 30.0 + 0.01).unwrap();
        assert_eq!((frame.texture.width(), number(&gpu, &frame)), (128, wanted % 10));
    }
}

/// A file written while it was sent says neither how long it is nor where
/// its frames are.
#[test]
fn a_file_that_does_not_say_how_long_it_is_is_read_all_the_same() {
    let Some(gpu) = device_and_ffmpeg("a_file_that_does_not_say_how_long_it_is_is_read_all_the_same") else { return };
    let clip = clip(Coding::Vp9, 90, 1, 30);
    let (whole, file) = (clip.write("told"), File::new("sent.webm"));
    make(&format!("-i|{}|-c|copy|-live|1", whole.path().display()), &file);
    let mut video = open(&gpu, &file);
    assert!((video.info().duration - 3.0).abs() < 2e-3, "{:?}", video.info());
    for wanted in [80, 3, 89, 45] {
        assert_eq!(number(&gpu, &video.frame(clip.time(wanted)).unwrap()), wanted);
    }
}

/// Each moment of a looping clip shows the frame that stands there, round
/// and round, and a frame that is held keeps its pixels.
#[test]
fn a_looping_clip_comes_round_and_a_held_frame_stays() {
    let Some(gpu) = device_and_ffmpeg("a_looping_clip_comes_round_and_a_held_frame_stays") else { return };
    let file = clip(Coding::Vp8, 30, 1, 30).write("round");
    let mut video = open(&gpu, &file);
    video.set_looping(true);
    let mut playback = Playback::new(video.info().duration).unwrap();
    playback.set_looping(0.0, true).unwrap();
    playback.set_playback_rate(0.0, 2.0).unwrap();
    let mut held = Vec::new();
    for moment in 0..100 {
        let frame = video.frame(playback.current_time(f64::from(moment) / 30.0)).unwrap();
        held.push((moment as usize * 2 % 30, frame));
    }
    drop(video);
    for (moment, (wanted, frame)) in held.iter().enumerate() {
        assert_eq!(number(&gpu, frame), *wanted, "moment {moment}");
    }
}

/// A call that must not wait answers what is there, and the frame asked
/// for once it has been decoded.
#[test]
fn a_live_call_does_not_wait() {
    let Some(gpu) = device_and_ffmpeg("a_live_call_does_not_wait") else { return };
    // One frame that stands alone, so that a seek has everything before it
    // to decode.
    let mut clip = clip(Coding::Vp9, 120, 1, 30);
    (clip.width, clip.height, clip.apart) = (1280, 720, Some(1000));
    let file = clip.write("heavy");
    let mut waiting = open(&gpu, &file);
    waiting.frame(0.0).unwrap();
    let began = Instant::now();
    waiting.frame(clip.time(118)).unwrap();
    let decoding = began.elapsed();
    drop(waiting);

    let mut video = open(&gpu, &file);
    let first = video.frame(0.0).unwrap();
    let began = Instant::now();
    let (mut calls, mut longest) = (0, Duration::ZERO);
    loop {
        let asked = Instant::now();
        let frame = video.try_frame(clip.time(118)).unwrap().expect("a frame has been shown");
        longest = longest.max(asked.elapsed());
        if calls == 0 {
            assert_eq!(frame, first, "the frame that was there stands until another is ready");
        }
        calls += 1;
        if (frame.time - clip.time(118)).abs() < 1e-3 {
            assert_eq!(number(&gpu, &frame), 118);
            break;
        }
        assert!(began.elapsed() < Duration::from_secs(20), "the frame sought never came");
        std::thread::sleep(Duration::from_millis(1));
    }
    assert!(calls > 2, "the frame sought was there at once, so nothing was tested");
    assert!(longest < decoding / 4, "a call that must not wait took {longest:?}, and decoding {decoding:?}");
}

#[test]
fn a_file_that_is_no_video_is_refused() {
    let Some(gpu) = device_and_ffmpeg("a_file_that_is_no_video_is_refused") else { return };
    // The second is the start of a file of this kind and nothing more.
    let header = b"\x1a\x45\xdf\xa3\x9f\x42\x86\x81\x01\x42\xf7\x81\x01\x42\xf2\x81\x04webm";
    for contents in [&b"not a video"[..], header] {
        let file = File::new("words.webm");
        std::fs::write(file.path(), contents).unwrap();
        let problem = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap_err();
        assert!(matches!(problem, Error::Damaged { .. }), "{problem:?}");
        assert!(problem.to_string().contains("words.webm"), "{problem}");
    }
    let song = File::new("song.webm");
    make("-f|lavfi|-t|1|-i|anullsrc|-c:a|libopus", &song);
    let problem = Video::open(song.path(), &gpu.device, &gpu.queue).unwrap_err();
    assert!(matches!(problem, Error::NoPicture { .. }), "{problem:?}");
}

/// Cut short, a file gives the frames that are there and refuses the rest.
#[test]
fn a_file_cut_short_gives_what_is_there_and_refuses_the_rest() {
    let Some(gpu) = device_and_ffmpeg("a_file_cut_short_gives_what_is_there_and_refuses_the_rest") else { return };
    let clip = clip(Coding::Vp9, 90, 1, 30);
    let whole = std::fs::read(clip.write("whole").path()).unwrap();
    let file = File::new("short.webm");
    std::fs::write(file.path(), &whole[..whole.len() / 2]).unwrap();
    let mut video = open(&gpu, &file);
    for _ in 0..2 {
        assert_eq!(number(&gpu, &video.frame(clip.time(3)).unwrap()), 3);
        let problem = video.frame(clip.time(88)).unwrap_err();
        assert!(matches!(problem, Error::Decode { .. }), "{problem:?}");
        assert!(video.try_frame(clip.time(88)).is_err());
    }
    std::fs::write(file.path(), &whole[..600]).unwrap();
    let problem = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap_err();
    assert!(matches!(problem, Error::Damaged { .. }), "{problem:?}");
}

/// A name that a program could take for something else is a file's name.
#[test]
fn a_file_is_opened_by_whatever_name_it_has() {
    let Some(gpu) = device_and_ffmpeg("a_file_is_opened_by_whatever_name_it_has") else { return };
    let clip = clip(Coding::Vp8, 5, 1, 30);
    for name in ["-y", "http:one %02d 'two' ünd", "pipe:0"] {
        let file = clip.write(name);
        assert_eq!(number(&gpu, &open(&gpu, &file).frame(clip.time(4)).unwrap()), 4, "{name}");
    }
}
