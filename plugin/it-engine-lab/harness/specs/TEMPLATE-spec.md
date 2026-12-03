# Spec — <project name>

Slug: `<slug>` · Created: YYYY-MM-DD · Criticality: low | medium | high | critical (why: …)
Status: draft | validated | amended (vN)

> The spec says WHAT is needed and WHY. It never names a stack, a library or a repository layout —
> those belong to `plan.md`. Mark anything unknown as `[NEEDS CLARIFICATION: question]`.

## 1. Objective

One paragraph: the outcome the user wants and the problem it solves. Who benefits.

## 2. Context

- Current situation (systems, data, teams, processes involved). Cite sources: files, URLs, the brief.
- Triggers / deadlines / dependencies on other work.

## 3. Scope

**In scope**
- …

**Out of scope (non-goals)**
- …

## 4. Users, actors and systems

| Actor / system | Role in this project | Interface (API, UI, event, file, CLI) |
|---|---|---|

## 5. Functional requirements

Numbered, testable, one behaviour each. Use Given/When/Then for anything with logic.

- FR-1 …
- FR-2 …

## 6. Non-functional requirements

| Area | Requirement | How it will be verified |
|---|---|---|
| Availability / SLO | | |
| Downtime tolerance (maintenance window allowed? how long?) | | |
| Max time to revert a bad release | | |
| Performance / scale | | |
| Security / compliance | | |
| Cost ceiling | | |
| Observability | | |
| Data retention / privacy | | |

## 7. Constraints and assumptions

- Constraints (hard): …
- Assumptions (default readings taken; the user can overturn them): …

## 8. Success criteria

Measurable, checkable at phase 6/7:
- SC-1 …

## 9. Risks (initial)

| Risk | Likelihood | Impact | Mitigation / owner |
|---|---|---|---|

## 10. Open questions

- [NEEDS CLARIFICATION: …]

## Spec checklist (phase 1 gate)

- [ ] No `[NEEDS CLARIFICATION]` markers remain
- [ ] Every FR is testable and every SC is measurable
- [ ] Non-goals are explicit
- [ ] Criticality is justified
- [ ] No implementation details leaked in (stack, libraries, repo layout)

## Validation report (phase 2, appended by the orchestrator)

```
VERDICT:
BLOCKING:
RISKS:
GAPS:
CONTRADICTIONS:
SIMPLIFICATIONS:
Decisions taken on findings: (see DECISIONS.md)
```
