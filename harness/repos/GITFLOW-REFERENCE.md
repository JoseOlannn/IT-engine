# GitFlow reference

*Read when:* starting a repository, opening or merging any pull request, cutting a release, fixing
production, or deciding where a change belongs. Rules in `GIT-WORKFLOW.md` are the short form; this
file is the full model, the exact commands and the recovery paths. Written for an autonomous agent
acting as a senior engineer: every step here is one it can run, verify and explain.

## 1. What GitFlow is, and why this harness uses it

GitFlow (Vincent Driessen, 2010) separates **what is released** (`main`) from **what is being
integrated** (`develop`), and gives three kinds of temporary branches a fixed origin and a fixed
destination. Its author later noted that continuously delivered web apps are usually better served
by a simpler model (GitHub flow), while GitFlow still fits **explicitly versioned software, or
software with several versions in the wild**. Both the harness itself (a versioned plugin users pin
to) and most IT deliverables it produces (IaC, services with environments, data pipelines with
releases) are versioned software, so GitFlow is the standard here; the opt-out rule for
continuously delivered components is in `GIT-WORKFLOW.md`.

What it buys: a `main` that is always deployable, a release that can be stabilized while new work
continues, hotfixes that cannot drag unreleased work into production, and a history in which every
feature, release and fix is one visible merge. What it costs: two long-lived branches to keep in
sync, merge commits, and discipline about back-merges. The rules below are that discipline.

## 2. Branches

| Branch | Lifetime | Created from | Merges into | Who may commit directly | Meaning |
|---|---|---|---|---|---|
| `main` | permanent | — | — | nobody (PRs only) | released code only; every merge commit is a release and carries a tag |
| `develop` | permanent | `main` (once, at bootstrap) | — | nobody (PRs only) | integration branch for the next release; always buildable, not always releasable |
| `feature/<slug>` | until merged | `develop` | `develop` | its author | one feature, refactor, docs or infra change |
| `bugfix/<slug>` | until merged | `develop` (or an open `release/*`) | same branch it came from | its author | a non-urgent fix found before release |
| `release/X.Y.Z` | days | `develop` | `main`, then back into `develop` | release owner | stabilization: version bump, changelog, release-only fixes |
| `hotfix/X.Y.Z-<slug>` | hours–days | `main` (the released tag) | `main`, then back into `develop` | fix owner | urgent production fix, independent of `develop` |
| `support/X.Y` | optional, long | an old tag on `main` | nothing (own hotfixes) | maintainers | maintenance line for an older major still supported |

Naming: `<prefix>/<ticket-or-slug>-<short-desc>`, kebab-case, no uppercase, no spaces. The
Conventional Commit *type* lives in commit messages, not in the branch name. `release/*` and
`hotfix/*` carry the version they will produce; one of each at a time.

## 3. Invariants (must hold at every moment)

1. `main` contains only released code; every commit on `main` is reachable from a tag `vX.Y.Z` or
   is the merge commit that tag points to.
2. `develop` contains everything `main` contains (`git merge-base --is-ancestor main develop` is
   true) — restored by a back-merge right after every release and hotfix.
3. Nothing is committed directly to `main` or `develop`; both are protected (platform rule where
   available, harness hook always: force-push denied).
4. `develop` reaches `main` only through a `release/*` branch. A `feature/*` or `bugfix/*` PR never
   targets `main`.
5. One open `release/*` and one open `hotfix/*` at most. Finish or abandon before starting another.
6. The version number is decided and committed when the release or hotfix branch is created, not at
   merge time.
7. A release branch receives only its version bump, changelog and fixes for that release. New
   features wait for the next release branch.
8. Every merge into `main` or `develop` is a merge commit (`--no-ff`); no squash, no rebase-merge,
   unless the user asks for that PR. The merge commit is the unit you revert.
9. Merged branches are deleted locally and on the remote.
10. Tags are annotated, on `main`, pushed with the merge, and never moved or deleted once published.

## 4. Lifecycles with commands

Platform PRs (GitHub, GitLab, Bitbucket) replace the local `git merge` of the original model: the
merge happens through a reviewed PR with a merge commit. The local commands are shown because they
are what the PR does and what you run when no platform is involved.

### 4.1 Bootstrap a repository

