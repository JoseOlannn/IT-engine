---
name: sdd-spec
description: "Write or amend a spec.md (what and why, no implementation details) from a brief using the IT Engine Lab template, with [NEEDS CLARIFICATION] markers and a criticality assessment. Use for any new feature, system, migration or project before planning, including quick specs outside the full protocol."
---

# /sdd-spec — specification

> Harness root (templates, phase files, `routing.yaml`, guardrail documents): check `harness/` in the current workspace first; if absent (global plugin mode), read from `~/.gemini/config/plugins/it-engine-lab/harness/`. Project artifacts (`harness/state/`, `harness/specs/projects/`, `harness/feedback/LESSONS.md`) always live in the active project.


Apply this workflow to the arguments or request provided by the user. (slug, then the brief text or a file path).

1. Create or open `harness/specs/projects/<slug>/spec.md` from `harness/specs/TEMPLATE-spec.md`.
2. Fill every section from the brief and the evidence you can gather cheaply (`Grep`/`Read` for
   existing systems; `researcher` for external facts). Cite sources in *Context*.
3. Write requirements as testable statements (FR-n with Given/When/Then where logic exists;
   SC-n measurable). Non-goals explicit.
4. Mark each unknown `[NEEDS CLARIFICATION: precise question]`. Ask the 3–7 most impactful ones
   with `ask_question`; fold answers in; remove markers.
5. Assess criticality (low / medium / high / critical) with the reason: blast radius, data,
   money, compliance, users affected. It drives tiers, test depth and gates.
6. Tick the spec checklist. If amending an existing spec, bump the version, keep a short
   *Amendment log* at the bottom, and note the trigger in `DECISIONS.md`.

Never put stack, libraries or repo layout in the spec; if the user insists on a technology,
record it under *Constraints (hard)* with the reason.

Output: the spec path, the criticality line, and the open questions (if any).
