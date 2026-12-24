//! A caller that must not wait never does.
#![cfg(target_os = "macos")]

mod common;

use std::time::{Duration, Instant};

use common::{Clip, Pixels, device};
use sigil_video::Video;

/// How long a test waits for what is to come on its own.
const PATIENCE: Duration = Duration::from_secs(20);

/// Far more pixels than the other clips have, and one frame that stands
/// alone, so that a seek has everything before it to decode.
fn heavy() -> Clip {
    let mut clip = Clip::new(120, 1, 30);
    (clip.width, clip.height, clip.apart) = (1920, 1080, Some(1000));
    clip
}

/// A seek is answered at once with the frame that was there, and once it
/// has been decoded with the frame asked for, while the call that waits
/// takes as long as the decoding does.
#[test]
fn a_seek_is_not_waited_for() {
    let Some(gpu) = device("a_seek_is_not_waited_for") else { return };
    let clip = heavy();
    let file = clip.write("heavy");
    let mut waiting = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    waiting.frame(0.0).unwrap();
    let began = Instant::now();
    waiting.frame(clip.time(118)).unwrap();
    let decoding = began.elapsed();
    drop(waiting);

    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    let first = video.frame(0.0).unwrap();
    assert_eq!(video.try_frame(0.0).unwrap(), Some(first.clone()));
    let began = Instant::now();
    let (mut calls, mut longest) = (0, Duration::ZERO);
    loop {
        let asked = Instant::now();
        let frame = video.try_frame(clip.time(118)).unwrap().expect("a frame has been shown");
        longest = longest.max(asked.elapsed());
        // It is known at the call itself whether another is to come.
        assert_eq!(video.is_behind(), (frame.time - clip.time(118)).abs() > 1e-3);
        if calls == 0 {
            assert_eq!(frame, first, "the frame that was there stands until another is ready");
        }
        calls += 1;
        if (frame.time - clip.time(118)).abs() < 1e-3 {
            assert_eq!(Pixels::read(&gpu, &frame.texture).number(), 118);
            break;
        }
        assert!(began.elapsed() < PATIENCE, "the frame sought never came");
        std::thread::sleep(Duration::from_millis(1));
    }
    assert!(calls > 2, "the frame sought was there at once, so nothing was tested");
    assert!(
        longest < decoding / 4,
        "a call that must not wait took {longest:?}, and decoding what it asked for {decoding:?}"
    );
}

/// Before its first frame has been decoded there is none, and it comes
/// without being waited for.
#[test]
fn the_first_frame_comes_without_being_waited_for() {
    let Some(gpu) = device("the_first_frame_comes_without_being_waited_for") else { return };
    let file = heavy().write("first");
    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    let began = Instant::now();
    let first = loop {
        if let Some(frame) = video.try_frame(0.0).unwrap() {
            break frame;
        }
        assert!(began.elapsed() < PATIENCE, "the first frame never came");
        std::thread::sleep(Duration::from_millis(1));
    };
    assert_eq!(Pixels::read(&gpu, &first.texture).number(), 0);
}

/// Played by the clock, a looping clip shows frames in their order, never
/// one that is yet to come, and is not held up where it comes round.
#[test]
fn a_clip_played_live_goes_forward_and_comes_round() {
    let Some(gpu) = device("a_clip_played_live_goes_forward_and_comes_round") else { return };
    let clip = Clip::new(30, 1, 30);
    let file = clip.write("live");
    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    video.set_looping(true);
    video.frame(0.0).unwrap();
    let began = Instant::now();
    let mut late = 0;
    let (mut before, mut rounds, mut asked) = (0.0, 0, 0);
    while began.elapsed() < Duration::from_millis(2500) {
        let time = began.elapsed().as_secs_f64() % 1.0;
        let frame = video.try_frame(time).unwrap().unwrap();
        let round = time < before;
        rounds += usize::from(round);
        // On a machine that is busy the start may come a call or two late,
        // and the video says so.
        assert!(frame.time <= time + 1e-6 || video.is_behind(), "at {time} the frame of {} was shown", frame.time);
        late += usize::from(time - frame.time > 2.0 / 30.0 || frame.time > time + 1e-6);
        before = time;
        asked += 1;
        std::thread::sleep(Duration::from_millis(8));
    }
    assert_eq!(rounds, 2);
    assert!(late * 10 < asked, "{late} of {asked} moments showed a frame long past");
}
