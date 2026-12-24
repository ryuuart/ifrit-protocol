use taffy::NodeId;

use crate::{Boxes, Extent, PROPERTIES};

/// A box with the given declarations.
fn styled(boxes: &mut Boxes, declarations: &[(&str, &str)]) -> NodeId {
    let node = boxes.create();
    for (name, value) in declarations {
        boxes.set(node, name, value).unwrap();
    }
    node
}

fn rect(boxes: &Boxes, node: NodeId) -> (f32, f32, f32, f32) {
    let layout = boxes.layout(node).unwrap();
    (layout.location.x, layout.location.y, layout.size.width, layout.size.height)
}

fn style(boxes: &mut Boxes, node: NodeId) -> taffy::Style {
    boxes.tree()[node].style.clone()
}

fn unmeasured(_: u64, _: (Option<f32>, Option<f32>), _: (Extent, Extent)) -> (f32, f32) {
    (0.0, 0.0)
}

#[test]
fn a_row_shares_what_its_fixed_children_leave() {
    let mut boxes = Boxes::new();
    let fixed = styled(&mut boxes, &[("width", "30px"), ("height", "20px")]);
    let growing = styled(&mut boxes, &[("flex-grow", "1"), ("height", "20px")]);
    let row = styled(
        &mut boxes,
        &[("display", "flex"), ("width", "200px"), ("height", "100px"), ("gap", "10px"), ("padding", "5px"),
          ("align-items", "start")],
    );
    boxes.set_children(row, &[fixed, growing]).unwrap();
    boxes.compute(row, Some(200.0), Some(100.0), unmeasured).unwrap();

    assert_eq!(rect(&boxes, row), (0.0, 0.0, 200.0, 100.0));
    assert_eq!(rect(&boxes, fixed), (5.0, 5.0, 30.0, 20.0));
    assert_eq!(rect(&boxes, growing), (45.0, 5.0, 150.0, 20.0));
    assert_eq!(boxes.layout(row).unwrap().padding.left, 5.0);
}

#[test]
fn a_grid_places_children_in_its_tracks() {
    let mut boxes = Boxes::new();
    let cells: Vec<NodeId> = (0..3).map(|_| boxes.create()).collect();
    let wide = styled(&mut boxes, &[("grid-column", "1 / span 2")]);
    let grid = styled(
        &mut boxes,
        &[("display", "grid"), ("width", "300px"), ("grid-template-columns", "100px repeat(2, 1fr)"),
          ("grid-auto-rows", "40px"), ("gap", "10px 20px")],
    );
    boxes.set_children(grid, &[cells[0], cells[1], cells[2], wide]).unwrap();
    boxes.compute(grid, Some(300.0), None, unmeasured).unwrap();

    assert_eq!(rect(&boxes, cells[0]), (0.0, 0.0, 100.0, 40.0));
    assert_eq!(rect(&boxes, cells[1]), (120.0, 0.0, 80.0, 40.0));
    assert_eq!(rect(&boxes, cells[2]), (220.0, 0.0, 80.0, 40.0));
    assert_eq!(rect(&boxes, wide), (0.0, 50.0, 200.0, 40.0));
    assert_eq!(rect(&boxes, grid).3, 90.0);
}

#[test]
fn a_grid_that_holds_nothing_has_the_tracks_it_states() {
    let mut boxes = Boxes::new();
    let tracks = [("display", "grid"), ("grid-template-columns", "30px 12px"), ("grid-template-rows", "20px 25px"),
                  ("gap", "5px"), ("padding", "1px"), ("align-self", "start")];
    let grid = styled(&mut boxes, &tracks);
    let root = styled(&mut boxes, &[("display", "flex"), ("width", "200px")]);
    boxes.set_children(root, &[grid]).unwrap();
    boxes.compute(root, Some(200.0), None, unmeasured).unwrap();
    assert_eq!(rect(&boxes, grid), (0.0, 0.0, 49.0, 52.0));

    // One with content of its own is as large as that.
    boxes.set_content(grid, Some(9)).unwrap();
    boxes.compute(root, Some(200.0), None, sized).unwrap();
    assert_eq!(rect(&boxes, grid), (0.0, 0.0, 11.0, 12.0));
}

