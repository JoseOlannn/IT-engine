# Phase 4 — Permissions, credentials and connections

Goal: every external system the plan touches (directly or indirectly) is reachable with the right,
least-privileged credentials **before** development starts, so phase 5 never stalls on access.

## Steps

1. From `plan.md` and `deployment.md` §12 (deployment identities — copy them in), list every external dependency: cloud accounts, clusters, registries, databases,
   SaaS APIs (JIRA/Confluence/Trello, Datadog, Grafana, Splunk, Site24x7…), git remotes, package
   registries, VPN/bastions. Write `credentials.md` from `TEMPLATE-credentials.md`: one row per
   dependency with purpose, required scope/permission, how it will be provided (env var name,
   profile name, secret manager path, kubeconfig context), owner, and status.
2. Ask the user to provide the credentials **out of band**: set environment variables, run
   `aws sso login` / `az login` / `gcloud auth`, configure `~/.kube/config`, create a `.env` from
   `.env.example`. Never ask the user to paste secrets into the chat; if they do, do not repeat
   them, do not write them anywhere, and ask them to rotate the value.
3. Dispatch `credential-checker` with `credentials.md`. It validates each entry with read-only
   commands (`aws sts get-caller-identity`, `az account show`, `kubectl auth can-i`,
   `git ls-remote`, `psql -c 'select 1'`, an HTTP GET on a health endpoint…) and returns a table:
   name · check command · result · missing permission (if any) · fix.
4. For each red entry, report the exact failure and the fix the user must apply (role, policy,
   network path, MFA). Re-run the checker on the fixed entries. Repeat until all green.
5. Record validated scopes in `credentials.md` (status only, never values) and the decision
   to proceed in `PROGRESS.md`.

## Gate G4

- Every row in `credentials.md` is `green`, or explicitly `deferred` with the phase-5 tasks that
  depend on it marked blocked. Nothing in the repo or state files contains a secret value
  (`git grep -nE "(AKIA|BEGIN (RSA|OPENSSH) PRIVATE|secret_?key|password)"` returns nothing new).

## Permission matrix (what the checker may do)

Read-only verification only: identity calls, list/describe, `--dry-run`, `auth can-i`, `ls-remote`,
`select 1`. Any mutating call is a finding, not a test.
