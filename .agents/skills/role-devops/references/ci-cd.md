# CI/CD reference pipeline

A 10-stage pipeline proven on GitLab CI, generalized to any CI system.

## Stages and contents

| Stage | Contents | Blocking |
|---|---|---|
| pre-security | secret scan (gitleaks/TruffleHog), dependency vulnerability check (OWASP Dependency-Check, `pip-audit`, `npm audit`, `govulncheck`) | yes — no negotiation |
| build | compile/package, container image build (once), SBOM, push to registry with SHA tag | yes |
| test | unit + lint + format + type checks; drift checks (`makemigrations --check`, `terraform fmt -check`); coverage report artifact | yes |
| security-scan | SAST (semgrep/CodeQL), container scan (trivy), IaC scan (checkov/tfsec), license check | yes (critical/high) |
| deploy-dev | automatic on merge to main; `terraform plan` artifact for infra repos | — |
| deploy-qa / deploy-test | automatic or on tag; integration/contract tests run here | yes for promotion |
| security-validation | DAST (ZAP), smoke + auth checks against the deployed environment | yes for staging |
| deploy-staging | same artifact, production-like config; load test optional | — |
| production-gate | **manual approval** by a human (environment protection rule / `when: manual`) | yes |
| deploy-production | the release strategy from `deployment.md` (`deploy-advisor`); migrations before code | — |
| post-deployment | smoke tests, dashboards checked, release notes, notifications | — |

## Rules
- `[skip ci]` only for docs-only changes; never for code, config or IaC.
- Pin action/job images by version/sha; cache deps; artifacts for coverage, scan reports and plans.
- Secrets: CI secret store with environment scoping; OIDC federation to clouds (`aws-actions/
  configure-aws-credentials` with role, `azure/login` with federated credentials); mask outputs.
- One artifact per commit, promoted by digest across environments.
- Pipeline duration tracked; > 15 min for the test stage is a tech-debt item.

## GitHub Actions skeleton
```yaml
name: ci
on: { pull_request: {}, push: { branches: [main], tags: ['v*'] } }
permissions: { contents: read, id-token: write, packages: write }
jobs:
  pre-security: { runs-on: ubuntu-latest, steps: [ {uses: actions/checkout@v4}, {uses: gitleaks/gitleaks-action@v2} ] }
  build:   { needs: pre-security, ... }   # build image once, push by sha
  test:    { needs: pre-security, ... }
  scan:    { needs: build, ... }          # trivy image + checkov
  deploy-dev: { needs: [test, scan], if: github.ref == 'refs/heads/main', environment: dev, ... }
  deploy-prod: { needs: deploy-staging, environment: production }   # environment has required reviewers
```

## GitOps (Kubernetes)
- Desired state in a config repo (per environment folder/branch); Argo CD/Flux syncs; CI only
  updates image tags via PR; drift visible in the GitOps UI; promotion = PR between env folders.

## Rollback
- Application: redeploy previous tag/digest (pipeline job `rollback` with the tag as input).
- Infrastructure: `terraform apply` of the previous tagged state (plan reviewed) or stack rollback.
- Data: migrations are backward compatible, so rolling the app back is safe within the expand window.
