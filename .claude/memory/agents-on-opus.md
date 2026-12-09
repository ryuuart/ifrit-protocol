---
name: agents-on-opus
description: "Subagents must be launched with model: opus — the user's standing instruction (2026-08-30)"
metadata:
  type: feedback
---

Launch every subagent with `model: "opus"` (Agent tool parameter). Do
not run campaign agents on the default/Fable model.

**Why:** the user (2026-08-30): "You should be running your agents in
Opus." Said mid-campaign while three Fable agents were in flight; those
were left to finish, everything after runs on Opus.

**How to apply:** set `model: "opus"` on each Agent call (forks ignore
it — avoid forks for delegated work). Related:
[[library-granularity-campaign]].

2026-09-02 (session 018DqrvCJqbYjbS3upTtbZF7 only): the user allowed Fable 5.1 agents 'for this session only'. The standing rule (opus) resumes next session.

2026-09-02 (user): the Fable-for-this-session exception is OVER once the
two lift agents running now report — "after these agents we switch back
to opus subagents". Every later launch: `model: opus`. Do not spawn
Fable again without a fresh explicit instruction.

2026-09-04 (session 014PJSnBbLzDWLeSkBvDQtj6 only): the user said "We are
going to be using Fable 5.1 agents for this session" for the polish,
extraction and consolidation campaign. Every launch in that session runs
`model: fable`. The standing rule (opus) resumes in the next session
unless the user says otherwise again.

2026-09-05 (user): "we have to go back to using Opus agents after this
next cycle of agents. We're burning through budget pretty quickly." The
Fable exception ends after wave B of the 2026-09-05 Findings/thumbnails
round; every launch after that is `model: opus`.

2026-09-12 (user, mid-campaign): "You can use fable for the rest of the
session and subagents" — Fable is allowed again for every subagent launch
from here; opus remains acceptable where already running.

2026-09-13 (user, mid-wave-2): "Don't keep on using Fable subagents. Use
Opus; remember that's the default." The 2026-09-12 allowance is OVER.
Every subagent launch from here is `model: "opus"`, full stop; a Fable
launch needs a fresh, explicit instruction in the same session, and the
morning recommendation text must not assume Fable. Two Fable agents
already running at the time were left to finish.

2026-09-20 (user, mid-campaign, after the weekly all-models quota reached 56%): "You can use fable now
to optimize its use across agents. Change to opus once you reach 80% usage." → for THIS campaign, new
agents run `model: fable` until the plan's "Weekly · Fable" figure reaches 80%, then `opus` again.
Read the figures with mcp__ccd_session_mgmt__get_usage ([[pace-against-plan-limits]]). The standing
rule (opus) resumes in the next session unless the user says otherwise.

**Effort (owner, 2026-09-22):** every subagent runs at `effort: "high"` — the Agent tool and workflow `agent()` both take it; the reshape workflow passes `EFFORT` (default high, overridable by `args.effort`).

**Model (owner, evening 2026-09-22):** Opus 5.5 — the model id is `claude-opus-5-5` (the CLI from 2.1.280 knows it; the Agent tool enum does not, so pass the id through the workflow `model` string). Still effort high.

2026-12-09 (owner, during the sigil-text rebuild on `sigil/text-port`, in reply to a status where I was
reading SigilWeave sources and drafting briefs myself): "Please use more opus agents as we approach
usage max. Even analysis and thinking. Your role is to triage and report and decide". What was asked:
as the plan's usage limit nears, hand Opus agents the reading, analysis and thinking as well as the
implementing. My reading of it: I no longer read specification sources, digest them, draft briefs
from them or review diffs line by line in my own context; an Opus agent does each and hands back a
short report, and I triage the reports, decide, merge and report to the owner. Keep my own turns few
and small (each one re-reads this session's long context on the costlier model). Still `model: "opus"`,
`effort: "high"`. Scope as given: "as we approach usage max"; I am treating it as the rule for the rest
of this campaign.