#[test]
fn a_leaf_with_content_is_asked_its_size_until_it_is_marked() {
    // Content that is 120 wide on one line and wraps to 60 by 40 when it must.
    fn wrapping(_: u64, known: (Option<f32>, Option<f32>), room: (Extent, Extent)) -> (f32, f32) {
        let width = known.0.unwrap_or(match room.0 {
            Extent::Within(width) => width.min(120.0),
            Extent::Least => 60.0,
            Extent::Most => 120.0,
        });
        (width, if width < 120.0 { 40.0 } else { 20.0 })
    }

    let mut boxes = Boxes::new();
    let leaf = boxes.create();
    boxes.set_content(leaf, Some(7)).unwrap();
    let column = styled(
        &mut boxes,
        &[("display", "flex"), ("flex-direction", "column"), ("align-items", "start"), ("width", "200px")],
    );
    boxes.set_children(column, &[leaf]).unwrap();

    let mut asked = Vec::new();
    boxes
        .compute(column, Some(200.0), None, |content, known, room| {
            asked.push(content);
            wrapping(content, known, room)
        })
        .unwrap();
    assert!(!asked.is_empty() && asked.iter().all(|&content| content == 7));
    assert_eq!(rect(&boxes, leaf), (0.0, 0.0, 120.0, 20.0));
    assert_eq!(rect(&boxes, column).3, 20.0);

    // Nothing changed, so nothing is asked again.
    let mut asked_again = 0;
    boxes
        .compute(column, Some(200.0), None, |content, known, room| {
            asked_again += 1;
            wrapping(content, known, room)
        })
        .unwrap();
    assert_eq!(asked_again, 0);

    // A narrower column wraps the content, and a mark makes the leaf answer anew.
    boxes.set(column, "width", "80px").unwrap();
    boxes.mark(leaf).unwrap();
    boxes.compute(column, Some(80.0), None, wrapping).unwrap();
    assert_eq!(rect(&boxes, leaf), (0.0, 0.0, 80.0, 40.0));
}

#[test]
fn a_content_is_told_the_lengths_of_its_own_room_and_last_the_room_it_is_laid_out_in() {
    // Content 30 units for every 1,500 square units of width it is given:
    // as tall as a paragraph of that area set at that width.
    fn paragraph(_: u64, known: (Option<f32>, Option<f32>), room: (Extent, Extent)) -> (f32, f32) {
        let width = known.0.unwrap_or(match room.0 {
            Extent::Within(width) => width.min(100.0),
            Extent::Least => 25.0,
            Extent::Most => 100.0,
        });
        (width, (1500.0 / width).ceil() * 10.0)
    }

    for (padding, border, inset) in [("0px", "0px", 0.0), ("5px", "0px", 10.0), ("0px", "2px", 4.0),
                                     ("5px", "2px", 14.0)] {
        let mut boxes = Boxes::new();
        let leaf = styled(&mut boxes, &[("padding", padding), ("border-width", border)]);
        boxes.set_content(leaf, Some(1)).unwrap();
        let column = styled(
            &mut boxes,
            &[("display", "flex"), ("flex-direction", "column"), ("align-items", "stretch"), ("width", "64px")],
        );
        boxes.set_children(column, &[leaf]).unwrap();
        let mut asked = Vec::new();
        boxes
            .compute(column, Some(64.0), None, |content, known, room| {
                asked.push(known);
                paragraph(content, known, room)
            })
            .unwrap();
        let inner: f32 = 64.0 - inset;
        let height = (1500.0 / inner).ceil() * 10.0;
        assert!(asked.iter().all(|known| known.0.is_none_or(|width| width == inner)), "{padding} {border}: {asked:?}");
        assert_eq!(asked.last(), Some(&(Some(inner), Some(height))), "{padding} {border}");
        assert_eq!(rect(&boxes, leaf), (0.0, 0.0, 64.0, height + inset), "{padding} {border}");
    }
}

#[test]
fn a_content_in_a_block_is_told_the_room_it_is_laid_out_in_as_one_in_a_column_is() {
    // Content 40 tall, as wide as it may be.
    fn tall(_: u64, known: (Option<f32>, Option<f32>), room: (Extent, Extent)) -> (f32, f32) {
        let wide = if let Extent::Within(width) = room.0 { width } else { 10.0 };
        (known.0.unwrap_or(wide), known.1.unwrap_or(40.0))
    }
    for display in ["block", "flex", "grid"] {
        for (max_height, height) in [("auto", 40.0), ("25px", 15.0)] {
            let mut boxes = Boxes::new();
            let leaf = styled(&mut boxes, &[("padding", "5px"), ("max-height", max_height)]);
            boxes.set_content(leaf, Some(1)).unwrap();
            let parent =
                styled(&mut boxes, &[("display", display), ("flex-direction", "column"), ("width", "27.4px")]);
            boxes.set_children(parent, &[leaf]).unwrap();
            let mut last = None;
            boxes
                .compute(parent, Some(200.0), None, |content, known, room| {
                    last = Some(known);
                    tall(content, known, room)
                })
                .unwrap();
            let Some((Some(across), Some(down))) = last else { panic!("{display} {max_height}: {last:?}") };
            assert!((across - 17.4).abs() < 1e-4 && (down - height).abs() < 1e-4, "{display} {max_height}: {last:?}");
        }
    }
}

