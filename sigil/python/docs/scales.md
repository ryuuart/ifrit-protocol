# Scales: `sigil.scales`

A scale carries a value of the data to the place, or the colour, that
stands for it. It is a value, called with a datum:

```python
from sigil import scales

height = scales.linear((0, 80), (365, 32))       # a domain, and the range it is carried to
y = height(40)                                   # 198.5
under = height.invert(y)                         # 40.0, the value at a place
write = height.tick_format(5)
marks = [(height(tick), write(tick)) for tick in height.ticks(5)]    # 0, 20, 40, 60, 80

species = scales.band(["Staghorn", "Holly fern"], (0, 200))
left, width = species("Holly fern"), species.bandwidth

heat = scales.linear((0, 100), ("#203040", "#efb87e"))    # between two colours
```

- `sigil.scales.linear(domain, range)` spaces values evenly, `log` by
  their ratio, `power` by a power of them, and `symlog` as `log` does on
  both sides of 0 and through it. `power(..., exponent=0.5)` answers the
  radius of a circle whose area stands for the value
- `sigil.scales.time(domain, range)` takes moments, `datetime` or `date`,
  with ticks on round times of a clock and a calendar, or seconds since
  something began, written `1:30`
- `sigil.scales.band(names, range, padding=0.1)` gives each name a band
  of the range, and `point(names, range)` a point. `scale.center(name)` is
  the middle of a band, and on any other scale the place itself

The words are d3-scale's. The range is 0 to 1 unless stated, and so is
the domain of `linear`, `power` and `symlog`; `log`'s is 1 to 10, and a
`time` states its own. A range that runs down is how an axis runs up. `nice=True` rounds
the domain outward to a tick, `clamp=True` holds a value past an end at
that end, and `scale.replace(range=(0, 480))` is the scale with
something stated anew. `ticks(count)` answers about that many round
values and never one outside the domain. A tick is written with the
digits the ticks need, or as `tick_format(count, format)` is told: a
format of Python's (`".0%"`, `"%H:%M"`), text that holds one
(`"{:g} cm"`), or a function. A value a log scale has no place for is
answered `nan`. Every scale but `time`, `band` and `point` takes a NumPy
array and gives one back.

## Known limits

- The `constant` of `scales.symlog` is refused above 16,777,216, though the domain may go to numbers far past that, so a
  scale of distances in kilometres cannot be even as far as it is meant to be. That is the bound of a length on the
  page, and the constant is a number of the data. A test should assert that `scales.symlog((0, 1e10), constant=2e7)` is a scale. Until then
  divide the data.
