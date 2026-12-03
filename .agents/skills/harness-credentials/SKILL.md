---
name: harness-credentials
description: "Phase 4 procedure — inventory every external system the plan touches, request credentials out of band (never in chat), validate each connection read-only with the credential-checker sub-agent, and loop until all are green. User-invoked only."
---

# /harness-credentials — permissions, credentials and connections

> Harness root (templates, phase files, `routing.yaml`, guardrail documents): check `harness/` in the current workspace first; if absent (global plugin mode), read from `~/.gemini/config/plugins/it-engine-lab/harness/`. Project artifacts (`harness/state/`, `harness/specs/projects/`, `harness/feedback/LESSONS.md`) always live in the active project.


Target argument provided by the user (slug, or `recheck` for the active project). Phase guide:
`harness/protocol/phases/04-credentials.md`.

1. Build the inventory from `plan.md` and, when it exists, `deployment.md` §12 (deployment
   identities: OIDC roles, service principals, kube contexts) — cloud accounts, clusters, registries,
   databases, SaaS APIs, git remotes, package registries, VPN/bastions. Write `credentials.md` from
   `harness/specs/TEMPLATE-credentials.md`: purpose, minimum scope, provided-via (name only),
   owner, read-only check command, status.
2. Tell the user how to provide each credential out of band (SSO login commands, env var
   names, `.env` from `.env.example`, kubeconfig contexts). If a value is pasted in chat: do not
   repeat it, do not store it, ask for rotation, continue with the name only.
3. Dispatch `credential-checker` with the file. It returns a red/green table with exact failures
   and fixes.
4. Report red rows grouped by owner with the one-line fix each; mark dependent tasks `[!]` in
   `tasks.md`. Re-run `recheck` after the user applies fixes; repeat until all green.
5. Confirm there is no secret in the repo or state files (`git grep -nE
   "(AKIA[0-9A-Z]{12,}|BEGIN (RSA|OPENSSH|EC) PRIVATE|secret_?key|password=)"` limited to tracked
   files) and update `PROGRESS.md` (`gates.G4`).

Only read-only checks are ever run; a mutating command is a finding.
