## Plates: `sigil.plates`

A plate is a sketch's still kept beside it: a `.txt` transcript of the
frame and a `.png` of its pixels.

```sh
python -m sigil plates sketches --dir plates            # check
python -m sigil plates sketches --dir plates --update   # record
```

A sketch that has no plate is reported `missing`, and the check fails,
until `--update` records one; `--update` also replaces a plate that
differs. A frame the reference rasteriser can draw is compared exactly.
A frame that needs a device is compared within `sigil.plates.TOLERANCE`,
its transcript exactly, and is skipped on a machine with no device. How many
lines the program of a `shader` has stands in the transcript and is not
compared: a comment in one changes no picture, and what does is seen in the pixels.

