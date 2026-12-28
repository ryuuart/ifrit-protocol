# sigil-video

A video file's frames on the graphics device: open a file, ask for the
frame at a time, and have it as a texture; and the other way, hand frames
over one after another and have them as a file.

It is a crate because it isolates three things nothing else here should
carry: a platform framework, AVFoundation; an optional program, ffmpeg, for
the files the framework does not open; and an encoder in C, Google's of
WebP, which is built in under the feature `webp`, on unless it is left out.
Without it a name that ends in `.webp` is refused. It can also be
understood and tested alone: a file goes in and textures come out, or
the reverse. It knows wgpu and nothing else of Sigil's.

```rust
let mut video = sigil_video::Video::open("clouds.mp4", &device, &queue)?;
let playback = sigil_video::Playback::new(video.info().duration)?;

// A still or an export: exactly the frame of its moment.
let frame = video.frame(playback.current_time(4.25))?;

// A live window: what is ready, and never a wait.
if let Some(frame) = video.try_frame(playback.current_time(clock))? {
    // `frame.texture` is a wgpu texture, top row first.
}

// Written out: the k-th frame given stands at k over the frame rate.
let settings = sigil_video::Settings::new(1280, 720, (30, 1));
let mut writer = sigil_video::Writer::create("drawn.mp4", &settings)?;
for texture in drawn {
    writer.write_frame(&device, &queue, &texture)?;
}
let written = writer.finish()?;
```

## What it owns

- **`Video`** is an open file and the thread that reads it ahead. `info()`
  says what the file is: the size it is shown at, its duration, its frame
  rate, whether it can be seen through and whether it has sound. `frame`
  gives the frame at a time exactly and waits for it; `try_frame` gives
  the newest one ready at or before the time and never waits for one to be
  decoded. Opening waits until the file's header has been read.
- **`Moments`** is an open file shown at several times at once, with a
  `Video` for each time shown together.
- **`Frame`** is one picture: its texture and the time it is first shown.
- **`Playback`** is the arithmetic from a clock to a time in the file, in
  the words of an HTML video element: a playback rate, looping, playing,
  pausing, going to a time, having ended. `within` says where a time past
  either end of the file is shown. It knows no file and no device,
  and `Video` does not know it: a caller asks for the time it says.
- **`Writer`** is a file being written. It is made from a path, whose name
  says the kind of file (`Writer::knows` tells whether it does), and **`Settings`**: the size, the frame rate as a
  fraction, and where the usual does not do a width of the file's own, a
  **`Coding`**, whether alpha is kept, a bit rate, and of a clip how good it
  is and how many bytes it may have; and how many frames are to come, where
  that is known. `write_frame` takes a texture, `write_pixels`
  bytes, and `finish`, or `finish_with`, closes the file and answers with a **`Written`**: how
  large its frames are, how many there are and at what rate, how long it
  is, how many bytes it has, how it is coded and how well, and whether it
  can be seen through.
- **`Error`** says what was wrong. `MissingProgram` is the refusal that
  installing FFmpeg makes good, and says so.

## Which reader opens a file

The file decides, and nothing is asked of the caller. On a Mac the system
is tried first. It opens mp4, mov and m4v files with the codings the
machine has decoders for. What it does not know goes to FFmpeg's programs,
which open WebM and Matroska, with VP8, VP9 and AV1, animated GIF and
WebP images, and whatever else the installed release reads. On any other
system every file goes to them.

`ffprobe` and `ffmpeg` are run as programs and never linked, so nothing of
FFmpeg's is needed to build this crate or to read what the system reads.
They are looked for on `PATH`, and release 5.1 or later is needed. On a Mac
`brew install ffmpeg` installs both, on Windows `winget install Gyan.FFmpeg`,
and on Linux the package `ffmpeg` of the system. A program that is started from the
Finder and not from a shell has a shorter `PATH`, on which Homebrew's
programs are not found.

## Writing

A name ends in one of these, and nothing else has to be said:

| Name | Usual coding | Also | Alpha | Written by |
| --- | --- | --- | --- | --- |
| `.mp4` | H.264 | HEVC | let go | the system on a Mac, else ffmpeg |
| `.mov` | ProRes 4444, or HEVC where alpha is not to be kept | H.264 | kept by ProRes 4444, and by HEVC where the system writes it | the same |
| `.webm` | VP9 | | kept | ffmpeg |
| `.gif` | GIF | | kept as seen or not, half and more being seen | ffmpeg |
| `.webp` | WebP | | kept | this process |

