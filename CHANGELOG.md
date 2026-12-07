# Changelog

All notable changes to **IT Engine Lab** are documented in this file.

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
