# Platform selection — where each component runs

Choose the platform per component, together with the mechanism and the release strategy (a platform that
cannot split traffic limits the strategy — F5). Commands, limits and strategy support per family live in
the family files; facts marked `[verify]` are confirmed with official docs at planning time.

## Options

| Option | Best when | Avoid when | Ops burden | Cost shape |
|---|---|---|---|---|
| Serverless functions (Lambda, Azure Functions, Cloud Functions/Run functions) | event-driven, bursty, short tasks, small ops team | long-running, steady high throughput, strict cold-start limits | very low | per invocation; cheap at low volume, pricey at constant load |
| Managed containers without Kubernetes (ECS/Fargate, App Runner, Azure Container Apps, App Service, Cloud Run) | a few services, steady traffic, small team | you need the Kubernetes ecosystem (operators, mesh, custom schedulers) | low | per vCPU/GB-hour or per request |
| Kubernetes managed (EKS, AKS, GKE, OpenShift) | many services, autoscaling needs, platform team, portability, fine rollout control | ≤ 3 services and no platform team | medium–high | control plane + nodes always on |
| Kubernetes lightweight (k3s, MicroK8s, kind) | labs, edge, single-node on-prem, learning | production multi-tenant | medium | hardware you own |
| PaaS (Heroku, Render, Fly.io, Railway, DigitalOcean App Platform) | small teams, fast time to value, low/medium criticality | strict compliance, network control, very high scale | very low | per instance/plan |
| Edge / static (Vercel, Netlify, Cloudflare Pages/Workers, S3+CloudFront, Static Web Apps, Firebase Hosting) | frontends, SPAs, static sites, edge functions | heavy stateful back-ends | very low | per request/bandwidth, generous free tiers `[verify]` |
| VMs (EC2, Azure VM, Compute Engine, on-prem: VMware/Proxmox/bare metal) with systemd, Nomad or Kamal | legacy, licensing, a single stateful app, data residency on-prem | you need fine-grained rollouts and elastic scaling without tooling | medium | per instance-hour; cheaper with reservations |
| App stores and channels (Google Play, App Store, desktop channels, package registries) | mobile, desktop, libraries | — | low | store fees `[verify]` |

## Rules of thumb

- Kubernetes when the spec needs ≥ 2 of {many services, autoscaling, rollout control, multi-team
  platform} — or the organization already runs it well ("boring wins"). Otherwise managed containers,
  serverless or PaaS.
- Prefer the platform the team already operates when scores are close; a second platform needs an ADR.
- Autoscaling realities (HPA latency, memory scaling, KEDA): `role-sre/references/kubernetes-autoscaling.md`.
- Data stores, languages, IaC tool, CI tool and observability stay with `stack-advisor`, chosen
  consistently with the platform picked here.

## Family files

| File | Covers |
|---|---|
| `kubernetes.md` | Deployments, Argo Rollouts, Flagger, Gateway API, Argo CD / Flux — any distribution |
| `aws.md` | EC2/ASG, ECS/Fargate, Lambda, App Runner, Elastic Beanstalk, Amplify, CloudFront, ALB, Route 53 |
| `azure.md` | App Service, Container Apps, Functions, VMSS, Static Web Apps, Front Door / Traffic Manager |
| `gcp.md` | Cloud Run, App Engine, Cloud Functions, MIGs, Cloud Deploy, Firebase Hosting |
| `paas-edge.md` | Vercel, Netlify, Cloudflare, Heroku, Render, Fly.io, Railway, DigitalOcean App Platform |
| `vms-onprem.md` | systemd + Ansible, Nomad, Kamal, HAProxy/Nginx/Traefik switching; app-store staged rollouts |
