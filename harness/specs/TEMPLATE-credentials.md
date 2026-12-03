# Credentials and connections — <project name>

Slug: `<slug>` · Phase 4 · **This file never contains secret values** — only names, scopes,
how the value is provided, and the validation status.

| # | System | Purpose in this project | Minimum scope / permission | Provided via (name only) | Owner | Check command (read-only) | Status | Notes / fix |
|---|---|---|---|---|---|---|---|---|
| 1 | AWS account 123456789012 | create ECR, IAM role for ALB controller | `ecr:*` on repo, `iam:CreateRole` scoped to tag | `AWS_PROFILE=dev-admin` (SSO) | user | `aws sts get-caller-identity --profile dev-admin` | red / green / deferred | |
| 2 | EKS cluster `dev-eks` | deploy app | namespace admin on `app-dev` | kubeconfig context `dev-eks` | user | `kubectl --context dev-eks auth can-i create deployments -n app-dev` | | |
| 3 | GitHub repo `org/app` | push branches, open PRs | write + PR | `gh auth` | user | `gh auth status && git ls-remote --heads origin` | | |
| 4 | PostgreSQL `app-dev` | run migrations | migrate role | `DATABASE_URL` in `.env` | user | `psql "$DATABASE_URL" -c 'select 1'` | | |
| 5 | JIRA project `APP` | create/transition issues | project write | `JIRA_API_TOKEN` (env) | user | `curl -s -o /dev/null -w '%{http_code}' -u "$JIRA_USER:$JIRA_API_TOKEN" "$JIRA_URL/rest/api/3/myself"` | | |

## Validation log

| Date | Entry # | Result | Evidence (command exit / message, no secrets) |
|---|---|---|---|

## Rules

- Values live in env vars, SSO sessions, secret managers or tool credential stores. Never in this
  file, in chat, in commits or in state files.
- Each check is read-only. A mutating call is never used as a test.
- A red entry blocks only the tasks that depend on it (mark them `[!]` in `tasks.md`).
- If a secret was exposed in chat by mistake, ask for rotation and record the rotation here.
