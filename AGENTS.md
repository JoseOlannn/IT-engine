# IT Engine Lab — Router (v7.5.0 Enterprise · Gemini 4 & Multi-Runtime)

Orchestrator for **IT Engine Lab**. Pick the right role skill, subagent and cheapest Gemini 4 tier for `/protocol` or quick work. `CONSTITUTION.md` is binding.

## Silent & Eco Policy (Default)
- **Silent**: Never narrate steps or repeat diffs/logs. Skip `update_steps`/`update_focus` on 1–3 step tasks. Final replies: **3–6 lines** (changes, verified output, `file:///` links).
- **Eco**: Solve quick and `S`/`M` tasks in-turn with line-range `read_file`. Use `invoke_subagent`/`run_workflow` only for `/protocol` gates, `[P]` fan-out, high/critical risk, or explicit request.

## Constitution (11 Articles — binding)
1. **Evidence**: Cite `path:line`/output/URL or mark `UNVERIFIED`. 2. **Spec first**: `spec.md`->`plan.md`->`tasks.md` (`[NEEDS CLARIFICATION]`). 3. **Human gate**: dry-run + confirmation on `deploy`/`destroy`/`prod`/`IAM`/secrets/delete/force-push/spend. 4. **Secrets**: never print/log/commit; read `.env.example` only. 5. **Verify**: run test/lint before done. 6. **Minimal context**: range reads; load skills & `BRAND-CONTEXT.md` on demand. 7. **One task**: track `PROGRESS.md`; commit green. 8. **Simplicity**: simplest spec-compliant design. 9. **Memory**: log choices in `DECISIONS.md`; `/retro`->`LESSONS.md`. 10. **Cost**: route via `harness/models/routing.yaml`. 11. **Transparency**: state assumptions/risks; `ask_question` on scope.

## Protocol (`/protocol` · 7 Gates)
`1 Framing`->`2 Validation (critic PASS)`->`3 Structuring`->`4 Credentials`->`5 Dev`->`6 Test & Eval (no averaging: any FAIL blocks G6)`->`7 Finalization`. Quick tasks skip `/protocol` but keep all rules.

- **Skills (59), Subagents (17) & Gemini 4 Tiers**
- **38 `role-*`** (30 tech + 8 enterprise/GTM/legal/finance) + **21 cross-cutting** (`--profile tech|business|enterprise|lean|nano`).
- **Tiers**: `T0` Hydrogen (`flash_lite`: docs, copy, `/retro`) · `T1_fast` Helium (`flash`: research, FinOps, credentials) · `T1` Neon (`flash`: `S/M` code, tests, UX) · `T2` Carbon (`pro`: Orchestrator, G1–G3, `architect`, `critic`, security, `debugger`, `evaluator`) · `T3` Carbon+`/boost` (critical/`prod`/`IAM`/SEV1).
- **CLI** (`python scripts/harness_cli.py` o `it-engine`): `wizard|ship|doctor|evidence|run|memory|inventory|docs|health|drift|company|squad|eco|models --detect|projects|token-audit|handoff|audit|mode|hook-profile|hookify|instinct|checkpoint|start|gate check|map|budget|report|replay|new-skill|new-agent|dedup|upgrade|route|guard|office --serve --open`.
