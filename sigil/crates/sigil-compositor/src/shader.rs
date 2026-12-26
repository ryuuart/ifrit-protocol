//! WGSL assembled around an author's `shade` function.

use std::fmt::{self, Write as _};
use std::ops::Range;

use sigil_core::{Error, Result};

use crate::Uniform;

mod library;
mod names;

use names::Names;

/// The vertex stage and the declarations every pass shares.
const PRELUDE: &str = "\
struct Frame { resolution: vec2<f32>, time: f32, pixel_ratio: f32, }
@group(0) @binding(0) var<uniform> frame: Frame;
@group(0) @binding(1) var linear_sampler: sampler;

struct Corner { @builtin(position) position: vec4<f32>, @location(0) uv: vec2<f32>, }

@vertex fn vertex(@builtin(vertex_index) index: u32) -> Corner {
    let corner = vec2<f32>(f32((index << 1u) & 2u), f32(index & 2u));
    var out: Corner;
    out.position = vec4<f32>(corner * 2.0 - 1.0, 0.0, 1.0);
    out.uv = vec2<f32>(corner.x, 1.0 - corner.y);
    return out;
}

fn sample(texture: texture_2d<f32>, uv: vec2<f32>) -> vec4<f32> {
    return textureSampleLevel(texture, linear_sampler, uv, 0.0);
}
";

const FRAGMENT: &str = "
@fragment fn fragment(corner: Corner) -> @location(0) vec4<f32> {
    return shade(corner.uv);
}
";

/// What a uniform is declared as, which a program is compiled for: two
/// lists with room for different numbers of rows are two programs.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub(crate) enum Kind {
    Numbers(usize),
    /// An array with [`room`] for this many rows.
    List(usize),
}

/// How many rows the array of a list of `rows` has room for, more than it holds
/// of most, so that one that grows or shrinks from frame to frame is read by a
/// program compiled before: one less than a power of two, and past 255 one
/// less than a multiple of 256. The number of rows fills the one left out, so
/// a list of the last length a uniform buffer holds is still held. WGSL has no
/// array of none, so an empty list has room for one.
fn room(rows: usize) -> usize {
    let taken = (rows + 1).max(2);
    taken.next_multiple_of(taken.next_power_of_two().min(256)) - 1
}

impl Kind {
    pub(crate) fn of(uniform: &Uniform) -> Kind {
        match uniform {
            Uniform::Float(_) => Kind::Numbers(1),
            Uniform::Vec2(_) => Kind::Numbers(2),
            Uniform::Vec3(_) => Kind::Numbers(3),
            Uniform::Vec4(_) => Kind::Numbers(4),
            Uniform::List(rows) => Kind::List(room(rows.len())),
        }
    }
}

/// The WGSL type.
impl fmt::Display for Kind {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Kind::Numbers(1) => out.write_str("f32"),
            Kind::Numbers(numbers) => write!(out, "vec{numbers}<f32>"),
            Kind::List(rows) => write!(out, "array<vec4<f32>, {rows}>"),
        }
    }
}

/// The whole module for a pass with `inputs` textures and these uniforms.
///
/// The author's own text comes first, so that the line a refusal names is the
/// author's, and what the crate declares after it, which WGSL reads in any
/// order. The functions of the library come last, where [`meant`] looks for them.
pub(crate) fn assemble<N: AsRef<str>>(body: &str, inputs: usize, uniforms: &[(N, Uniform)]) -> Result<String> {
    // A line of its own, since the author's last may be a comment.
    let mut source = format!("{body}\n{PRELUDE}struct Params {{\n");
    if uniforms.is_empty() {
        source.push_str("    unused: f32,\n");
    }
    for (name, uniform) in uniforms {
        let name = name.as_ref();
        if !is_identifier(name) {
            return Err(Error::new(format!(
                "'{name}' cannot name a shader uniform: use letters, digits and underscores, \
                 starting with a letter"
            )));
        }
        let _ = writeln!(source, "    {name}: {},", Kind::of(uniform));
        if matches!(uniform, Uniform::List(_)) {
            let count = format!("{name}_count");
            if uniforms.iter().any(|(other, _)| other.as_ref() == count) {
                return Err(Error::new(format!(
                    "'{count}' is how many rows the list '{name}' has: give the uniform '{count}' another name"
                )));
            }
            let _ = writeln!(source, "    {count}: u32,");
        }
    }
    source.push_str("}\n@group(0) @binding(2) var<uniform> params: Params;\n");
    for index in 0..inputs {
        let _ = writeln!(
            source,
            "@group(0) @binding({}) var input{index}: texture_2d<f32>;",
            3 + index
        );
    }
    source.push_str(FRAGMENT);
    source.push_str(&library::called_by(body));
    Ok(source)
}

