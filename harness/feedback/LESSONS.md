# Lessons (append-only)

Format: see `harness/loop/FEEDBACK-LOOP.md`. Newest entries last; the session hook re-injects the
last three `- LESSON:` lines. Consolidate into skills/rules when an entry has been applied.

## 2026-10-08 · harness-bootstrap · criticality medium
- LESSON: Separators in policy files must not collide with regex syntax; the first critical-actions format used `|` and broke every pattern until tests ran.
  cause: policy file designed before the hook was tested · evidence: scripts/test-hooks.sh first run · patch: critical-actions.txt → ' ::: ' separator; test script added · status: applied
- LESSON: Point each AGENTS.md at where context lives and keep it under 200 lines; a pointer file plus domain docs with "read when…" headers beats a monolithic prompt.
  cause: design review · evidence: pointer-file + domain-docs pattern · patch: AGENTS.md router + path-scoped rules · status: applied
- LESSON: Every executed procedure must leave a runbook built from what actually ran; asking for manuals without a mechanism to collect the steps does not work.
  cause: design review · evidence: "manual from executed steps" rule needed a collection mechanism · patch: audit.jsonl + runbook skill + doc-writer agent · status: applied

## 2026-10-29 · harness-maintenance · criticality medium
- LESSON: When a sub-agent loses a capability (memory, a tool), update its prompt, output schema and docs in the same change and move what it learned into a versioned reference; orphaned instructions invite fabricated output.
  cause: 1.1.0 dropped `memory: project` from critic/security-reviewer but kept "use project memory" and a RECURRING field; learned patterns stayed in gitignored agent-memory · evidence: commit 6a2cafc; security-reviewer.md step 5 · patch: critic.md step 5, security-checklists.md, CONTEXT-POLICY.md · status: applied

## 2026-12-02 · harness-v4-evolution · criticality medium
- LESSON: Workspace rebuild scripts must preserve active `specs/projects/`, `PROGRESS.md`, `DECISIONS.md` and `LESSONS.md`, and CLI bootstrappers must write to the exact same `harness/specs/projects/<slug>/` path read by `/protocol` and the Virtual Office.
  cause: v3 CLI `start` targeted `projects/` while `/protocol` and `office_data.py` read `harness/specs/projects/`, and `build_harness_tree` wiped `harness/` on rebuild · evidence: `scripts/build_antigravity_harness.py`, `scripts/harness_cli.py` · patch: `preserve_user_state=True` in `build_harness_tree` + unified `harness/specs/projects/<slug>/` · status: applied

## 2026-12-02 · office-live-v41 · criticality high
- LESSON: On Windows, Python hook JSON stdout/stdin must force UTF-8 bytes with `ensure_ascii=True` on output and `.buffer.read().decode("utf-8")` on input, and deduplicated `PreToolUse` hooks must return `{"decision": "allow"}` (never `{}`) so Windows `cp1252` characters (like em-dash `0x97`) or empty JSON never freeze/block Antigravity tool execution.
  cause: cp1252 `sys.stdout.write` emitted raw `0x97` in `force_ask` reason strings (crashing `protojson`) and `neutral_output("track-activity")` returned `{}` in plugin dedup mode · evidence: `critic` subagent error log & `scripts/test_hooks.py` UTF-8 guard check · patch: binary UTF-8 stdout/stdin + `"track-activity"` in `neutral_output()` + strict `inherit` vs explicit subagent model accounting · status: applied


## 2026-12-02 · studio-design-effort-v42 · criticality medium
- LESSON: Whenever UI JS fallbacks (`assets/office/js/roster.js`) mirror backend Python definitions (`scripts/office_data.py`), enforce 1-to-1 field parity (`id`, `name`, `kind`, `tier`, `effort`, `model`) in automated tests (`scripts/test_hooks.py`), and recompute derived telemetry (`effort`/`effort_es`) whenever `tier` is updated instead of only filling missing keys.
  cause: critic caught `role-incident-commander` `T2` vs `T3` drift, 3 name mismatches, `read_live_activity` only backfilling empty `effort`, and missing `effort` fields on non-subagent `audit.jsonl` events · evidence: `scripts/office_data.py`, `assets/office/js/roster.js`, `scripts/agy_hooks_src.py` · patch: parity test in `test_hooks.py` + `tier -> effort` sync in `update_live_activity()` & `read_live_activity()` + `stop-gate` effort reset · status: applied
## 2026-12-02 · protocol-ux-effort-v43 · criticality medium
- LESSON: In adaptive task-effort classifiers (`classify_task_effort` / `classify_work`), high-reasoning and critical checks (`T3`, `T2` security/architecture, Phase 1–3 framing) MUST evaluate before mechanical `T0` keywords (`readme`, `documenta`, `formato`), and every `edit_file` failure in multi-edit batches must be re-verified with a dedicated precedence test (`"/role-developer audita seguridad en readme" -> T2`).
  cause: critic round 1 flagged `T0` precedence over `T2` security/docs combos and `harness_cli.py` multi-edit rollback had left old `classify_work` · evidence: `scripts/agy_hooks_src.py`, `scripts/harness_cli.py`, `scripts/test_hooks.py` · patch: ordered `T3 -> T2 -> Phase 1-3 -> T0 -> T1_fast -> T1` + word-boundary regexes + regression case in `test_hooks.py` · status: applied