```bash
git init -b main && git add . && git commit -m "chore: initial scaffold"
git switch -c develop main
git push -u origin main develop
# then protect main and develop on the platform (require PR, no force-push, no deletion)
```
If the platform cannot protect branches (e.g. a private repository on GitHub Free), record the gap
in `DECISIONS.md`; the harness hooks deny force-push to `main`, `develop`, `release*` regardless.

### 4.2 Feature (and bugfix)

```bash
git switch develop && git pull --ff-only
git switch -c feature/APP-123-order-endpoint
# ... one task = one commit that compiles, lints and passes its check ...
git fetch origin && git rebase origin/develop      # keep it current; your own unshared branch only
git push -u origin feature/APP-123-order-endpoint
# PR: base = develop. Merge method = merge commit. Delete branch after merge.
```
Done when: PR merged into `develop` with a merge commit, branch deleted, `git fetch --prune` run.
Equivalent local merge (no platform): `git switch develop && git merge --no-ff feature/… && git branch -d feature/…`.

### 4.3 Release

```bash
git switch develop && git pull --ff-only
git switch -c release/2.1.0
# bump: plugin/package manifests, README version line; CHANGELOG: rename "Unreleased" → "2.1.0 — YYYY-MM-DD"
git commit -am "chore(release): 2.1.0"
git push -u origin release/2.1.0
# run the release gates (tests, validators, security scan); fix on this branch only
# PR 1: release/2.1.0 → main (merge commit). After merge:
git fetch origin && git switch main && git pull --ff-only
git tag -a v2.1.0 -m "<project> 2.1.0" && git push origin v2.1.0
# publish the release (notes = the CHANGELOG entry, attach build outputs)
# back-merge: main → develop. Fast-forward if develop has not moved; otherwise PR 2: main → develop.
git switch develop && git merge --ff-only main || echo "open PR main → develop"
git push origin develop
git push origin --delete release/2.1.0 && git branch -d release/2.1.0
```
Done when: tag on the `main` merge commit, release published, `develop` contains `main`, release
branch gone. Features that landed on `develop` while the release was open ship in the next release.

### 4.4 Hotfix

```bash
git switch main && git pull --ff-only
git switch -c hotfix/2.1.1-null-session main
# fix + test; bump version to 2.1.1; CHANGELOG entry
git commit -am "fix(session): handle null session on resume"
git push -u origin hotfix/2.1.1-null-session
# PR: hotfix → main (merge commit). Then tag v2.1.1 on main, publish, back-merge as in 4.3.
```
If a `release/*` branch is open, back-merge the hotfix **into the release branch** instead of
`develop`; it reaches `develop` when the release finishes. Merge it into `develop` as well only if
`develop` needs the fix immediately.

### 4.5 Back-merge (after every release and hotfix)

The back-merge brings the version bump, the changelog and the release fixes into `develop`. Expect
a conflict on the version line when `develop` already moved to the next version: keep `develop`'s
higher version and the union of changelog entries. The merge commit message is
`chore: back-merge vX.Y.Z into develop`.

## 5. Versioning and the changelog

- Semantic versioning. `feature/*` decides *minor* (new capability) or *major* (breaking change,
  `feat!:` / `BREAKING CHANGE:`); `bugfix/*` and `hotfix/*` are *patch*. The project's own mapping
  (what counts as breaking) is stated at the top of its `CHANGELOG.md` and wins.
- The bump is one commit on the `release/*` or `hotfix/*` branch and touches every place the version
  appears: `git grep -n "<previous version>"` lists them; historical entries keep their number.
- `CHANGELOG.md` follows *Keep a Changelog*: an `## Unreleased` section accumulates entries as
  features merge into `develop`; the release commit renames it to `## X.Y.Z — YYYY-MM-DD`.
- **Each release entry is short, concise and clear**: what changed and what the user must do about
  it, grouped (Added / Changed / Fixed / Security / Removed), one line per change, no narrative, no
  implementation detail — the PR and the commits hold those. A reader should know in ten seconds
  whether to upgrade. Release notes on the platform are that entry, verbatim.

## 6. Pull requests under GitFlow

| PR | Base | Reviewer focus | Merge |
|---|---|---|---|
| `feature/*`, `bugfix/*` | `develop` | correctness, tests, scope matches the task | merge commit, delete branch |
| `release/*` | `main` | gates green, version and changelog correct, nothing but release changes | merge commit, then tag |
| `hotfix/*` | `main` | minimal fix, test proving it, version bumped | merge commit, then tag |
| back-merge | `develop` | conflicts resolved toward `develop`'s version | merge commit |

