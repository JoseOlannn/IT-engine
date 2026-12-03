# Git workflow

Applied by the `git-workflow` skill and enforced partly by permissions (`git push` asks,
force-push to protected branches is denied).

## Branching model (record in `plan.md` §4)

**GitFlow is the standard for every repository and every pull request** (owner decision,
2026-10-29). Another model is used only when the user explicitly opts out for a repository; the
opt-out and its reason go to `DECISIONS.md` and `plan.md` §4.

| Model | Use when | Branches |
|---|---|---|
| **GitFlow** (standard) | always, unless the user opts out | `main`, `develop`, `feature/*`, `bugfix/*`, `release/*`, `hotfix/*` |
| Trunk-based | explicit opt-out only | `main` + short-lived branches (≤ 2 days), release tags |
| GitHub flow | explicit opt-out only | `main` + feature branches, PR required |

Branch names: `<prefix>/<ticket-or-slug>-<short-desc>`. Example: `feature/APP-123-order-endpoint`.
The Conventional Commit type (feat, fix, docs, chore, refactor, test, ci, infra…) goes in the
commit message, not in the branch prefix.

## GitFlow rules

Full model, exact commands, CI mapping and recovery paths: `GITFLOW-REFERENCE.md` (read it before
bootstrapping a repository, cutting a release or fixing production).

| Branch | Created from | PR into | After merge |
|---|---|---|---|
| `feature/<slug>` — features, refactors, docs, chores, CI, infra | `develop` | `develop` | delete the branch |
| `bugfix/<slug>` — non-urgent fix of what is on `develop` | `develop` | `develop` | delete the branch |
| `release/X.Y.Z` — stabilize a version | `develop` | `main` | annotated tag `vX.Y.Z` on the merge commit, release notes, back-merge `main` → `develop`, delete the branch |
| `hotfix/X.Y.Z-<slug>` — urgent fix of production | `main` | `main` | tag `vX.Y.Z`, back-merge into `develop` (or into the open `release/*`), delete the branch |

- `main` holds only released code; `develop` is the integration branch and the base of every
  normal PR. Nothing is committed directly to `main` or `develop`, and neither is ever force-pushed.
- `develop` reaches `main` only through a `release/*` PR; a `feature/*` or `bugfix/*` PR never
  targets `main`.
- A `release/*` branch carries only the version bump (`CHANGELOG.md`, manifests), its date and
  release fixes; new features wait for the next release.
- Merge method: merge commit (`--no-ff`) for every GitFlow PR so the topology stays readable; no
  squash or rebase merges into `main` or `develop` unless the user asks for that PR.
- Back-merge right after every release or hotfix so `develop` contains every commit of `main`
  (fast-forward when `develop` has not moved, otherwise a PR `main` → `develop`).
- New repository: the first commit lands on `main`, then `develop` is created from it and pushed;
  protect both on the platform. If the platform cannot protect branches (e.g. a private repository
  on GitHub Free), the harness hooks enforce the force-push ban and the gap is recorded in
  `DECISIONS.md`.

## Commits

- One task = one commit that compiles, lints and passes its check (Constitution Art. VII).
- Conventional Commits: `type(scope): imperative summary` ≤ 72 chars, body explains *why*,
  footer references tickets (`Refs: APP-123`) and breaking changes (`BREAKING CHANGE:`).
  Types: feat, fix, docs, style, refactor, perf, test, build, ci, chore, revert, infra.
- Never commit: secrets, state files, generated lockfile edits by hand, `.DS_Store`, caches,
  large binaries (use LFS or object storage). The pre-commit stage should run secret scanning
  (gitleaks/trufflehog), formatters and linters.
- Attribution lines required by the organization go in the footer (configure `attribution` in
  settings if the org wants Claude Code's co-author trailer removed or changed).

## Pull requests

- ≤ 400 net lines; larger work is chained PRs with declared dependencies.
- Description answers: what changed, why, how it was verified (commands + results), risk and
  rollback. Link the spec requirement (FR-n) and the task id.
- Base branch per GitFlow: `develop` for `feature/*` and `bugfix/*`, `main` for `release/*` and
  `hotfix/*`. At least one human approval for anything that reaches `main`; the harness never
  merges its own PR without the user's explicit confirmation (`gh pr merge` asks).
- CI must be green including security stages; `[skip ci]` only for docs-only changes.

## Releases and tags

- Semantic versioning. Tag annotated: `vX.Y.Z`; release notes = the `CHANGELOG.md` entry, verbatim.
- `CHANGELOG.md` keeps an `## Unreleased` section that the release commit renames to
  `## X.Y.Z — YYYY-MM-DD`. **Every release entry is short, concise and clear**: grouped
  (Added / Changed / Fixed / Security / Removed), one line per change, what changed and what the
  user must do — no narrative, no implementation detail (the PR and commits hold those).
- IaC repos: tag every applied state (`iac-vX.Y.Z` or environment tags `prod-2026-10-08`).
- Container images are tagged with the git SHA and the semver; `latest` is never deployed.
- Rollback = redeploy the previous tag; the runbook documents the exact commands.

## Migrations and destructive changes

- Database and schema changes follow expand → migrate → contract across separate releases; the
  code that uses a column ships after the migration that adds it.
- Infrastructure replacements use `create_before_destroy`/blue-green where possible; destructive
  plans are reviewed line by line and confirmed (hook `ask`).

## Hygiene

- `git status` clean at the end of every session; stashes named; no long-lived local branches.
- `git fetch --prune` before starting; update `feature/*` and `bugfix/*` from `develop` (rebase asks:
  explain why); after each merge delete the branch locally and on the remote.
- Signed commits/tags if the organization requires them (`git config commit.gpgsign true`).