## 2026-12-03 · studio-polish-clean-v44 · criticality medium
- LESSON: Verify host runtime paths (`plugin_data` vs `plugin-data`), anchor directory ignores in `.gitignore` (`/it-engine-lab/` so `plugin/it-engine-lab/` stays tracked), and isolate offline evals (`run_evals_offline.py`) inside `tempfile.TemporaryDirectory()` so cached `.preinv-*.json` state never breaks repeat CI runs.
  cause: live sidecar was pinned to `plugin_data/active-workspace.json` while workspace hooks wrote `plugin-data/`; `run_evals_offline.py` collided on `eval-offline` across repeat runs; unanchored `it-engine-lab/` hid `plugin/it-engine-lab/` from git · evidence: `scripts/routing_engine.py`, `scripts/run_evals_offline.py`, `.gitignore` · patch: shared dual `plugin_data` resolver + isolated temp eval `cwd` + root-anchored `/it-engine-lab/` · status: applied

## 2026-12-03 · office-3d-health-v45 · criticality medium
- LESSON: Test 3D canvas geometry bounds mathematically in `test_hooks.py` (desk/seat boxes vs patio courtyard & slab bounds) and keep doctor/simulator checks (`validate.py`) isolated with `IT_ENGINE_LAB_AUDIT=0` while preserving real `audit.jsonl` on workspace rebuilds.
  cause: unguarded coordinates placed Archivo desk inside the green courtyard and `build_harness_tree` unlinked `audit.jsonl` · evidence: `assets/office/js/renderer-world.js`, `scripts/build_antigravity_harness.py`, `scripts/test_hooks.py` · patch: 4-quadrant `pushPrism` culling, non-overlapping courtyard coordinates, geometric boundary tests, and `preserve_user_state` telemetry backup · status: applied

## 2026-12-03 · studio-v46-polish · criticality medium
- LESSON: Always test `--ide-into` end-to-end by executing the installed `.agents/scripts/harness_cli.py` inside a clean temporary repository (catching missing sibling scripts and assets before release), and keep `audit.jsonl` bounded with consecutive route deduplication.
  cause: `copy_ide_bridges()` previously copied `harness_cli.py` without `routing_engine.py`, `office_data.py`, `render_office_snapshot.py`, or `assets/office/` · evidence: `scripts/install_antigravity.py`, `scripts/test_hooks.py` · patch: full runtime copy in `copy_ide_bridges()` + automated `--ide-into` smoke test · status: applied

## 2026-12-03 · enterprise-v5-pack · criticality medium
- LESSON: When adding a new Virtual Office wing/department, update ALL 5 coupled places (`life.js` `AUTO_FOLLOW` switch, `inspector.html` & `ui-panels.js` & `state.js` & `ui-finops.js` fallback labels, `VIRTUAL_OFFICE_SKILL_MD`, `PLUGIN_README_MD`, and MCP `6 -> 7 departments` assertions) and keep SDD `spec.md`/`PROGRESS.md` gates strictly synced with `critic` status.
  cause: adding `business-hub` left `life.js` falling back to `garden` and older `42/43/15/6` labels in UI/CLI strings until caught by `critic` · evidence: `assets/office/js/life.js`, `assets/office/components/inspector.html`, `scripts/build_antigravity_harness.py`, `scripts/test_hooks.py` · patch: added `business-hub -> business` check + UI count assertions in `test_hooks.py` · status: applied

## 2026-12-04 · harness-efficiency-v51-v53 · criticality medium
- LESSON: Default generic routing fallbacks (`classify_task_effort`) to `T1` (Neon / `flash`) instead of `T2` (Carbon / `pro`), capture multi-word acknowledgments (`"vale ok"` -> `T0`) with anchored repeat groups, and keep JS initialization (`syncRuntimeAgents`/`initMcpBridge`) after `let CAM` in `main.js` backed by a headless Node DOM smoke test.
  cause: `T2` generic fallback escalated 75% of short prompts to Carbon, premature `life.js` boot caused a `CAM` TDZ crash on fresh live telemetry, and single-word `QUICK_ACK_RE` missed two-word confirmations · evidence: `scripts/routing_engine.py`, `assets/office/js/main.js`, `scripts/test_hooks.py` · patch: calibrated `T0`/`T1` routing + 35-prompt offline eval (`100%`) + Node DOM runtime smoke check + `harness_gates.py` (`gate check`, `map`, `budget`, `dedup`, `sync-issues`, `upgrade`) · status: applied