- **Every frame once.** The k-th frame given is the k-th of the file, but
  of a clip that was to be small, and stands at k over the frame rate, however long it took to come and
  whether or not it differs from the one before. In an mp4 or a mov that
  time is exact, since the frame rate gives the file its clock; a WebM
  and a WebP round it to a thousandth of a second and a GIF to a hundredth,
  each frame by itself, so that nothing adds up. In a WebP a frame that is
  the same as the one before is not there a second time: that one stands
  longer.
- **Alpha that is let go** leaves the frame as it is seen over black. A
  frame that is to be over another colour is drawn over it before it is
  given. `keep_alpha` set to false lets it go in every coding.
- **Colour** is taken as sRGB's values and the file says so: the matrix
  and the primaries of BT.709 with the curve of sRGB. A Mac older than
  macOS 15 has no word for that curve and is told BT.709's. A GIF says
  nothing and is sRGB's by custom.
- **Sizes.** H.264 and HEVC keep one colour for two by two pixels. A size
  with an odd side is refused, and the refusal names the nearest even one
  and the even width that `written_width` may say instead; no row is added or cut without a word. The other codings take any.
- **A width of its own.** `written_width` says how many pixels across the
  frames are in the file, and they keep their shape. Each pixel is then the
  mean of what it covers of the frame that was given, worked out by the pass
  that draws it or, for bytes, by the processor. The file has as many whole
  rows as that fills, and in H.264 and HEVC the even number below; what is over
  at the bottom is left out. Frames are never made larger.
- **Whole pixels.** `width` and `height` are those of the picture and need not
  be whole: something 520 units high drawn at a scale of 0.3137 is 163.14
  pixels high. A frame of it is given in 164 rows, as many as hold it, the last
  of which it covers in part and is seen through in part, and the file has the
  163 it fills. A GIF with one clear pixel in it holds every frame whole, so
  that row alone would make it many times larger.
- **Rates.** A GIF is refused above 50 frames a second and a WebP above 90,
  because what shows them slows down shorter frames.
- **Bits.** Without a bit rate the picture is to look as it was given, and
  the file is as large as that takes. ProRes 4444, GIF and WebP refuse one.
- **Frames that stand alone** are at most two seconds apart in H.264, HEVC
  and VP9, and every two seconds in VP9, in its colour and its alpha alike,
  so that a file written here is quickly sought in.

**A clip** is an animated WebP or a GIF: a file that is shown where a
picture is, plays for ever and is small enough to share. It holds nothing of
how its pictures move, as a video does, so a frame costs what changed in it.
Four things are done about that, unasked.

- What hardly changes is held. A pixel is drawn anew only once it differs
  from what is shown by more than a few of its 256 steps, so that the shiver
  of a grain takes no bytes. It is held against what is shown and not against
  the frame before, so what changes slowly is not lost. A light that passes
  over a smooth ground moves its pixels one way together, and would leave a
  stain of that depth behind: a block of eight by eight pixels is drawn anew
  once the mean of it is off by a step and a half.
- A GIF has one set of colours for the whole clip, found in a first pass over
  all of it, and stands for those between them with a pattern that keeps its
  place. What stands still is then written once.
- A WebP is written by Google's encoder, which codes the part of each frame
  that changed, in its lossy or its lossless coding, whichever is smaller. That
  is mostly smaller than a GIF; a fine grain or line that moves over a still
  ground can come out the other way round, as every colour of it is coded. It
  has no frame that stands alone but the first.
- `Writer::usual` says what is to be given of a run where nobody says, a
  **`Usual`**: one of so many frames that there are at most 30 a second, at most
  640 pixels across, and four seconds of what does not say how long it is. A
  video takes it all. The writer itself leaves nothing out unasked.

`quality` is from 0, the smallest file, to 1, and 0.75 where nothing is said.
In a WebP it is the encoder's own, and at 1 every pixel is kept. In a GIF it
is how many colours there are, 256 from 0.75 up and 32 at 0. In both it is by
how much a pixel or a block has to change, by nothing at 1. `most_bytes` is how many bytes the
file may have. One that has more is coded again, each time from the frames
as they were given, and gives up **quality** first, down to 0.3; then
**frames**, one of every two, of three and so on, as long as 10 a second are
left; then **pixels**, down to a quarter of the width. As soon as it is small
enough, as much quality as fits is given back. It lasts as long as before: the
last frame stands for no more than were left for it. `Written` says what became of
it, and where all of that is not enough `TooLarge` says how small it came to
be, and no file is written. `finish_with` calls back as each attempt begins, for
a caller that shows how far it is, and takes a word to give up.

