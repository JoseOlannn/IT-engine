# Decisions (ADR-lite log)

One entry per non-obvious decision, newest last. Long-form records go to
`harness/specs/projects/<slug>/adr/`. Format:

```
## YYYY-MM-DD · <slug> · <title>
Context: … · Options: A / B / C · Decision: … · Consequences: … · Evidence: …
```

## 2026-10-08 · harness · Routing by lookup, not by classifier
Context: the user asked for model recommendations per task without spending tokens on analysis ·
Options: A) rule table applied at planning time + sub-agent defaults + deterministic escalation;
B) per-prompt classifier hook; C) manual · Decision: A (B available as an opt-in flag) ·
Consequences: zero marginal cost; routing quality depends on the planner's task typing; escalation
ladder covers mis-typing · Evidence: harness/models/MODEL-ROUTING.md

## 2026-10-08 · harness · Roles as skills, workers as sub-agents
Context: 12 roles requested as selectable capabilities; sub-agents cost context per description and
duplicate knowledge if one per role · Options: one sub-agent per role / functional sub-agents that
load role skills / skills only · Decision: 9 functional sub-agents (planner, critic, researcher,
credential-checker, implementer, tester, security-reviewer, doc-writer, retro) + 13 role skills ·
Consequences: knowledge lives once, in skills; any worker can act in any role; fewer always-on
tokens · Evidence: AGENTS.md role table, .agents/agents/

## 2026-10-08 · harness · acceptEdits + allowlist + ask on critical actions
Context: the user wants fewer interruptions but confirmation on every critical move · Decision:
`defaultMode: acceptEdits`, broad read-only allowlist, `ask` rules for mutations, hooks for
context-aware cases (prod, flags, secrets) · Consequences: edits flow; every mutation of shared
state prompts; the hook matrix must be tuned from audit.jsonl over time.
