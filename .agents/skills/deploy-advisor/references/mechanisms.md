# Delivery mechanism — how the artifact reaches the platform

| Mechanism | How it works | Fits | Avoid when |
|---|---|---|---|
| **CI push** | the pipeline builds once and deploys with platform credentials (OIDC) | most projects; one or few services | many clusters/environments drifting; strict audit of desired state |
| **GitOps pull** (Argo CD, Flux) | desired state lives in a config repo; an agent in the cluster syncs it; CI only opens a PR that bumps the image tag | Kubernetes with several services/environments; audit and drift detection; high/critical | no Kubernetes; a team that will not maintain a config repo |
| **Immutable images** (Packer/AMI, golden VM images) | bake a new machine image per release; replace instances (rolling or blue/green) | VMs at scale, compliance hardening, fast scale-out | small fleets where config management is simpler |
| **Config management in place** (Ansible) | update packages/files on existing hosts, a few at a time (`serial`) | on-prem, legacy, pets you cannot replace | anything you can make immutable |
| **Platform git integration** (Vercel, Netlify, App Service, Render, Heroku) | push to a branch → the platform builds and deploys; previews per PR | PaaS, low/medium criticality, small teams | when you need the same artifact promoted across environments under your control |
| **Store / registry release** | publish to app stores, package registries, Helm repos; users pull | mobile, desktop, libraries, charts | — |
| **Break-glass manual** | documented runbook steps, audited | emergencies only | as a normal path |

## Rules that apply to every mechanism

- **Build once, promote by digest**: the artifact that passed staging is the one that reaches
  production; environments differ only by configuration.
- **Credentials**: OIDC federation from CI to the cloud, least privilege per environment, no long-lived
  keys in CI variables (`credentials.md` lists names, never values).
- **Production gate**: manual approval from criticality high (F9 makes it mandatory under compliance).
- **Evidence**: every deploy leaves a run URL or command output in the audit log; the runbook is built
  from what actually ran.
- **Drift**: GitOps shows it; with CI push, run a scheduled `plan`/diff and alert on differences.
- Pipeline stages and security gates: `role-devops/references/ci-cd.md`.