#[test]
fn a_row_lined_up_by_baselines_stands_as_a_new_one_does_when_what_is_beside_it_changes() {
    // As many words of 20 by 10 as the content's number says, 5 apart, in as many lines as the room makes them take.
    fn words(content: u64, known: (Option<f32>, Option<f32>), room: (Extent, Extent)) -> (f32, f32) {
        let words = content as f32;
        let fitting = |width: f32| ((width + 5.0) / 25.0).floor().clamp(1.0, words);
        let line = |words: f32| words * 25.0 - 5.0;
        let width = known.0.unwrap_or(match room.0 {
            Extent::Within(width) => line(fitting(width)),
            Extent::Least => line(1.0),
            Extent::Most => line(words),
        });
        (width, (words / fitting(width)).ceil() * 10.0)
    }
    fn text(boxes: &mut Boxes, words: u64) -> NodeId {
        let leaf = boxes.create();
        boxes.set_content(leaf, Some(words)).unwrap();
        leaf
    }
    for (row_aligns, child_aligns) in [("baseline", "auto"), ("start", "baseline")] {
        // A status over a row of a number and its unit on one baseline, in a grid, which measures them at their least.
        let page = |status: u64| {
            let mut boxes = Boxes::new();
            let column = [("display", "flex"), ("flex-direction", "column")];
            let unit = text(&mut boxes, 4);
            let around = styled(&mut boxes, &[("display", "grid"), ("align-items", "start")]);
            boxes.set_children(around, &[unit]).unwrap();
            let number = text(&mut boxes, 2);
            if child_aligns != "auto" {
                boxes.set(number, "align-self", child_aligns).unwrap();
                boxes.set(around, "align-self", child_aligns).unwrap();
            }
            let row = styled(&mut boxes, &[("display", "flex"), ("align-items", row_aligns)]);
            boxes.set_children(row, &[around, number]).unwrap();
            let status = text(&mut boxes, status);
            let over = styled(&mut boxes, &column);
            boxes.set(over, "align-items", "start").unwrap();
            boxes.set_children(over, &[status]).unwrap();
            let panel = styled(&mut boxes, &column);
            boxes.set_children(panel, &[over, row]).unwrap();
            let root = styled(&mut boxes, &[("display", "grid"), ("width", "200px")]);
            boxes.set_children(root, &[panel]).unwrap();
            boxes.compute(root, Some(200.0), None, words).unwrap();
            (boxes, root, status, unit)
        };
        let (mut kept, root, status, unit) = page(3);
        kept.set_content(status, Some(1)).unwrap();
        kept.compute(root, Some(200.0), None, words).unwrap();
        let (new, _, _, same) = page(1);
        assert_eq!(rect(&new, same), (0.0, 0.0, 95.0, 10.0));
        assert_eq!(rect(&kept, unit), rect(&new, same), "{row_aligns} {child_aligns}");
    }
}

#[test]
fn a_box_given_to_another_parent_is_answered_though_it_stands_there_as_it_stood() {
    let mut boxes = Boxes::new();
    let child = styled(&mut boxes, &[("width", "10px"), ("height", "10px")]);
    let (first, second) = (boxes.create(), boxes.create());
    let root = styled(&mut boxes, &[("display", "flex"), ("width", "100px"), ("height", "10px")]);
    boxes.set_children(first, &[child]).unwrap();
    boxes.set_children(root, &[first, second]).unwrap();
    boxes.compute(root, Some(100.0), None, unmeasured).unwrap();
    boxes.changed(root).unwrap();

    boxes.set_children(second, &[child]).unwrap();
    boxes.compute(root, Some(100.0), None, unmeasured).unwrap();
    assert_eq!(rect(&boxes, child), (0.0, 0.0, 10.0, 10.0));
    assert!(boxes.changed(root).unwrap().contains(&child));
}

