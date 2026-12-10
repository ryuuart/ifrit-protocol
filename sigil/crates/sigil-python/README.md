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

`Device` is the one class that joins two primitives: it rasterises each
picture a composition reads into a texture and hands the textures to a
compositor, keeping one compositor a stream of frames so that a
composition that reads the frame before it finds its own.

A refusal of what the caller wrote is a `ValueError` or `TypeError` in
the caller's terms; a failure of the machine is a `RuntimeError`.

## Boundary

Nothing an author composes with is defined here. A graphics, an element, a
scene, a composition, a sketch and a session are Python
(`python/sigil`), built on these classes. A method that would need a
model of its own belongs in a primitive or in Python.

Build it into a virtual environment with `maturin develop`, run from the
workspace root.
