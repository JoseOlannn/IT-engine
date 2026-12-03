# Spec — IT Engine Lab v4.0.0 Evolution

Slug: `harness-v4-evolution` · Created: 2026-12-02 · Criticality: medium (why: expands subagents/skills, modifies harness builder state preservation, CLI bootstrap paths, and modular 3D Office while keeping existing 108 guardrails intact)
Status: validated

## 1. Objective

Evolve IT Engine Lab into **v4.0.0** so that any developer or team can use the harness in seconds with clear Spanish documentation, a guided CLI wizard, unified SDD project paths, an expanded roster of **33 specialists** (Orquestador + 12 subagents + 20 roles across 37 skills), and a **Studio Pro + Neon 3D Virtual Office** that visually reflects real workspace activity without overlapping characters.

## 2. Context

- Current workspace: `c:/Users/jose.olan/Documents/herness antigravity` (v3.0.0 modular office + hooks + multi-IDE bridges).
- Observed gaps:
  1. `build_antigravity_harness.py` overwrites `harness/specs/projects/`, `PROGRESS.md`, `DECISIONS.md`, and `LESSONS.md` when rebuilding.
  2. `harness_cli.py start` writes to `projects/<slug>/` instead of `harness/specs/projects/<slug>/` used by `/protocol` and `office_data.py`.
  3. Team needs deeper coverage in QA Automation, Backend APIs, Frontend, AI Engineering, Automation workflows, DBA, Product Ownership, Debugging, Performance Profiling, and Onboarding (`quickstart`).
  4. Documentation lacks a structured `docs/` suite and interactive beginner wizard.

## 3. Scope

**In scope**
- Fix `build_harness_tree()` to preserve active user project specs and logs (`PROGRESS.md`, `DECISIONS.md`, `LESSONS.md`) on workspace rebuilds.
- Unify `harness_cli.py start` to `harness/specs/projects/<slug>/` and add `harness_cli.py wizard` (with `--show-menu`).
- Add 8 new skills (`role-qa-automation`, `role-backend-api`, `role-frontend`, `role-ai-engineer`, `role-automation`, `role-dba`, `role-product-owner`, `quickstart`) -> **37 skills, 20 roles**.
- Add 2 new subagents (`debugger`, `performance-profiler`) -> **12 subagents**, bringing the Virtual Office to **33 characters**.
- Upgrade Virtual Office 3D visuals (Studio Pro + Night Neon particles, room banners, sofas, plants, bookshelves, smooth camera glide, room filter pills, 5 new 3D accessories) keeping `assets/office/` modular (`< 350` lines/file).
- Create `docs/` (`GUIA-RAPIDA.md`, `CATALOGO-AGENTES.md`, `OFICINA-VIRTUAL.md`, `ARQUITECTURA-Y-CUSTOMIZACION.md`) and polish `README.md`.

**Out of scope (non-goals)**
- External paid API dependencies or third-party JS CDNs (three.js, etc.).
- Modifying sibling Antigravity plugins outside `it-engine-lab`.

## 4. Functional requirements

- **FR-1**: `build_harness_tree(..., preserve_user_state=True)` preserves existing `harness/specs/projects/`, `PROGRESS.md`, `DECISIONS.md`, and `LESSONS.md`.
- **FR-2**: `harness_cli.py start <slug> <brief>` creates `spec.md`, `plan.md`, `tasks.md`, `credentials.md` under `harness/specs/projects/<slug>/` and sets `project:` and `slug:` in `PROGRESS.md`.
- **FR-3**: `harness_cli.py wizard --show-menu` outputs a clear 5-option Spanish quickstart menu and exits 0.
- **FR-4**: Workspace & plugin expose 37 discoverable skills (including `quickstart` and 7 new `role-*`) and 12 custom subagents (including `debugger`, `performance-profiler`), while `AGENTS.md` stays `<= 24,000` bytes.
- **FR-5**: Hooks (`agy_hooks_src.py`) and `office_data.py` track prompts, reads of `SKILL.md`, and edits for all 33 staff profiles without overlapping coordinates in the 3D Virtual Office.
- **FR-6**: `docs/` contains the 4 structured Spanish guides linked from `README.md`.

## 5. Non-functional requirements

| Area | Requirement | Verification |
|---|---|---|
| Reliability / Safety | 108 guardrails + pre-commit remain 100% enforced | `python scripts/install_antigravity.py --test` |
| Maintainability | All 6 files under `assets/office/` stay `< 350` lines | Automated check in `test_hooks.py` |
| Router footprint | `AGENTS.md` remains `<= 24,000` bytes | `install_antigravity.py --check` |
| Client portability | Standalone HTML compiles cleanly with `node --check` | `verify_office_js.py` |

## 6. Success criteria

- SC-1: `install_antigravity.py --check` reports `14 pass, 0 warn, 0 fail` in both workspace and plugin modes.
- SC-2: `install_antigravity.py --test` passes all assertions including v4.0 checks (`33` staff, `37` skills, `12` subagents, `wizard`, preserved specs, `docs/`).
- SC-3: `run_evals_offline.py` passes `8/8`.
- SC-4: Updated 3D Virtual Office artifact renders cleanly in `<agent-embed>`.

## Spec checklist (phase 1 gate)

- [x] No `[NEEDS CLARIFICATION]` markers remain
- [x] Every FR is testable and every SC is measurable
- [x] Non-goals are explicit
- [x] Criticality is justified
- [x] No implementation details leaked into FR outcomes

## Validation report (phase 2)

```
VERDICT: PASS
BLOCKING: none
RISKS: Adding 9 new profiles to AGENTS.md & office_template.html must respect 24KB router cap and <350 lines/module budget.
GAPS: none
CONTRADICTIONS: none
SIMPLIFICATIONS: Keep new v4 skill/agent definitions in scripts/extra_pack_v4.py rather than bloating build_antigravity_harness.py.
```