#[test]
fn what_changed_answers_the_boxes_a_compute_moved_and_no_others() {
    let mut boxes = Boxes::new();
    let (a, b, c) = (
        styled(&mut boxes, &[("width", "10px"), ("height", "10px")]),
        styled(&mut boxes, &[("width", "20px"), ("height", "10px")]),
        styled(&mut boxes, &[("width", "30px"), ("height", "10px")]),
    );
    let row = styled(&mut boxes, &[("display", "flex")]);
    let below = styled(&mut boxes, &[("width", "10px"), ("height", "10px")]);
    let column = styled(
        &mut boxes,
        &[("display", "flex"), ("flex-direction", "column"), ("align-items", "start"), ("width", "200px")],
    );
    boxes.set_children(row, &[a, b, c]).unwrap();
    boxes.set_children(column, &[row, below]).unwrap();

    // Every box is answered the first time, a box before what it holds.
    boxes.compute(column, Some(200.0), None, unmeasured).unwrap();
    assert_eq!(boxes.changed(column).unwrap(), [column, row, a, b, c, below]);

    // A wider first box: it, the two it pushes along and the row that holds them; not the column or the box below.
    boxes.set(a, "width", "15px").unwrap();
    boxes.compute(column, Some(200.0), None, unmeasured).unwrap();
    assert_eq!(boxes.changed(column).unwrap(), [row, a, b, c]);

    boxes.compute(column, Some(200.0), None, unmeasured).unwrap();
    assert!(boxes.changed(column).unwrap().is_empty());
}

#[test]
fn a_box_out_of_the_flow_is_removed_from_a_box_that_is_hidden_since() {
    // By the box itself, or by its style first put back into the flow; hidden, or left with nothing in it.
    for (reset, hidden) in [(false, true), (true, true), (false, false)] {
        let mut boxes = Boxes::new();
        let placed = styled(&mut boxes, &[("position", "absolute"), ("left", "5px"), ("width", "10px")]);
        let inside = styled(&mut boxes, &[("width", "4px")]);
        let innermost = styled(&mut boxes, &[("position", "absolute"), ("width", "2px")]);
        boxes.set_children(placed, &[inside, innermost]).unwrap();
        let against = styled(&mut boxes, &[("display", "flex"), ("position", "relative"), ("width", "50px")]);
        boxes.set_children(against, &[placed]).unwrap();
        let outer = styled(&mut boxes, &[("display", "flex")]);
        boxes.set_children(outer, &[against]).unwrap();
        let root = styled(&mut boxes, &[("display", "flex")]);
        boxes.set_children(root, &[outer]).unwrap();
        boxes.compute(root, Some(200.0), Some(100.0), unmeasured).unwrap();
        assert_eq!(rect(&boxes, placed).0, 5.0);

        if reset {
            boxes.set(placed, "position", "static").unwrap();
        }
        boxes.remove(placed).unwrap();
        boxes.remove(innermost).unwrap();
        assert_eq!((boxes.len(), boxes.layout(placed).is_err()), (4, true));
        if hidden {
            boxes.set(outer, "display", "none").unwrap();
        }
        // What was in it may be given elsewhere, as after any removal.
        boxes.set_children(root, &[outer, inside]).unwrap();
        boxes.compute(root, Some(200.0), Some(100.0), unmeasured).unwrap();
        assert_eq!(rect(&boxes, inside).2, 4.0);
        assert_eq!(boxes.changed(root).unwrap().len(), 4);

    }
}

#[test]
fn a_box_out_of_the_flow_is_placed_by_the_tracks_of_a_grid_only_while_it_is_one() {
    let mut boxes = Boxes::new();
    let placed = styled(
        &mut boxes,
        &[("position", "absolute"), ("grid-column", "2"), ("left", "0px"), ("width", "10px"), ("height", "10px")],
    );
    let root = styled(
        &mut boxes,
        &[("display", "grid"), ("position", "relative"), ("width", "100px"), ("height", "50px"),
          ("grid-template-columns", "30px 1fr")],
    );
    boxes.set_children(root, &[placed]).unwrap();
    boxes.compute(root, Some(100.0), Some(50.0), unmeasured).unwrap();
    assert_eq!(rect(&boxes, placed), (30.0, 0.0, 10.0, 10.0));
    boxes.set(root, "display", "flex").unwrap();
    boxes.compute(root, Some(100.0), Some(50.0), unmeasured).unwrap();
    assert_eq!(rect(&boxes, placed), (0.0, 0.0, 10.0, 10.0));
}

#[test]
fn children_are_replaced_whole_and_a_removed_box_is_gone() {
    let mut boxes = Boxes::new();
    let (a, b, c) = (
        styled(&mut boxes, &[("width", "10px"), ("height", "10px")]),
        styled(&mut boxes, &[("width", "20px"), ("height", "10px")]),
        styled(&mut boxes, &[("width", "30px"), ("height", "10px")]),
    );
    let row = styled(&mut boxes, &[("display", "flex")]);
    boxes.set_children(row, &[a, b, c]).unwrap();
    boxes.compute(row, None, None, unmeasured).unwrap();
    assert_eq!([rect(&boxes, a).0, rect(&boxes, b).0, rect(&boxes, c).0], [0.0, 10.0, 30.0]);

    boxes.set_children(row, &[c, a]).unwrap();
    boxes.remove(b).unwrap();
    boxes.compute(row, None, None, unmeasured).unwrap();
    assert_eq!([rect(&boxes, c).0, rect(&boxes, a).0], [0.0, 30.0]);
    assert_eq!(rect(&boxes, row).2, 40.0);
    assert_eq!(boxes.len(), 3);

    assert!(boxes.layout(b).is_err());
    assert!(boxes.set_children(row, &[a, a]).is_err());
    assert!(boxes.set_children(row, &[row]).is_err());
}