The frames of a GIF, and of any clip that has a number of bytes to keep to,
are kept as they come, in a second hidden file beside the first, four bytes a
pixel, until the last has: `finish` then does the coding. A minute of 640 by
360 pixels at 30 a second is 1.7 GB, and as much of 1920 by 1080 is 15 GB. They
take at most half of what is free on the disk, and more is refused: before the
first frame where `expected_frames` says how many are to come, and else once
they are too many. A WebP without a number of bytes is coded as it comes and
keeps none.

**What a frame is given as.** A texture is in `Rgba8Unorm` or
`Bgra8Unorm`, of colour multiplied by its alpha, and may be bound for a
shader to read; what a `Video` gives is one. Bytes are red, green, blue
and alpha, the colour not multiplied by it, as an image is kept, and need
no device. Either is taken as it is at the call and may be drawn over at
once.

**How it gets there.** On the caller's thread a pass draws the texture as
its coding takes it: the alpha multiplied out, left in, or gone. Where the
system writes, it draws straight onto a surface the encoder reads, and no
pixel crosses the processor. For ffmpeg and for a clip it is copied to memory the writer's
thread reads and hands over. That thread waits for the device and for the
encoder. Two frames may wait for it, and giving one more waits until there
is room, so memory does not grow behind a slow coding.

**Half a file is never at the path.** The file is written in the same
folder under a hidden name, `.sigil-video-` and two numbers, and takes its
place in one step when `finish` has closed it. What was there before stays
until then. Dropped without that, a writer ends its program, removes the
file and waits until both are done. A path that cannot be written to is
refused by `create`, before any encoder is started.

**When something goes wrong.** A frame of another size or format is refused
with `WrongFrame`, is not in the file, and the next takes its place. After
any other error the video is given up: every later call says it again, and
no file is left. A coding error may come with a later frame than its own,
or with `finish`.

**The file is the one that was opened.** Each reader holds it open, and
ffmpeg is handed it so and not by its name, so a file that is replaced, as a
`Writer` does, or removed goes on as it was, through every seek and every
round. `another` is refused then, with `Replaced` or `NotFound`. A file
written over where it lies, with no new one made, cannot go on: the next seek
is refused with `Replaced`, and frames read on before that may be of either.

## The frame at a time

The frame at a time is the last that begins at or before it; before the
first it is the first, and after the last the last. A frame's time in a
file is a whole number of ticks of the file's clock, so where the clock is
finer than the frames, or does not tick a whole number of times for each,
their times have been rounded, up as often as down.
A frame therefore counts as begun half a tick early, and the k-th frame is
the one at k over the frame rate.

The length `info()` gives is freed of such rounding too: many a file tells it
in thousandths of a second, and where that is all it is off by it is a whole
number of frames, so that a file that loops comes round when its last frame
is over. A GIF is as long as it says, in hundredths of a second, which are too
coarse to tell 30 frames a second from television's 29.97.

Times may be asked for in any order. Going forward, frames are read before
they are asked for. A time before the last one, or more than a second past
what has been read, is sought: the file is decoded again from the last
place before it that it can be decoded from. With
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
`is_behind` tells whether what it last gave stood in so for a frame still to
come, for a caller whose clock stands still and who would not ask again.
Before the first frame has been decoded it answers none, so a caller that
wants a picture from the first moment asks `frame` once.

One video is asked for one time at a time: two moments of one file shown
at once, far apart, seek against each other, and are two videos.
`another` opens the file of a video once more without waiting for it, since
what the file is is known.

`Moments` does this for whoever shows any number of times: it is asked for
a time under a number, the turn, which says what is shown together, and
hands each time to the video that reads toward it, whatever order they are
asked in. The file is opened once more only where every video it holds is
shown already in the turn, and no more than eight times. Past that a caller
that waits has each frame by a seek, and one that does not is given what
the video standing nearest shows. A video is let go once 120 turns have
passed that did not ask for it, but for one, which stays as long as the
`Moments` does.

## The texture

