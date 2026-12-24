//! A file that cannot be shown is refused in words, and never brings the
//! program down.
#![cfg(target_os = "macos")]

mod common;

use common::{Clip, File, Pixels, device, silence};
use sigil_video::{Error, Video};

#[test]
fn a_file_that_is_not_there_is_refused_by_name() {
    let Some(gpu) = device("a_file_that_is_not_there_is_refused_by_name") else { return };
    let file = File::new("missing.mp4");
    let problem = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap_err();
    assert!(matches!(problem, Error::NotFound { .. }), "{problem:?}");
    assert!(problem.to_string().contains("missing.mp4"), "{problem}");
    let folder = file.path().parent().unwrap();
    assert!(matches!(Video::open(folder, &gpu.device, &gpu.queue), Err(Error::NotFound { .. })));
}

#[test]
fn a_file_that_is_no_video_is_refused() {
    let Some(gpu) = device("a_file_that_is_no_video_is_refused") else { return };
    for contents in [&b"not a video"[..], b""] {
        let file = File::new("words.mp4");
        std::fs::write(file.path(), contents).unwrap();
        let problem = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap_err();
        assert!(matches!(problem, Error::Damaged { .. }), "{problem:?}");
    }
}

#[test]
fn a_sound_file_is_refused_for_want_of_a_picture() {
    let Some(gpu) = device("a_sound_file_is_refused_for_want_of_a_picture") else { return };
    let file = silence("song.wav");
    let problem = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap_err();
    assert!(matches!(problem, Error::NoPicture { .. }), "{problem:?}");
}

/// A Matroska header, which is also WebM's. The refusal says who reads it.
#[test]
fn a_format_the_system_does_not_know_is_refused_as_one_ffmpeg_reads() {
    let Some(gpu) = device("a_format_the_system_does_not_know_is_refused_as_one_ffmpeg_reads") else { return };
    let file = File::new("clip.webm");
    std::fs::write(file.path(), b"\x1a\x45\xdf\xa3\x9f\x42\x86\x81\x01\x42\xf7\x81\x01\x42\xf2\x81\x04webm").unwrap();
    let problem = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap_err();
    assert!(matches!(problem, Error::UnknownFormat { .. }), "{problem:?}");
    assert!(problem.to_string().contains("ffmpeg"), "{problem}");
}

/// Cut short, a file whose header comes last cannot be opened; one whose
/// header comes first opens, gives the frames that are there and refuses
/// the others.
#[test]
fn a_file_cut_short_gives_what_is_there_and_refuses_the_rest() {
    let Some(gpu) = device("a_file_cut_short_gives_what_is_there_and_refuses_the_rest") else { return };
    let mut clip = Clip::new(90, 1, 30);
    let whole = std::fs::read(clip.write("whole").path()).unwrap();
    let file = File::new("short.mp4");
    std::fs::write(file.path(), &whole[..whole.len() / 2]).unwrap();
    let problem = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap_err();
    assert!(matches!(problem, Error::Damaged { .. }), "{problem:?}");

    clip.header_first = true;
    let whole = std::fs::read(clip.write("whole").path()).unwrap();
    std::fs::write(file.path(), &whole[..whole.len() * 9 / 10]).unwrap();
    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    let first = video.frame(0.0).unwrap();
    assert_eq!(Pixels::read(&gpu, &first.texture).number(), 0);
    let problem = video.frame(clip.time(89)).unwrap_err();
    assert!(matches!(problem, Error::Decode { .. }), "{problem:?}");
    assert!(video.try_frame(clip.time(89)).is_err());
    // What is there is still given.
    assert_eq!(video.frame(0.0).unwrap().time, first.time);
}
