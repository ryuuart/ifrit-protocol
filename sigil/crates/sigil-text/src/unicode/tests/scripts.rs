//! Scripts and the runs of one script.

use icu_properties::props::Script;

use crate::unicode::{ScriptRun, is_specific, script_of, script_runs, shaper_script};

#[test]
fn a_character_names_its_script_and_only_a_script_of_its_own_is_specific() {
    let latin = script_of('a');
    let han = script_of('中');
    assert!(is_specific(latin));
    assert!(is_specific(han));
    assert_ne!(latin, han);
    assert_eq!(shaper_script(latin).as_str(), "Latn");
    assert_eq!(shaper_script(han).as_str(), "Hani");
    assert_eq!(script_of(' '), Script::Common);
    assert_eq!(script_of('\u{0301}'), Script::Inherited);
    assert!(!is_specific(Script::Common));
    assert!(!is_specific(Script::Inherited));
}

#[test]
fn the_shaper_is_told_the_iso_code_and_text_of_no_script_the_default() {
    assert_eq!(shaper_script(script_of('a')).as_str(), "Latn");
    assert_eq!(shaper_script(script_of('中')).as_str(), "Hani");
    assert_eq!(shaper_script(script_of('א')).as_str(), "Hebr");
    assert_eq!(shaper_script(Script::Common).as_str(), "Zyyy");
    assert_eq!(
        shaper_script(Script::Inherited),
        shaper_script(Script::Common),
        "text of no script of its own is shaped under the default rules"
    );
}

#[test]
fn common_characters_join_the_runs_around_them() {
    let text = "  abc, 中文! ";
    let runs: Vec<ScriptRun> = script_runs(text).collect();
    assert_eq!(
        runs,
        [
            // The leading spaces take the first script of their own, and
            // the comma and space stay with Latin.
            ScriptRun {
                range: 0..7,
                script: script_of('a')
            },
            // The closing punctuation stays with Han.
            ScriptRun {
                range: 7..text.len(),
                script: script_of('中')
            },
        ]
    );
}

#[test]
fn a_text_with_no_script_of_its_own_is_one_common_run() {
    let empty: Vec<ScriptRun> = script_runs("").collect();
    assert_eq!(
        empty,
        [ScriptRun {
            range: 0..0,
            script: Script::Common
        }]
    );
    let punctuation: Vec<ScriptRun> = script_runs("... 123").collect();
    assert_eq!(
        punctuation,
        [ScriptRun {
            range: 0..7,
            script: Script::Common
        }]
    );
    let emoji: Vec<ScriptRun> = script_runs("a\u{1F600}b").collect();
    assert_eq!(
        emoji,
        [ScriptRun {
            range: 0..6,
            script: Script::Latin
        }],
        "the emoji is Common and joins Latin"
    );
}

#[test]
fn a_character_no_script_claims_joins_the_run_around_it() {
    // Not assigned, and for private use: neither has a script of its own.
    assert_eq!(script_of('\u{0378}'), Script::Common);
    assert_eq!(script_of('\u{E000}'), Script::Common);
    let runs: Vec<ScriptRun> = script_runs("a\u{0378}b").collect();
    assert_eq!(runs.len(), 1);
    assert_eq!(runs[0].range, 0..4);
    assert_eq!(runs[0].script, script_of('a'));
}
