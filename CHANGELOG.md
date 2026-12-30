# Changelog

All notable changes to **IT Engine Lab** are documented in this file.

## [8.3.0] - 2026-12-30
### Added & Improved (Universal AI Platform, Real CI Fixes & P2 Closure)
- **Fases 4A–4C — Multiplatform & Universal AI Ecosystem**: Added multi-distro/libc/init/desktop/headless detection (`runtime_detector.py`, `it-engine platform`), 5-layer decoupled adapter registry (`harness_adapters.py`: 11 providers, 6 agents, 5 IDEs incl. Windsurf, 5 protocols), Windsurf bridge (`.windsurf/`), real stdlib HTTP client (`harness_provider_client.py`), and CI matrices for Ubuntu/Windows/macOS + 5 Linux families (`debian`, `fedora`, `arch`, `opensuse`, `alpine`).
- **Fase 5 — Multi-Agent Runtime (`harness_orchestrator.py`)**: Added validated DAG orchestration with parallel `ThreadPoolExecutor` waves, typed secret-redacted `MessageBus`, project-isolated shared memory, allowlist/path-jail tool execution, SHA-256 Art. III approvals, append-only `orchestration.jsonl` ledger, and `it-engine orchestrate`.
- **Fase 6 — External Agent Runtime (`harness_agent_runtime.py`)**: Added 7 official external adapters (`codex_cli`, `claude_code`, `gemini_cli`, `antigravity_cli`, `cursor_agent`, `vscode_cli`, `windsurf_ide`), executable allowlist, `shell=False` (+ Windows `.cmd`/`.bat` CR/LF fix), tree-kill termination, prompt-injection defense (`[UNTRUSTED_EXTERNAL_DATA]`), private per-agent memory, conflict detection, `resume_session_id` recovery, `inspect_session`, and `it-engine agents`.
- **Fase 7 — Universal Configuration, Adaptive Routing & Benchmarks (`harness_universal_config.py`, `harness_benchmarks.py`)**: Added 6-level config precedence (`defaults < global < project < project_local < workflow < task`), secret-free `credential_refs` validation, 6-state diagnostics, 8 routing strategies with privacy/authorization/idempotency gates, provider-agnostic workflows (`analyze -> plan -> execute -> verify -> report`), equivalence benchmarks (`measured`/`estimated`/`unavailable`), `it-engine config` / `orchestrate workflow` / `benchmark equivalence`, and 5 user guides.
- **Pure-Stdlib AWS Bedrock SigV4 (`harness_provider_client.py`)**: Implemented `_sign_aws_sigv4()` using stdlib `hmac`/`hashlib` for Bedrock Converse API (`POST /model/<id>/converse`), moving `aws_bedrock` from `incompatible` to supported (`available` when `AWS_REGION`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` are set).
- **Standalone Self-Contained Builder (`build_antigravity_harness.py --standalone`)**: Rebuilds `AGENTS.md`, scripts, assets, `inventory.txt`, Multi-IDE bridges, templates, and `plugin/it-engine-lab/` without requiring the external `it-engine-lab/` upstream clone.
- **Virtual Office Universal AI Panel**: Added compact `universal` state in `office_data.py`, 3 operations inside existing compact dispatchers (`office_universal_diagnose`, `office_set_universal_config`, `office_orchestrate_workflow` — keeping exact **4 compact / 20 legacy** MCP tools and **19 Office files < 220L**), HTTP routes `/api/universal/*`, and mode/workflow controls in `assets/office/js/ui-finops.js` + `ui-panels.js`.

### Fixed (Remote CI & P2 Technical Debt Closure)
- **macOS & openSUSE Leap 15.6 CI**: Added `PYTHONUTF8=1` in `.github/workflows/ci.yml` and safe `stdout`/`stderr` UTF-8 `reconfigure()` in `harness_cli.py`, `install_antigravity.py`, and `run_evals_offline.py`; fixed `/var` vs `/private/var` symlink comparison in `test_v6_features.py` and widened subprocess timeout/cancel timers for slower macOS runners.
- **LF Hygiene (26/26 runtime `write_text()`)**: Added explicit `newline="\n"` to all 26 remaining runtime `write_text()` calls across 12 scripts (`0` remaining non-test).
- **Complexity Refactoring**: Refactored `office_mcp_handlers.execute_office_operation` into `_OP_DISPATCH`, `harness_gates.evaluate_gates` into `_eval_g1_to_g4`/`_eval_g5_gate`/`_eval_g6_gate`/`_eval_g7_gate`, and `office_data.collect_office_state` into focused helpers with 100% API compatibility.

## [8.2.0] - 2026-12-21
### Added & Improved (Ultra-Eco v4)
- **Immutable Baseline (`harness/benchmarks/baseline-v8.1.1.json`)**: Captured `v8.1.1` (`b29e191`) across separated non-double-counted categories (`static_workspace`, `skill_abs_paths_overhead`, `mcp_surface`, `duplicate_and_third_party_plugins`, `dynamic_outputs`, `observed_cache_telemetry`).
- **Large Un-ranged `read_file` Guardrail (`scripts/agy_hooks_src.py`)**: Enforces `force_ask` in `standard` and `strict` profiles when reading without line range: `>400` lines, `>45 KB`, lockfiles `>10 KB`, CSV/TSV/JSONL/logs (`>20 KB` or `>200` lines), or minified bundles. Suggests `it-engine slice <file> --outline|--symbol <name>` and `StartLine`/`EndLine`. Supports explicit override (`allow_full_read`, `IT_ENGINE_LAB_ALLOW_FULL_READ=1`, or `harness/state/allow-full-read.json`). Secret/protected `deny` checks stay untouched.
- **AST Outline & Symbol Slice (`scripts/harness_intel.py`, `scripts/harness_cli.py`)**: Added `it-engine slice <file> [--outline | --symbol <name> | --range START:END]` using Python `ast` + JS/TS/Go/Markdown structural parsing (0 LLM tokens).
- **Reversible Skill Pruning (`scripts/harness_eco.py`, `scripts/harness_cli.py`)**: Added `it-engine eco --prune [--apply]` and `--restore [--apply]`. Moves non-profile skills/agents reversibly to `.agents/skills.archived/` and `.agents/agents.archived/` with `.prune-manifest.json` while protecting the source repository unless `--force-source` is passed.
- **Compact MCP Surface (`scripts/office_mcp_server.py`, `assets/office/js/mcp-bridge.js`)**: Exposes **4 dispatchers by default** (`office_view`, `office_state`, `office_action`, `office_audit`), reducing MCP tool count **`20 -> 4` (`-80.0%`)** and JSON schema **`5,968 B -> 2,339 B` (`-60.8%`, `~1,492 -> ~585` est. tokens)**. All **20 internal handlers** and legacy aliases remain intact; set `IT_ENGINE_LAB_MCP_COMPACT=0` for temporary legacy 20-tool mode.
- **Context Pack from Change Impact (`scripts/harness_intel.py`, `scripts/harness_cli.py`)**: Added `it-engine impact <file> --context-pack [--max-lines N]` combining `analyze_impact()` with `outline_file()` under a strict line budget (`is_exhaustive=False`).
- **Execution Output Compression (`scripts/agy_hooks_src.py`)**: Added `_collapse_stacktraces()` (collapses `>=3` consecutive `site-packages`/`node_modules`/stdlib frames) and `_compact_large_diff()` (`git diff` `>12 KB` summarized per file + first 60 lines).
- **Hooks & Prompt Cache Hygiene (`scripts/agy_hooks_src.py`)**: Strips volatile `snapshot:` timestamps in `SessionStart` and seeds `.session-state-seed.json` so `PreInvocation` avoids duplicating the same `project=/phase=` line on turn 1.
- **Full Token Audit & Baseline Comparator (`scripts/harness_eco.py`, `scripts/harness_cli.py`)**: Added non-double-counted `breakdown` (`skill_abs_paths`, `mcp_surface`, `duplicate_context`, `estimated_true_total_bytes`), fixed `routing_saved_usd` reporting in `eco --bench`, and added `eco --save-baseline` / `eco --compare`.
- **Test #27 (`scripts/test_v6_features.py`)**: Covers all 8 Ultra-Eco v4 capabilities plus legacy MCP mode compatibility.

### Refactored & Hardened (Architecture Modularization E1–E5 & Packaging Hygiene)
- **E1 Hooks (`scripts/agy_hooks_src.py` -> 254L)**: Split into flat sibling modules `hooks_core.py` (thread-safe `PolicyCache`, `Context`, role inference), `hooks_exec.py` (`exec-test` runner, Win32 Job Object, output compactors), `hooks_guards.py` (command/file guards & large-read `force_ask`), and `hooks_session.py` (`SessionStart`, `PreInvocation`, `PostEdit`, `StopGate`) behind a compatible facade.
- **E2 Builder (`scripts/build_antigravity_harness.py` -> 461L)**: Split into flat build-time modules `builder_templates.py`, `builder_converters.py`, and `builder_bridges.py` with zero build-time leaks into `.agents/` or `plugin/it-engine-lab/`.
- **E3 Office MCP & HTTP (`scripts/office_mcp_server.py` -> 336L)**: Extracted `office_mcp_schema.py`, `office_mcp_handlers.py` (shared 20-handler layer), and `office_http_server.py` (extracted from `harness_cli.py`), encapsulating stdio framing in a thread-safe `McpStdioTransport`.
- **E4 Project Intel (`scripts/harness_intel.py` -> 90L)**: Split into `intel_impact.py`, `intel_scanner.py`, and `intel_slice.py`.
- **E5 Ultra-Eco (`scripts/harness_eco.py` -> 78L)**: Split into `eco_audit.py`, `eco_pruning.py`, and `eco_benchmarks.py`.
- **Runtime SSOT & Packaging Hygiene**: Registered all 37 runtime scripts in `harness_meta.RUNTIME_SCRIPT_FILES` and `inventory.txt` (151 entries, 0 AST import cycles); ignored ephemeral `harness/state/.session-state-seed.json` in `.gitignore`, `install_antigravity.py` (`ensure_gitignore_lines()`), and `build_antigravity_harness.py` (`_EPHEMERAL_STATE_FILES`); enforced UTF-8 decoding for `git` subprocess output in `HANDOFF.md` (`eco_audit.py`); and excluded `__pycache__`/`*.pyc`/`*.pyo` from release ZIP packaging in `.github/workflows/release.yml`.
- **P1 Security, Import, RPC, LF & Hook Hardening (Test #28, 285/285)**: Hardened `office_http_server.py` against localhost CSRF (`Host`/`Origin` strict loopback parsing, `Content-Type: application/json`, 65,536 B body limit with `400`/`403`/`413`/`415`, no wildcard CORS) (`SEC-001`); made Python import resolution in `intel_impact.py` deterministic for sibling modules, paired `.agents/scripts/` mirrors, and explicit `ambiguous_imports` (`INTEL-001`); added JSON-RPC `-32600`/`-32602`/`-32603` defensive validation and error isolation in `office_mcp_server.py` (`CON-001`); enforced explicit `newline="\n"` in `office_mcp_handlers.py`, `harness_cli.py`, `eco_pruning.py`, `extra_pack_v4.py`, and `enterprise_pack_v5.py` (`CRLF-001`); and added `IT_ENGINE_LAB_AUTO_HANDOFF=0` opt-out in `hooks_session.py` (`ARCH-001`) without disabling `PreInvocation` or guardrails.
- **Known Limitation**: Full upstream rebuild via `scripts/build_antigravity_harness.py` requires the external `it-engine-lab/` upstream clone (gitignored). Distributable `.agents/` and `plugin/it-engine-lab/` bundles remain self-contained for installation, sync, and validation.

## [8.1.1] - 2026-12-21
### Fixed (Maintenance Release)
- **Win32 Job Object in `exec-test` (`scripts/agy_hooks_src.py`)**: Assigns spawned test commands to a stdlib `ctypes` Win32 Job Object (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`) so surviving grandchildren cannot keep inherited `stdout` pipes open after the parent exits or times out.
- **POSIX Process-Group Management (`scripts/agy_hooks_src.py`)**: Runs `exec-test` commands in an isolated session (`start_new_session=True`) and terminates lingering process groups via `os.killpg(..., SIGKILL)` on pipe stall or timeout.
- **Inherited-Pipe & Stream Hygiene (`scripts/agy_hooks_src.py`)**: Switches `exec-test` to unbuffered `Popen` (`stdin=DEVNULL`, `bufsize=0`), daemon stream draining, bounded flush window, safe `stdout.close()`, and default `IT_ENGINE_LAB_TEST_TIMEOUT=180`.
- **EOL Normalization for Windows CI (`.gitattributes`)**: Updated rule `* text=auto` -> `* text=auto eol=lf` (preserving `.cmd`/`.bat` CRLF overrides) so all tracked text files (`.gitattributes`, `.gitignore`, `LICENSE`, `*.svg`, `pyproject.toml`, scaffold templates) check out with LF on `windows-latest` CI.
- **Regression Test #26 (`scripts/test_v6_features.py`)**: Verifies inherited-pipe early completion (`rc=0`), hung child process-tree kill (`rc=124`), and repo-wide `git ls-files --eol` LF parity.

## [8.1.0] - 2026-12-21
### Added & Improved
- **Docs Audit & README Sync (`scripts/harness_doctor.py`, `README.md`, `docs/*.md`, `assets/banner.svg`, `pyproject.toml`)**: Synchronized stale active counts against live disk inventory (`59` skills, `38` roles, `56` Office specialists, `124` guardrails, `20` MCP tools, `11/11` evals, `70/70` calibrated prompts, `Gemini Helium` with legacy `argon` alias, exact profile counts `nano=3/lean=10/tech=51/business=22/enterprise=59`). Hardened `audit_docs_consistency()` to catch stale references while preserving historical changelog/benchmark rows and cross-check active version across `README.md` badge, `CHANGELOG.md`, and `HARNESS_VERSION`.
- **Evidence Engine v2.1 (`scripts/harness_evidence.py`, `scripts/harness_gates.py`, `scripts/harness_cli.py`)**: Stores full 40-char `HEAD` SHA and SHA-256 content fingerprint of staged blobs, live unstaged edits, and relevant untracked files (excluding `harness/state/`). Evaluates evidence strictly as `valid`, `stale`, or `unverifiable` so editing already-modified files invalidates evidence while writing logs/handoffs/evidence under `harness/state/` does not.
- **Project Intel v2 & Change Impact Analyzer (`scripts/harness_intel.py`, `scripts/harness_cli.py`)**: Detects 12 frameworks (`React`, `Next.js`, `Vue`, `Angular`, `Django`, `FastAPI`, `Flask`, `Express`, `NestJS`, `Spring`, `Go`, `Rust`), parses JS/TS imports and aliases (`tsconfig.json`/`jsconfig.json`/`package.json#imports` confirmed; framework configs inferred), and adds `it-engine impact <file>` reporting `confirmed_dependents`, `inferred_dependents`, `unknown_dependencies`, and `candidate_tests` with explicit `is_exhaustive = False`.
- **Data Engineering Lab Streaming (`scripts/harness_data_lab.py`)**: Streams `.csv`, `.tsv`, `.jsonl`, and `.json` (incremental `raw_decode` array parser) without loading full datasets into RAM; uses O(1) numeric accumulators, `MAX_EXACT_DISTINCT = 10_000` (`distinct_capped`/`distinct_exact`/`distinct_note`), and bounded SHA-256 row digests (`MAX_EXACT_DUPLICATE_HASHES = 100_000`) with explicit `exact_results` and `limitations` reporting.
- **Clean-Run `exec-test` Tail Trim (`scripts/agy_hooks_src.py`)**: Reduces `exec-test` summary tail from `35` to `10` lines strictly when `rc == 0` and no error highlights exist; preserves full `35`-line tail and all highlights on failures/warnings.
- **Test #25 (`scripts/test_v6_features.py`)**: Covers Evidence v2.1 (clean, `harness/state/`, unstaged re-edit, staged, untracked, HEAD change, non-git), Project Intel v2 + `impact` CLI, Data Lab streaming + capped distinct/duplicate reporting, Docs Audit, and `exec-test` tail trim.

### Known Limitations & Backlog (`v8.2.0` Ultra-Eco v4 — not yet implemented)
- `it-engine impact` is static and explicitly NOT exhaustive (`is_exhaustive = False`) for runtime DI, reflection, dynamic imports, or non-Python/JS/TS consumers.
- Data Lab distinct counts and duplicate checks become explicitly marked lower bounds when `MAX_EXACT_DISTINCT` (`10_000`) or `MAX_EXACT_DUPLICATE_HASHES` (`100_000`) is exceeded.
- Deferred to `v8.2.0` backlog: large-read guardrail, AST outline & symbol slice, physical skill pruning, MCP tool consolidation, Impact Context Pack, general output compression, Prompt Cache hygiene, and full `token-audit` overhead measurement.

## [8.0.0] - 2026-12-21
### Added & Improved
- **Project Understanding Engine (`scripts/harness_intel.py`, `it-engine analyze`)**: Zero-token static architecture analyzer for any repository — detects languages/LOC, manifests, entry points, monolith hotspots (`>600L`), internal Python import fan-in, risks, recommendations, and writes `REPO-INTEL.md` (`--write`).
- **Evaluation Lab L1–L3 (`scripts/harness_eval_lab.py`, `it-engine eval run|compare`)**: Executes L1 static checks, L2 Router 2.0 behavioral checks, and L3 integration scenarios A–E in isolated temp git repos (normal run, rejected/tampered SHA-256 approval, pause/resume checkpoint recovery, failed test blocking G6, prompt-injection & secret memory isolation), plus regression comparison (`eval compare`).
- **Data Engineering Lab (`scripts/harness_data_lab.py`, `it-engine data profile|quality|schema|sql-lint`)**: Pure-stdlib local dataset profiler (`.csv/.tsv/.json/.jsonl`), quality validator (emptiness, duplicates, nulls, mixed types), PostgreSQL `CREATE TABLE` DDL generator, and static SQL anti-pattern linter.

## [7.5.0] - 2026-12-21
### Added & Improved
- **Task Graph DAG & Run Ledger (`scripts/harness_runs.py`)**: Parses `tasks.md` as a dependency DAG with 3-color cycle detection and missing-dep checks, persists recoverable `RUN-YYYYMMDD-XXXXXX` executions in `harness/state/runs.jsonl` (`create|list|show|next|pause|resume|cancel|complete`), and enforces SHA-256 argument-bound human approvals (`harness/state/approvals.jsonl`, rejecting tampered payloads).
- **Project-Isolated Memory (`scripts/harness_memory.py`)**: Append-only `harness/state/memory.jsonl` strictly scoped by `project_id` (`add|query|prune`) with secret scanning (`harness_secrets.py`, Art. IV), anti-poisoning Constitution-override blocking, and TTL expiration.
- **Virtual Office Run Monitor & API**: Added lightweight `active_run` telemetry in `office_data.py`, compact status strip in `assets/office/js/state.js` (`<220L`, `0` emojis), and `POST /api/run-action`.

## [7.4.0] - 2026-12-21
### Added & Improved
- **Evidence Engine v2 (`scripts/harness_evidence.py`, `harness_gates.py`, `agy_hooks_src.py`)**: Structured `harness/state/evidence.jsonl` linking gate verdicts (`PASS|FAIL|STALE|UNVERIFIED|BLOCKED`) to `project_id`, `run_id`, `commit_sha`, and `exit_code`. Removed lax `has_critic` audit fallback on `G2`, added `STALE` commit-drift detection on `G2`/`G5`/`G6`, blocked `G6` when `G5` fails/stales, and added `it-engine evidence list|record` plus automatic `G5` recording inside `exec-test`.
- **Router 2.0 Explainable & 70 Categorized Evals (`scripts/routing_engine.py`, `run_evals_offline.py`)**: Added negation & educational-context suppression (`NEGATED_ACTION_RE`), `explain_route()` (`it-engine route "<prompt>" --explain|--json`) with `0` LLM calls, and expanded eval matrix from `45` to `70` categorized prompts (`classification` 35, `security` 15, `negations` 10, `mixed_intents` 10).
- **Live Inventory & Automated Docs Audit (`scripts/harness_doctor.py`, `harness_cli.py`, `README.md`)**: Added `it-engine inventory --json` and `it-engine docs audit` (integrated in `doctor --deep`), and synchronized stale counts in `README.md` (`56` specialists, `38` roles, `59` skills, `20` MCP tools) and `harness_cli.py` docstring (`v7.4.0`, `124` policy rules).

## [7.3.0] - 2026-12-21
### Added & Improved
- **Upgraded `/role-ux-ui` (`scripts/company_pack_v7.py`) & Office A11y (`aria-live="polite"`)**: Replaced obsolete upstream copy (`"optional 13th role"`, `WCAG 2.1`) with **WCAG 2.2 AA**, anti-slop visual direction, 6 mandatory UI states, complete department handoffs (`role-frontend`, `role-accessibility`, `role-copywriter-brand`, `role-software-engineer`, `role-devops`), and added screen-reader live region announcements in `inspector.html` / `state.js`.
- **Ultra-Eco v3 (`agy_hooks_src.py`, `harness_eco.py`, `harness_cli.py`)**: Extended `exec-test` log compaction to `docker logs`, `kubectl logs`, and `kubectl describe`; added automatic global-plugin deduplication in `it-engine ship` (`--no-duplicate` / `--force-embedded`, saving `~2,044 tok/turno` in external repos); added `it-engine eco --bench` measuring static tokens, log compaction bytes, FinOps USD savings, and live Antigravity cache hit %.
- **Office 1-Click HTML/PDF Export & Modular `scripts/harness_doctor.py`**: Added `POST /api/squad-export` (traversal-guarded) and `PDF` buttons per squad deliverable in the Virtual Office (`19` files `<220L`, `0` emojis), and extracted `run_deep_doctor()` into `scripts/harness_doctor.py`.

## [7.2.0] - 2026-12-20
### Added & Improved
- **5 New Strategic IT Company Roles (`scripts/company_pack_v7.py`: `33 -> 38` Roles, `54 -> 59` Skills, `51 -> 56` Office Specialists)**: Added deep playbooks for `role-cto-advisor` (`T2 Carbon`), `role-presales-solutions` (`T1_fast Helium`), `role-scrum-delivery` (`T1 Neon`), `role-pentester-redteam` (`T2 Carbon`), and `role-mlops-platform` (`T1 Neon`) with 1-to-1 Office roster & chair-locked `SEAT_SPOTS` parity.
- **2 New Squads (`rfp`, `redteam` -> 6 Total), 9 Workflows & Print/PDF HTML Exporter (`it-engine squad export`)**: Added `company_rfp_squad.py` and `company_redteam_squad.py`, pure-stdlib Warm Editorial HTML/PDF exporter (`export_deliverable_html()` with `BRAND-CONTEXT.md` branding & `@media print` CSS), and CEO Office `RFP` / `Red Team` buttons.
- **Deep Diagnostic CLI (`it-engine doctor --deep`) & LF / `Gemini Helium` Hygiene**: Enforced `newline="\n"` in `build_antigravity_harness.py` and `install_antigravity.py`, renormalized tracked LF line endings, eliminated stale `Gemini 4 Argon` / `18 tools` / `v6.5` references across docs, skills, workflows and plugin README, and updated `assets/banner.svg` to `RELEASE v7.2.0`.

## [7.1.0] - 2026-12-20
### Added & Improved
- **4/4 Squad Workflows (`scripts/workflows_src/company_launch_squad.py`, `company_audit_client_squad.py`)**: Completed native `run_workflow` coverage for all 4 IT company squads (`7` workflows verified by AST in `run_evals_offline.py`).
- **CEO Office Company Form & Squad Deliverables Viewer (`20` MCP tools, `office_set_company`, `POST /api/company`, `squad:<file>.md`)**: Edit `BRAND-CONTEXT.md` directly inside the Virtual Office, preview generated squad reports with strict traversal protection, and monitor active deliverables (`19` files `<220L`, `0` emojis).
- **1-Command `it-engine ship`, Expanded Wizard, 24 VS Code Tasks & `banner.svg` v7.1.0**: Added `it-engine ship <repo> [--profile auto|nano|lean|tech|business|enterprise] [--company]`, wizard options `[7]`–`[9]`, 4 new dual `python3`/`python` VS Code tasks (`models --detect`, `eco --plan`, `company show`, `squad list`), and updated `assets/banner.svg` to `RELEASE v7.1.0`.

## [7.0.0] - 2026-12-20
### Added & Fixed
- **IT Company OS (`scripts/harness_company.py`, `extra_pack_v4.py`, `enterprise_pack_v5.py`, `harness/workflows/company_*.py`)**: Upgraded all 20 short `role-*` skills into full executable playbooks (`Entrada mínima`, `Entregable estándar`, `Checklist`, `Handoff`, zero extra tokens/turn), added `it-engine company init|show` (`BRAND-CONTEXT.md`), 4 multi-department squads (`proposal`, `launch`, `incident`, `audit-client`) with `it-engine squad list|run --apply`, and 2 native `run_workflow` scripts (`company_proposal_squad.py`, `company_incident_squad.py`).
- **33-Role Certification & CEO Virtual Office (`run_evals_offline.py`, `office_mcp_server.py`, `office_data.py`, `state.js`, `ui-panels.js`)**: Added Eval #11 (`roles-33-certification`: 33/33 playbooks + 51/51 seat/roster parity), 19th MCP tool `office_run_squad`, `POST /api/squad`, `company` dept health summary, and 1-click **CEO · Squads Empresa TI** launcher card in the `En Vivo` tab (19 files `<220L`, 0 emojis).
- **CI Cross-OS Fixes (`.github/workflows/ci.yml`, `scripts/test_v6_features.py`)**: Installed git pre-commit hook on CI, fixed Linux case-sensitive `normcase` assertion in check #17, and relaxed `v6.3.0` audit check to `"/80"` + `"Grade A"` for clean checkouts without untracked local `audit.jsonl`.

## [6.6.0] - 2026-12-20
### Added & Fixed
- **Dynamic `agy models` Catalog & `Gemini Helium` (`scripts/runtime_detector.py`, `routing_engine.py`, `office_roster.py`, `routing.yaml`)**: Auto-discovers available account models via `agy models` (5-min cache) including `Gemini Helium`, `Hydrogen`, `Neon`, `Carbon`, `Orchestrator`, and `Claude 5.5`; upgrades `T1_fast` from `Gemini 4 Argon` to `Gemini Helium` while keeping legacy `"argon"` log alias.
- **Near-Zero Token Mode (`--profile nano`, Zero-Noise Hooks & MCP Schema Diet)**: Added `--profile nano` (3 skills, 3 agents, micro `AGENTS.md <= 700B`), silent cache-preserving PreInvocation `[effort]` suppression (`IT_ENGINE_LAB_VERBOSE_HOOKS=1` opt-in), compacted 18-tool MCP schema descriptions, and `it-engine eco --plan` copy-ready savings table.
- **Multi-Project Live Tracking & Unclipped Office UI (`scripts/office_data.py`, `assets/office/styles/*.css`, `ui-finops.js`, `ui-panels.js`)**: Fixed Windows casing fallback via `workspace.json`, prevented foreign repos from leaking `harness_root` state, added `live_active` workspace badges and `[workspace]` banner tag, unified `static_tokens_per_turn` with `audit_token_footprint()`, removed `#topbar` horizontal clipping, wrapped `.card-row` cleanly, and renamed `Orquestador [inherit]` -> `Chat principal (heredado)`.

## [6.5.0] - 2026-12-20
### Added & Improved
- **Real Runtime, Model & Cache Telemetry (`scripts/runtime_detector.py`, `scripts/routing_engine.py`, `scripts/harness_cli.py`)**: Pure-stdlib read-only detector reading Antigravity's `transcript.jsonl` (`active_model_display`, `cache_hit_pct`, `in/cache/out` tokens) and local AI CLIs/IDEs (`agy`, VS Code, Cursor, Gemini CLI, Claude Code, Codex CLI, Ollama), plus optional `.harness-models.json` tier overrides (`get_effective_tier_table()`, `it-engine models --detect|--sync-detected [--apply]`).
- **Ultra-Eco v2 Token Engine (`scripts/harness_eco.py`, `scripts/agy_hooks_src.py`, `scripts/build_antigravity_harness.py`, `scripts/install_antigravity.py`)**: Extended `exec-test` with ANSI stripping, `\r` collapse, consecutive duplicate dedup (`xN`), and install/build/plan commands (`npm install|ci`, `pnpm/yarn install`, `pip install`, `uv sync`, `docker build`, `terraform plan`); real-context `/compact` threshold (`IT_ENGINE_LAB_COMPACT_TOKENS=120000`); large un-ranged `read_file` guard (`>45KB` or minified); `compact_agent_descriptions()` for all 17 subagents (`<=95` chars); `SessionStart` skips duplicate `CONSTITUTION.md` when `AGENTS.md` is present; stack-scoped `detect_repo_profile()` + `--profile auto` and `it-engine eco`.
- **Virtual Office Live Telemetry (`18` MCP tools, `GET /api/runtimes`, `assets/office/js/ui-finops.js`)**: Added `office_detect_runtimes` MCP tool, `/api/runtimes` endpoint, 30s-cached `runtime_telemetry` state, and **Modelo Real y Cache (Antigravity / Local)** card in the **Modelos** tab (still 19 files `<220` lines, 0 emojis).

## [6.4.1] - 2026-12-09
### Fixed & Improved
- **Centered & Responsive 3D Studio Fit (`assets/office/js/config.js`, `main.js`, `life.js`, `ui-panels.js`, `renderer-agents.js`)**: Added `fitAllZoom()` auto-centering on load and `Todo` room view, kept `AUTO_FOLLOW` centered unless a non-orchestrator agent is actively running a tool (preventing top-corner Suites jump on boot/idle), limited rotating ambient speakers to 1 crisp 30-char bubble, and fixed `Cerrar`/`Panel` right-edge header clipping (`panels.css`, `base.css`).
- **Clean Multi-Repo Onboarding & `--serve` Auto-Switch (`install_antigravity.py`, `routing_engine.py`, `harness_cli.py`)**: `--into` now initializes a clean idle `PROGRESS.md` (`phase: 0`, `project: none`) instead of copying source repo state, and launching `it-engine office --serve` inside any repo registers & activates that workspace immediately (`register_active_workspace()`).
- **Stop-Gate Cooldown Preservation (`agy_hooks_src.py`)**: Avoided overwriting `last_agent`/`last_summary` with `"Turno completado"` across consecutive idle turns so the real last specialist remains visible during cooldown.

## [6.4.0] - 2026-12-08
### Added & Improved
- **Cross-Platform Global CLI & Multi-OS / Multi-IDE Portability (`scripts/install_antigravity.py`, `.gitattributes`, `build_antigravity_harness.py`, `harness_cli.py`)**:
  - Added pure-stdlib `install_antigravity.py --install-cli [--cli-dir DIR]` creating `it-engine` (POSIX `python3`/`python` launcher for Linux/macOS/WSL/Git Bash) and `it-engine.cmd` (Windows CMD/PowerShell) without requiring `setuptools`.
  - Added `.gitattributes` enforcing consistent `LF` across `.py/.sh/.js/.css/.html/.md` and `CRLF` only for `.cmd/.bat`, POSIX-portable `.git/hooks/pre-commit`, cross-platform `.vscode/tasks.json` (`python3` + `windows: {command: python}` + Checkpoints task), lowercase Linux/macOS workspace folder scanning, and `.git`-aware `find_roots()` fallback.
  - Updated `.github/workflows/ci.yml` to enforce `harness_cli.py drift` on both `ubuntu-latest` and `windows-latest`, and ignored ephemeral state (`active-mode.json`, `workspace.json`, `checkpoints.jsonl`, `PROJECT-REPORT.md`) in `.gitignore`.
- **Virtual Office Full Control v6.4 (`17` MCP tools, `state.js`, `ui-finops.js`, `office_data.py`, `harness_cli.py`)**: Added 1-click Hook Rigor profile toggles (`minimal|standard|strict` via `/api/hook-profile` & `office_set_hook_profile`), Git Checkpoint creation & verification (`/api/checkpoint` & `office_checkpoint`), and live Instinct management (`+0.1` reinforce & quick-add via `/api/instincts` & `office_manage_instincts`).
- **Optional Playwright Visual QA (`scripts/qa_office_playwright.py`)**: Standalone headless Chromium verifier testing `1280x720` desktop and `720x640` narrow `aux_pane` viewports for zero overflow and zero JS errors (with `--optional` graceful skip).

## [6.3.2] - 2026-12-08
### Fixed & Improved
- **Retroactive SHA-256 Workspace Discovery (`scripts/routing_engine.py`)**: Extended `read_recent_workspaces()` to read per-workspace `workspace.json` metadata and retroactively match previously tracked `plugin_data/state/<name>_<hash8>` folders via exact SHA-256 verification against local workspace roots (isolated safely from temp `PLUGIN_DATA` tests).
- **Narrow-Pane Responsive Layout & A11y (`assets/office/`)**: Added `@media (max-width: 780px)` overlay drawer mode + `auto-fit` responsive grids for `.flow-gates`/`.flow-effort`/`.task-board` (`panels.css`), `min-width: 0` on `#stage` (`base.css`), synchronized `aria-selected`/`aria-pressed` attributes (`stage.html`, `ui-flow.js`, `ui-panels.js`), and updated remaining `54 skills / 124 guardrails` references (`office_mcp_server.py`, `ui-panels.js`).

## [6.3.1] - 2026-12-08
### Fixed & Improved
- **Live Antigravity Telemetry & Cooldown (`scripts/agy_hooks_src.py`, `assets/office/js/life.js`, `ui-panels.js`)**: Cleared stale `current_focus`/`steps` at the start of every new prompt, tracked regular file reads (`Leyendo <file>`) without spamming `audit.jsonl`, decoded `exec-test --cmd-b64` commands cleanly in timelines, and preserved `last_agent`/`last_summary`/`last_model`/`completed_at` across `stop-gate` for a 45-second visual cooldown instead of clearing activity instantaneously.
- **Multi-Workspace Live Auto-Follow & Switcher (`scripts/routing_engine.py`, `render_office_snapshot.py`, `office_data.py`, `office_mcp_server.py`, `harness_cli.py`)**: Tracked up to 10 active Antigravity workspaces in `recent-workspaces.json`, added `Auto (vivo)` follow-active resolution + manual workspace pinning (`POST /api/workspace/select` + `office_select_workspace`), and exposed `server_version` vs `disk_version` stale-process detection.
- **Control Mode Switch, Route Mix Charts & Inspector CSS (`assets/office/js/ui-finops.js`, `ui-actions.js`, `styles/panels.css`, `components/inspector.html`)**: Fixed `setOfficeWorkMode()` (`renderDrawer()` instead of missing `renderInspector()`, with real HTTP/MCP error feedback), added `Gemini 4` route-tier distribution bars + clearer Eco vs Subagent labels, made skill count (`54`) dynamic, and eliminated horizontal right-edge clipping / long regex overflow in Inspector cards.

## [6.3.0] - 2026-12-08
### Added & Improved
- **Visual Colorized CLI Engine (`scripts/harness_ui.py`)**: Pure Python 3 stdlib box banners (`╭─╮`), Unicode/ASCII-safe tables, progress bars, and semantic ANSI color badges (`PASS`, `FAIL`, `DENY`, `ASK`, `SYNC OK`, `A+`) with native Windows VT100 support and automatic `--json` / `NO_COLOR` / `--no-color` / `--color` handling across all `harness_cli.py` commands.
- **True-3D Projected Monitors & Wall TV (`assets/office/js/renderer-details.js`, `renderer-world.js`)**: Replaced flat 2D monitor/TV overlays with true 3D affine-projected screens (`drawProjectedScreen3D` via `ctx.transform`, back-face culling, 3D stands & bezels, `drawWallTv3D`) so screens stay physically locked at every 360° camera angle.
- **Symmetrical Studio Pavilion**: Uniform slab margins (`0.4` symmetric skirt), perimeter curbs & corner pillars (`x=21.58`, `z=15.52`), West wall windows (`drawWestWindow`), and flush Suite 4 closure without altering the 26-desk / 51-seat collision-free floor plan.
- **Living Agent Activities & Props (`renderer-agents.js`, `life.js`)**: Raised Focus-mode ambient visibility (`0.25 -> 0.58`), started ambient agents at activity hubs immediately on boot, and added animated typing code sparks, coffee cup + steam, whiteboard marker sketching, server rack diagnostic tablet, and chat/meeting bubbles.
- **Inspector Project Switcher & Text Selection Fix (`ui-actions.js`, `mcp-bridge.js`, `base.css`)**: Replaced clipped native `<select>` with direct 1-click project pill buttons, shielded active interactions from 1.5s polling redraws, and enabled `user-select: text` inside Inspector cards (`#ins-body`, `.card`).

## [6.2.0] - 2026-12-08
### Added
- **Anti-Sabotage Guardrails (`scripts/agy_hooks_src.py`, `critical-actions.txt`)**:
  - `PROTECTED_LINTER_CONFIGS` in `protect-files`: protects existing linter/formatter configs (`.eslintrc*`, `eslint.config.*`, `.prettierrc*`, `biome.json*`, `ruff.toml`, `.stylelintrc*`, etc., intentionally excluding `pyproject.toml`) with `force_ask` in `standard`, `deny` in `strict`, allows first-time creation, and supports `IT_ENGINE_LAB_ALLOW_CONFIG_EDIT=1`.
  - Quote-aware `_detect_git_hook_bypass()` in `guard-command`: detects `git commit -n` / `--no-verify`, `git push --no-verify`, `git -c core.hooksPath=...`, `git -c include.path=...`, `HUSKY=0`, and `LEFTHOOK=0` outside quoted commit messages (124 total rules in `critical-actions.txt`).
  - `_scan_modified_debug_statements()` in `stop-gate`: non-blocking warning when modified source files retain `console.log(`, `debugger;`, `breakpoint()`, or `pdb.set_trace()`.
- **Hook Profiles & Declarative Hookify Rules (`scripts/harness_hookify.py`)**: Added `minimal | standard | strict` hook rigor profiles (`harness_cli.py hook-profile`), `IT_ENGINE_LAB_DISABLED_HOOKS`, and cached per-project `.agents/hookify/*.md` declarative rules (`harness_cli.py hookify list|add`).
- **Continuous Learning v2 — Atomic Instincts (`scripts/harness_instincts.py`)**: Project-scoped (`harness/feedback/instincts/`) + global (`~/.gemini/config/it-engine-lab/instincts/`) atomic behavioral rules with confidence `[0.3, 0.9]`, `reinforce`, `promote`, secret-safe JSON `export`/`import`, domain cluster `evolve`, and `<= 300B` Ultra-Eco `session-start` injection.
- **Deterministic Harness Audit (`/80`) (`scripts/harness_audit.py`)**: 8-category reproducible readiness scorecard (`0–10` each, `max_score = 80`, grade `A+..F`) with prioritized `top_actions` (`harness_cli.py audit`).
- **Dynamic Work Modes & Git Checkpoints (`scripts/harness_gates.py`, `harness/contexts/`)**: `dev`, `review`, `research`, and `auto` modes (`harness_cli.py mode`) + verifiable Git checkpoints (`harness_cli.py checkpoint create|verify|list`).
- **4 Curated Universal Skills (`scripts/extra_pack_v4.py`, `50 -> 54` skills)**: `verification-loop`, `tdd-workflow`, `search-first`, and `continuous-learning`.
- **Virtual Office Control v6.2 (`13` MCP tools, `assets/office/js/ui-finops.js`)**: Added `office_run_audit`, `office_set_mode`, `/api/audit`, `/api/mode`, interactive `Audit /80` scorecard card, mode switcher buttons (`auto|dev|review|research`), and Instincts/Hookify status badges.

## [6.1.0] - 2026-12-08
### Added
- **FinOps USD Cost Estimator & Session Replay (`scripts/harness_eco.py`, `scripts/harness_cli.py`)**: Added `estimate_finops_usd()` (estimated session USD vs always-Carbon baseline + % savings) and `harness_cli.py replay [--limit N] [--json]` CLI timeline + USD savings panel in the Virtual Office FinOps tab (`assets/office/js/ui-finops.js`).
- **Virtual Office v6.1 Actions (`scripts/office_mcp_server.py`, `assets/office/js/ui-actions.js`, `assets/office/js/mcp-bridge.js`)**:
  - Exposed **11 MCP tools** total (adding `office_switch_project` and `office_export_report`) plus parallel HTTP endpoints (`POST /api/project/switch`, `POST /api/report`).
  - Interactive **Project Switcher** directly inside the **En Vivo** tab (`renderProjectSwitcherHtml()` / `switchOfficeProject()`).
  - Native **Abrir IDE** button on artifact previews using `com.google.antigravity/toggle-aux-pane` with `file_uri`.
  - 1-click **Exportar Reporte** (`PROJECT-REPORT.md`) inside the **Modelos / FinOps** tab.
- **Custom Per-Repo Profiles (`.harness-profile.json`)**: Added `load_custom_profile()` in `scripts/harness_meta.py`, integrated into `install_antigravity.py` and `harness_gates.py` (`upgrade`) to allow `extends`, `include_skills`, `exclude_skills`, `include_agents`, and `exclude_agents`.
- **Optional Fast Post-Edit Linters (`scripts/agy_hooks_src.py`)**: Guarded by `IT_ENGINE_LAB_FAST_LINT=1`, runs `biome`/`eslint` for `.ts/.tsx/.jsx` and `yamllint` for `.yml/.yaml` (non-blocking, with 4s timeout).
- **Automated GitHub Release Workflow (`.github/workflows/release.yml`)**: On `v*` tag pushes, runs full verification, packages `plugin/it-engine-lab/` into a versioned `.zip`, extracts release notes from `CHANGELOG.md`, and publishes a GitHub Release.

### Fixed
- **45/45 (100.0%) Calibrated Routing (`scripts/routing_engine.py`)**: Updated `SECURITY_ARCH_RE` (`(?<!token-)audit`) so `"revisa drift y token-audit"` routes cleanly to `T1_fast` instead of `T2`.
- **Parallelized Multi-Runtime Hook Tests (`scripts/test_hooks.py`)**: Parallelized hook validation batches via `run_hooks_parallel()` and added comprehensive `v6.1.0` coverage in `scripts/test_v6_features.py`.

## [6.0.0] - 2026-12-07
### Added
- **Single Source of Truth (`scripts/harness_meta.py`)**: Centralized `HARNESS_VERSION`, profile definitions (`enterprise`/`tech`/`business`/`lean`), runtime script inventory, and SHA-256 drift verification/repair (`harness_cli.py drift [--fix]`).
- **Unified Secret Engine (`scripts/harness_secrets.py`)**: Shared high-confidence secret patterns across `PreInvocation` hooks, Gate `G4` (`credentials.md`), and `pre-commit` Git hooks, adding Stripe (`sk_live_`/`rk_live_`/`whsec_`), HuggingFace (`hf_`), npm (`npm_`), PyPI (`pypi-`), and SendGrid (`SG.`).
- **Interactive Virtual Office Control Center (`assets/office/js/ui-actions.js`)**:
  - 5 new MCP tools (`office_token_audit`, `office_generate_handoff`, `office_test_guard`, `office_read_artifact`, plus app-only `office_copy_text` with native Win32/macOS/Linux OS clipboard) + parallel HTTP `--serve` endpoints (`/api/doctor`, `/api/token-audit`, `/api/handoff`, `/api/guard`, `/api/copy`, `/api/artifact`).
  - Topbar quick actions (`Doctor`, `Handoff`), native **`Enviar al chat`** (SEP-1865 `ui/message`), persistent `_UI_CACHE` immune to 1.5s polling, non-destructive `renderStaffList()`, `isStandaloneHttp()` MCP iframe handshake fix, inline artifact preview reader, live Guardrail dry-run simulator, and SDD Task Board in 2D Flow view.
- **120 Guardrail Rules (`harness/restrictions/critical-actions.txt`)**: Expanded from 108 to 120 rules covering `git push --mirror`, Supabase linked resets/deletes, MongoDB `dropDatabase()`, Azure PowerShell `Remove-Az*`, `gh/glab secret delete`, `twine upload`, `npm publish --access public`, `stripe --live`, `aws ecr batch-delete-image`, `Clear-Content` on system paths, and `chmod 777` on system dirs.
- **CLI & Multi-IDE DX**: Added `harness_cli.py projects [--switch <slug>]`, `pyproject.toml` (`it-engine` optional CLI entrypoint, zero external dependencies), and 8 new `.vscode/tasks.json` entries.
- **Parallel Test Runner (`scripts/test_hooks.py`)**: `ThreadPoolExecutor` parallel execution for isolated subprocess guardrail & hook tests (~4x faster) and 45-prompt calibrated routing eval (`scripts/run_evals_offline.py`).

### Fixed
- Eliminated UTF-8 mojibake in `harness/state/audit.jsonl` on Windows consoles (`ensure_ascii=True`).
- Expanded `exec-test` filter (`uv run pytest`, `vitest`, `jest`, `playwright test`, `bun test`, `flutter test`, `tsc`, `biome`, `install_antigravity.py --test`) and logged real `raw_bytes`/`saved_bytes` telemetry.
- Added automatic background `HANDOFF.md` refresh on long-session FinOps budget alerts (`IT_ENGINE_LAB_AUTO_HANDOFF=1`).

## [5.6.0] - 2026-12-07
- Ultra-Eco Token Engine (-72.8% static tokens/turn), `token-audit`, `handoff`, `--pause-plugin`, and extended `exec-test`.

## [5.5.0] - 2026-12-06
- Unified brand identity, Office minimap, hotkeys (`1-7`, `Space`, `F`, `/`), activity replay, `new-skill`, `new-agent`, `report`, and compiled `_POLICY_CACHE`.

## [5.4.0] - 2026-12-04
- Markdown-wrapped `verify:` parser, Win32 atomic JSON retry protection, profile-aware `upgrade`, and Windows + Linux CI matrix.

## [5.1.0 - 5.3.0] - 2026-12-04
- Calibrated Gemini 4 routing (`T0`/`T1_fast`/`T1`/`T2`/`T3`), `--profile lean`, `--no-duplicate`, `gate check`, `map`, `budget`, `dedup`, `sync-issues`, and `upgrade`.

## [5.0.0] - 2026-12-03
- Enterprise & Business Pack: 7 enterprise roles, 2 business subagents (`gtm-strategist`, `business-analyst`), `BRAND-CONTEXT.md`, `--profile tech|business|enterprise`, and 3D `business-hub` wing (51 specialists).

## [4.0.0 - 4.6.0] - 2026-12-02 to 2026-12-03
- Native Antigravity + Multi-IDE harness, 3D Isometric Architectural Studio Virtual Office (MCP App SEP-1865), 360-degree camera rotation, live hook heartbeat (`health`), `start --template`, and automatic `audit.jsonl` rotation.
