//! Marks that blend with what is beneath them, put in as few layers as
//! show each mark blended after those it covers.

use kurbo::Rect;

/// The most cells a side of the grid has.
const MOST: usize = 512;

/// How many cells the side of a mark of the usual size crosses.
const ACROSS: f64 = 4.0;

/// The indices of `boxes` in tiers, to be laid down one tier after another:
/// no two boxes of a tier share a pixel, and one that shares a pixel with
/// another given before it is in a later tier. A box is where a mark can
/// leave ink, in pixels, and is rounded out to whole ones.
///
/// Marks that share no pixel do not blend with one another, so a tier drawn
/// in one layer that blends is its marks drawn in a layer each.
///
/// Which boxes meet is read from a grid whose cells hold the last tier that
/// reached them, so two boxes in one cell are taken to meet whether or not
/// they do, which costs a layer and changes no pixel.
pub(crate) fn tiers(boxes: &[Rect]) -> Vec<Vec<usize>> {
    let boxes: Vec<Rect> = boxes.iter().map(|each| each.expand()).collect();
    let bounded = || boxes.iter().filter(|each| each.is_finite());
    let Some(whole) = bounded().copied().reduce(|whole, each| whole.union(each)) else {
        return (0..boxes.len()).map(|index| vec![index]).collect();
    };
    let sides: f64 = bounded().map(|each| (each.width() + each.height()) / 2.0).sum();
    let cell = (sides / bounded().count() as f64 / ACROSS)
        .max(whole.width().max(whole.height()) / MOST as f64)
        .max(1.0);
    let cells = |length: f64| ((length / cell).ceil() as usize).clamp(1, MOST + 1);
    let (columns, rows) = (cells(whole.width()), cells(whole.height()));
    let mut last = vec![0_usize; columns * rows];
    let mut tiers: Vec<Vec<usize>> = Vec::new();
    for (index, each) in boxes.iter().enumerate() {
        // A box without an end reaches every cell on that side.
        let span = |low: f64, high: f64, start: f64, count: usize| {
            let from = if low.is_finite() { ((low - start) / cell) as usize } else { 0 }.min(count - 1);
            let to = if high.is_finite() { ((high - start) / cell).ceil() as usize } else { count };
            from..to.clamp(from + 1, count)
        };
        let across = span(each.x0, each.x1, whole.x0, columns);
        let reached = || span(each.y0, each.y1, whole.y0, rows).map(|row| row * columns + across.start..row * columns + across.end);
        let tier = reached().flat_map(|cells| &last[cells]).max().map_or(0, |tier| *tier);
        for cells in reached() {
            last[cells].fill(tier + 1);
        }
        if tier == tiers.len() {
            tiers.push(Vec::new());
        }
        tiers[tier].push(index);
    }
    tiers
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_box_is_in_a_later_tier_than_every_box_it_covers() {
        let boxes: Vec<Rect> = (0..400_u32)
            .map(|index| {
                let (x, y) = (f64::from(index * 7919 % 503), f64::from(index * 6101 % 307));
                Rect::new(x, y, x + f64::from(index % 23) + 0.5, y + f64::from(index % 11) + 0.5)
            })
            .collect();
        let tiers = tiers(&boxes);
        let mut tier_of = vec![usize::MAX; boxes.len()];
        for (tier, held) in tiers.iter().enumerate() {
            held.iter().for_each(|index| tier_of[*index] = tier);
        }
        assert!(tier_of.iter().all(|tier| *tier != usize::MAX));
        for later in 0..boxes.len() {
            for earlier in 0..later {
                let shared = boxes[later].expand().intersect(boxes[earlier].expand());
                assert!(shared.area() <= 0.0 || tier_of[earlier] < tier_of[later], "{earlier} and {later}");
            }
        }
        assert!(tiers.len() < 40, "{}", tiers.len());
    }

    #[test]
    fn boxes_apart_share_a_tier_and_one_without_an_end_shares_none() {
        let square = |x: f64| Rect::new(x, 0.0, x + 10.0, 10.0);
        assert_eq!(tiers(&[square(0.0), square(40.0), square(80.0), square(5.0)]), [vec![0, 1, 2], vec![3]]);
        let endless = Rect::new(f64::NEG_INFINITY, f64::NEG_INFINITY, f64::INFINITY, f64::INFINITY);
        assert_eq!(tiers(&[square(0.0), endless, square(40.0)]), [vec![0], vec![1], vec![2]]);
        assert_eq!(tiers(&[endless, endless]), [vec![0], vec![1]]);
        assert!(tiers(&[]).is_empty());
    }
}
