/// How many pixels each way are looked at together. Google's encoder of WebP
/// draws anew or leaves as they are as many, from the same corner on.
const BLOCK: usize = 8;

/// What is drawn anew of a block in which something changed.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(super) enum Anew {
    /// The pixels that did, for a file in which each costs what it is.
    Pixels,
    /// All of it, for a coder that takes a block or leaves it, and takes one
    /// only where a value in it changes by more than what is passed over.
    Blocks,
}

/// What a clip shows as its frames go by, with what hardly changes held as
/// it is, since a pixel that does not change takes no bytes.
#[derive(Debug)]
pub(super) struct Held {
    shown: Vec<u8>,
    width: usize,
    still: u8,
    adrift: f64,
    anew: Anew,
}

impl Held {
    /// Holds the pixels of frames `width` across, at a quality from 0 to 1.
    ///
    /// A pixel is held while none of its values differs by more than `still`,
    /// which is the shiver of a grain: as many go up as down. Where a light
    /// passes over they go one way together, and what it leaves behind is
    /// seen as a stain long before one of them is so far off, so a block is
    /// drawn anew once the mean of what it shows is off by much less.
    pub(super) fn new(width: u32, quality: f64, still: u8, anew: Anew) -> Self {
        Self {
            shown: Vec::new(),
            width: width as usize,
            still,
            adrift: (1.0 - quality) * 6.0,
            anew,
        }
    }

    /// What is shown once `frame` has come. It is held against what is shown
    /// and not against the frame before, so that what changes slowly is not
    /// lost.
    pub(super) fn after(&mut self, frame: &[u8]) -> &[u8] {
        if self.shown.len() != frame.len() {
            self.shown = frame.to_vec();
        }
        let frame = frame.as_chunks::<4>().0;
        for top in (0..frame.len()).step_by(self.width * BLOCK) {
            for left in (top..top + self.width).step_by(BLOCK) {
                let across = BLOCK.min(top + self.width - left);
                let rows = (left..frame.len()).step_by(self.width).take(BLOCK);
                self.hold(frame, rows.flat_map(|row| row..row + across));
            }
        }
        &self.shown
    }

    /// Holds or draws anew one block, whose pixels are at `places`.
    fn hold(&mut self, frame: &[[u8; 4]], places: impl Iterator<Item = usize> + Clone) {
        let shown = self.shown.as_chunks_mut::<4>().0;
        let is_far = |shown: &[u8; 4], new: &[u8; 4]| shown.iter().zip(new).any(|(shown, new)| shown.abs_diff(*new) > self.still);
        let (mut off, mut pixels, mut far) = ([0_i32; 4], 0, false);
        for at in places.clone() {
            pixels += 1;
            far |= is_far(&shown[at], &frame[at]);
            for ((off, shown), new) in off.iter_mut().zip(shown[at]).zip(frame[at]) {
                *off += i32::from(new) - i32::from(shown);
            }
        }
        let adrift = off.iter().any(|off| f64::from(off.abs()) > self.adrift * f64::from(pixels));
        if !(far || adrift) {
            return;
        }
        if self.anew == Anew::Pixels && !adrift {
            for at in places {
                if is_far(&shown[at], &frame[at]) {
                    shown[at] = frame[at];
                }
            }
            return;
        }
        let marked = if self.anew == Anew::Blocks && !far {
            // Without a mark the coder would not take it, and it would never
            // be mended.
            let Some(marked) = mark(shown, frame, places.clone(), self.still) else { return };
            Some(marked)
        } else {
            None
        };
        places.for_each(|at| shown[at] = frame[at]);
        if let Some((at, part, value)) = marked {
            shown[at][part] = value;
        }
    }
}

