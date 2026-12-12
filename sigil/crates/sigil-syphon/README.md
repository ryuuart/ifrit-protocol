# sigil-syphon

Frames shared between programs on a Mac while they are still textures,
through [Syphon](https://syphon.github.io). A program that publishes and
a program that reads hold the same surface on the graphics device, so no
pixel of a frame crosses a CPU between them. A `Server` publishes a
program's frames, a `Client` is open onto one publication, and a
`Reader` keeps a publication's newest frame as a texture of the reading
program's own.

The crate knows wgpu and Syphon and nothing else of Sigil's. On any
system but macOS it is empty.

```rust
let server = sigil_syphon::Server::new(&device, "plaque")?;
// ... draw the frame into `texture` and submit ...
server.publish(&queue, &texture)?;

let client = sigil_syphon::Client::named("plaque", "")?;
let mut reader = sigil_syphon::Reader::new(client, wgpu::TextureFormat::Rgba8Unorm);
reader.read(&device, &queue)?;
if let Some(frame) = reader.texture() {
    // `frame` is a texture of this program's own, top row first.
}
```

## Publishing

`Server::new(device, name)` starts a publication under `name` from the
Metal device `device` is driven on. The name need not be unique; it is
what a person picks the publication by in another program.
`Server::identity()` is text that tells this publication from every
other, for a reader that must find exactly this one.

`Server::publish(queue, frame)` publishes a texture:

- What draws the frame must have been submitted to `queue` before the
  call. The copy is put on the same queue after it; a write that has not
  been submitted has not reached the texture.
- The texture is copied, so it is the caller's to draw on again as soon
  as the call returns.
- The texture's first row is taken to be the top of the picture. The
  surface a publication is carried on holds its first row at the
  picture's bottom, and every program that reads one reads it that way
  round, so the frame is turned over on the way across.
- Colour is carried as the texture holds it. A frame of Sigil's is
  premultiplied by its alpha, which is also what programs that read
  Syphon expect.

The framework keeps the last frame published, so a reader that attaches
later has it at once. Dropping the server stops the publication.

## Reading

A `Client` is open onto one publication, which it is told of in one of
three ways:

- `Client::named(name, application)` reads the publication a person
  picks: one offered under `name` by the program called `application`.
  Either left empty is any, so both empty is whatever is published.
  Where several are what was asked for, it is the first of them that has
  a frame.
- `Client::identified(identity)` reads the publication with that
  identity and no other, in this program or another.
- `Client::onto(description)` reads the publication a
  `Server::description()` describes without looking it up, which is how
  one program reads its own.

The publication need not be there yet: `Client::frame(device)` attaches
when it is, and attaches again when it has gone and come back, so a
reader that asks every frame follows it. `Client::publication()` says
which one frames arrive from, by its name and its program's.

`Client::frame(device)` gives the publication's frame as the publication
holds it, as a wgpu texture on `device`, or none while there is nothing
to read:

- Its first row is the picture's bottom.
- Its format is `Bgra8Unorm`.
- It is the frame's for a short while: the publisher may draw on it
  again. It is sampled or copied at once, and asked for again for the
  next frame. `Client::has_new_frame()` says whether there is a frame
  newer than the one last taken.

## Keeping a frame

`Reader::new(client, format)` keeps the newest frame of what `client` is
open onto the way a program keeps its own textures. `Reader::read(device,
queue)` brings it up to date and says whether it changed:

- A newer frame is copied on the device into a texture the reader owns,
  top row first, in `format`, so nothing the publisher does afterwards
  changes it. The colour is carried value for value, as the publication
  holds it.
- The same texture is drawn on again for the next frame while the
  publication keeps its size, and another is made when the size changes.
- When the publication leaves, the texture is let go, and that counts as
  a change.

`Reader::texture()` is what is kept, or none, and `Reader::changes()`
counts the changes: a number that stays the same only while the texture
and its pixels do, which is what a compositor asks of a texture it did
not make.

## Finding one another

Programs learn of one another's publications by notifications between
processes, and those arrive when the main thread's run loop turns. A
program with a window turns it as part of running. A program without one
calls `turn()` on its main thread from time to time: otherwise a program
started after it never finds what it publishes, and a reader in it never
hears of a publication that started after it did. `Reader::read` turns
it, so a reader read on the main thread needs nothing more.

`publications()` lists what is published on the machine now, each by its
name, its program's name and its identity. A program that has only just
started looking has heard of none yet; it turns the run loop and asks
again.

`available()` says whether Syphon is on the machine at all, for a
program that would sooner choose another route than be refused.

## A publisher that dies

A publisher that quits says so, and its readers let go at once. One that
is killed says nothing: its publication stays listed, and a client open
onto it would wait on frames that never come. The framework's directory
drops a publication only after every publication has been asked to say
that it stands and that one has not answered, and it asks only when a
program first looks at it. So a client asks: when the publication it
found has given no new frame for a few seconds, it posts that request,
and again for as long as the quiet lasts. A publication the directory no
longer lists is one the client counts itself detached from, and it then
looks for what it was asked for again, which finds a publisher started
again under the same name.

A publication that holds one picture still is quiet too, and is asked
the same; it answers, and nothing changes.

## The framework

Syphon is not linked. `Syphon.framework` is loaded as a bundle when the
first server or client is made, so a program that makes neither needs no
Syphon, and one that does on a machine without it is told so in a
sentence. It is looked for in `~/Library/Frameworks` and then
`/Library/Frameworks`, or only where the environment variable
`SIGIL_SYPHON` names it (`FRAMEWORK` is that variable's name).

It must be a release that has the Metal server and client. The
framework's message receiver gives its port a context that does not keep
the receiver alive, so a message already queued when a reader leaves can
call into a receiver that has been freed; the `syphon` port in the
sigil-vcpkg-registry builds the framework with that corrected, and
`SIGIL_SYPHON` is how a program is pointed at that build.

## Unsafe code

The workspace denies unsafe code and this crate is where it is allowed.
Sending a message to an Objective-C object is unsafe, and so is reaching
the Metal device, queue and texture under wgpu's and handing wgpu a Metal
texture it did not make. All of it is here, behind `Server`, `Client`
and the directory, so that nothing else in the workspace needs any: a
`Reader` is safe code over a `Client`. Each use states what it relies on
beside it.

## Testing

```sh
cargo test -p sigil-syphon
```

The tests publish a texture and read it back in the same process, on
the machine's own device: one through a client, as the publication holds
it, and one through a reader, as a program keeps it. They are skipped,
saying why, on a machine with no graphics adapter or no Syphon
framework. A test runs off the main thread, where no notification
arrives, so finding a publication by name and seeing one leave are
tested from Python, in `python/tests/test_guest.py`.
