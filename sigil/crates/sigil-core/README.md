# sigil-core

The vocabulary every Sigil crate shares, and nothing that draws.

- **`Color`** is straight sRGB with alpha, four `f32`s from 0 to 1. It
  parses CSS colour text (`Color::parse`), prints as hex (`to_hex`) and
  compares exactly, so a description that carries one compares too.
- **`parse_duration`** reads a CSS time (`300ms`, `1.5s`) into seconds.
- **`Part`** is a rectangle of whole pixels of something larger, which an
  executor or a compositor draws alone. `Part::of` works it out from a
  region in units: it has every pixel the region covers any of, and what is
  no part of the whole is refused. `Part::scale_for_width` is the scale at
  which that is a stated number of pixels across.
- **`Error`** and **`Result`** carry one sentence a person can act on. A
  crate that refuses what a caller wrote says so in the caller's terms.
- **`report`** and **`report_once`** are the one door a crate speaks
  through when it carries on past something it could not do, such as a
  CSS filter it does not draw. `set_reporter` routes those messages; the
  Python package sends them to the sketch's host.

A crate that needs to tell another crate something uses these types.
Anything richer than these belongs to the crate whose domain it is.
