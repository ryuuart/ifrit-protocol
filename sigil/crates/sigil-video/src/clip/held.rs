/// What a clip shows as its frames go by, with every pixel that hardly
/// changes held as it is, since one that does not change takes no bytes.
#[derive(Debug)]
pub(super) struct Held {
    shown: Vec<u8>,
    still: u8,
}

impl Held {
    /// A pixel is held while none of its values differs by more than
    /// `still`.
    pub(super) fn new(still: u8) -> Self {
        Self { shown: Vec::new(), still }
    }

    /// What is shown once `frame` has come. It is held against what is shown
    /// and not against the frame before, so that what changes slowly is not
    /// lost.
    pub(super) fn after(&mut self, frame: &[u8]) -> &[u8] {
        if self.shown.len() != frame.len() {
            self.shown = frame.to_vec();
        }
        for (shown, new) in self.shown.as_chunks_mut::<4>().0.iter_mut().zip(frame.as_chunks::<4>().0) {
            if shown.iter().zip(new).any(|(shown, new)| shown.abs_diff(*new) > self.still) {
                *shown = *new;
            }
        }
        &self.shown
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_pixel_is_drawn_anew_once_it_is_far_enough_from_what_is_shown() {
        let mut held = Held::new(3);
        let mut seen = |value: u8| {
            let shown = held.after(&[value, 100, 100, 255, 100, 100, 100, value]);
            (shown[0], shown[7])
        };
        assert_eq!([10, 12, 13, 14, 16, 18].map(&mut seen).map(|(color, _)| color), [10, 10, 10, 14, 14, 18]);
        assert_eq!(seen(200), (200, 200));
    }
}
