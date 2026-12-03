# Permissions matrix

Base mode: `acceptEdits` (file edits inside the project proceed; commands follow the rules below).
Hooks add context-aware decisions that static rules cannot express (production contexts, flags,
compound commands, inline secrets). Deny > ask > allow, across all settings scopes.

| Action class | Examples | Decision | Enforced by |
|---|---|---|---|
| Read project files | `Read`, `Grep`, `Glob` | allow | settings |
| Evaluator writes | the `evaluator` sub-agent writing anywhere but `acceptance/` or `harness/state/eval/` at the project root — Write tool, in-place editors, redirections, `tee`, `cp`/`mv`/`rm`, repository mutations | deny | `protect-files.sh` and `guard-critical.sh` (read `agent_type`); not a sandbox — phase 6 checks `git status` after each evaluation |
| Read secret material | `.env`, `*.pem`, `*.key`, tfstate, kubeconfig, `~/.aws/credentials`, `cat .env` | deny | settings deny rules + `guard-critical.sh` |
| Edit project source/docs | `Edit`, `Write` in the working directory | allow (acceptEdits) | settings |
| Edit secrets, lockfiles, state, VCS internals | `.env`, `package-lock.json`, `terraform.tfstate`, `.git/*` | deny | settings + `protect-files.sh` |
| Edit harness governance | `CONSTITUTION.md`, `.agents/hooks.json`, hooks, `critical-actions.txt` | ask | `protect-files.sh` |
| Read-only CLI inspection | `git status/diff/log`, `kubectl get/describe/logs`, `aws * describe-*`, `terraform plan/validate`, `helm template` | allow | settings allow rules |
| Local build/test/lint | `pytest`, `npm test`, `go test`, `ruff`, `terraform fmt`, `hadolint` | allow | settings |
| Git mutations shared with others | `git push`, `rebase`, `reset --hard`, `merge`, PR merge, release | ask | settings + hook |
| Force-push to protected branches | `git push --force origin main` | deny | settings + hook |
| IaC mutation | `terraform apply/destroy/import/state`, CloudFormation deploy, Pulumi up, CDK deploy | ask (destroy `-auto-approve`: deny) | settings + hook |
| Cluster mutation | `kubectl apply/delete/scale/rollout/exec`, `helm install/upgrade/uninstall` | ask; prod context always ask; system namespaces deny | settings + hook |
| Cloud resource mutation | `aws ec2/rds/eks/iam/s3 …` create/delete/modify, `az … create/delete`, `gcloud … delete` | ask; account/org level deny | settings + hook |
| Database sessions | `psql`, `mysql`, `mongosh`, `redis-cli`, destructive SQL | ask; `DROP DATABASE` deny | settings + hook |
| Host operations | `sudo`, `systemctl`, package managers, firewall, cron, users | ask; power/format deny | settings + hook |
| Network egress | `curl`, `wget`, `ssh`, `scp` | ask; `curl | sh` ask | settings + hook |
| Web research | `WebSearch`, `WebFetch` on official docs domains | allow; other domains ask | settings |
| Spending money | anything that creates billable resources, buys domains, publishes packages | ask, with cost stated | hook reasons + Constitution Art. III |

## Modes you may switch to

| Mode | When |
|---|---|
| `plan` | exploration and framing (phases 1–3) when the codebase is unfamiliar |
| `acceptEdits` (default) | phases 5–7 |
| `auto` | long unattended runs on low/medium criticality work; the critical-action hooks still apply (v2.1.283+) |
| `dontAsk` | batch `claude -p` runs where any prompt must fail closed |
| `bypassPermissions` | never for this harness |

## Adding a rule

1. Prefer a permission rule when the command prefix is enough (`Bash(tool subcommand *)`).
2. Use `critical-actions.txt` when flags, targets or context matter.
3. Test with `scripts/test-hooks.sh`; keep the matrix above in sync.
