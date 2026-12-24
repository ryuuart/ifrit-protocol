//! What reading through ffmpeg starts and leaves behind, and what is said
//! where it is not installed. One test, so that every program and thread
//! of this process is its own.

mod common;

use std::process::{Command, id};
use std::time::{Duration, Instant};

use common::{Clip, Coding, device, device_and_ffmpeg};
use sigil_video::{Error, Video};

/// Set in the process this test starts of itself, where no program is
/// found, to the clip that is to be opened there.
const CLIP: &str = "SIGIL_VIDEO_TEST_CLIP";

#[test]
fn programs_are_ended_and_a_missing_one_is_named() {
    const NAME: &str = "programs_are_ended_and_a_missing_one_is_named";
    if let Some(clip) = std::env::var_os(CLIP) {
        let Some(gpu) = device(NAME) else { return };
        let problem = Video::open(clip, &gpu.device, &gpu.queue).unwrap_err();
        assert!(matches!(problem, Error::MissingProgram { program: "ffprobe", .. }), "{problem:?}");
        assert!(problem.to_string().contains("brew install ffmpeg"), "{problem}");
        return;
    }
    let Some(gpu) = device_and_ffmpeg(NAME) else { return };
    let mut clip = Clip::new(300, 1, 30);
    (clip.coding, clip.width, clip.height) = (Coding::Vp9, 1280, 720);
    let file = clip.write("left");

    let told = Command::new(std::env::current_exe().unwrap())
        .args(["--exact", NAME])
        .env(CLIP, file.path())
        .env("PATH", "")
        .output()
        .unwrap();
    assert!(told.status.success(), "{}", String::from_utf8_lossy(&told.stdout));

    // The graphics device keeps threads of its own once it has been used.
    drop(Video::open(file.path(), &gpu.device, &gpu.queue).unwrap().frame(1.0).unwrap());
    until("the first was let go", || programs().is_empty());
    std::thread::sleep(Duration::from_millis(200));
    let threads = threads();

    for before in ["opened", "decoding", "waiting", "sought", "failed"] {
        // The one that fails is alone, for its program is ended by its number.
        let count = if before == "failed" { 1 } else { 4 };
        let mut videos: Vec<_> =
            (0..count).map(|_| Video::open(file.path(), &gpu.device, &gpu.queue).unwrap()).collect();
        for video in &mut videos {
            match before {
                "decoding" => drop(video.try_frame(clip.time(290)).unwrap()),
                "waiting" => drop(video.frame(clip.time(3)).unwrap()),
                "sought" => {
                    for frame in [200, 100, 0, 250] {
                        video.frame(clip.time(frame)).unwrap();
                        assert!(programs().len() <= count, "a seek left a program behind: {:?}", programs());
                    }
                }
                "failed" => {
                    // The program is ended under the video's hands.
                    video.frame(clip.time(3)).unwrap();
                    for program in programs() {
                        assert!(Command::new("kill").args(["-9", &program]).status().unwrap().success());
                    }
                    let problem = (4..300).find_map(|frame| video.frame(clip.time(frame)).err()).unwrap();
                    assert!(matches!(problem, Error::Decode { .. }), "{problem:?}");
                    until("it failed", || programs().is_empty());
                    video.frame(0.0).unwrap();
                }
                _ => {}
            }
        }
        if before == "waiting" {
            std::thread::sleep(Duration::from_millis(300));
            assert_eq!(programs().len(), count, "each video has one program, standing still");
        }
        drop(videos);
        until(&format!("a video was dropped, {before}"), || programs().is_empty() && self::threads() <= threads);
    }
}

/// Waits for what is to come on its own.
fn until(after: &str, done: impl Fn() -> bool) {
    let began = Instant::now();
    while !done() {
        assert!(
            began.elapsed() < Duration::from_secs(10),
            "after {after}: programs {:?} and {} threads are left",
            programs(),
            threads()
        );
        std::thread::sleep(Duration::from_millis(5));
    }
}

/// The programs this process has started that are still there, by their
/// numbers, those over and not waited for among them.
fn programs() -> Vec<String> {
    let listed = Command::new("ps").args(["-A", "-o", "ppid=,pid=,command="]).output().unwrap();
    let listed = String::from_utf8_lossy(&listed.stdout).into_owned();
    let of_this = |line: &str| {
        let mut words = line.split_whitespace();
        let (parent, number, name) = (words.next()?, words.next()?, words.next()?);
        (parent == id().to_string() && !name.ends_with("ps")).then(|| number.to_owned())
    };
    listed.lines().filter_map(of_this).collect()
}

fn threads() -> usize {
    if cfg!(target_os = "macos") {
        let listed = Command::new("ps").args(["-M", "-p", &id().to_string()]).output().unwrap();
        String::from_utf8_lossy(&listed.stdout).lines().count() - 1
    } else {
        std::fs::read_dir("/proc/self/task").unwrap().count()
    }
}
