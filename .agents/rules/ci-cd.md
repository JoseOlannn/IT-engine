---
trigger: glob
description: "CI/CD pipeline stages, secret scanning, security gates, and deployment order"
globs: "**/github/workflows/**, **/.gitlab-ci.yml, **/Jenkinsfile, **/azure-pipelines*.yml, **/bitbucket-pipelines.yml, **/.circleci/**"
---

# CI/CD pipeline rules

- Stage order (reference pipeline): `pre-security` (secret scan: gitleaks/trufflehog, dependency
  check) → `build` → `test` (unit + lint + type + `makemigrations --check` style drift checks) →
  `security-scan` (SAST, container/IaC scan) → `deploy-dev` → `deploy-qa`/`staging` →
  `security-validation` (DAST/smoke) → `production-gate` (**manual approval**) →
  `deploy-production` → `post-deployment` (smoke, dashboards, notify).
- `pre-security` and `security-scan` are blocking; `[skip ci]` only for docs-only changes.
- Secrets from the CI provider's secret store or OIDC federation (no long-lived cloud keys);
  least-privilege per job; no `echo $SECRET`, mask outputs.
- Pin action/image versions (sha or exact tag); cache dependencies; fail fast; artifacts for
  coverage, scan reports and `terraform plan` output attached to the PR.
- Deployments are idempotent and reversible: tag-based, with a documented rollback job.
- The harness never approves a `production-gate` or triggers production deployments without the
  user's explicit confirmation (`gh workflow run` asks).
