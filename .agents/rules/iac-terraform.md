---
trigger: glob
description: "Terraform and OpenTofu modular layout, remote state locking, and version pinning"
globs: "**/*.tf, **/*.tfvars, **/*.hcl"
---

# Terraform / OpenTofu rules

- Structure: `modules/<resource-group>/` (one responsibility each) + `environments/<env>/` that
  composes modules with variables. No monolithic `main.tf`; no copy-pasted environments.
- Remote state with locking (S3+DynamoDB, Azure Storage with lease, Terraform Cloud); state never
  in git; `backend` config per environment.
- Pin: `required_version`, provider versions (`~>` minor), module sources by tag/sha.
- Every variable has `description` and `type`; sensitive ones `sensitive = true`; outputs documented.
- Tags/labels on every taggable resource: `project`, `environment`, `owner`, `managed-by=terraform`.
- Least-privilege IAM: no `"*"` actions/resources without a justification comment and an ADR.
- Workflow: `fmt` → `validate` → `tflint` → `checkov`/`tfsec` → `plan -out=tfplan` (review it) →
  `apply tfplan` (asks). Never `-auto-approve` on destroy. Imports and state moves are ADR-worthy.
- Destructive plan lines (`-/+`, `-`) are listed explicitly before asking for confirmation.
- Prefer `create_before_destroy`, `prevent_destroy` on stateful resources (databases, buckets,
  key vaults), `ignore_changes` only with a comment.