#[test]
fn a_box_is_not_put_in_one_that_it_holds_however_deep() {
    let mut boxes = Boxes::new();
    let [outer, middle, inner, leaf] = std::array::from_fn(|_| boxes.create());
    boxes.set_children(outer, &[middle]).unwrap();
    boxes.set_children(middle, &[inner]).unwrap();
    for (parent, child) in [(middle, outer), (inner, outer), (inner, middle)] {
        assert!(boxes.set_children(parent, &[leaf, child]).is_err());
    }
    // What was refused left the tree as it was, and one that its holder let go of may hold it.
    boxes.compute(outer, Some(10.0), Some(10.0), unmeasured).unwrap();
    assert_eq!(boxes.changed(outer).unwrap(), [outer, middle, inner]);
    boxes.set_children(outer, &[]).unwrap();
    boxes.set_children(inner, &[outer, leaf]).unwrap();
    boxes.compute(middle, Some(10.0), Some(10.0), unmeasured).unwrap();
    assert_eq!(boxes.changed(middle).unwrap(), [outer, leaf]);
}

#[test]
fn every_property_takes_a_value_and_goes_with_a_style_that_does_not_state_it() {
    let values = |name: &str| -> &str {
        match name {
            "display" => "grid",
            "position" => "absolute",
            "box-sizing" => "content-box",
            "overflow" | "overflow-x" | "overflow-y" => "hidden",
            "aspect-ratio" => "1.5",
            "flex-grow" | "flex-shrink" => "2",
            "flex-direction" => "column",
            "flex-wrap" => "wrap",
            "align-items" | "align-self" | "justify-items" | "justify-self" => "center",
            "align-content" | "justify-content" => "space-between",
            "grid-template-columns" | "grid-template-rows" => "[start] 1fr minmax(10px, 2fr) [end]",
            "grid-auto-columns" | "grid-auto-rows" => "min-content 20px",
            "grid-auto-flow" => "column",
            "grid-column" | "grid-row" => "2 / span 3",
            "grid-column-start" | "grid-column-end" | "grid-row-start" | "grid-row-end" => "2",
            "gap" => "4px 8px",
            "margin" | "padding" | "border-width" | "inset" => "1px 2px 3px 4px",
            _ => "12px",
        }
    };
    let mut boxes = Boxes::new();
    let untouched = boxes.create();
    for name in PROPERTIES {
        let node = boxes.create();
        boxes.set(node, name, values(name)).unwrap_or_else(|error| panic!("{name}: {error}"));
        assert_ne!(style(&mut boxes, node), style(&mut boxes, untouched), "{name} changed nothing");
        boxes.give(&[(vec![node], vec![])]).unwrap();
        assert_eq!(style(&mut boxes, node), style(&mut boxes, untouched), "{name} was left behind");
    }
}

#[test]
fn styles_are_given_whole_to_every_box_listed_or_to_none() {
    let mut boxes = Boxes::new();
    let nodes = [styled(&mut boxes, &[("width", "10px"), ("flex-grow", "2")]), boxes.create(), boxes.create()];
    let (sides, wide) = (vec![("padding", "4px"), ("padding-left", "1px"), ("height", "8px")], vec![("width", "3px")]);
    boxes.give(&[(nodes[..2].to_vec(), sides.clone()), (vec![nodes[2]], wide.clone())]).unwrap();
    let alone = [styled(&mut boxes, &sides), styled(&mut boxes, &wide)].map(|node| style(&mut boxes, node));
    let given = |boxes: &mut Boxes| nodes.map(|node| style(boxes, node));
    let expected = [alone[0].clone(), alone[0].clone(), alone[1].clone()];
    assert_eq!(given(&mut boxes), expected);

    // Whichever of them is refused, by a value or by a box that is gone.
    let gone = boxes.create();
    boxes.remove(gone).unwrap();
    let other = (nodes.to_vec(), vec![("width", "30px")]);
    for refused in [(vec![nodes[1]], vec![("width", "3px"), ("height", "tall")]), (vec![gone], wide)] {
        assert!(boxes.give(&[other.clone(), refused.clone()]).is_err());
        assert!(boxes.give(&[refused, other.clone()]).is_err());
        assert_eq!(given(&mut boxes), expected);
    }
}

