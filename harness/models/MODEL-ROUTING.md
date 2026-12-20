# Model routing and cost management

Goal: run every task on the cheapest tier that does it reliably, with no per-task classification
call and no extra latency (Constitution Art. X). Routing is a **lookup** performed once, at
planning time, plus fixed defaults per sub-agent and a deterministic escalation ladder.

## Tiers

| Tier | Alias | Default effort | Use for | Never for |
|---|---|---|---|---|
| T0 | `Gemini 4 Hydrogen` (slot `flash_lite`) | low–medium | boilerplate, formatting, classification, doc assembly from evidence, log triage, retro notes | design, security, anything irreversible |
| T1 | `Gemini 4 Neon`/`Helium` (slot `flash`) | medium | standard implementation, tests, scripts, IaC modules, pipelines, refactors with tests, credential checks | planning of critical projects |
| T2 | `Gemini 4 Carbon` (slot `pro`) | medium–high | framing, validation, planning, architecture, security review, root-cause debugging, critical infra changes, migrations | bulk mechanical work |
| T3 | `Gemini 4 Carbon` T3 (slot `pro`) | high | long autonomous multi-repo work, large migrations run end-to-end, when explicitly enabled by the user | default work; cost opt-in only |

The main session runs on `Gemini 4 Carbon` (slot `pro`) at `medium` effort (set in `.agents/hooks.json`); the
orchestrator's job is reasoning and dispatch, which is where T2 pays for itself. Cheaper
alternative for routine days: `Antigravity Plan/Execute mode (Carbon plan / Neon execute)` (Opus in plan mode, Sonnet while executing).

## How a task gets its tier (phase 3, one pass)

While writing `tasks.md`, the planner applies `routing.yaml` rules in order, first match wins:

1. criticality `critical`, or the task touches prod / IAM / secrets / data deletion / networking
   boundaries → **min T2**, effort `high`
2. phase 1–3 artifacts (spec, validation, plan) and security reviews → **T2**
3. type ∈ {architecture, root-cause, migration-design, cost-model} → **T2**
4. type ∈ {implementation, test, iac-module, pipeline, script, refactor} and size ≤ M → **T1**
5. type ∈ {docs, runbook, formatting, classification, summarization, boilerplate, changelog} → **T0**
6. otherwise → **T1**

Sub-agents carry defaults in their frontmatter (`planner`/`critic`/`security-reviewer` = opus,
`implementer`/`tester`/`credential-checker`/`researcher` = sonnet, `doc-writer`/`retro` = haiku).
Dispatching with the Agent tool's `model` parameter overrides the default for that run, which is
how a `tasks.md` tier is honoured: `invoke_subagent(TypeName: implementer, model: opus, …)`.

## Escalation ladder (deterministic)

- A task fails its verification twice at the same tier → re-dispatch one tier up (T0→T1→T2);
  T2→T3 only if `routing.yaml: t3_enabled: true`.
- A critic FAIL on a plan written at T1 → rewrite at T2.
- Three escalations in one project → stop and ask the user whether the task is mis-specified
  (usually it is) before spending more.
- Never de-escalate inside a task; a cheaper tier may be chosen for the *next* task of the same type
  if the previous three succeeded first try (recorded in `LESSONS.md` by `/retro`).

## Effort

Effort scales thinking depth. Defaults: T0 `low`, T1 `medium`, T2 `high` for planning/security and
`medium` for ordinary reviews, `xhigh` only for critical root-cause work. Set per sub-agent in
frontmatter, per skill with `effort:`, per session with `/effort`.

## Manual control

- `/route <task-id> <tier>` edits the tier in `tasks.md` and records why.
- `/model <alias>` changes the main session; `/effort <level>` the thinking budget.
- `Model parameter on invoke_subagent / routing.yaml=sonnet` forces one model for all sub-agents (cost cap for a session) —
  it also pushes `planner`, `critic` and `security-reviewer` below opus, against Art. X; use it only
  for sessions without planning, review or security work;
  `availableModels` in settings caps what can be selected at all.
- `--max-budget-usd` on `claude -p` runs caps spend for unattended work.

## Cost discipline checklist

- Context hygiene first (`CONTEXT-POLICY.md`): a smaller context saves more than a cheaper model.
- Delegate noisy work (tests, logs, research) to T0/T1 sub-agents; keep the orchestrator's context
  for decisions.
- Prefer CLI tools over MCP servers; prefer hooks over prompt instructions.
- Use `/usage` to see attribution by skill/sub-agent/plugin and the cache-hit ratio; long idle
  gaps cause cache misses — resume from a summary when offered.
- Batch independent `[P]` tasks into parallel sub-agents only when they touch disjoint files.

## Why not a per-task classifier?

A classifier call per prompt costs 300–600 tokens and 1–2 s each, and its verdict is rarely better
than the rule table because the planner already knows the task's type, size and criticality when it
writes `tasks.md`. The table is auditable, versionable and free. If a team wants adaptive routing
for ad-hoc prompts outside the protocol, add a `UserPromptSubmit` prompt-hook on `Gemini 4 Hydrogen` (slot `flash_lite`) as an
opt-in (`routing.yaml: adhoc_classifier`), accepting the cost.