/// What a program evidently meant that the device refused, where that is
/// known, with `source` what [`assemble`] made of it.
pub(crate) fn meant<N: AsRef<str>>(body: &str, uniforms: &[(N, Uniform)], source: &str) -> Option<String> {
    meant_a_list(body, uniforms).or_else(|| past_its_end(body, source))
}

/// What is meant by a program that is refused in what the crate wrote after
/// it. A mistake in its own text is told by the device's words alone.
fn past_its_end(body: &str, source: &str) -> Option<String> {
    let refused = refused(source)?;
    if refused.start < body.len() {
        return None;
    }
    let own = Names::of(body);
    if own.left_open > 0 {
        return Some("the program ends with a { that no } closes".to_owned());
    }
    let given = library::called_by(body);
    let library = source.len() - given.len();
    if refused.start >= library {
        return library::laid_over_its_own(body, &given, refused.start - library);
    }
    let word = &source[refused.clone()];
    let declared = refused.start < library - FRAGMENT.len() && own.declared.contains(word);
    declared.then(|| {
        format!("the program declares {word}, a name that every program has already: give the program's own another")
    })
}

/// Where in `source` the device refuses it, by the device's own reading.
fn refused(source: &str) -> Option<Range<usize>> {
    use wgpu::naga::valid::{Capabilities, ValidationFlags, Validator};

    let at = match wgpu::naga::front::wgsl::parse_str(source) {
        Err(refusal) => refusal.location(source),
        Ok(module) => {
            let mut reader = Validator::new(ValidationFlags::all(), Capabilities::all());
            reader.validate(&module).err().and_then(|refusal| refusal.location(source))
        }
    }?;
    Some(at.offset as usize..(at.offset + at.length) as usize)
}

/// What is meant by a program that reads how many rows a uniform has that is
/// one value.
fn meant_a_list<N: AsRef<str>>(body: &str, uniforms: &[(N, Uniform)]) -> Option<String> {
    uniforms.iter().find_map(|(name, uniform)| {
        let (name, kind) = (name.as_ref(), Kind::of(uniform));
        let counted = matches!(kind, Kind::Numbers(_)) && body.contains(&format!("params.{name}_count"));
        counted.then(|| {
            format!(
                "the program reads params.{name}_count, and '{name}' was given as one value, {kind}, and not as a list: \
                 give a list as rows, each number in a row of its own"
            )
        })
    })
}

