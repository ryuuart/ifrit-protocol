//! The functions an author's program calls without writing them.
//!
//! Which of them a program is given is read from its text, so that one that
//! calls none is compiled as it was written, and one that writes a function of
//! the same name has its own.
//
// Joining WGSL out of modules is what `wesl` does, and it is what Bevy's
// shaders are joined by: each file says what it imports, and a name it did
// not import is an error. A program here is one text whose plain case says
// nothing, so what is wanted is the other way round, the names it calls and
// does not declare. `naga` reads a program only once every name in it is
// known. The scan below asks no more of the text than those names.

use super::names::Names;

struct Function {
    name: &'static str,
    wgsl: &'static str,
}

/// Every function there is, each before the ones it calls.
const LIBRARY: [Function; 3] = [
    Function {
        name: "cloud",
        // Each layer is a little more than twice as fine as the one before and
        // set aside from it, so that the squares of no two lie on one another.
        wgsl: "
fn cloud(at: vec2<f32>, octaves: i32) -> f32 {
    var place = at;
    var share = 1.0;
    var shares = 0.0;
    var total = 0.0;
    for (var octave = 0; octave < max(octaves, 1); octave++) {
        total += share * noise(place);
        shares += share;
        share *= 0.5;
        place = place * 2.13 + 7.1;
    }
    return total / shares;
}
",
    },
    Function {
        name: "noise",
        wgsl: "
fn noise(at: vec2<f32>) -> f32 {
    let cell = floor(at);
    let part = at - cell;
    let eased = part * part * (3.0 - 2.0 * part);
    let above = mix(chance(cell), chance(cell + vec2<f32>(1.0, 0.0)), eased.x);
    let below = mix(chance(cell + vec2<f32>(0.0, 1.0)), chance(cell + vec2<f32>(1.0, 1.0)), eased.x);
    return mix(above, below, eased.y);
}
",
    },
    Function {
        name: "chance",
        // Worked out in whole numbers, which every device multiplies alike,
        // where the sine of a large number is each device's own. The bits of a
        // small whole number stored as an `f32` are nearly all in its upper
        // half, so that half is laid over the lower before they are mixed.
        // Nought has two spellings and is one place.
        wgsl: "
fn chance(at: vec2<f32>) -> f32 {
    let spelt = bitcast<vec2<u32>>(at);
    let bits = select(spelt, vec2<u32>(0u), spelt == vec2<u32>(0x80000000u));
    var drawn = vec3<u32>(bits ^ (bits >> vec2<u32>(16u)), 0u) * 1664525u + 1013904223u;
    drawn.x += drawn.y * drawn.z; drawn.y += drawn.z * drawn.x; drawn.z += drawn.x * drawn.y;
    drawn = drawn ^ (drawn >> vec3<u32>(16u));
    drawn.x += drawn.y * drawn.z; drawn.y += drawn.z * drawn.x; drawn.z += drawn.x * drawn.y;
    return f32(drawn.x >> 8u) * 0x1p-24f;
}
",
    },
];

/// The functions of the library that `program` calls and does not write, with
/// those that they call in turn. One that calls a function the program does
/// write calls the program's.
pub(super) fn called_by(program: &str) -> String {
    let own = Names::of(program);
    let mut called = own.called;
    let mut given = String::new();
    for function in &LIBRARY {
        if called.contains(function.name) && !own.declared.contains(function.name) {
            given.push_str(function.wgsl);
            called.extend(Names::of(function.wgsl).called);
        }
    }
    given
}

/// What a program evidently meant that is refused `at` a byte of `given`, the
/// text of [`called_by`]. That text is refused only where a name in it is the
/// program's, declared for a use of its own: a `chance` that takes more than a
/// place, or a value called as one of WGSL's functions is.
pub(super) fn laid_over_its_own(program: &str, given: &str, at: usize) -> Option<String> {
    let begun = |function: &&Function| given.find(function.wgsl).is_some_and(|start| start <= at);
    let function = LIBRARY.iter().rfind(begun)?;
    let own = Names::of(program).declared;
    let mut taken: Vec<&str> = Names::of(function.wgsl).called.into_iter().filter(|name| own.contains(name)).collect();
    taken.sort_unstable();
    let above = function.name;
    (!taken.is_empty()).then(|| {
        format!(
            "{above}, which the program has without writing it, cannot call the program's own {}: give that another \
             name, or write {above} too",
            taken.join(" or ")
        )
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn given(program: &str) -> Vec<&'static str> {
        let text = called_by(program);
        LIBRARY.iter().map(|function| function.name).filter(|name| text.contains(&format!("fn {name}("))).collect()
    }

    #[test]
    fn a_program_is_given_what_it_calls_and_what_that_calls() {
        assert_eq!(given("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(chance(uv)); }"), ["chance"]);
        assert_eq!(given("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(noise (uv)); }"), ["noise", "chance"]);
        assert_eq!(given("let a = cloud/* of three */(uv, 3);"), ["cloud", "noise", "chance"]);
    }

    #[test]
    fn a_program_that_calls_none_is_given_nothing_however_it_uses_the_words() {
        for program in [
            "fn shade(uv: vec2<f32>) -> vec4<f32> { return sample(input0, uv); }",
            "// noise(at) is not called\n/* nor /* is */ cloud(at, 3) */ fn shade() { let noise = params.noise * (1.0); }",
            "fn grained(color: vec3<f32>, noise: f32) -> vec3<f32> { return color * noise; }",
            "fn my_noise(at: vec2<f32>) -> f32 { return at.x; } fn other() { my_noise(uv); }",
            "/* left open noise(at)",
        ] {
            assert_eq!(called_by(program), "", "{program}");
        }
    }

    #[test]
    fn a_program_has_its_own_of_a_name_it_writes() {
        assert_eq!(given("fn  noise(at: vec2<f32>, salt: f32) -> f32 { return 0.0; } fn a() { noise(uv, 1.0); }"), [""; 0]);
        assert_eq!(given("struct cloud { wide: f32 } alias chance = f32; fn a() { cloud(1.0); chance(2); }"), [""; 0]);
        assert_eq!(given("fn a() { noise(uv); } fn chance(at: vec2<f32>) -> f32 { return 0.5; }"), ["noise"]);
        assert_eq!(given("const chance = 0.3; fn a() { noise(uv); }"), ["noise"]);
        assert_eq!(given("fn a() { let noise = noise(uv); var chance = chance(uv); }"), ["noise", "chance"]);
    }
}