#[test]
fn a_value_or_a_name_that_is_not_css_is_refused_by_name() {
    let mut boxes = Boxes::new();
    let node = boxes.create();
    let refused = |boxes: &mut Boxes, name: &str, value: &str| boxes.set(node, name, value).unwrap_err().to_string();

    assert_eq!(refused(&mut boxes, "width", "12"), "'12' is not a value of 'width'");
    assert_eq!(refused(&mut boxes, "padding", "1px 2px 3px 4px 5px"), "'1px 2px 3px 4px 5px' is not a value of 'padding'");
    assert_eq!(refused(&mut boxes, "display", "inline"), "'inline' is not a value of 'display'");
    assert!(refused(&mut boxes, "colour", "red").starts_with("'colour' is not a layout property"));
}

#[test]
fn a_layout_leaves_nothing_to_round_in_a_box_it_hides_or_shows() {
    let mut boxes = Boxes::new();
    let [root, hidden, inside, leaf] = std::array::from_fn(|_| boxes.create());
    boxes.set(leaf, "width", "12.5px").unwrap();
    boxes.set(leaf, "height", "8px").unwrap();
    for (parent, child) in [(root, hidden), (hidden, inside), (inside, leaf)] {
        boxes.set_children(parent, &[child]).unwrap();
    }
    for display in ["flex", "none", "flex"] {
        boxes.set(hidden, "display", display).unwrap();
        boxes.compute(root, Some(40.0), Some(20.0), unmeasured).unwrap();
        // Every mark is taken: one left behind would lead no walk, since the boxes above it have none.
        for node in [root, hidden, inside, leaf] {
            assert!(!boxes.tree()[node].to_round.any(), "{display}: {node:?}");
        }
        let shown = if display == "none" { (0.0, 0.0) } else { (13.0, 8.0) };
        assert_eq!((rect(&boxes, leaf).2, rect(&boxes, leaf).3), shown);
    }
}

#[test]
fn a_change_asks_nothing_of_the_rows_lined_up_by_baselines_beside_it() {
    for rows in [4, 400] {
        let mut boxes = Boxes::new();
        let text = |boxes: &mut Boxes| {
            let text = boxes.create();
            boxes.set_content(text, Some(8)).unwrap();
            text
        };
        let changed = text(&mut boxes);
        let mut held = vec![changed];
        for _ in 0..rows {
            let row = styled(&mut boxes, &[("display", "flex"), ("align-items", "baseline")]);
            let inside = [text(&mut boxes), text(&mut boxes)];
            boxes.set_children(row, &inside).unwrap();
            held.push(row);
        }
        let root = styled(&mut boxes, &[("display", "flex"), ("flex-direction", "column"), ("width", "100px")]);
        boxes.set_children(root, &held).unwrap();
        boxes.compute(root, Some(100.0), None, sized).unwrap();
        for wider in 9..12 {
            boxes.set_content(changed, Some(wider)).unwrap();
            let mut asked = Vec::new();
            boxes
                .compute(root, Some(100.0), None, |content, known, room| {
                    asked.push(content);
                    sized(content, known, room)
                })
                .unwrap();
            assert!(!asked.is_empty() && asked.iter().all(|&content| content == wider), "{rows}: {}", asked.len());
        }
    }
}

/// Content as many units wide as its number, ten tall, that may be as narrow as it is given.
fn sized(content: u64, known: (Option<f32>, Option<f32>), room: (Extent, Extent)) -> (f32, f32) {
    let wide = if let Extent::Within(width) = room.0 { width.clamp(0.0, content as f32) } else { content as f32 };
    (known.0.unwrap_or(wide).max(0.0), known.1.unwrap_or(10.0).max(0.0))
}

