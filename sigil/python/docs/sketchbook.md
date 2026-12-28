## The sketchbook: `sigil.sketchbook`

The sketchbook is a folder of sketches kept by name, one folder a sketch:
`NAME/NAME.py`, the modules it imports from beside itself, and
`NAME/NAME.png`, a still of it. It is the folder `SIGIL_SKETCHBOOK` names,
or else `sigil/sketches` under `XDG_DATA_HOME` (`~/.local/share` when
unset). A kept sketch is an ordinary file, edited in place.

```python
sketchbook.new("orbit")                      # a starter sketch; gives its file
sketchbook.new()                             # the same, named for today: sketch_251231a, then b
sketchbook.save("drafts/plaque.py")          # a copy of a file, under its own name
sketchbook.save("drafts/plaque.py", "plaque-2", replace=True)
sketchbook.keep("dot", source)               # text made on the fly, as a sketch
[entry.name for entry in sketchbook.entries()]

sigil.load("orbit")                          # a kept name, wherever a file goes
sigil.render("orbit", time=2.0)
```

- `sigil.sketchbook.save(script, name=None, replace=False)` copies a
  sketch file and the modules it imports from beside itself. Other files
  the sketch reads (images, data) are not found and are copied by hand.
- `sigil.sketchbook.keep(name, source, beside=None, replace=False)` keeps
  text. Both run the sketch once to see that it declares one; neither
  needs the page engine or a device, and a sketch whose still cannot be
  drawn is kept without one.
- A kept name is not written over unless `replace` is true; replacing
  leaves the other files of its folder as they were.
- `sigil.sketchbook.find(target)` is the rule every loader follows: a
  file, then a folder holding a file of its own name, then a kept name.
  `sigil.sketchbook.entries()` lists what is kept without running any of
  it, each entry with the first line of its file's docstring as its
  `summary`, and `sigil.sketchbook.directory()` says where.

At a prompt, `save_sketch(name)` keeps the text of the file the sketch
was read from, if it was read from one, followed by the statements typed
that declared something: imports, functions, classes and assignments to
plain names. Statements that drove the session (`seek(2)`,
`self.count = 0`) are left out. A sketch started at an empty prompt
is kept with the imports of the starting names its statements read. With
no name, `save_sketch()` keeps under the name the sketch was opened by or
last kept under.

