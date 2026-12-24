//! The fonts installed on this machine, as one collection in which a
//! family name finds the same face in every process.
//!
//! The page engine compiles this file as well, against the release of
//! Parley it is built with, so text on a page and text set by this crate
//! find a name's face by one rule.

use std::collections::BTreeSet;
use std::path::Path;

use parley::fontique::{Blob, Collection, CollectionOptions, FontInfo, SourceKind};
use skrifa::string::StringId;
use skrifa::{FontRef, MetadataProvider};

use super::fonts::LATEST_FIRST;

/// A collection over the machine's fonts, which its clones share.
pub(crate) fn installed() -> Collection {
    let mut collection = Collection::new(CollectionOptions {
        shared: true,
        system_fonts: true,
    });
    // workaround: on macOS fontique lists the machine's font files out of a
    // hash set seeded anew for each collection, and tries the faces of a
    // family that share a width, a style and a weight in the order listed, so
    // which of them a name finds changes from process to process. The files of
    // such a family are registered here, in one order: a registered family is
    // found by its name before the one the search listed. The fallback for a
    // script still names the family as the search listed it.
    if cfg!(target_os = "macos") {
        let families = families(&mut collection);
        let mut files: Vec<(Plainness, &Path)> = ambiguous(&families)
            .into_iter()
            .map(|file| (plainness(&families, file), file))
            .collect();
        files.sort();
        if LATEST_FIRST {
            files.reverse();
        }
        for (_, path) in files {
            if let Some(bytes) = bytes(&families, path) {
                collection.register_fonts(bytes, None);
            }
        }
    }
    collection
}

/// The faces of every family, each family once.
fn families(collection: &mut Collection) -> Vec<Vec<FontInfo>> {
    let ids: BTreeSet<_> = collection.family_ids().collect();
    ids.into_iter()
        .filter_map(|id| Some(collection.family(id)?.fonts().to_vec()))
        .collect()
}

/// The files of every family in which two files hold a face of one width,
/// style and weight. A family that shares one of those files is here with
/// all of its own, so that none is registered without some of its faces.
fn ambiguous(families: &[Vec<FontInfo>]) -> BTreeSet<&Path> {
    let mut files: BTreeSet<&Path> = families
        .iter()
        .filter(|family| is_ambiguous(family))
        .flatten()
        .filter_map(file)
        .collect();
    loop {
        let known = files.len();
        for family in families {
            if family
                .iter()
                .filter_map(file)
                .any(|file| files.contains(file))
            {
                files.extend(family.iter().filter_map(file));
            }
        }
        if files.len() == known {
            return files;
        }
    }
}

fn is_ambiguous(family: &[FontInfo]) -> bool {
    let asked_for = |face: &FontInfo| (face.width(), face.style(), face.weight());
    family.iter().enumerate().any(|(index, face)| {
        family[..index]
            .iter()
            .any(|other| asked_for(other) == asked_for(face) && file(other) != file(face))
    })
}

/// The file a face was found in.
fn file(face: &FontInfo) -> Option<&Path> {
    match &face.source().kind {
        SourceKind::Path(path) => Some(path),
        SourceKind::Memory(_) => None,
    }
}

/// A file as fontique maps it, which reads nothing until a face is set.
fn bytes(families: &[Vec<FontInfo>], path: &Path) -> Option<Blob<u8>> {
    families
        .iter()
        .flatten()
        .find(|face| file(face) == Some(path))?
        .load(None)
}

/// How plainly a face is what its family's name alone asks for, the plainest
/// first. A family can hold a face whose style no CSS property names, an
/// ornament or an outline, or one whose file gives it a weight that is
/// another's; the face called by the plain name is the one meant.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
enum Plainness {
    /// The family's regular face.
    Regular,
    /// One of the three faces a regular one is commonly joined by.
    Companion,
    /// A face with a style name of its own.
    Named,
}

impl Plainness {
    fn of(style: &str) -> Self {
        match style {
            "Regular" => Self::Regular,
            "Italic" | "Bold" | "Bold Italic" => Self::Companion,
            _ => Self::Named,
        }
    }
}

/// The plainness of the plainest face in a file.
fn plainness(families: &[Vec<FontInfo>], path: &Path) -> Plainness {
    families
        .iter()
        .flatten()
        .filter(|face| file(face) == Some(path))
        .filter_map(style_name)
        .map(|style| Plainness::of(&style))
        .min()
        .unwrap_or(Plainness::Named)
}

/// The name a face's file gives its style within its family.
fn style_name(face: &FontInfo) -> Option<String> {
    let bytes = face.load(None)?;
    let font = FontRef::from_index(bytes.as_ref(), face.index()).ok()?;
    [
        StringId::TYPOGRAPHIC_SUBFAMILY_NAME,
        StringId::SUBFAMILY_NAME,
    ]
    .into_iter()
    .find_map(|name| font.localized_strings(name).english_or_first())
    .map(|name| name.chars().collect())
}

#[cfg(test)]
mod tests {
    use std::collections::BTreeMap;

    use parley::fontique::{FontStyle, FontWeight, FontWidth};
    use skrifa::raw::TableProvider;

    use super::*;

    /// A face as the checksum of its font and its place in its file.
    fn identity(face: &FontInfo) -> Option<(u32, u32)> {
        let bytes = face.load(None)?;
        let font = FontRef::from_index(bytes.as_ref(), face.index()).ok()?;
        Some((font.head().ok()?.checksum_adjustment(), face.index()))
    }

    /// The face each name finds at every width, style and weight its family
    /// has.
    fn found() -> BTreeMap<String, Vec<(u32, u32)>> {
        let mut collection = installed();
        let names: Vec<String> = collection.family_names().map(str::to_owned).collect();
        let faces = |name: &String| {
            let family = collection.family_by_name(name)?;
            let mut faces: Vec<_> = family
                .fonts()
                .iter()
                .filter_map(|face| {
                    family.match_font(face.width(), face.style(), face.weight(), true)
                })
                .filter_map(identity)
                .collect();
            faces.sort();
            Some((name.clone(), faces))
        };
        names.iter().filter_map(faces).collect()
    }

    #[test]
    fn a_family_name_finds_the_same_face_whatever_order_the_files_are_listed_in() {
        // Each collection lists the machine's files anew, on macOS in an
        // order of its own.
        let first = found();
        for _ in 0..8 {
            for (name, faces) in found() {
                assert_eq!(Some(&faces), first.get(&name), "{name}");
            }
        }
    }

    #[cfg(target_os = "macos")]
    #[test]
    fn a_family_name_finds_its_regular_face_and_not_an_ornament_of_the_same_weight() {
        let family = installed()
            .family_by_name("Hoefler Text")
            .expect("macOS has the family");
        let normal = (FontWidth::NORMAL, FontStyle::Normal, FontWeight::NORMAL);
        let styles: Vec<_> = family
            .fonts()
            .iter()
            .filter(|face| (face.width(), face.style(), face.weight()) == normal)
            .filter_map(style_name)
            .collect();
        assert_eq!(styles, ["Regular", "Ornaments"]);
    }
}