Every frame is in `Bgra8Unorm`, which can be viewed as `Bgra8UnormSrgb`:
sRGB-encoded colour multiplied by its alpha, top row first, at the size
`info()` gives. It may be sampled and copied from. This holds whichever
reader opened the file; how the pixels come to the texture does not.

### Read by the system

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
its colour is taken as the system takes it: BT.601 for pictures of up to
640 by 480 and BT.709 for larger ones.

### Read by ffmpeg

The pictures are bytes on a pipe, so here pixels do cross the processor.
They are asked for as they are coded, one plane of 8-bit values after
another with colour at the size it is kept in, uploaded, and made into
the frame by a pass on the device that turns them into red, green and
blue, multiplies the alpha in and squares the pixels. Upload and pass are
the work of the video's own thread. The planes are written over by the
next picture; the frame is a texture of its own.

Alpha in VP8 and VP9 lies beside the pictures as pictures of its own.
`ffprobe` calls such a file `yuv420p` and FFmpeg's own decoders leave the
alpha out without a word, so those of libvpx are asked for by name where
the file's `alpha_mode` says there is alpha. The colour of such a file is
not multiplied by it.

Colour comes out as it does from the system, within what rounding does to
it: a file both read has one look. There are two differences. A file with
no word on its colour is taken as web browsers take it, BT.601 below 720
rows and BT.709 from there on. High dynamic range is brought into sRGB's
by ffmpeg and in its way.

## Threads

Each video has one thread, which opens the file, waits for the decoder and
makes the textures. The calling thread waits for it in `open` and `frame`
and nowhere else: `try_frame` never waits for a decoder or a pipe. Where a pass is needed the thread submits it to the
queue the video was opened with, before the frame is given, so work a
caller submits afterwards finds it done. Dropping the video tells the
thread to end and does not wait for it; it ends after the frame it is
decoding.

A video read by ffmpeg has one running `ffmpeg` at most, which decodes on
until the pipe is full and then stands still, and a second thread that
listens to what it says, the time of each picture among it. Coming to a
time out of order is another `ffmpeg`, started once the one before is
gone. Told a time, `ffmpeg` begins with the first frame at that time or
after it, never the one that stands there, so it is told a time two
frames early, and where that is not enough, one further back. Dropping
the video ends the program at once, and the thread then waits for it to
be gone, so that nothing is left in the system's list. Should this whole
process end without letting go of anything, `ffmpeg` finds its pipe
closed and ends by itself.

A `Writer` has one thread too, and through ffmpeg one program and a second
thread that listens to it. Unlike a `Video`'s, its drop waits for them.

## What it refuses to own

- **The clock.** It is asked for a time and never keeps one. Which moment
  it is, and whether it may wait, are the caller's to say.
- **How a frame is shown**: its place, its fit and its blend belong to
  whatever draws the texture.
- **Pacing.** A writer is given frames and never asks for one: which moment
  of a sketch each shows is the caller's to say.
- **Fetching.** It opens a file on this machine.

## Unsafe code

`unsafe` is allowed in the module `apple` and its child alone, which send
messages to AVFoundation and hand wgpu Metal textures it did not make,
and in the tests, which write some clips with the same framework. Each
block says what it relies on.

## Testing

```sh
cargo test -p sigil-video
```

The tests write their own files, with a `Writer` where it can and with the
system's writer or ffmpeg where a clip is one it does not make: each frame carries its number, so a frame read back says which it
is. They need a graphics device, and those of WebM and of writing need FFmpeg's
programs with libvpx; on a machine without them they are skipped by name. Those of
`Playback` need nothing, and nor do most of `tests/clips.rs`, which read a WebP back with the decoder that comes with the encoder. On a Mac the two readers are also held against
each other, over files both open, and ffmpeg writes what the system does.

## Known limits

- Sound is noticed and not read, and none is written.
- `MissingProgram` calls the file one in a format the program is used for "as
  WebM, Matroska and GIF files are", and says how FFmpeg is installed on a Mac
  and on Linux. On Windows and on Linux it is said of an mp4 and a mov too, and
  Windows is not named. It was meant to be true of the system it is said on: a
  test should assert that the message for an mp4 on Windows names mp4 and
  `winget install Gyan.FFmpeg`.
- Frames are written from 8 bits a value, in ProRes 4444 too, and in the
  range of sRGB.