#[test]
fn a_tree_stands_as_taffys_own_tree_of_the_same_styles_does() {
    let declarations = [
        ("display", "flex"), ("display", "grid"), ("display", "none"), ("flex-direction", "column"),
        ("position", "static"), ("position", "absolute"), ("position", "fixed"), ("inset", "10% auto auto 3.4px"),
        ("width", "33.3px"), ("width", "40%"), ("height", "12.6px"), ("height", "50%"), ("padding", "1.5px 2.2px"),
        ("border-width", "0.7px"), ("margin", "1.3px auto"), ("gap", "2.5px"), ("flex-grow", "1"),
        ("flex-wrap", "wrap"), ("align-items", "baseline"), ("align-items", "center"), ("overflow", "hidden"),
        ("grid-template-columns", "1fr 2fr"), ("grid-column", "1 / span 2"), ("grid-row", "2"),
    ];
    let mut compared = 0;
    for seed in 0..500 {
        let mut chance = fastrand::Rng::with_seed(seed);
        let mut boxes = Boxes::new();
        let mut children: Vec<Vec<usize>> = Vec::new();
        let nodes: Vec<NodeId> = (0..chance.usize(2..60))
            .map(|index| {
                let stated: Vec<_> = (0..chance.usize(..6)).map(|_| declarations[chance.usize(..declarations.len())]).collect();
                let node = styled(&mut boxes, &stated);
                boxes.set_content(node, chance.bool().then(|| chance.u64(1..90))).unwrap();
                children.push(Vec::new());
                if index > 0 {
                    children[chance.usize(..index)].push(index);
                }
                node
            })
            .collect();
        let mut taffy = taffy::TaffyTree::new();
        let theirs: Vec<NodeId> =
            nodes.iter().map(|&node| taffy.new_leaf(style(&mut boxes, node)).unwrap()).collect();
        for (index, held) in children.iter().enumerate() {
            let of = |nodes: &[NodeId]| held.iter().map(|&child| nodes[child]).collect::<Vec<_>>();
            boxes.set_children(nodes[index], &of(&nodes)).unwrap();
            taffy.set_children(theirs[index], &of(&theirs)).unwrap();
            if held.is_empty() {
                // Taffy's own tree lays out a grid that holds nothing as a box with no tracks.
                boxes.set_content(nodes[index], Some(chance.u64(0..90))).unwrap();
            }
            taffy.set_node_context(theirs[index], boxes.tree()[nodes[index]].content).unwrap();
        }
        boxes.compute(nodes[0], Some(200.0), Some(90.5), sized).unwrap();
        let room = taffy::Size { width: 200.0, height: 90.5 }.map(taffy::AvailableSpace::Definite);
        taffy
            .compute_layout_with_measure(theirs[0], room, |inputs, _, content, style| {
                crate::content::lay_out_leaf(inputs, style, content.copied(), sized)
            })
            .unwrap();
        // A box wider than the room it was offered is as tall as it is at its own width here, and in Taffy's own tree
        // as it was in the room.
        if boxes.tree().overfull > 0 {
            continue;
        }
        compared += 1;
        for (ours, theirs) in nodes.iter().zip(theirs) {
            assert_eq!(boxes.layout(*ours).unwrap(), taffy.layout(theirs).unwrap(), "seed {seed}");
        }
    }
    assert!(compared > 300, "{compared}");
}

#[test]
fn a_box_wider_than_its_room_is_as_tall_as_what_it_holds_is_at_its_own_width() {
    // A picture twice as wide as it is tall, 200 by 100 left to itself; and as many cells of 10 by 10 as the number
    // says, none narrower than three of them side by side.
    fn content(content: u64, known: (Option<f32>, Option<f32>), room: (Extent, Extent)) -> (f32, f32) {
        if content == 0 {
            return match known {
                (Some(width), _) => (width, width / 2.0),
                (_, Some(height)) => (height * 2.0, height),
                _ => (200.0, 100.0),
            };
        }
        let offered = match room.0 {
            Extent::Within(width) => width,
            Extent::Least => 0.0,
            Extent::Most => f32::INFINITY,
        };
        let cells = |width: f32| (width / 10.0).floor().clamp(1.0, content as f32);
        let width = known.0.unwrap_or(cells(offered).max(3.0) * 10.0);
        // Set in the room offered, not in the width answered, as text is.
        (width, (content as f32 / cells(known.0.unwrap_or(offered))).ceil() * 10.0)
    }
    let column = [("display", "flex"), ("flex-direction", "column"), ("align-items", "start")];
    for (within, bound, number, expected) in [
        ("15px", ("max-width", "none"), 6, (30.0, 20.0)),
        ("15px", ("max-width", "20px"), 6, (20.0, 30.0)),
        ("15px", ("max-width", "15px"), 6, (15.0, 60.0)),
        ("300px", ("max-width", "20px"), 6, (20.0, 30.0)),
        ("300px", ("min-width", "90px"), 6, (90.0, 10.0)),
        ("120px", ("max-width", "none"), 0, (200.0, 100.0)),
        ("120px", ("max-width", "100px"), 0, (100.0, 50.0)),
        ("300px", ("max-height", "40px"), 0, (80.0, 40.0)),
    ] {
        // By itself, and in boxes that are as wide as what they hold.
        for deep in 0..3 {
            let mut boxes = Boxes::new();
            let leaf = boxes.create();
            boxes.set(leaf, bound.0, if bound.1 == "none" { "auto" } else { bound.1 }).unwrap();
            boxes.set_content(leaf, Some(number)).unwrap();
            let mut inside = leaf;
            for _ in 0..deep {
                let around = styled(&mut boxes, &column);
                if number > 0 {
                    boxes.set(around, "align-items", "stretch").unwrap();
                }
                boxes.set_children(around, &[inside]).unwrap();
                inside = around;
            }
            let root = styled(&mut boxes, &column);
            boxes.set(root, "width", within).unwrap();
            boxes.set_children(root, &[inside]).unwrap();
            boxes.compute(root, Some(400.0), None, content).unwrap();
            assert_eq!((rect(&boxes, leaf).2, rect(&boxes, leaf).3), expected, "{within} {bound:?} {number} {deep}");
            assert_eq!(rect(&boxes, root).3, expected.1, "{within} {bound:?} {number} {deep}");
        }
    }
}