## 2026-12-04 · stabilization-v54 · criticality medium
- LESSON: Parse Markdown-wrapped contract fields (`r"[`*_]*\bverify[`*_]*\s*:\s*(.+)"`) across both gate validators and task parsers, protect Windows `os.replace()` atomic JSON writes with `pid+time_ns` temp names + `PermissionError` retries, and run a `ubuntu-latest` + `windows-latest` + Node 20 CI matrix.
  cause: `` - `verify`: `` backticks in `harness_cli.py` and `tasks.md` caused `gate check` G3 to fail with `verify=0`, single-attempt `os.replace` risked Win32 file locks under concurrent hooks, and CI only covered Ubuntu · evidence: `scripts/harness_gates.py`, `scripts/office_data.py`, `scripts/agy_hooks_src.py`, `.github/workflows/ci.yml` · patch: unified Markdown `verify:` regex + Win32 retry atomic JSON + full profile-aware `upgrade` + Windows/Linux CI matrix · status: applied

## 2026-12-07 · release-v6-control-center · criticality medium
- LESSON: Keep version, install profiles, and secret patterns in dedicated stdlib SSOT modules (`harness_meta.py`, `harness_secrets.py`), enforce `ensure_ascii=True` on JSONL audit logs for Windows console fidelity, and parallelize isolated subprocess test batches with `ThreadPoolExecutor` to keep verification fast.
  cause: global plugin drifted at v5.5.0 while workspace was v5.6.0, profiles were duplicated in `install_antigravity.py` and `harness_gates.py`, `audit.jsonl` showed cp1252 mojibake on PowerShell, and sequential subprocess tests took ~72s · evidence: `scripts/harness_meta.py`, `scripts/harness_secrets.py`, `scripts/agy_hooks_src.py`, `scripts/test_hooks.py` · patch: SSOT modules + `harness_cli.py drift --fix` + ASCII-safe audit JSONL + parallelized test batches · status: applied

## 2026-12-08 · release-v61-finops-actions · criticality low
- LESSON: In `SECURITY_ARCH_RE`, guard `audit` with a negative lookbehind `(?<!token-)audit` so compound CLI commands like `token-audit` do not over-escalate to `T2`; also keep `isStandaloneHttp()` checking `window.parent === window` so Antigravity MCP iframes with `http:` origins always use SEP-1865 MCP tools instead of `fetch()`.
  cause: `\baudit\b` matched `token-audit` inside the 45-prompt routing benchmark, and Antigravity hosts MCP Apps on an `http:` iframe origin · evidence: `scripts/routing_engine.py`, `assets/office/js/mcp-bridge.js`, `scripts/run_evals_offline.py` · patch: `(?<!token-)audit` (`45/45` routing) + `isStandaloneHttp()` parent check + native `office_copy_text` / `toggle-aux-pane` · status: applied

## 2026-12-08 · release-v62-ecc-integration · criticality medium
- LESSON: When selectively integrating external harnesses (affaan-m/ECC), reimplement only high-ROI controls in pure stdlib (`config-protection`, quote-aware `--no-verify` guard, Hookify, atomic instincts, deterministic `/80` audit, mode contexts, checkpoints) and keep `ui-actions.js`/`ui-panels.js` below 220 lines by placing new dashboard controls in slim sibling modules like `ui-finops.js`.
  cause: porting Node.js hooks or 200+ niche skills would violate zero-dependency portability and burn the `-72.5%` static token savings, while adding cards into `ui-actions.js` (216 lines) would breach the 220-line module ceiling · evidence: `scripts/harness_hookify.py`, `scripts/harness_instincts.py`, `scripts/harness_audit.py`, `assets/office/js/ui-finops.js` · patch: pure stdlib 7-pillar `v6.2.0` + Control v6.2 panel in `ui-finops.js` · status: applied

## 2026-12-08 · release-v63-visual-3d-cli · criticality low
- LESSON: On isometric 2D canvas offices with 360-degree camera rotation, screens (desk monitors, wall TV, whiteboard) MUST be drawn via affine matrix `ctx.transform(...)` from 3 projected 3D corners with back-face normal culling (`vz >= -0.06`), never flat axis-aligned `fillRect` overlays, and Inspector selection requires `user-select: text` on `#ins-body` plus button pills instead of `<select>` inside polling iframes.
  cause: unrotated `fillRect` screens detached from extruded 3D monitor/TV prisms during camera rotation, global `user-select: none` blocked copying Inspector card text, and `<select>` dropdowns in Electron iframes were disrupted or clipped by 1.5s polling · evidence: `assets/office/js/renderer-details.js`, `assets/office/js/ui-actions.js`, `assets/office/styles/base.css` · patch: `drawProjectedScreen3D` (`ctx.transform`), 1-click project switcher pills, and `SELECT` poll guard · status: applied