- A process that is ended outright while it writes leaves the hidden file
  behind, of a clip those with its frames and its colours too, and on a Mac
  one of the system's beside it. Nothing removes them.
- Through ffmpeg HEVC is written without alpha.
- The system's coder of H.264 spends its bits by how fast frames are given
  to it, so two files written from the same frames may decode a few levels
  apart. ProRes comes out the same each time.
- A GIF has 256 colours for all of it, so a clip that goes through many
  different pictures has few for each.
- A GIF with clear pixels holds each of its frames whole, so it is larger.
  Where a frame without any is followed by one with some, those are not
  clear but show the frame before, until the next: ffmpeg says of a frame
  that it is to be taken away only where it has clear pixels itself. A test
  should write a frame that is opaque and one that is clear in its left half,
  and assert that the second is clear there.
- A clip that is to keep to a number of bytes is coded up to some fifteen
  times over, one after another, and its frames take the room of their
  pixels on disk meanwhile.
- Quality and a number of bytes are said of a clip alone. An mp4, a mov and a
  WebM take a bit rate.
- An animated WebP is read back only by an ffmpeg that has a decoder for it,
  which not every release has.
- A GIF is always said to be one that can be seen through, because ffprobe
  does not tell which are.
- H.264 and HEVC files are refused above 8192 pixels a side, and a machine's
  encoder may take less; the system then gives a number and no word for it.
- There is no high dynamic range: a file that has it is converted to the
  range of sRGB, by the system or by ffmpeg. A release of ffmpeg whose
  `scale` filter has no `out_primaries` cannot, and the file's values are
  then taken as they are. Every frame is made of 8 bits a value.
- A file in the primaries of a wide display and with sRGB's own curve is
  converted through BT.709's, which makes its middle tones a little
  darker. The system can be asked for sRGB's curve only from macOS 15 on.
- Running backward, each frame is a seek, and through ffmpeg each seek is
  a program started.
- Read by ffmpeg, a file whose alpha is not coded afresh where its
  pictures are, as many clips made for the web are not, cannot be decoded
  from there. A seek then tries from further and further back and takes
  several programs. Remembering the places that serve would save that.
- An mp4 or mov file that marks a part of its pictures to be seen is shown
  squeezed when ffmpeg reads it, which is on a system that is no Mac:
  ffmpeg takes the shape of a pixel from the size of the part and that of
  the whole picture. A test should hold such a file, read by ffmpeg, to
  the size the part has.
- A file whose own clock begins later than nought, as an MPEG transport
  stream's does, is timed from where it begins when ffmpeg reads it.
- A file that does not say how long it is, as one written while it was
  sent does not, is read through once without decoding it when it is
  opened.
- Of the primaries of wide displays those of BT.2020 and Display P3 are
  converted when ffmpeg reads the file, and any others are taken as
  sRGB's.
- Built and tested on a Mac. The build without the system's reader has
  been checked there too, and no other system has been tried.
- The system gives a program a limited number of decoders, and each open
  video it reads holds one, so a great many videos open at once are
  refused with `Decode`.
- `Moments` opens no further reader of a file that was replaced or removed,
  so of more times shown together than it then has readers for, a caller that
  waits has each by a seek and one that does not sees some as the nearest.
- A program is handed the file and not its name, so a format that only the
  name tells is not known, and nor is a file that says which others to read,
  as a playlist does.
- Only the first picture track is read.
- An AVIF that moves is read by ffmpeg as a still over black. Such a file
  holds its first picture by itself and then the moving ones, and the alpha
  of each in a track of its own; the first track is taken, so every time
  answers that one picture, opaque, with the `duration` of the whole file
  and a `frame_rate` of 1. It was meant to be shown as it moves and to be
  seen through, as an animated WebP is, or else to be refused. A test should
  write an AVIF of eight frames, a red bar that moves over a clear ground,
  and assert that the frame at a time in its fifth has the bar where the
  fifth has it and is clear at its corner. Until then make it a WebP or a
  WebM.
- The frame rate read back from a file just written is, rarely and only on a
  machine busy with other work, not the rate it was written at:
  `every_frame_is_in_the_file_once_at_its_own_time` in `tests/writing.rs`
  asserts that the two agree within a thousandth, and that assertion does not
  always hold. It is meant to hold always, since what a file says of its rate
  does not depend on what else runs. The cause is not known. Where the
  assertion fails the test should say which kind of file it was and which
  reader answered, and keep the file.
