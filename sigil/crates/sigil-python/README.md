# sigil-python

The primitives as one Python extension module, `sigil._native`.

This crate is the whole of the boundary between Rust and the Python
package authors use, and it is deliberately thin. Each class wraps one
primitive and each method is one verb of it, taking numbers, text, bytes
and the other wrapped classes:

| Class or function | Wraps |
| --- | --- |
| `Path`, `Gradient`, `Picture`, `Image`, `render_cpu`, `compare_images` | `sigil-picture` |
| `Fonts`, `Flow`, `TextLayout`, `layout_text`, `hyphenate` | `sigil-text` |
| `Page`, `check_declaration` | `sigil-page` |
| `Boxes` | `sigil-layout` |
| `Node`, `Device` | `sigil-compositor`, with `sigil-picture`'s GPU rasteriser |
| `World` | `sigil-world` |
| `parse_color`, `parse_duration`, `set_reporter` | `sigil-core` |

`Device` is the one class that joins two primitives. It hands a frame's
surfaces to one compositor on one graphics device: a picture as a
drawing the device's rasteriser records when the compositor asks for it,
an image as a texture uploaded once, and a composition with its size as
a composition. The compositor makes them in the order they read one
another and the device reads back the finished frame only when asked
to. Each stream of frames is a run of the compositor's, so a composition
that reads the frame before finds its own.

A refusal of what the caller wrote is a `ValueError` or `TypeError` in
the caller's terms; a failure of the machine is a `RuntimeError`.

## Boundary

Nothing an author composes with is defined here. A graphics, an element, a
scene, a composition, a sketch and a session are Python
(`python/sigil`), built on these classes. A method that would need a
model of its own belongs in a primitive or in Python.

Build it into a virtual environment with `maturin develop`, run from the
workspace root.
