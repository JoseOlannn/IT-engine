---
name: git-workflow
description: "Apply git best practices — GitFlow branching (standard for every repo and PR), branch naming, Conventional Commits, PR size and description, semantic versioning, annotated tags, releases and changelogs, expand→contract migrations, safe rebase/reset — for the active repository. Use whenever committing, branching, tagging, releasing, opening PRs or cleaning history."
---

# git-workflow

> Harness root (templates, phase files, `routing.yaml`, guardrail documents): check `harness/` in the current workspace first; if absent (global plugin mode), read from `~/.gemini/config/plugins/it-engine-lab/harness/`. Project artifacts (`harness/state/`, `harness/specs/projects/`, `harness/feedback/LESSONS.md`) always live in the active project.


Canonical rules: `harness/repos/GIT-WORKFLOW.md`. Deep reference (branch lifecycles with commands,
invariants, CI mapping, recovery, `git flow` CLI): `harness/repos/GITFLOW-REFERENCE.md` — read it
before bootstrapping a repository, cutting a release or a hotfix.

Quick reference
- Model: **GitFlow on every repository and PR** unless the user opted out (recorded in
  `DECISIONS.md`). `feature/*` and `bugfix/*` from and into `develop`; `release/X.Y.Z` from
  `develop` into `main`; `hotfix/X.Y.Z-<slug>` from and into `main`; tag on `main`, then back-merge
  `main` → `develop`. Never a PR from `feature/*`/`bugfix/*` into `main`; merge commits (`--no-ff`).
- Branch: `<prefix>/<ticket-or-slug>-<desc>`; the Conventional Commit type lives in the message.
- Commit = one task that compiles, lints and passes its check. Message:
  `type(scope): imperative summary` (≤ 72 chars) + body (why) + footer (`Refs: T-012`,
  `BREAKING CHANGE:`). Stage only the task's files (`git add <paths>`, never `git add -A` blindly).
- Before committing: `git status`, `git diff --staged`, check for secrets/generated files; the
  pre-commit hooks of the repo run (secret scan, format, lint).
- PR ≤ 400 net lines; description: what, why, verification (commands + results), risk, rollback,
  linked requirement/task. One human approval required; the harness never merges its own PR
  without the user's confirmation.
- Release: `release/X.Y.Z` from `develop`; one bump commit (manifests, README, `CHANGELOG.md`:
  `Unreleased` → `X.Y.Z — date`, short and concise, grouped, one line per change); gates green; PR
  into `main` (merge commit); annotated tag `vX.Y.Z` on the merge; release notes = the changelog
  entry; back-merge `main` → `develop`; delete the branch. Images tagged SHA + semver; IaC tagged
  per applied state.
- Rollback = deploy the previous tag; document in the runbook.
- History rewrites (`rebase -i`, `reset --hard`, `push --force-with-lease`) only on your own
  unshared branch, with the reason stated; protected branches are never force-pushed (denied).
- End of session: working tree clean, merged branches deleted (local and remote), `main` and
  `develop` in sync after any release, `git fetch --prune`.

Critical actions (ask): `push`, `rebase`, `reset`, `clean`, `merge`, PR create/merge, tag delete,
release create. Prepare the exact command and the diff summary before asking.
