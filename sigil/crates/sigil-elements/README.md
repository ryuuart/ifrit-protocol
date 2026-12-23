# sigil-elements

What the elements of a tree hold, measured where their boxes are laid
out.

It is a crate because it joins two that may not know each other.
`sigil-layout` places boxes and asks somebody how large a leaf's content
is; `sigil-text` sets text and has never heard of a box. The code that
answers the one from the other stands above both, and with no Python in
it is understood and tested by itself.

- **`Text`** is a paragraph with the settings lately made of it. `set`
  answers it broken at one extent (how long a line may be: a width, or a
  height for text in columns), setting it only when that extent is not
  among the last sixteen asked for. `measure` answers its size in the
  room a layout offers.
- **`Texts`** holds the text of each leaf that shows one, under the
  number the leaf's content has in `Boxes::set_content`. `compute` lays
  the boxes out, measures those leaves from their texts, and calls the
  caller's function only for the leaves it holds nothing for. It answers
  which texts were laid out in lines of another length than before, and
  that length, which is what a caller paints them set at. Fonts set one
  text at a time, and `compute` is refused while those of a text it holds
  are setting another; `busy` says whether they are, so that a caller can
  tell that refusal from any other.

A length layout has decided is answered as it is; any other is rounded
up to a whole unit, so that a box on the surface's grid is never smaller
than the text in it.

Whoever gives a leaf another text marks its box, since the boxes keep
the sizes they were told; `Texts` does not mark for them.

## Boundary

The crate owns what a leaf holds and the answer to how large it is. It
does not own the boxes, which are `sigil-layout`'s and are lent to it for
a layout; how text is shaped and broken, or the fonts, which are
`sigil-text`'s; what an element is, inherits or states, which is
described in Python; or painting.

## Known limits

- A `Text` is one paragraph set by itself in one column. Text that runs
  round other elements, goes on from one element into another, stands in
  several columns or is lined up by its baseline is measured by the
  caller.
- A `compute` refused for its fonts has already laid the boxes out, with the
  texts in those fonts given no size, and the boxes keep that until those
  leaves are marked.

Its tests set text in the instrument fonts, which
`python assets/fonts/install.py` installs.