PR description: what, why, verification (commands and results), risk, rollback, linked requirement
and task. ≤ 400 net lines; chain larger work. One human approval before anything reaches `main`.

## 7. CI/CD mapping

| Event | Pipeline | Typical target |
|---|---|---|
| PR to `develop` | build, lint, unit tests, security scan | none (checks only) |
| merge to `develop` | full test suite, build artifact tagged with the SHA | integration / dev environment |
| push to `release/*` | full suite + acceptance/e2e | staging / pre-production (release candidate) |
| tag `vX.Y.Z` on `main` | build immutable artifact tagged SHA + semver, publish | production (with the human gate from Article III) |
| `hotfix/*` | same as release, expedited | staging smoke → production |

Artifacts are built once and promoted; `latest` is never deployed. Rollback is redeploying the
previous tag.

## 8. Recovery

| Situation | Action |
|---|---|
| Release gate fails on `release/*` | fix on the release branch (or a `bugfix/*` from it), never on `develop`; re-run gates |
| Release must be abandoned | delete the release branch; nothing reached `main`; the bump commit is lost on purpose |
| Hotfix needed while a release is open | hotfix from `main`; back-merge into the release branch (§4.4) |
| `develop` missing commits from `main` | `git log develop..main` shows them; back-merge now |
| Feature accidentally merged to `main` | `git revert -m 1 <merge-sha>` on `main` via a hotfix PR; the feature stays on `develop` |
| Wrong tag pushed | do not move it: tag the corrected merge with the next patch version and note it in the changelog |
| Conflict on back-merge | resolve toward `develop`'s version and the union of changelog entries; commit; verify build |
| Interrupted finish (merged to `main`, no tag) | tag the merge commit now, then back-merge; the model is restartable at every step |

## 9. The `git-flow` CLI (optional)

`git flow` (AVH edition, `gitflow-avh`) scripts the model: `git flow init -d`, `feature|bugfix|release|hotfix|support start|finish|publish|track|delete`. `release finish` merges into `main` with `--no-ff`, creates the annotated tag, merges the tag (not the branch) into `develop`, deletes the branch; useful flags: `-F` fetch first, `-p` push, `-m "<msg>"` tag message, `-s`/`-u <key>` sign, `-k` keep branch, `-n` no tag, `-b` no back-merge, `-S` squash, `-T <name>` tag name. It refuses a second open release or hotfix ("Finish that one first"). Configuration lives in `git config gitflow.branch.master|develop` and `gitflow.prefix.feature|bugfix|release|hotfix|support|versiontag`. Its last release is 1.12.3 (2019): stable but slow-moving. The harness uses plain `git` plus platform PRs so every merge is reviewed and recorded; use the CLI when the user already relies on it, and never let it bypass a PR into `main` or `develop`.

## 10. Checklists for the agent

**Before opening a PR**
- branch from the right base (§2); current with it; one task per commit; Conventional Commit messages
- tests/lint/validators run and their output read; no secrets, state files or generated outputs staged
- PR base correct (§6); description complete; size ≤ 400 net lines

**Before merging a release or hotfix**
- version bumped everywhere `git grep` finds it; changelog entry short, concise, dated
- all deterministic gates green; behavioural or costly gates run or their skip recorded in `DECISIONS.md`
- user confirmation obtained (Article III: merge to `main`, tag, publish, deploy are critical)

**After merging a release or hotfix**
- tag on the `main` merge commit, pushed; release published with the changelog entry
- `develop` contains `main`; release/hotfix branch deleted locally and remotely; `git fetch --prune`
- `PROGRESS.md` and `DECISIONS.md` updated; runbook has the rollback command

## Sources

- V. Driessen, *A successful Git branching model* (2010) and its 2020 note of reflection — the
  original model, the `--no-ff` rationale, hotfix-into-release rule.
- `petervanderdoes/gitflow-avh` sources (`git-flow-release`, `git-flow-hotfix`, `git-flow-init`) —
  finish semantics, flags, one-open-branch rule, config keys.
- Atlassian, *Gitflow workflow* tutorial — branch roles and PR-based usage.
- *Keep a Changelog* and *Semantic Versioning* specifications — changelog shape and bump rules.
