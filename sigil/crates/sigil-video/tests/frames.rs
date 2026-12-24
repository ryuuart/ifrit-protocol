//! The frame asked for at a time is that frame, in whatever order it is
//! asked for.
#![cfg(target_os = "macos")]

mod common;

use std::collections::HashMap;

use common::{COLORS, Clip, Coding, Pixels, device, near};
use sigil_compositor::{self as compositor, Gpu};
use sigil_video::{Frame, Playback, Video};

fn number(gpu: &Gpu, frame: &Frame) -> usize {
    Pixels::read(gpu, &frame.texture).number()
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
        let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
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
fn every_frame_at_thirty_a_second_is_the_one_asked_for() {
    let Some(gpu) = device("every_frame_at_thirty_a_second_is_the_one_asked_for") else { return };
    every_frame_is_the_one_asked_for(&gpu, &Clip::new(100, 1, 30), "thirty");
}

/// The rate of film brought to television, which no whole number of frames
/// divides a second into.
#[test]
fn every_frame_at_a_rate_that_does_not_divide_a_second_is_the_one_asked_for() {
    let Some(gpu) = device("every_frame_at_a_rate_that_does_not_divide_a_second_is_the_one_asked_for") else { return };
    every_frame_is_the_one_asked_for(&gpu, &Clip::new(100, 1001, 24000), "film");
}

/// A file whose clock is finer than its frames and does not divide by them
/// has each frame's time rounded, up as often as down. The k-th frame is
/// still the one at k over the frame rate.
#[test]
fn a_frame_whose_time_was_rounded_is_found_at_its_true_time() {
    let Some(gpu) = device("a_frame_whose_time_was_rounded_is_found_at_its_true_time") else { return };
    let mut clip = Clip::new(100, 0, 600);
    let exact = |frame: usize| frame as f64 * 1001.0 / 24000.0;
    clip.times = (0..=100).map(|frame| (exact(frame) * 600.0).round() as i64).collect();
    assert!((0..100).any(|frame| clip.time(frame) > exact(frame) + 1e-4), "no time was rounded up");
    let file = clip.write("rounded");
    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    for wanted in (0..100).chain(shuffled(100)) {
        assert_eq!(number(&gpu, &video.frame(exact(wanted)).unwrap()), wanted);
    }
}

/// A frame that stands for seconds is found from any time it stands at,
/// opened there or come to.
#[test]
fn a_frame_that_stands_for_seconds_is_found_from_inside_it() {
    let Some(gpu) = device("a_frame_that_stands_for_seconds_is_found_from_inside_it") else { return };
    let mut clip = Clip::new(0, 0, 30);
    // Ten frames of a thirtieth, one of seven seconds, ten of a thirtieth.
    clip.times = (0..=10).chain(220..=230).collect();
    let file = clip.write("long");
    for (time, wanted) in [(0.2, 6), (0.34, 10), (3.0, 10), (7.3, 10), (7.34, 11), (7.6, 19)] {
        let mut opened = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
        assert_eq!(number(&gpu, &opened.frame(time).unwrap()), wanted, "opened at {time}");
    }
    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    for (time, wanted) in [(7.6, 19), (3.0, 10), (7.34, 11), (0.2, 6), (7.0, 10)] {
        assert_eq!(number(&gpu, &video.frame(time).unwrap()), wanted, "come to at {time}");
    }
}

/// Frames asked for in any order of one video are those of a video opened
/// for each.
#[test]
fn a_frame_come_to_is_the_frame_of_a_video_opened_for_it() {
    let Some(gpu) = device("a_frame_come_to_is_the_frame_of_a_video_opened_for_it") else { return };
    let clip = Clip::new(60, 1, 30);
    let file = clip.write("opened");
    let mut kept = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    for wanted in shuffled(60) {
        let mut fresh = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
        let time = clip.time(wanted) + 0.01;
        let (kept, fresh) = (kept.frame(time).unwrap(), fresh.frame(time).unwrap());
        assert_eq!(kept.time, fresh.time);
        assert_eq!(number(&gpu, &kept), number(&gpu, &fresh));
    }
}

#[test]
fn before_the_first_frame_is_the_first_and_after_the_last_the_last() {
    let Some(gpu) = device("before_the_first_frame_is_the_first_and_after_the_last_the_last") else { return };
    let clip = Clip::new(60, 1, 30);
    let file = clip.write("ends");
    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    for (time, wanted) in [(-5.0, 0), (2.0, 59), (900.0, 59), (0.0, 0), (1.99, 59), (-1e9, 0)] {
        assert_eq!(number(&gpu, &video.frame(time).unwrap()), wanted, "at {time}");
    }
    assert!(video.frame(f64::NAN).is_err() && video.try_frame(f64::INFINITY).is_err());
}

#[test]
fn a_file_says_what_it_is() {
    let Some(gpu) = device("a_file_says_what_it_is") else { return };
    let clip = Clip::new(48, 1001, 24000);
    let file = clip.write("info");
    let video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    let info = video.info();
    assert_eq!((info.width, info.height), (128, 96));
    assert!((info.duration - 48.0 * 1001.0 / 24000.0).abs() < 2e-3, "{info:?}");
    assert!((info.frame_rate - 24000.0 / 1001.0).abs() < 1e-9, "{info:?}");
    assert!(!info.has_alpha && !info.has_sound);
}

#[test]
fn a_file_with_a_sound_track_says_so() {
    let Some(gpu) = device("a_file_with_a_sound_track_says_so") else { return };
    let mut clip = Clip::new(30, 1, 30);
    clip.sound = true;
    let file = clip.write("sound");
    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    assert!(video.info().has_sound);
    assert_eq!(number(&gpu, &video.frame(clip.time(17)).unwrap()), 17);
}

/// Playing at another rate and coming round are arithmetic on the clock:
/// each moment shows the frame that stands there.
#[test]
fn a_looping_playback_at_twice_the_rate_shows_every_other_frame_round_and_round() {
    let Some(gpu) = device("a_looping_playback_at_twice_the_rate_shows_every_other_frame_round_and_round") else { return };
    let clip = Clip::new(30, 1, 30);
    let file = clip.write("round");
    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    video.set_looping(true);
    let mut playback = Playback::new(video.info().duration).unwrap();
    playback.set_looping(0.0, true).unwrap();
    playback.set_playback_rate(0.0, 2.0).unwrap();
    for moment in 0..100 {
        let time = playback.current_time(moment as f64 / 30.0);
        assert_eq!(number(&gpu, &video.frame(time).unwrap()), moment * 2 % 30, "moment {moment}");
    }
    playback.set_playback_rate(0.0, -1.0).unwrap();
    for moment in 1..70_usize {
        let time = playback.current_time(moment as f64 / 30.0);
        assert_eq!(number(&gpu, &video.frame(time).unwrap()), (90 - moment) % 30, "moment {moment} backward");
    }
}

/// A frame a caller holds keeps its pixels while the video goes on and
/// after it is gone.
#[test]
fn a_held_frame_keeps_its_pixels() {
    let Some(gpu) = device("a_held_frame_keeps_its_pixels") else { return };
    let clip = Clip::new(90, 1, 30);
    let file = clip.write("held");
    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    let held: Vec<_> = (0..90).step_by(9).map(|frame| (frame, video.frame(clip.time(frame)).unwrap())).collect();
    drop(video);
    for (wanted, frame) in &held {
        assert_eq!(number(&gpu, frame), *wanted);
    }
}

#[test]
fn colours_come_back_as_they_were_written() {
    let Some(gpu) = device("colours_come_back_as_they_were_written") else { return };
    let file = Clip::new(5, 1, 30).write("colours");
    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    let pixels = Pixels::read(&gpu, &video.frame(0.0).unwrap().texture);
    for (block, [red, green, blue]) in COLORS.into_iter().enumerate() {
        let found = pixels.at((block as f64 + 0.5) / 8.0, 0.75);
        assert!(near(found, [red, green, blue, 255]), "colour {block} came back as {found:?}");
    }
}

/// A colour of a wide display is turned into the sRGB that looks the same:
/// greys stand, and a strong colour takes stronger numbers.
#[test]
fn the_colours_of_a_wide_display_come_back_as_srgb() {
    let Some(gpu) = device("the_colours_of_a_wide_display_come_back_as_srgb") else { return };
    let mut clip = Clip::new(5, 1, 30);
    clip.wide = true;
    let file = clip.write("wide_display");
    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    let pixels = Pixels::read(&gpu, &video.frame(0.0).unwrap().texture);
    for grey in 3..6 {
        let found = pixels.at((f64::from(grey) + 0.5) / 8.0, 0.75);
        let [red, green, blue] = COLORS[grey as usize];
        assert!(near(found, [red, green, blue, 255]), "a grey came back as {found:?}");
    }
    let [red, green, blue, _] = pixels.at(6.5 / 8.0, 0.75);
    assert!(red > 210 && green < 90 && blue < 20, "{:?} came back as {:?}", COLORS[6], [red, green, blue]);
}

/// Alpha is kept, and multiplied into the colour once however the file
/// holds it.
#[test]
fn a_clip_that_can_be_seen_through_is_multiplied_by_its_alpha_once() {
    let Some(gpu) = device("a_clip_that_can_be_seen_through_is_multiplied_by_its_alpha_once") else { return };
    for coding in [Coding::ProRes4444, Coding::HevcWithAlpha] {
        let mut clip = Clip::new(12, 1, 30);
        clip.coding = coding;
        let file = clip.write(&format!("{coding:?}"));
        let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
        assert!(video.info().has_alpha);
        for wanted in shuffled(12) {
            let pixels = Pixels::read(&gpu, &video.frame(clip.time(wanted)).unwrap().texture);
            assert_eq!(pixels.number(), wanted, "{coding:?}");
            for (block, color) in COLORS.into_iter().enumerate() {
                let alpha: u8 = if block < 4 { 128 } else { 255 };
                let [red, green, blue] = color.map(|channel| (u32::from(channel) * u32::from(alpha) / 255) as u8);
                let found = pixels.at((block as f64 + 0.5) / 8.0, 0.75);
                assert!(near(found, [red, green, blue, alpha]), "{coding:?}, colour {block} came back as {found:?}");
            }
        }
    }
}

/// A clip filmed on its side is shown upright.
#[test]
fn a_clip_that_says_it_is_turned_is_shown_turned() {
    let Some(gpu) = device("a_clip_that_says_it_is_turned_is_shown_turned") else { return };
    let mut clip = Clip::new(12, 1, 30);
    // A quarter turn clockwise: what was the left edge is the top.
    (clip.transform.a, clip.transform.b, clip.transform.c, clip.transform.d) = (0.0, 1.0, -1.0, 0.0);
    clip.transform.tx = 96.0;
    let file = clip.write("turned");
    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    assert_eq!((video.info().width, video.info().height), (96, 128));
    let frame = video.frame(clip.time(5)).unwrap();
    assert_eq!((frame.texture.width(), frame.texture.height()), (96, 128));
    let pixels = Pixels::read(&gpu, &frame.texture);
    for (block, [red, green, blue]) in COLORS.into_iter().enumerate() {
        // The colours lay along the lower half, left to right; they now
        // lie along the left half, top to bottom.
        let found = pixels.at(0.25, (block as f64 + 0.5) / 8.0);
        assert!(near(found, [red, green, blue, 255]), "colour {block} came back as {found:?}");
    }
}

/// A clip whose pixels are twice as wide as they are high is shown twice
/// as wide, and one that marks part of itself to be seen shows that part.
#[test]
fn a_clip_is_shown_at_the_size_it_is_meant_to_be_seen_at() {
    let Some(gpu) = device("a_clip_is_shown_at_the_size_it_is_meant_to_be_seen_at") else { return };
    let mut wide = Clip::new(4, 1, 30);
    wide.pixel = (2, 1);
    let file = wide.write("wide");
    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    assert_eq!((video.info().width, video.info().height), (256, 96));
    let pixels = Pixels::read(&gpu, &video.frame(0.1).unwrap().texture);
    assert_eq!(pixels.number(), 3);

    let mut part = Clip::new(4, 1, 30);
    part.seen = Some((64, 96));
    let file = part.write("part");
    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    assert_eq!((video.info().width, video.info().height), (64, 96));
    let pixels = Pixels::read(&gpu, &video.frame(0.0).unwrap().texture);
    for (block, [red, green, blue]) in COLORS[2..6].iter().copied().enumerate() {
        let found = pixels.at((block as f64 + 0.5) / 4.0, 0.75);
        assert!(near(found, [red, green, blue, 255]), "colour {block} came back as {found:?}");
    }
}

/// A composition reads a frame as the texture it is, with no copy made for
/// it, in the order of colour it is in.
#[test]
fn a_frame_is_a_surface_of_a_composition_as_it_is() {
    let Some(gpu) = device("a_frame_is_a_surface_of_a_composition_as_it_is") else { return };
    let file = Clip::new(4, 1, 30).write("composed");
    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    let frame = video.frame(0.0).unwrap();
    let view = frame.texture.create_view(&wgpu::TextureViewDescriptor::default());
    let mut composed = compositor::Frame {
        width: 128,
        height: 96,
        scale: 1.0,
        time: 0.0,
        run: 0,
        surfaces: HashMap::from([("clip".to_owned(), compositor::Surface::Texture { view, version: None })]),
    };
    let target = gpu.texture(128, 96, "composed").unwrap();
    let view = target.create_view(&wgpu::TextureViewDescriptor::default());
    let mut encoder = gpu.device.create_command_encoder(&wgpu::CommandEncoderDescriptor::default());
    compositor::Compositor::new(&gpu, compositor::FORMAT)
        .render(&compositor::Node::source("clip"), &mut composed, &view, &mut encoder)
        .unwrap();
    gpu.queue.submit([encoder.finish()]);
    let pixels = gpu.read(&target).unwrap();
    for (block, [red, green, blue]) in COLORS.into_iter().enumerate() {
        let at = (72 * 128 + block * 16 + 8) * 4;
        let found = pixels[at..at + 4].try_into().unwrap();
        assert!(near(found, [red, green, blue, 255]), "colour {block} was composed as {found:?}");
    }
}

/// A renderer that works in light views a frame through the format that
/// decodes it.
#[test]
fn a_frame_can_be_viewed_as_light() {
    let Some(gpu) = device("a_frame_can_be_viewed_as_light") else { return };
    let file = Clip::new(4, 1, 30).write("light");
    let mut video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
    let frame = video.frame(0.0).unwrap();
    let lit = sample_the_grey(&gpu, &frame.texture, wgpu::TextureFormat::Bgra8UnormSrgb);
    let encoded = sample_the_grey(&gpu, &frame.texture, wgpu::TextureFormat::Bgra8Unorm);
    assert!((encoded - 0.502).abs() < 0.02, "{encoded}");
    assert!((lit - 0.216).abs() < 0.02, "{lit}");
}

/// What a shader reads of the grey of the lower half through a view of
/// `format`.
fn sample_the_grey(gpu: &Gpu, texture: &wgpu::Texture, format: wgpu::TextureFormat) -> f32 {
    let module = gpu.device.create_shader_module(wgpu::ShaderModuleDescriptor {
        label: None,
        source: wgpu::ShaderSource::Wgsl(
            "@group(0) @binding(0) var frame: texture_2d<f32>;
             @group(0) @binding(1) var<storage, read_write> read: vec4<f32>;
             @compute @workgroup_size(1) fn grey() { read = textureLoad(frame, vec2<i32>(56, 72), 0); }"
                .into(),
        ),
    });
    let pipeline = gpu.device.create_compute_pipeline(&wgpu::ComputePipelineDescriptor {
        label: None,
        layout: None,
        module: &module,
        entry_point: Some("grey"),
        compilation_options: wgpu::PipelineCompilationOptions::default(),
        cache: None,
    });
    let buffer = |usage| {
        gpu.device.create_buffer(&wgpu::BufferDescriptor {
            label: None,
            size: 16,
            usage,
            mapped_at_creation: false,
        })
    };
    let read = buffer(wgpu::BufferUsages::STORAGE | wgpu::BufferUsages::COPY_SRC);
    let back = buffer(wgpu::BufferUsages::MAP_READ | wgpu::BufferUsages::COPY_DST);
    let view = texture.create_view(&wgpu::TextureViewDescriptor {
        format: Some(format),
        ..wgpu::TextureViewDescriptor::default()
    });
    let bindings = gpu.device.create_bind_group(&wgpu::BindGroupDescriptor {
        label: None,
        layout: &pipeline.get_bind_group_layout(0),
        entries: &[
            wgpu::BindGroupEntry {
                binding: 0,
                resource: wgpu::BindingResource::TextureView(&view),
            },
            wgpu::BindGroupEntry {
                binding: 1,
                resource: read.as_entire_binding(),
            },
        ],
    });
    let mut encoder = gpu.device.create_command_encoder(&wgpu::CommandEncoderDescriptor::default());
    {
        let mut pass = encoder.begin_compute_pass(&wgpu::ComputePassDescriptor::default());
        pass.set_pipeline(&pipeline);
        pass.set_bind_group(0, &bindings, &[]);
        pass.dispatch_workgroups(1, 1, 1);
    }
    encoder.copy_buffer_to_buffer(&read, 0, &back, 0, 16);
    gpu.queue.submit([encoder.finish()]);
    back.map_async(wgpu::MapMode::Read, .., |mapped| mapped.unwrap());
    gpu.device.poll(wgpu::PollType::wait_indefinitely()).unwrap();
    let bytes = back.get_mapped_range(..).unwrap();
    f32::from_ne_bytes(bytes[..4].try_into().unwrap())
}
