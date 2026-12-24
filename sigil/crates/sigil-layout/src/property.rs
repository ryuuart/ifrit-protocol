//! A box's style, one named property at a time.
//!
//! Each value is parsed by Taffy's own reading of CSS text. What is added
//! here is the name of each field, the shorthands that set several fields
//! at once, and a refusal that says which property and which value.

use std::str::FromStr;

use sigil_core::{Error, Result};
use taffy::{GridAutoTracks, GridPlacement, GridTemplateComponent, GridTemplateTracks, Line, Rect, Size, Style};

/// Every property [`crate::Boxes::set`] and [`crate::Boxes::give`] take.
pub const PROPERTIES: &[&str] = &[
    "align-content",
    "align-items",
    "align-self",
    "aspect-ratio",
    "border-bottom-width",
    "border-left-width",
    "border-right-width",
    "border-top-width",
    "border-width",
    "bottom",
    "box-sizing",
    "column-gap",
    "display",
    "flex-basis",
    "flex-direction",
    "flex-grow",
    "flex-shrink",
    "flex-wrap",
    "gap",
    "grid-auto-columns",
    "grid-auto-flow",
    "grid-auto-rows",
    "grid-column",
    "grid-column-end",
    "grid-column-start",
    "grid-row",
    "grid-row-end",
    "grid-row-start",
    "grid-template-columns",
    "grid-template-rows",
    "height",
    "inset",
    "justify-content",
    "justify-items",
    "justify-self",
    "left",
    "margin",
    "margin-bottom",
    "margin-left",
    "margin-right",
    "margin-top",
    "max-height",
    "max-width",
    "min-height",
    "min-width",
    "overflow",
    "overflow-x",
    "overflow-y",
    "padding",
    "padding-bottom",
    "padding-left",
    "padding-right",
    "padding-top",
    "position",
    "right",
    "row-gap",
    "top",
    "width",
];

