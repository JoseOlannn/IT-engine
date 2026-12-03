---
name: sdd-plan
description: "Produce plan.md (architecture, stack, repositories, environments, delivery order, constitution gates) from a validated spec using the IT Engine Lab template and the stack/repo advisors. Use when a spec exists and the user asks how to build it, for architecture proposals, or in phase 3."
---

# /sdd-plan — implementation plan

> Harness root (templates, phase files, `routing.yaml`, guardrail documents): check `harness/` in the current workspace first; if absent (global plugin mode), read from `~/.gemini/config/plugins/it-engine-lab/harness/`. Project artifacts (`harness/state/`, `harness/specs/projects/`, `harness/feedback/LESSONS.md`) always live in the active project.


Target argument provided by the user (slug).

1. Read `harness/specs/projects/<slug>/spec.md` (and its validation report). Stop if the spec has
   unresolved `[NEEDS CLARIFICATION]` markers — planning on an ambiguous spec is wasted work.
2. Decide what is already fixed (existing codebase, mandated stack) with `Grep`/`Read`. Load
   `deploy-advisor` when where it runs or how it is released is open, `stack-advisor` only for the
   other open stack concerns, and `repo-strategy` for the repository layout.
   Load the dominant role skill for the architecture (`role-solutions-architect` for cloud,
   `role-data-engineer` for pipelines, `role-software-engineer` for applications).
3. Dispatch `planner` for projects of medium criticality or above (it writes the file and
   returns a summary); write the plan yourself for small, low-criticality work.
4. Fill `harness/specs/TEMPLATE-plan.md` completely: architecture (Mermaid), stack table with
   alternatives and reasons, repositories and git model, delivery order, testing summary,
   operations (deploy/rollback/monitoring/backups/cost estimate), constitution gates with
   *Complexity tracking* for any failure, risks, deferred items.
5. Record contentious choices as ADRs (`harness/specs/TEMPLATE-decision-record.md`) under
   `<slug>/adr/`.
6. Present a one-paragraph summary per contentious choice and the gate table; ask for G3 (or
   state the default).

Output: plan path, ADR paths, gate status, the open decisions for the user.
