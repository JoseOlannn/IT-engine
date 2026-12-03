---
name: repo-strategy
description: "Propose how to split a project into repositories (single repo, IaC + app, platform + services, data platform, monorepo), with git model, protected branches, conventions and cross-repo contracts. Use when starting a project, when the user asks \\\"one repo or several\\\", or when IaC, web app and architecture artifacts need homes."
---

# /repo-strategy — repository layout

> Harness root (templates, phase files, `routing.yaml`, guardrail documents): check `harness/` in the current workspace first; if absent (global plugin mode), read from `~/.gemini/config/plugins/it-engine-lab/harness/`. Project artifacts (`harness/state/`, `harness/specs/projects/`, `harness/feedback/LESSONS.md`) always live in the active project.


Input: the user's request and the active `plan.md` if present. Rules: `harness/repos/REPO-STRATEGY.md`;
git conventions: `harness/repos/GIT-WORKFLOW.md`.

1. Identify deployables, their lifecycles, approvers, toolchains and owners from the spec/plan and
   `deployment.md` when it exists (a GitOps mechanism needs a configuration repository; add it).
2. Score the splitting criteria (different cadence/approvers, security posture, toolchains,
   versioning, size/ownership). ≥ 2 true → split along that line; otherwise keep together.
3. Pick a shape from the defaults (single, IaC + app, platform + services, data platform,
   monorepo) and name the repositories (`<name>-iac`, `<name>-app`, `<name>-architecture`…).
   Architecture artifacts (diagrams, UML, ADRs) live in `docs/` of the main repo unless shared.
4. For each repository: purpose, owner, git model (GitFlow standard; another model only on explicit opt-out), protected branches (`main`, `develop`), CI
   stages, release/tag scheme, required files (README order setup→run→test→deploy, CHANGELOG,
   CODEOWNERS, `.env.example`, `AGENTS.md` pointer from `templates/project-scaffold/`).
5. Define cross-repo contracts and order of work (infra → contracts → producers → consumers).
6. Write the table into `plan.md` §4; raise an ADR when the split is contentious.

Output: the repository table, the git model per repo, the contracts list, and the first-week
order of work. Creating remote repositories or pushing is a critical action — propose the `gh`/
`glab` commands and wait for confirmation.
