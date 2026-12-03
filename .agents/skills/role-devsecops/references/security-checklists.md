# Security checklists by surface

Severity rubric: **critical** = exploitable now with high impact (RCE, credential exposure, public
data store, admin wildcard) · **high** = exploitable with preconditions or high impact on
confidentiality/integrity · **medium** = weakness that needs chaining or has limited impact ·
**low** = hygiene. Critical/high block the gate.

## Recurring bypass patterns (check first)
Controls declared done while a neighbouring grant still bypasses them. Seen in real reviews.
- Broad managed policy next to scoped ones: diff every role's managed-policy attachments against
  its scoped policies (e.g. `ReadOnlyAccess` on a staging apply role reads prod state and logs).
  Prefer `ViewOnlyAccess` plus an explicit data-plane `Deny`.
- Human gate only in workflow code: an approval job or approver variable gates nothing if the
  cloud OIDC trust accepts any job on the branch. The trust condition (`sub`, `job_workflow_ref`,
  `environment`) must carry the gate. Private repos on GitHub Free have no environment reviewers
  or branch protection.
- Shared execution role: app and migration/admin task definitions on one execution role let the
  app read the admin/master secret. One role per task family.

## Application
- Input validation at boundaries; parameterized queries; output encoding; file path and command
  construction never from raw input; deserialization of untrusted data avoided.
- AuthN via OIDC/bearer with expiry; AuthZ enforced server-side per resource; CSRF for cookie
  sessions; rate limiting on auth and public endpoints.
- Secrets from env/secret store; no PII/secrets in logs; error messages generic to clients.
- Dependencies: audited, pinned, licenses acceptable; no abandoned packages on critical paths.
- Security headers (CSP, HSTS), TLS everywhere, CORS explicit.

## Container
- Non-root user, read-only root FS, no privileged, capabilities dropped, no Docker socket mount.
- Base image pinned (digest for prod), minimal (slim/distroless), rebuilt on base CVE fixes.
- No secrets in layers/ENV; `.dockerignore`; image scanned (trivy) and signed where possible.

## Kubernetes
- Namespaces per app/env; RBAC least privilege (no cluster-admin for workloads); service
  accounts dedicated with `automountServiceAccountToken: false` unless needed.
- Pod security standards (restricted) via admission (PSA/Kyverno/Gatekeeper); NetworkPolicy
  default-deny; resource limits; image pull from allowed registries only.
- Secrets from external stores (ESO/CSI); etcd encryption at rest; audit logging on.
- Ingress TLS, WAF in front; no NodePort to the internet; control plane private where possible.

## Infrastructure as code
- No `0.0.0.0/0` ingress except LB 80/443; no public buckets/blobs; encryption at rest enabled;
  logging/versioning on storage; IAM without `*` unless justified; `prevent_destroy` on stateful.
- State encrypted and access-controlled; plans reviewed for destroy/replace; `checkov`/`tfsec`
  clean of critical/high.

## Cloud account
- MFA on humans, no root/global-admin daily use, break-glass documented; CloudTrail/Activity
  logs centralized and immutable; GuardDuty/Defender on; budgets/alerts; SCP/Policy guardrails
  (deny region, deny public, require tags).

## CI/CD
- OIDC federation, no static cloud keys; scoped tokens; protected branches and environments;
  pinned actions/images; artifacts scanned; secrets masked; no `curl | sh`.

## Data
- Classification (public/internal/confidential/PII); encryption at rest/in transit; backups
  encrypted and tested; retention and deletion procedures; access logged; masking in non-prod.

## Negative tests (prove controls work)
- Denied IAM action returns AccessDenied; NetworkPolicy blocks the cross-namespace call; public
  bucket creation is denied by policy; a planted test secret is caught by the pre-commit/CI scan.