/// Whether an assembled pass reads the frame's time anywhere in it, by
/// the device's own reading of the source: a member named `time` of the
/// `frame` it is handed, or the whole of `frame` taken at once. A source
/// that cannot be read is taken to, since nothing says it does not.
pub(crate) fn reads_clock(source: &str) -> bool {
    use wgpu::naga::{Expression, TypeInner};

    let Ok(module) = wgpu::naga::front::wgsl::parse_str(source) else {
        return true;
    };
    let frame = module
        .global_variables
        .iter()
        .find(|(_, variable)| variable.name.as_deref() == Some("frame"));
    let Some((frame, variable)) = frame else {
        return true;
    };
    let TypeInner::Struct { members, .. } = &module.types[variable.ty].inner else {
        return true;
    };
    let Some(time) = members.iter().position(|member| member.name.as_deref() == Some("time")) else {
        return true;
    };
    let functions = module.functions.iter().map(|(_, function)| function);
    functions
        .chain(module.entry_points.iter().map(|entry| &entry.function))
        .any(|function| {
            let is_frame = |at| matches!(function.expressions[at], Expression::GlobalVariable(of) if of == frame);
            function.expressions.iter().any(|(_, expression)| match expression {
                Expression::AccessIndex { base, index } => is_frame(*base) && *index as usize == time,
                Expression::Load { pointer } => is_frame(*pointer),
                _ => false,
            })
        })
}

fn is_identifier(name: &str) -> bool {
    let mut characters = name.chars();
    characters.next().is_some_and(|first| first.is_ascii_alphabetic())
        && characters.all(|character| character.is_ascii_alphanumeric() || character == '_')
}