#[test]
fn a_change_costs_by_what_it_moves_and_not_by_the_tree() {
    // Columns of cards in a row, a card a title over a row of six texts.
    let page = |columns: u64| {
        let mut boxes = Boxes::new();
        let mut first = None;
        let column = |boxes: &mut Boxes, stated: &[(&str, &str)], children: &[NodeId]| {
            let node = styled(boxes, &[("display", "flex"), ("flex-direction", "column")]);
            stated.iter().for_each(|(name, value)| boxes.set(node, name, value).unwrap());
            boxes.set_children(node, children).unwrap();
            node
        };
        let columns: Vec<NodeId> = (0..columns)
            .map(|_| {
                let cards: Vec<NodeId> = (0..5)
                    .map(|_| {
                        let texts: Vec<NodeId> = (0..7)
                            .map(|_| {
                                let text = boxes.create();
                                boxes.set_content(text, Some(8)).unwrap();
                                text
                            })
                            .collect();
                        first.get_or_insert(texts[1]);
                        let row = styled(&mut boxes, &[("display", "flex"), ("gap", "2px")]);
                        boxes.set_children(row, &texts[1..]).unwrap();
                        column(&mut boxes, &[], &[texts[0], row])
                    })
                    .collect();
                column(&mut boxes, &[("width", "80px"), ("flex-shrink", "0")], &cards)
            })
            .collect();
        let root = styled(&mut boxes, &[("display", "flex"), ("width", "400px"), ("height", "300px")]);
        boxes.set_children(root, &columns).unwrap();
        boxes.compute(root, Some(400.0), Some(300.0), sized).unwrap();
        assert_eq!(boxes.changed(root).unwrap().len(), boxes.len());
        (boxes, root, first.unwrap())
    };
    for columns in [4, 40] {
        let (mut boxes, root, text) = page(columns);
        let looked_at = |boxes: &mut Boxes, moved: usize| {
            boxes.tree().looked_at = 0;
            boxes.compute(root, Some(400.0), Some(300.0), sized).unwrap();
            assert_eq!(boxes.changed(root).unwrap().len(), moved);
            boxes.tree().looked_at
        };
        // With nothing changed only the root is looked at, by each walk.
        assert_eq!(looked_at(&mut boxes, 0), 2);

        // A wider text moves itself and the five beside it. Rounding looks at what the boxes it is in hold, and the
        // answer at those boxes and the ones that moved.
        boxes.set_content(text, Some(11)).unwrap();
        let path = 4;
        assert_eq!(looked_at(&mut boxes, 6), 1 + columns as usize + 5 + 2 + 6 + path + 6);

        // One measured anew that is as large as it was moves nothing, and the answer looks at the root alone.
        boxes.mark(text).unwrap();
        assert_eq!(looked_at(&mut boxes, 0), 1 + columns as usize + 5 + 2 + 6 + 1);
    }
}

#[test]
fn what_is_not_displayed_costs_nothing_as_the_box_it_is_in_moves() {
    let mut boxes = Boxes::new();
    let inside: Vec<NodeId> = (0..50).map(|_| boxes.create()).collect();
    let inner = boxes.create();
    boxes.set_children(inner, &inside).unwrap();
    let hidden = styled(&mut boxes, &[("display", "none")]);
    boxes.set_children(hidden, &[inner]).unwrap();
    let around = styled(&mut boxes, &[("margin-left", "5px")]);
    boxes.set_children(around, &[hidden]).unwrap();
    let root = styled(&mut boxes, &[("width", "100px")]);
    boxes.set_children(root, &[around]).unwrap();
    boxes.compute(root, Some(100.0), None, unmeasured).unwrap();
    boxes.changed(root).unwrap();

    boxes.tree().looked_at = 0;
    boxes.set(around, "margin-left", "7px").unwrap();
    boxes.compute(root, Some(100.0), None, unmeasured).unwrap();
    // The box not displayed is come to, and what is in it is turned from at its first box.
    assert_eq!(boxes.tree().looked_at, 3 + 1);
    assert_eq!(boxes.changed(root).unwrap(), [around]);
}
