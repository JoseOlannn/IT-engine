# IaC and containers reference

## Terraform layout
```
infra/
├── modules/
│   ├── vpc/        (main.tf, variables.tf, outputs.tf, README.md, examples/)
│   ├── eks/ | aks/
│   ├── rds/ | postgres-flexible/
│   ├── ecr/ | acr/
│   ├── iam/ | identity/
│   └── s3/ | storage/
├── environments/
│   ├── dev/        (main.tf composing modules, backend.tf, terraform.tfvars, versions.tf)
│   ├── qa/
│   └── prod/
└── global/         (org-level: accounts, DNS zones, shared registries)
```
- One resource group of responsibility per module; environments compose, never define resources
  directly except glue.
- `backend.tf` per environment (S3+DynamoDB / Azure Storage); `versions.tf` pins Terraform and
  providers; `.terraform.lock.hcl` committed.
- Workflow per change: `fmt` → `validate` → `tflint` → `checkov` → `plan -out=tfplan` (artifact in
  the PR) → review (destroy/replace lines called out) → `apply tfplan` (confirmed).
- Secrets: never in tfvars committed; use SSM/Secrets Manager/Key Vault data sources or
  variables injected by CI; mark outputs `sensitive`.
- Tagging module or `default_tags`; cost estimate with `infracost` when available.

## CloudFormation / CDK / Bicep
- Layered stacks (network → data → compute → app) with exports/SSM parameters; change sets
  reviewed; `cdk diff` before deploy; `what-if` for Bicep; retain policies on stateful resources.

## Dockerfile template (Python example)
```dockerfile
# syntax=docker/dockerfile:1.7
FROM python:3.12-slim AS build
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN pip install --no-cache-dir uv && uv sync --frozen --no-dev
COPY src/ ./src/

FROM python:3.12-slim
RUN useradd -r -u 10001 app
WORKDIR /app
COPY --from=build /app /app
USER app
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz')" || exit 1
CMD ["uvicorn", "pipeline.api:app", "--host", "0.0.0.0", "--port", "8000"]
```
Build for the target platform (`--platform linux/amd64|arm64`); tag with git SHA and semver;
scan (`trivy image`), lint (`hadolint`), keep `.dockerignore`.

## Registry and promotion
- One registry per org (ECR/ACR/GHCR); immutable tags; images promoted by digest; retention
  policy for untagged images; pull-through cache for public images where available.

## Kubernetes packaging
- Helm chart per service with `values-<env>.yaml`; `helm lint`, `helm template | kubeconform`;
  Kustomize overlays for environment deltas when Helm is overkill; both reviewed with
  `kubectl diff`/`--dry-run=server` before apply.