/// Where in a block that is to be drawn anew one value is to be, and what,
/// for it to have changed by just more than `still`: the one that is
/// furthest off already, of what is not seen through.
fn mark(
    shown: &[[u8; 4]],
    frame: &[[u8; 4]],
    places: impl Iterator<Item = usize>,
    still: u8,
) -> Option<(usize, usize, u8)> {
    let opaque = places.filter(|at| shown[*at][3] == 255 && frame[*at][3] == 255);
    let (at, part) = opaque
        .flat_map(|at| (0..3).map(move |part| (at, part)))
        .max_by_key(|(at, part)| shown[*at][*part].abs_diff(frame[*at][*part]))?;
    let (from, enough) = (shown[at][part], still.saturating_add(1));
    let (up, down) = (from.checked_add(enough), from.checked_sub(enough));
    let value = if frame[at][part] >= from { up.or(down) } else { down.or(up) };
    value.map(|value| (at, part, value))
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A frame of three blocks by one and a half, of the greys that `grey`
    /// says of a place across and down.
    fn frame(grey: impl Fn(usize, usize) -> u8) -> Vec<u8> {
        (0..12).flat_map(|y| (0..24).map(move |x| (x, y))).flat_map(|(x, y)| [grey(x, y), grey(x, y), grey(x, y), 255]).collect()
    }

    fn at(shown: &[u8], x: usize, y: usize) -> u8 {
        shown[(y * 24 + x) * 4]
    }

    #[test]
    fn a_pixel_is_drawn_anew_once_it_is_far_enough_from_what_is_shown() {
        let mut held = Held::new(24, 0.75, 3, Anew::Pixels);
        let mut seen = |value: u8| {
            let shown = held.after(&frame(|x, y| if (x, y) == (9, 10) { value } else { 100 }));
            (at(shown, 9, 10), at(shown, 10, 10))
        };
        assert_eq!([90, 92, 93, 94, 96, 98].map(&mut seen), [90, 90, 90, 94, 94, 98].map(|value| (value, 100)));
    }

    /// Every other pixel goes up as the others go down, which is held; and
    /// all go up by less, which is not, but in the block where they do.
    #[test]
    fn a_block_is_drawn_anew_once_its_mean_is_off() {
        for anew in [Anew::Pixels, Anew::Blocks] {
            let mut held = Held::new(24, 0.75, 5, anew);
            let first = frame(|_, _| 100);
            assert_eq!(held.after(&first), first);
            assert_eq!(held.after(&frame(|x, y| if (x + y) % 2 == 0 { 104 } else { 96 })), first, "{anew:?}");
            assert_eq!(held.after(&frame(|_, _| 101)), first, "{anew:?}");
            let lit = frame(|x, _| if (8..16).contains(&x) { 102 } else { 100 });
            let shown = held.after(&lit);
            let differ = shown.iter().zip(&lit).filter(|(shown, lit)| shown != lit).count();
            assert_eq!(differ, if anew == Anew::Blocks { 2 } else { 0 }, "one value in each block is marked");
            assert!(shown.iter().zip(&first).filter(|(shown, first)| shown.abs_diff(**first) > 5).count() == differ, "{anew:?}");
        }
    }

    #[test]
    fn a_block_that_a_pixel_of_changed_is_drawn_anew_whole_where_that_costs_no_more() {
        let mut held = Held::new(24, 0.75, 5, Anew::Blocks);
        held.after(&frame(|_, _| 100));
        let next = frame(|x, y| if (x, y) == (1, 1) { 200 } else { 101 });
        let shown = held.after(&next);
        assert_eq!((at(shown, 1, 1), at(shown, 7, 7), at(shown, 8, 0)), (200, 101, 100));
    }

    /// At the ends of what a value may be the mark goes the other way.
    #[test]
    fn a_mark_is_a_value_there_is() {
        let (white, near) = ([[253, 253, 253, 255]], [[255, 255, 255, 255]]);
        assert_eq!(mark(&white, &near, 0..1, 5).unwrap().2, 247);
        assert_eq!(mark(&[[1, 1, 1, 255]], &[[0, 0, 0, 255]], 0..1, 5).unwrap().2, 7);
        assert_eq!(mark(&[[1, 1, 1, 0]], &[[0, 0, 0, 0]], 0..1, 5), None);
    }
}