/// Sets the fields `name` stands for from `value`.
pub(crate) fn set(style: &mut Style, name: &str, value: &str) -> Result<()> {
    let text = value.trim();
    // One field, read by its own type's parser.
    macro_rules! field {
        ($($path:tt)+) => {
            style.$($path)+ = parse(name, text)?
        };
    }
    // A field that `auto` leaves unset.
    macro_rules! optional {
        ($($path:tt)+) => {
            style.$($path)+ = match text {
                "auto" => None,
                _ => Some(parse(name, text)?),
            }
        };
    }
    match name {
        "display" => field!(display),
        "position" => field!(position),
        "box-sizing" => field!(box_sizing),
        "overflow" => {
            field!(overflow.x);
            style.overflow.y = style.overflow.x;
        }
        "overflow-x" => field!(overflow.x),
        "overflow-y" => field!(overflow.y),

        "width" => field!(size.width),
        "height" => field!(size.height),
        "min-width" => field!(min_size.width),
        "min-height" => field!(min_size.height),
        "max-width" => field!(max_size.width),
        "max-height" => field!(max_size.height),
        "aspect-ratio" => optional!(aspect_ratio),

        "inset" => style.inset = sides(name, text)?,
        "top" => field!(inset.top),
        "right" => field!(inset.right),
        "bottom" => field!(inset.bottom),
        "left" => field!(inset.left),
        "margin" => style.margin = sides(name, text)?,
        "margin-top" => field!(margin.top),
        "margin-right" => field!(margin.right),
        "margin-bottom" => field!(margin.bottom),
        "margin-left" => field!(margin.left),
        "padding" => style.padding = sides(name, text)?,
        "padding-top" => field!(padding.top),
        "padding-right" => field!(padding.right),
        "padding-bottom" => field!(padding.bottom),
        "padding-left" => field!(padding.left),
        "border-width" => style.border = sides(name, text)?,
        "border-top-width" => field!(border.top),
        "border-right-width" => field!(border.right),
        "border-bottom-width" => field!(border.bottom),
        "border-left-width" => field!(border.left),

        "align-items" => field!(align_items),
        "align-self" => optional!(align_self),
        "justify-items" => field!(justify_items),
        "justify-self" => optional!(justify_self),
        "align-content" => field!(align_content),
        "justify-content" => field!(justify_content),
        "gap" => {
            style.gap = match *words(text).as_slice() {
                [both] => {
                    let both = parse(name, both)?;
                    Size { width: both, height: both }
                }
                [row, column] => Size { width: parse(name, column)?, height: parse(name, row)? },
                _ => return Err(refusal(name, text)),
            }
        }
        "row-gap" => field!(gap.height),
        "column-gap" => field!(gap.width),

        "flex-direction" => field!(flex_direction),
        "flex-wrap" => field!(flex_wrap),
        "flex-basis" => field!(flex_basis),
        "flex-grow" => field!(flex_grow),
        "flex-shrink" => field!(flex_shrink),

        "grid-template-columns" => {
            let tracks = template(name, text)?;
            style.grid_template_columns = tracks.tracks;
            style.grid_template_column_names = tracks.line_names.into_iter().collect();
        }
        "grid-template-rows" => {
            let tracks = template(name, text)?;
            style.grid_template_rows = tracks.tracks;
            style.grid_template_row_names = tracks.line_names.into_iter().collect();
        }
        "grid-auto-columns" => style.grid_auto_columns = parse::<GridAutoTracks>(name, text)?.0,
        "grid-auto-rows" => style.grid_auto_rows = parse::<GridAutoTracks>(name, text)?.0,
        "grid-auto-flow" => field!(grid_auto_flow),
        "grid-column" => style.grid_column = span(name, text)?,
        "grid-column-start" => field!(grid_column.start),
        "grid-column-end" => field!(grid_column.end),
        "grid-row" => style.grid_row = span(name, text)?,
        "grid-row-start" => field!(grid_row.start),
        "grid-row-end" => field!(grid_row.end),

        _ => {
            return Err(Error::new(format!(
                "'{name}' is not a layout property: use one of {}",
                PROPERTIES.join(", ")
            )));
        }
    }
    Ok(())
}

fn parse<T: FromStr>(name: &str, text: &str) -> Result<T> {
    text.parse().map_err(|_| refusal(name, text))
}

fn refusal(name: &str, text: &str) -> Error {
    Error::new(format!("'{text}' is not a value of '{name}'"))
}

fn words(text: &str) -> Vec<&str> {
    text.split_ascii_whitespace().collect()
}

fn sides<T: FromStr + Copy>(name: &str, text: &str) -> Result<Rect<T>> {
    let (top, right, bottom, left) = match *words(text).as_slice() {
        [all] => (all, all, all, all),
        [upright, across] => (upright, across, upright, across),
        [top, across, bottom] => (top, across, bottom, across),
        [top, right, bottom, left] => (top, right, bottom, left),
        _ => return Err(refusal(name, text)),
    };
    Ok(Rect {
        top: parse(name, top)?,
        right: parse(name, right)?,
        bottom: parse(name, bottom)?,
        left: parse(name, left)?,
    })
}

type Template = GridTemplateTracks<String, GridTemplateComponent<String>>;

/// A grid's explicit tracks, with none for `none`.
fn template(name: &str, text: &str) -> Result<Template> {
    match text {
        "none" => Ok(Template::default()),
        _ => parse(name, text),
    }
}

/// The lines an item runs between: `start / end`, or a start alone.
fn span(name: &str, text: &str) -> Result<Line<GridPlacement<String>>> {
    let (start, end) = match text.split_once('/') {
        Some((start, end)) => (start.trim(), Some(end.trim())),
        None => (text, None),
    };
    Ok(Line {
        start: parse(name, start)?,
        end: end.map_or(Ok(GridPlacement::Auto), |end| parse(name, end))?,
    })
}
