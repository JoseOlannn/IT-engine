# Phase 1 — Framing

Goal: turn the user's brief into a `spec.md` complete enough that phase 3 can plan without guessing.

## Steps

1. Create the project folder `harness/specs/projects/<slug>/` from `harness/specs/TEMPLATE-spec.md`
   and set `PROGRESS.md` to `phase: 1, phase_status: in_progress`.
2. Read the brief and any attached material. Identify: objective, users/consumers, success
   criteria, constraints (budget, deadlines, compliance, existing systems), environments, data,
   integrations, non-goals, downtime tolerance and how fast a bad release must be reverted (two NFR
   rows that `deploy-advisor` reuses in phase 3).
3. Select the role skills the project will need (see the role table in `AGENTS.md`) and load only
   the one needed to frame correctly (usually `role-solutions-architect` or `role-project-manager`).
   For unfamiliar technology, dispatch `researcher` with a precise question instead of guessing.
4. Draft `spec.md`. Mark every ambiguity `[NEEDS CLARIFICATION: question]`. Prefer 3–7 sharp
   questions over 20 shallow ones; group them by impact (scope, risk, cost, integration).
5. Ask the questions with `ask_question` (multiple-choice where possible, with the recommended
   option first). Fold the answers into the spec and remove the markers.
6. Write the criticality assessment (low / medium / high / critical) with the reason — it drives
   model tiers, test depth and the confirmation policy for the rest of the project.
7. Present a short summary (objective, scope in/out, success criteria, criticality, open risks)
   and ask for G1 confirmation.

## Gate G1

- `spec.md` exists, has no `[NEEDS CLARIFICATION]` markers left, and its checklist is ticked.
- The user confirmed the scope (or, if absent, the default reading is stated at the top of the spec
  under *Assumptions* and `PROGRESS.md` says `gate_pending`).

## Anti-patterns

- Jumping to solutions or stacks in the spec: the spec says *what* and *why*; *how* is phase 3.
- Asking questions the brief already answers, or that `PROGRESS.md` / existing specs answer.
- Inventing requirements "the user probably wants" — write them as questions instead.