/// The bytes of a `Params` struct holding these uniforms, laid out as WGSL
/// lays out a struct in a uniform buffer: each member on its alignment, the
/// whole rounded up to sixteen bytes.
pub(crate) fn pack<N>(uniforms: &[(N, Uniform)]) -> Vec<u8> {
    let mut bytes = Vec::new();
    for (_, uniform) in uniforms {
        let (values, alignment): (&[f32], usize) = match uniform {
            Uniform::Float(value) => (std::slice::from_ref(value), 4),
            Uniform::Vec2(values) => (values, 8),
            Uniform::Vec3(values) => (values, 16),
            Uniform::Vec4(values) => (values, 16),
            Uniform::List(rows) => (rows.as_flattened(), 16),
        };
        bytes.resize(bytes.len().next_multiple_of(alignment), 0);
        for value in values {
            bytes.extend_from_slice(&value.to_le_bytes());
        }
        if let Uniform::List(rows) = uniform {
            bytes.resize(bytes.len() + (room(rows.len()) - rows.len()) * 16, 0);
            bytes.extend_from_slice(&(rows.len() as u32).to_le_bytes());
        }
    }
    bytes.resize(bytes.len().next_multiple_of(16).max(16), 0);
    bytes
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn uniforms_are_packed_where_wgsl_reads_them() {
        let uniforms = vec![
            ("a".to_owned(), Uniform::Float(1.0)),
            ("b".to_owned(), Uniform::Vec2([2.0, 3.0])),
            ("c".to_owned(), Uniform::Vec3([4.0, 5.0, 6.0])),
            ("d".to_owned(), Uniform::Float(7.0)),
            ("e".to_owned(), Uniform::Vec4([8.0, 9.0, 10.0, 11.0])),
        ];
        let floats: Vec<f32> = pack(&uniforms)
            .as_chunks::<4>()
            .0
            .iter()
            .map(|bytes| f32::from_le_bytes(*bytes))
            .collect();
        assert_eq!(
            floats,
            [1.0, 0.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0]
        );
        assert_eq!(pack::<&str>(&[]).len(), 16);
    }

    /// The count stands after the rows, and the whole is rounded up to a row.
    #[test]
    fn the_longest_list_a_uniform_buffer_of_the_usual_size_holds_is_one_short_of_its_rows() {
        let taken = |rows: usize| pack(&[("rows", Uniform::List(vec![[0.0; 4]; rows]))]).len();
        let usual = wgpu::Limits::default().max_uniform_buffer_binding_size as usize;
        assert_eq!(usual, 65_536);
        assert_eq!(taken(4095), usual);
        assert!(taken(4096) > usual);
    }

    #[test]
    fn a_list_is_an_array_with_room_for_its_rows_of_four_and_its_count_and_an_empty_one_is_a_row_of_zeros() {
        let uniforms = vec![
            ("size".to_owned(), Uniform::Float(9.0)),
            ("balls".to_owned(), Uniform::list(&[[1.0, 2.0], [3.0, 4.0]]).unwrap()),
            ("none".to_owned(), Uniform::List(vec![])),
            ("last".to_owned(), Uniform::Float(5.0)),
        ];
        let source = assemble("", 0, &uniforms).unwrap();
        assert!(source.contains("    balls: array<vec4<f32>, 3>,\n    balls_count: u32,\n"), "{source}");
        assert!(source.contains("    none: array<vec4<f32>, 1>,\n    none_count: u32,\n"), "{source}");
        let words: Vec<u32> = pack(&uniforms)
            .as_chunks::<4>()
            .0
            .iter()
            .map(|bytes| u32::from_le_bytes(*bytes))
            .collect();
        let numbers = |values: [f32; 4]| values.map(f32::to_bits);
        let expected = [
            numbers([9.0, 0.0, 0.0, 0.0]),
            numbers([1.0, 2.0, 0.0, 0.0]),
            numbers([3.0, 4.0, 0.0, 0.0]),
            [0; 4],
            [2, 0, 0, 0],
            [0; 4],
            [0, 5.0_f32.to_bits(), 0, 0],
        ];
        assert_eq!(words, expected.concat());
    }

    #[test]
    fn a_list_whose_rows_are_not_alike_or_whose_count_is_taken_is_refused() {
        let refused = |rows: &[&[f32]]| Uniform::list(rows).unwrap_err().message().to_owned();
        let unlike = refused(&[&[1.0], &[1.0, 2.0]]);
        assert!(unlike.contains("row 1 holds 2 numbers where the first holds 1: give the shorter each number it lacks"), "{unlike}");
        assert!(refused(&[&[0.0; 5]]).contains("row 0 holds 5"));
        assert!(refused(&[&[]]).contains("row 0 holds 0"));
        let taken = [("ball", Uniform::List(vec![])), ("ball_count", Uniform::Float(1.0))];
        let refused = assemble("", 0, &taken).unwrap_err();
        assert!(refused.message().contains("give the uniform 'ball_count' another name"), "{refused}");
    }

    #[test]
    fn a_pass_reads_the_clock_when_its_program_does_and_not_when_it_spells_the_word() {
        let assembled = |body: &str| assemble(body, 0, &[("time_scale".to_owned(), Uniform::Float(1.0))]).unwrap();
        let still = "// no time passes here\nfn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(params.time_scale); }";
        assert!(!reads_clock(&assembled(still)));
        let direct = "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(frame.time); }";
        assert!(reads_clock(&assembled(direct)));
        let through = "fn phase() -> f32 { let now = frame; return now.time; }\n\
                       fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(phase()); }";
        assert!(reads_clock(&assembled(through)));
        // What the device would refuse is taken to read it.
        assert!(reads_clock("fn shade("));
    }

    /// The program writes a `chance` of its own and calls `noise`, and neither
    /// is what is wrong with it.
    #[test]
    fn a_program_that_is_not_ended_is_told_so() {
        let body = "fn chance(at: vec2<f32>) -> f32 { return 0.5; }
            fn shade(uv: vec2<f32>) -> vec4<f32> { if uv.x > 0.5 { return vec4<f32>(noise(uv)); }";
        let none: &[(&str, Uniform)] = &[];
        let told = |body: &str| meant(body, none, &assemble(body, 0, none).unwrap());
        assert_eq!(told(body).as_deref(), Some("the program ends with a { that no } closes"));
        assert_eq!(told(&format!("{body} return vec4<f32>(); }} // and no more")), None);
    }

    #[test]
    fn a_uniform_name_that_is_not_an_identifier_is_refused() {
        let refused = assemble("", 0, &[("my speed".to_owned(), Uniform::Float(1.0))]).unwrap_err();
        assert!(refused.message().starts_with("'my speed' cannot name a shader uniform"));
    }
}
