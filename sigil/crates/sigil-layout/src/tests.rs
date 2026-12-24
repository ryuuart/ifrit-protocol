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
        // A status over a row of a number and its unit on one baseline, beside a box that takes the rest.
        let page = |status: u64| {
            let mut boxes = Boxes::new();
            let column = [("display", "flex"), ("flex-direction", "column")];
            let unit = text(&mut boxes, 3);
            let around = styled(&mut boxes, &column);
            boxes.set_children(around, &[unit]).unwrap();
            let number = text(&mut boxes, 1);
            if child_aligns != "auto" {
                boxes.set(number, "align-self", child_aligns).unwrap();
                boxes.set(around, "align-self", child_aligns).unwrap();
            }
            let row = styled(&mut boxes, &[("display", "flex"), ("align-items", row_aligns), ("gap", "4px")]);
            boxes.set_children(row, &[number, around]).unwrap();
            let status = text(&mut boxes, status);
            let panel = styled(&mut boxes, &column);
            boxes.set_children(panel, &[status, row]).unwrap();
            let main = text(&mut boxes, 1);
            boxes.set(main, "flex-grow", "1").unwrap();
            let beside = styled(&mut boxes, &[("display", "flex")]);
            boxes.set_children(beside, &[panel, main]).unwrap();
            let root = styled(&mut boxes, &column);
            boxes.set(root, "width", "320px").unwrap();
            boxes.set(root, "height", "120px").unwrap();
            boxes.set_children(root, &[beside]).unwrap();
            boxes.compute(root, Some(320.0), Some(120.0), words).unwrap();
            (boxes, root, status, unit)
        };
        let (mut kept, root, status, unit) = page(2);
        kept.set_content(status, Some(3)).unwrap();
        kept.compute(root, Some(320.0), Some(120.0), words).unwrap();
        let (new, _, _, same) = page(3);
        assert_eq!(rect(&new, same), (0.0, 0.0, 70.0, 10.0));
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
            boxes.reset(placed, "position").unwrap();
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

        // Once what listed it is gone, nothing is held of it.
        boxes.remove(against).unwrap();
        boxes.compute(root, Some(200.0), Some(100.0), unmeasured).unwrap();
        assert!(boxes.holds_no_box_removed());
    }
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
fn every_property_takes_a_value_and_goes_back_to_its_default() {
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
        assert_ne!(boxes.style(node), boxes.style(untouched), "{name} changed nothing");
        boxes.reset(node, name).unwrap();
        assert_eq!(boxes.style(node), boxes.style(untouched), "{name} did not reset");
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
