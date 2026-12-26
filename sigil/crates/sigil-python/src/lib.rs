//! The Sigil primitives as a Python extension module.
//!
//! This is the whole of the boundary between the Rust primitives and the
//! Python package that authors use. It is deliberately thin: each class
//! wraps one primitive and each method is one verb of it, taking numbers,
//! text, bytes and the other wrapped primitives. Everything an author
//! composes with (a pen, elements, motion, the sketch contract) is Python
//! built on these.

use pyo3::prelude::*;

mod brush;
mod convert;
mod device;
mod elements;
mod layout;
mod outline;
mod own_thread;
mod page;
mod part;
mod paths;
mod picture;
mod syphon;
mod text;
mod video;
mod world;

#[pymodule]
mod _native {
    #[pymodule_export]
    use crate::brush::{check_brush, hatch_path, lay_dabs, ribbon_path};
    #[pymodule_export]
    use crate::convert::{parse_color, parse_duration, set_reporter};
    #[pymodule_export]
    use crate::device::{Device, Node, Texture};
    #[pymodule_export]
    use crate::elements::Tree;
    #[pymodule_export]
    use crate::layout::Boxes;
    #[pymodule_export]
    use crate::outline::Path;
    #[pymodule_export]
    use crate::page::{Page, check_declaration, has_page_engine, set_page_engine_directory};
    #[pymodule_export]
    use crate::part::{part_of, scale_for_width};
    #[pymodule_export]
    use crate::paths::{combine_paths, displace_path, offset_path, path_crossings};
    #[pymodule_export]
    use crate::picture::{Gradient, Image, Pattern, Picture, check_paint, compare_images, render_cpu};
    #[pymodule_export]
    use crate::syphon::{Syphon, SyphonReader};
    #[pymodule_export]
    use crate::text::{Flow, Fonts, Paragraph, TextLayout, hyphenate};
    #[pymodule_export]
    use crate::video::{MissingProgramError, Playback, Video, VideoWriter, Written};
    #[pymodule_export]
    use crate::world::{Instances, KeptScene, Triangles, World};
}
