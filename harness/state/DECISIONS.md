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

## 2026-12-02 · harness-v4-evolution · Preserve project state, unify SDD paths, and modularize v4 pack
Context: workspace rebuilds previously overwrote `harness/specs/projects/` and `PROGRESS.md`, while `harness_cli.py start` wrote to `projects/` instead of `harness/specs/projects/`, and adding 8 skills + 2 subagents threatened script size · Options: keep monolithic builder vs extract `extra_pack_v4.py` + `preserve_user_state=True` · Decision: add `preserve_user_state=True` for workspace builds, unify `start` to `harness/specs/projects/<slug>/`, and isolate v4 definitions in `scripts/extra_pack_v4.py` · Consequences: rebuilds are non-destructive, `/protocol` and CLI share one source of truth, and `AGENTS.md` stays compact (< 24 KB). · Evidence: `scripts/build_antigravity_harness.py`, `scripts/harness_cli.py`, `scripts/extra_pack_v4.py`

## 2026-12-02 · office-live-v41 · Production-only SEP-1865 Virtual Office, UTF-8 safe hooks, and honest model accounting
Context: Virtual Office previously relied on `office_template.html` monolith, `[Demo]`/`Vida ON/OFF` simulation, missing SEP-1865 handshake, missing workspace pointer, synthetic model attribution when `slot == "inherit"`, and cp1252 `emit()` bytes breaking Antigravity protojson · Options: patch demo toggles vs move to 100% production modular architecture (`assets/office/` 15 files `<220` lines) with `live-activity.json` + `active-workspace.json` + strict subagent model slot separation · Decision: delete `office_template.html`, drop all Demo/Vida toggles, implement SEP-1865 polling + `caller -> callee` walking handoffs + autonomous idle routines, separate `Orquestador [inherit]` from explicit `flash_lite`/`flash`/`pro` subagents, and enforce UTF-8 safe ASCII-escaped JSON stdout/stdin in `agy_hooks_src.py` · Consequences: live telemetry reflects actual execution without stalls or cp1252 crashes, and all 15 UI components remain maintainable under 220 lines. · Evidence: `scripts/agy_hooks_src.py`, `scripts/office_data.py`, `scripts/render_office_snapshot.py`, `assets/office/`

## 2026-12-02 · studio-design-effort-v42 · Architectural Studio aesthetic, Bajo->Muy Alto effort scale, 42-specialist parity & non-git verification mode
Context: the user reported that the Virtual Office looked "AI-templated", lacked a knowledge/effort scale (`Bajo` -> `Muy Alto`), needed richer engineering specialization, and did not visibly react when inspecting the static chat snapshot · Options: A) tweak colors in place; B) full Architectural Studio redesign (warm stone/zinc + single Forest Teal `#0f766e` accent, 0 emojis, 42 non-overlapping `SEAT_SPOTS`), explicit `effort`/`effort_es` propagation (`low` -> `very_high`) with `T3` `/boost`, +3 subagents & +6 role skills, automated Python/JS parity tests, and explicit distinction between static chat snapshots and live MCP/HTTP polling · Decision: B; document non-git workspace verification mode in `test-plan.md` (since `.git` is absent locally, verification uses `--check`, 202 `--test` assertions, offline evals, and read-only `critic` review rather than `git diff <base>...HEAD`) · Consequences: zero visual AI-slop, deterministic 1-to-1 parity between `STAFF_DEFS` and `DEFAULT_STAFF`, accurate `effort`/`effort_es` tracking across `audit.jsonl`, `live-activity.json`, CLI and UI. · Evidence: `harness/models/routing.yaml`, `scripts/office_data.py`, `scripts/agy_hooks_src.py`, `assets/office/`, `scripts/test_hooks.py`



## 2026-12-02 · protocol-ux-effort-v43 · Reset G1..G7, anti-clutter Virtual Office (A+B+C) & adaptive task effort
Context: users observed that starting a new project did not reset `G1..G7` gates, the 42-label 3D office felt visually cluttered, and a fixed role like `/role-developer` used one static tier regardless of task difficulty · Decision: reset `G1..G7` to `pending` and clear `live-activity.json` steps on `harness_cli.py start`/`reset` (retaining `--resume` via exact frontmatter slug match); redesign `assets/office/` (16 modules `< 220` lines, 0 emojis) with Focus Mode (on-demand labels + dim idle), Auto-Follow active room, and dual 2D Flow view (`ui-flow.js`); add adaptive classifier `classify_task_effort` / `classify_work` with precedence `T3 > T2 (security/arch) > Phase 1-3 > T0 (mechanical) > T1_fast > T1` · Consequences: `/protocol` cleanly restarts at G1, studio canvas stays uncluttered, and roles scale dynamically across `Bajo..Muy Alto` · Evidence: `scripts/harness_cli.py`, `scripts/agy_hooks_src.py`, `assets/office/`, `scripts/test_hooks.py`

