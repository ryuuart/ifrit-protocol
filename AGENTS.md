# Repository guide

Sigil is a renderer for live visuals: a page is laid out, typeset and
drawn on the GPU, shown flat or worn by a lit 3D surface, at the pace of
a game. Sketches are written in Python.

**Work happens in `sigil/`**: Rust crates under one Python package.
`apps/` is the first Sigil, in C++. Nothing new is built on it, and
nothing in `sigil/` includes, links or imports anything from it; its
catalogue of sketches is the measure of what `sigil/` must draw, and its
structure and vocabulary are not a pattern to copy. `touchdesigner/`
holds a TouchDesigner project and its scripts; it is the owner's and is
changed only when asked. Each tree has its own guide. Read it before
changing anything in that tree:

- `sigil/AGENTS.md`: commands, where new code goes, how Rust and Python
  are divided.
- `apps/AGENTS.md`: the C++ libraries and Grimoire, their sketch host.

## Where the documentation is

- `sigil/README.md` is the canon for how the crates fit and what each
  maker may know of the others, `sigil/AGENTS.md` for how code is divided
  there, `sigil/python/README.md` and its pages, one a subject under
  `sigil/python/docs/`, for authoring a sketch, and each crate's
  `README.md` for that crate.
- `sigil/PARITY.md` is the ledger of the C++ catalogue against `sigil/`:
  what its sketches draw and whether `sigil/` says it, reaches it by hand
  or lacks it. A change to what can be drawn updates it in the same
  commit.
- `sigil/TRADITIONS.md` is the record of the made things outside the
  screen that sketches construct, such as a tiled wall or an astrolabe:
  each with its rule, its material and its sketch.
- A README is written for someone with no prior context and is checked
  against the code. Read the one beside the code before changing it, and
  do not infer a library's rules from another's.
- A defect found and not fixed in the same change is written down where
  the next reader will meet it: what the code does, what it was evidently
  meant to do, and what a test should assert once that is restored. In
  `sigil/` it goes under the limits in the README beside the code or, for
  the Python package, at the end of the page of its subject under
  `sigil/python/docs/`; in `apps/`, in
  `apps/spell-circle-canvas/FINDINGS.md`. An entry is deleted when it is
  fixed.

## How code is divided

These hold in every tree. Whoever writes the change decides by them,
without asking. The reason is given with each so that a case not listed
can be judged.

- **A file holds one subject and is named for it.** Split a file when it
  holds two subjects or is hard to find your way in. Length is only the
  prompt to look, seriously so near a thousand lines; a long file with
  one subject that reads well stays whole. A directory listing reads as
  an outline.
- **Split where something is hidden.** A module earns its place by
  putting real behaviour behind a small interface. A piece that hides
  nothing (a helper that only names one line, a wrapper that only
  forwards, a file for one small function) is folded into its user,
  because every extra
  piece is one more thing to hold in mind.
- **Private first.** A name is internal until a second module needs it
  and public only when a user of the library does. A new public name, a
  new re-export and a new dependency between libraries are design
  changes: make each on purpose and name it in the commit.
- **Dependencies point one way**, toward the libraries most others stand
  on, and never in a circle. Shared code moves to the lowest library
  whose subject it is when a second user needs it, not before. There is
  no catch-all utility library.
- **No abstraction before its second use.** A trait, a protocol or an
  extension point is added when two real implementations exist or are
  being written. With one, write the plain function.
- **An optional thing stays optional.** It is its own module, its heavy
  dependency sits behind a feature or an extra, and using it without that
  dependency raises an error that names what to install.
- **A change that cannot be made locally is a design signal.** When one
  edit forces the whole tree to re-verify, split what is too integrated;
  do not add checking.

## How to work

- **Use what exists.** Read the dependency and the code already here
  before writing a mechanism, and look at how other engines solved it.
  What is written here anyway says in its comment what was found and why
  it did not serve. When a dependency has what is needed but
  not quite, fork it and pin the fork by revision; never copy its source
  in, and never send changes to its own repository. A dependency that
  does the job is added after the usual look: who maintains it, its
  licence, what it pulls in, and whether one already present does the
  same.
- **Start from something observable.** A change names what will be seen
  to differ: a sketch, an input sequence and the expected result. A
  missing capability, a port, a visual comparison and a claim of speed
  are four different changes, and each is reported as what it is.
- **Nothing here is released.** Change a name or a signature outright,
  fix every use and keep no old spelling. Commit as each piece works; a
  pass of work may carry several breaking changes and fix forward.
- **Quick checks are part of the change; slow ones run once.** Build and
  test the one crate or module you touched as you go. The pass over the
  whole tree runs once, before a push or an integration point, which the
  owner calls.
- **One change does one thing.** Moving or renaming code is its own
  commit, with the code moved unmodified; behaviour changes after. A file
  that is split can only be reviewed this way.
- **Several hands share one index.** Stage by explicit path and commit
  with `git commit --only -m <message> -- <paths>`; a bare commit takes
  whatever another hand staged. A change you do not recognise is another
  hand's: leave it. Never rewrite the shared branch: no `reset`, `amend`
  or `rebase`. `main` is the owner's.
- **Generated files are never edited by hand.** Each tree's guide names
  them, the source to edit and the command that regenerates them.
- **Speed is designed in and measured on a release build** with the
  tree's own benches. Numbers live in bench output, never in comments or
  documents.

## Comments and documentation

A comment describes the code it sits next to, and must make sense to a
reader who has opened no other document and never saw the change.

- **No citations.** No section numbers, no document names, no "see the
  design doc". State the constraint itself. A link from one documented
  item to another in generated API documentation is not a citation.
- **No performance measurements.** A behavioural constant is different:
  if only editing the code could falsify it, keep it; if re-running a
  benchmark could, cut it.
- **No history.** No dates, no "renamed", no "used to be", no campaign
  names. When a past attempt revealed a real constraint, state the
  constraint, never the attempt.
- **One marker is allowed**: a comment line beginning `workaround:` above
  a place where this repository compensates for a defect or gap in
  something it depends on, so `grep -r 'workaround:'` lists them all.
- **Strings that ship follow the same rules**: assertion messages,
  warnings, error text.
- **Names are full words and say what they act on**, in the casing and
  conventions of the language they are written in. No invented
  abbreviations; a domain's own word is allowed in the library that is
  that domain.

## This file

A rule belongs here only if it holds in every tree and an agent would not
learn it by reading the code. A rule of one tree goes in that tree's
guide. A rule that allows no exception becomes a lint or a test whose
message says how to fix the fault, and which checks that one thing: a
test that freezes a whole listing fails for reasons that are no fault. The `CLAUDE.md` beside each
`AGENTS.md` only imports it.
