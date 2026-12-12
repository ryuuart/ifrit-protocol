# sigil-syphon

A frame shared with other programs on a Mac while it is still a texture,
through [Syphon](https://syphon.github.io). A program that publishes and
a program that reads hold the same surface on the graphics device, so no
pixel of a frame crosses a CPU between them.

The crate knows wgpu and Syphon and nothing else of Sigil's. On any
system but macOS it is empty.

```rust
let server = sigil_syphon::Server::new(&device, "plaque")?;
// ... draw the frame into `texture` and submit ...
server.publish(&queue, &texture)?;

let mut client = sigil_syphon::Client::identified(&identity)?;
if let Some(frame) = client.frame(&device)? {
    // `frame` is a wgpu texture: sample it or copy it now.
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

`Client::identified(identity)` reads the publication with that identity,
in this program or another. The publication need not be there yet:
`Client::frame(device)` attaches when it is, and attaches again when it
has gone and come back, so a reader that asks every frame follows it.
`Client::onto(description)` reads the publication a `Server::description()`
describes without looking it up, which is how one program reads its own.

`Client::frame(device)` gives the publication's frame as it stands, as a
wgpu texture on `device`, or none while there is nothing to read:

- Its first row is the picture's bottom.
- Its format is `Bgra8Unorm`.
- It is the frame's for a short while: the publisher may draw on it
  again. It is sampled or copied at once, and asked for again for the
  next frame. `Client::has_new_frame()` says whether there is a frame
  newer than the one last taken.

A publisher that died says nothing, so a reader of it would wait on
frames that never come. The framework's directory drops a publication
that stops answering, and a client attached by identity counts itself
attached only while the directory lists what it is attached to.

`available()` says whether Syphon is on the machine at all, for a
program that would sooner choose another route than be refused.

## Finding one another

Programs learn of one another's publications by notifications between
processes, and those arrive when the main thread's run loop turns. A
program with a window turns it as part of running. A program without one
calls `turn()` on its main thread from time to time: otherwise a program
started after it never finds what it publishes, and a reader in it never
hears of a publication that started after it did.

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
texture it did not make. All of it is here, behind `Server` and `Client`,
so that nothing else in the workspace needs any. Each use states what it
relies on beside it.

## Testing

```sh
cargo test -p sigil-syphon
```

The test publishes a texture and reads it back through a client in the
same process, on the machine's own device. It is skipped, saying why, on
a machine with no graphics adapter or no Syphon framework.
