# Plates: `sigil.plates`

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

## Known limits

- `sigil plates` of a folder that holds no Python file says "0 of 0 plates hold" and answers 0, so a check of a folder that was
  moved passes. It was meant to fail, as it does for a folder that is not there. A test should assert that it answers 1 and
  names the folder. Until then have what runs it look for the names that it prints.