## 2026-12-03 · studio-polish-clean-v44 · Unified routing_engine, dual plugin_data live sync, Studio Craft v4.4 & Git/CI
Context: Antigravity MCP server ran with `${PLUGIN_DATA}` under `plugin_data` (underscore) while workspace hooks wrote `plugin-data` (hyphen) and `mcp-bridge.js` pinned `workspace_path`, freezing the sidecar on an older workspace; mid-turn `inherit` tool calls also overwrote `T0`/`T2` prompt effort back to `T1` · Decision: consolidate effort classification and `plugin_data_write_dirs`/`read_newest_active_workspace` into pure-stdlib `scripts/routing_engine.py` (preserving isolated temp `PLUGIN_DATA` in tests); remove `workspace_path` pin in `mcp-bridge.js`; preserve turn `prompt_tier` across non-skill `inherit` calls until `stop-gate` or `T3` escalation; extract `assets/office/js/renderer-details.js` (17 modules `<220` lines, 0 emojis); initialize `main` with anchored `/it-engine-lab/` in `.gitignore`, pre-commit secret guard, and `.github/workflows/ci.yml` · Consequences: live Virtual Office immediately tracks active workspaces and per-turn effort across windows/panels while Git + CI enforce quality gates · Evidence: `scripts/routing_engine.py`, `assets/office/js/mcp-bridge.js`, `assets/office/js/renderer-details.js`, `.github/workflows/ci.yml`, `.gitignore`

## 2026-12-03 · office-3d-health-v45 · True 360° prism culling, overlap-free courtyard layout & persistent route telemetry
Context: user screenshot exposed Archivo desk overlapping Patio Jardín, broken prism walls when rotating camera angle, `audit.jsonl` wiped on workspace rebuilds, and simulated `validate.py` guard probes polluting real audit history · Decision: rewrite `pushPrism` with 4-quadrant camera-space culling (`vx/vz`) and angle controls (`CAM.targetAngle`), move Archivo outside patio (`13.0, 7.3`) & Coffee bar away from racks (`17.6, 5.2`), emit deduplicated `event: "route"` in `PreInvocation`, preserve `audit.jsonl`/`live-activity.json`/`last-test-output.log` on `preserve_user_state=True` rebuilds, set `IT_ENGINE_LAB_AUDIT=0` inside `validate.py`, and add `harness_cli.py health` · Consequences: solid 360° 3D rotation, zero spatial collisions, honest live health/effort observability, and permanent FinOps history · Evidence: `assets/office/js/renderer-world.js`, `assets/office/js/config.js`, `scripts/harness_cli.py`, `scripts/build_antigravity_harness.py`, `scripts/test_hooks.py`

## 2026-12-03 · studio-v46-polish · Branded SVG Office, full --ide-into portability, audit rotation & domain start templates
Context: live audit uncovered `install_antigravity.py --ide-into` leaving `harness_cli.py` without sibling modules, generic `IT` logo text in Virtual Office topbar, unrotated `WASD` panning, unbounded `audit.jsonl` growth, consecutive duplicate `route` entries, and lack of starter templates in `start` · Decision: embed vector SVG brand logo (`topbar.html`/`ui-flow.js`), extract `ui-finops.js` (18 modules `< 220` lines), rotate `WASD` in camera space with `+`/`-` zoom controls, segment the north wall in 3 prisms, copy full sibling scripts & `assets/office/` in `--ide-into`, cap `audit.jsonl` at 500 newest lines with 30s `route` dedup, add `--template <default|api|web|data|iac>` to `start`, and expand `README.md` with Multi-IDE/Diagnostics/FAQ · Consequences: portable standalone `--ide-into` repos, crisp branded UI across all angles, bounded logs, and clearer documentation · Evidence: `assets/office/`, `scripts/install_antigravity.py`, `scripts/agy_hooks_src.py`, `scripts/harness_cli.py`, `README.md`

## 2026-12-03 · enterprise-v5-pack · Enterprise & Business Pack (7 roles, 2 subagents, profiles, BRAND-CONTEXT & 3D Growth Hub)
Context: engineering teams needed Go-To-Market, Growth/SEO, Copywriting, Sales RevOps, Customer Success, Legal Compliance, and Finance/BizOps capabilities inside the same SDD harness without inflating per-turn token prompts for pure engineering repos · Decision: isolate the new capabilities in `scripts/enterprise_pack_v5.py`, extend `routing_engine.py` and `office_data.py` to 51 specialists across 7 departments (`growth-negocio`), add `--profile tech|business|enterprise` pruning in `install_antigravity.py`, add `saas`/`gtm-launch`/`enterprise-app` templates to `harness_cli.py`, carve a non-overlapping `business-hub` floor wing (`bizFloor`, 4 desks, 9 seats) in `assets/office/` with `AUTO_FOLLOW` `"business"`, and keep compacted `<= 135`-char skill descriptions (`-55.1%` static context savings) · Consequences: full company lifecycle in one SDD harness with configurable token footprint · Evidence: `scripts/enterprise_pack_v5.py`, `scripts/routing_engine.py`, `scripts/office_data.py`, `scripts/install_antigravity.py`, `assets/office/`
