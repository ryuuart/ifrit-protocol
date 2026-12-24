# sigil-video

A video file's frames on the graphics device: open a file, ask for the
frame at a time, and have it as a texture.

It is a crate because it isolates two things nothing else here should
carry: a platform framework, AVFoundation, and an optional program,
ffmpeg, for the files the framework does not open. It can also be
understood and tested alone: a file goes in and textures come out. It
knows wgpu and nothing else of Sigil's. Reading through ffmpeg is not
built; on any system but macOS every file is refused.

```rust
let mut video = sigil_video::Video::open("clouds.mp4", &device, &queue)?;
let playback = sigil_video::Playback::new(video.info().duration)?;

// A still or an export: exactly the frame of its moment.
let frame = video.frame(playback.current_time(4.25))?;

// A live window: what is ready, and never a wait.
if let Some(frame) = video.try_frame(playback.current_time(clock))? {
    // `frame.texture` is a wgpu texture, top row first.
}
```

## What it owns

- **`Video`** is an open file and the thread that reads it ahead. `info()`
  says what the file is: the size it is shown at, its duration, its frame
  rate, whether it can be seen through and whether it has sound. `frame`
  gives the frame at a time exactly and waits for it; `try_frame` gives
  the newest one ready at or before the time and never waits for one to be
  decoded. Opening waits until the file's header has been read.
- **`Frame`** is one picture: its texture and the time it is first shown.
- **`Playback`** is the arithmetic from a clock to a time in the file, in
  the words of an HTML video element: a playback rate, looping, playing,
  pausing, going to a time, having ended. It knows no file and no device,
  and `Video` does not know it: a caller asks for the time it says.
- **`Error`** says what was wrong. `UnknownFormat` is the refusal another
  reader could make good.

## The frame at a time

The frame at a time is the last that begins at or before it; before the
first it is the first, and after the last the last. A frame's time in a
file is a whole number of ticks of the file's clock, so where the clock is
finer than the frames their times have been rounded, up as often as down.
A frame therefore counts as begun half a tick early, and the k-th frame is
the one at k over the frame rate.

Times may be asked for in any order. Going forward, frames are read before
they are asked for. A time before the last one, or more than a second past
what has been read, is sought: the system decodes again from the last
place before it that the file can be decoded from. With
`set_looping(true)` the start of the file is read once its end has been,
so that coming round is not a seek; that changes when a frame is ready and
never which frame is given.

What is kept is the frame last asked for, up to four that follow it and,
looping, as many from the file's start. Each is known by its time. None
goes stale; each is let go when a later one is asked for, when a seek
leaves it behind, or with the video. A kept frame is the frame a video
opened for that time alone would give.

`try_frame` answers from what is kept. After a seek it goes on answering
the frame it last gave until one that leads to the new time is ready.
Before the first frame has been decoded it answers none, so a caller that
wants a picture from the first moment asks `frame` once.

One video is asked for one time at a time: two moments of one file shown
at once, far apart, seek against each other, and are two videos.

## The texture

Every frame is in `Bgra8Unorm`, which can be viewed as `Bgra8UnormSrgb`:
sRGB-encoded colour multiplied by its alpha, top row first, at the size
`info()` gives. It may be sampled and copied from.

The decoder leaves each picture on a surface the graphics device can read,
and the texture is laid over that surface: no pixel is copied, by the
processor or by the device. The surface is held until the texture is let
go and the device has finished with it, so a frame's pixels never change,
and a frame that is held keeps one of the decoder's surfaces. `Bgra8Unorm`
is the one 8-bit order the system decodes to.

A picture that is not a frame as it lies is drawn as one, once, by a short
pass on the device, into a texture of its own: one the file says is
turned, one whose pixels are not square, one of which only a part is meant
to be seen, and one whose colour is not yet multiplied by its alpha.

Colour is converted by the system to the primaries of sRGB. The values of
a BT.709 curve are taken as sRGB's own, as web browsers take them, so
white, black and every grey keep the value they were written with. A file
whose values are sRGB's already is taken as it is. A file with no word on
its colour is taken as the system takes it: BT.709 for large pictures and
BT.601 for small ones.

## Threads

Each video has one thread, which opens the file, waits for the decoder and
makes the textures. The calling thread waits for it in `open` and `frame`
and nowhere else. Where a pass is needed the thread submits it to the
queue the video was opened with, before the frame is given, so work a
caller submits afterwards finds it done. Dropping the video tells the
thread to end and does not wait for it; it ends after the frame it is
decoding.

## What it refuses to own

- **The clock.** It is asked for a time and never keeps one. Which moment
  it is, and whether it may wait, are the caller's to say.
- **How a frame is shown**: its place, its fit and its blend belong to
  whatever draws the texture.
- **Fetching.** It opens a file on this machine.

## Unsafe code

`unsafe` is allowed in the module `apple` and its child alone, which send
messages to AVFoundation and hand wgpu a Metal texture it did not make,
and in the tests, which write their clips with the same framework. Each
block says what it relies on.

## Testing

```sh
cargo test -p sigil-video
```

The tests write their own clips with the system's writer: each frame
carries its number, so a frame read back says which it is. They need a
graphics device and are skipped by name on a machine that has none; those
of `Playback` need nothing.

## Known limits

- WebM, Matroska and every other format AVFoundation does not open are
  refused with `UnknownFormat`. The seam for a second reader is the enum
  `Reader`: one case for each way of reading, and `Reader::open` going on
  to the next when one answers `UnknownFormat`.
- Sound is noticed and not read.
- There is no high dynamic range: a file that has it is converted to the
  range of sRGB, as the system does that. Every file is decoded in 8 bits.
- A file in the primaries of a wide display and with sRGB's own curve is
  converted through BT.709's, which makes its middle tones a little
  darker. The system can be asked for sRGB's curve only from macOS 15 on.
- Running backward, each frame is a seek.
- The system gives a program a limited number of decoders, and each open
  video holds one, so a great many videos open at once are refused with
  `Decode`.
- A file replaced while it is open is not read again.
- Only the first picture track is read.
