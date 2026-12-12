//! The version of the interface, worked out from the interface's own source.

/// Every file of this crate, by name, as the compiler reads it.
const SOURCE: [(&str, &str); 10] = [
    ("bytes.rs", include_str!("bytes.rs")),
    ("engine.rs", include_str!("engine.rs")),
    ("layer.rs", include_str!("layer.rs")),
    ("lib.rs", include_str!("lib.rs")),
    ("paint.rs", include_str!("paint.rs")),
    ("path.rs", include_str!("path.rs")),
    ("sink.rs", include_str!("sink.rs")),
    ("stroke.rs", include_str!("stroke.rs")),
    ("text.rs", include_str!("text.rs")),
    ("version.rs", include_str!("version.rs")),
];

/// The version of [`Engine`](crate::Engine) this crate describes: a
/// fingerprint of every declaration in the crate's source. Two builds
/// agree on it exactly when they were compiled from the same
/// declarations, so an engine built from another state of this crate is
/// refused whatever changed in it: a field, a type, the order of a table,
/// a function's arguments or a named number. Comments and spacing are
/// not part of it. A taker refuses a library whose table carries any
/// other number, and reads nothing past `version` in it.
pub const VERSION: u32 = fingerprint(&SOURCE);

/// FNV-1a over the bytes of `sources` that are not comments or spacing,
/// each source closed by a byte of its own so that two sources never run
/// into one. A comment begins `//` or `/*` outside a double-quoted
/// string; a string is read whole, its escapes with it.
pub(crate) const fn fingerprint(sources: &[(&str, &str)]) -> u32 {
    let mut hash: u32 = 0x811c_9dc5;
    let mut file = 0;
    while file < sources.len() {
        let text = sources[file].1.as_bytes();
        let mut at = 0;
        let mut quoted = false;
        while at < text.len() {
            let byte = text[at];
            let next = if at + 1 < text.len() { text[at + 1] } else { 0 };
            if quoted {
                hash = (hash ^ byte as u32).wrapping_mul(0x0100_0193);
                if byte == b'\\' && at + 1 < text.len() {
                    hash = (hash ^ next as u32).wrapping_mul(0x0100_0193);
                    at += 2;
                    continue;
                }
                quoted = byte != b'"';
                at += 1;
            } else if byte == b'/' && next == b'/' {
                while at < text.len() && text[at] != b'\n' {
                    at += 1;
                }
            } else if byte == b'/' && next == b'*' {
                at += 2;
                while at + 1 < text.len() && !(text[at] == b'*' && text[at + 1] == b'/') {
                    at += 1;
                }
                at += 2;
            } else if byte.is_ascii_whitespace() {
                at += 1;
            } else {
                hash = (hash ^ byte as u32).wrapping_mul(0x0100_0193);
                quoted = byte == b'"';
                at += 1;
            }
        }
        hash = (hash ^ 0xff).wrapping_mul(0x0100_0193);
        file += 1;
    }
    hash
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_version_follows_the_declarations_and_nothing_else() {
        let table = "pub struct Engine {\n    pub version: u32,\n    pub page_release: unsafe extern \"C\" fn(page: *mut Page),\n}\n";
        let version = fingerprint(&[("engine.rs", table)]);
        let commented = "/// The table.\npub struct Engine { // the first field\n  pub version: u32, /* read alone */\n  \
                         pub page_release: unsafe extern \"C\" fn(page: *mut Page),\n}";
        assert_eq!(fingerprint(&[("engine.rs", commented)]), version, "comments and spacing count for nothing");
        let changed = [
            table.replace("version: u32", "version: u64"),
            table.replace("page: *mut Page", "page: *mut Page, node: u64"),
            table.replace("pub version: u32,\n    pub page_release", "pub page_release"),
            table.replace("\"C\"", "\"C-unwind\""),
            table.replace("page_release", "page_free"),
        ];
        for text in &changed {
            assert_ne!(fingerprint(&[("engine.rs", text)]), version, "{text}");
        }
        // A comment's marks inside a string are the string's.
        assert_ne!(fingerprint(&[("a.rs", "\"//x\"")]), fingerprint(&[("a.rs", "\"")]));
        // Where one file ends and the next begins is part of the source.
        assert_ne!(fingerprint(&[("a.rs", "ab"), ("b.rs", "c")]), fingerprint(&[("a.rs", "a"), ("b.rs", "bc")]));
    }

    #[test]
    fn every_file_of_the_crate_is_in_the_version() {
        let directory = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("src");
        let mut files: Vec<String> = std::fs::read_dir(directory)
            .unwrap()
            .map(|entry| entry.unwrap().file_name().to_string_lossy().into_owned())
            .collect();
        files.sort();
        let named: Vec<&str> = SOURCE.iter().map(|(name, _)| *name).collect();
        assert_eq!(files, named);
    }
}
