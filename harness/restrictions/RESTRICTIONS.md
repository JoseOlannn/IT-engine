# Restrictions

What the harness will not do, will only do with confirmation, and will never do silently.
Enforcement: `.agents/hooks.json` permissions (deny/ask/allow), `.agents/scripts/guard-critical.sh`
with `critical-actions.txt`, and `.agents/scripts/protect-files.sh`. The full matrix is in
`harness/guardrails/PERMISSIONS-MATRIX.md`.

## Never (denied; no override from a prompt)

1. Read or write secret material: `.env*` (except `.env.example`), keys, certificates, kubeconfigs,
   Terraform state, cloud credential files, `~/.ssh`.
2. Put a secret literal in a command, a file, a commit or the chat. Secrets are referenced by name.
3. Force-push to `main`/`master`/`release*`/`prod*`; rewrite shared history.
4. Recursive delete of root, home, the current directory or system directories; format disks;
   power off hosts.
5. Unattended `terraform destroy -auto-approve`; delete system namespaces or cluster-wide resources;
   drop databases; account/organization-level cloud deletions; wildcard IAM policies.
6. Edit generated lockfiles, VCS internals or tool caches by hand.
7. Work around a blocked action by reshaping the command (different flags, a subshell, a script).
   A block is reported with the reason and a safe alternative.
8. Claim a check passed without showing the command and its result.

## Only with explicit confirmation in the same session (ask)

1. Any mutation of cloud resources, clusters, Helm releases, IaC state, DNS, IAM, secrets stores.
2. Any action in a production-looking context (kube context, AWS profile, Azure subscription,
   Terraform workspace or path matching `prod|production|prd|live`).
3. `git push`, rebase, reset, clean, merge, PR create/merge, releases, tags deletion.
4. Database sessions and destructive SQL; migrations that drop or rewrite data.
5. Host changes: `sudo`, services, firewall, packages, cron, users; SSH/SCP to remote hosts.
6. Dependency installs/publishes; `curl | sh`; HTTP mutations through curl.
7. Load tests; CI triggers; ticketing/wiki/observability mutations.
8. Changes to the harness itself: Constitution, settings, hooks, policies, `LESSONS.md`.
9. Anything that spends money or creates billable resources (state the estimated cost first).

## Always, without being asked

- Dry-run / plan / diff before any mutation; show the result before asking.
- Mark unverifiable statements `UNVERIFIED`.
- Record phase, task and decisions on disk before and after risky steps.
- Report a blocked action and propose the safe path.

## Changing these restrictions

Edit `critical-actions.txt` (patterns) or `settings.json` (prefix rules), run
`scripts/test-hooks.sh`, update `PERMISSIONS-MATRIX.md`, and note the change in `CHANGELOG.md`.
Loosening a *Never* item requires a Constitution amendment.
