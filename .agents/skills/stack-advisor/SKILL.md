---
name: stack-advisor
description: "Recommend the best technology stack for a project or component (languages, container tooling, Terraform vs CloudFormation vs Bicep..."
---

# /stack-advisor — stack selection

> Harness root (templates, phase files, `routing.yaml`, guardrail documents): check `harness/` in the current workspace first; if absent (global plugin mode), read from `~/.gemini/config/plugins/it-engine-lab/harness/`. Project artifacts (`harness/state/`, `harness/specs/projects/`, `harness/feedback/LESSONS.md`) always live in the active project.


Input: the user's request plus the active spec if one exists. Method: `harness/stack/STACK-SELECTION.md`.

1. Extract the inputs: criticality, cost ceiling, team skills and current stack, integrations,
   compliance/residency, load shape, deadline. Missing inputs → ask (max 3 questions) or state
   the assumption.
2. List only the concerns the spec raises. Compute/hosting is not one of them: it comes from
   `deploy-advisor` (platform + mechanism + release strategy); choose the rest consistently with it. For each, shortlist 2–3 options from
   `references/catalog.md` (read the relevant section only) that satisfy the hard constraints.
3. Score 1–5 on: fit to criticality · cost at stated scale · team familiarity · integration
   effort with the other choices · operational burden · lock-in/exit cost. Show the table.
4. Facts that depend on the world as it is now (service limits, regional availability, pricing,
   versions) are verified by `researcher` against official docs — never recalled.
5. Choose; "boring wins" on ties (what the team already operates). Return the decision table for
   `plan.md` §3 — in phase 3 the `planner` writes it (sole writer of `plan.md`); when `plan.md`
   already exists, update §3 directly — and an ADR for any contentious choice.

Output
```
| Concern | Recommendation | Alternatives | Score summary | Why |
ASSUMPTIONS: …
VERIFY WITH DOCS: <facts handed to researcher / already verified with URLs>
ADR NEEDED FOR: …
```
Keep the recommendation to the simplest set of tools that meets the spec (Constitution Art. VIII);
never add a tool "for later".
