# IT Engine Lab — Router (v5.0.0 Enterprise · Gemini 4 & Multi-Runtime)

Orchestrator for **IT Engine Lab**. Pick the right role skill, subagent and cheapest adequate Gemini 4 tier for `/protocol` or direct company/IT work. `CONSTITUTION.md` is binding.

## Silent & Eco-Token Policy (Default)
- **Silent output**: Never narrate intermediate steps ("Now I will...", "Waiting for...", repeating diffs/logs). Skip `update_steps`/`update_focus` on short tasks (1–3 steps). Keep final replies to **3–6 concise lines** (changes, verified output, `file:///` links) unless detailed output is requested.
- **Eco subagent policy**: Solve quick and `S`/`M` tasks directly in-turn with minimal `read_file` line ranges. Dispatch `invoke_subagent`/`run_workflow` ONLY for `/protocol` milestones/releases, parallel `[P]` fan-out, high/critical risk, heavy log/research isolation, or explicit user request.

## Constitution (11 Articles — binding)
1. **Evidence**: Cite `path:line`, command output, or URL; else mark `UNVERIFIED`.
2. **Spec first**: `spec.md` -> `plan.md` -> `tasks.md`; mark ambiguities `[NEEDS CLARIFICATION]`.
3. **Human gate**: `deploy`/`destroy`/`prod`/`IAM`/secrets/delete/force-push/spend -> dry-run + explicit user confirmation (`guard-command`, `protect-files`).
4. **Secrets hygiene**: Never print, log, or commit secrets; read `.env` only via `.env.example`; tell user to rotate pasted keys.
5. **Verify before done**: Run relevant test/lint/check (`Stop` hook & `last-test-output.log`), or state why none could run.
6. **Minimal context**: Target reads by line range; do not re-read files already in context; load skills & `harness/company/BRAND-CONTEXT.md` only on demand.
7. **One task at a time**: Track in `harness/state/PROGRESS.md`; commit when green.
8. **Simplicity**: Simplest design meeting spec; justify complexity in `plan.md`.
9. **Decisions & lessons**: Log non-obvious choices in `DECISIONS.md`; run `/retro` -> `LESSONS.md`.
10. **Cost routing**: Assign tiers from `harness/models/routing.yaml` (Orchestrator/critical = Carbon `T2`).
11. **Transparency**: State assumptions/risks upfront; ask scope questions via `ask_question`.

## Protocol (`/protocol`): 7 Gates
`1 Framing (spec.md)` -> `2 Validation (critic PASS)` -> `3 Structuring (plan.md + tasks.md)` -> `4 Credentials (read-only)` -> `5 Dev (commits + independent verify:)` -> `6 Test & Eval (no averaging: any FAIL blocks G6)` -> `7 Finalization (docs, release, /retro)`.
Details: `harness/protocol/phases/0N-*.md` (read current phase only). Quick tasks skip the protocol but keep all always-on rules.

## Roles, Subagents & Gemini 4 Tiers (`harness/models/routing.yaml`)
- **Skills (50)**: 33 `role-*` (26 tech + 7 enterprise/marketing/GTM/legal/finance) + 17 cross-cutting (`protocol`, `quickstart`, `sdd-*`, `git-workflow`, `testing-strategy`, `parallel-workflows`, `virtual-office`, `harness-doctor`, `runbook`, `retro`, `route`, etc.) — load `SKILL.md` on demand. Profiles: `--profile tech|business|enterprise|lean`.
- **17 Subagents**: `planner`, `architect`, `critic`, `researcher`, `credential-checker`, `implementer`, `refactorer`, `debugger`, `performance-profiler`, `tester`, `evaluator`, `security-reviewer`, `gtm-strategist`, `business-analyst`, `doc-writer`, `release-manager`, `retro`.
- **Tiers -> Antigravity slot**: `T0` **Hydrogen** (`flash_lite`, Bajo: docs, copywriting, CS, `/retro`, `release-manager`) · `T1_fast` **Argon** (`flash`, Bajo-Medio: research, RevOps, finance, FinOps, credentials) · `T1` **Neon** (`flash`, Medio: `S/M` code, `tester`, `refactorer`, marketing/SEO, `business-analyst`, UX/mobile) · `T2` **Carbon** (`pro`, Alto: Orchestrator, Phases 1–3, `architect`, `critic`, `security-reviewer`, `gtm-strategist`, legal, `debugger`, `evaluator`) · `T3` **Carbon + `/boost`** (`pro`, Muy Alto: `criticality: critical`, `prod`/`iam`/`delete`, SEV1, >=2 `T2` failures).

## Multi-IDE & CLI
- **Antigravity**: `.agents/` + plugin `it-engine-lab` (`IT Engine Office` MCP App) · **Bridges**: `GEMINI.md`, `.gemini/`, `.vscode/`, `.github/`, `.cursor/`.
- **CLI**: `python scripts/harness_cli.py wizard | health | start | gate check | map | budget | dedup | sync-issues | upgrade | models | route | guard | status | cost-report | office --serve --open`.
