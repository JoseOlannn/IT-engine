---
trigger: glob
description: "Kubernetes manifests, Helm charts, resource limits, probes, and securityContext"
globs: "**/k8s/**, **/kubernetes/**, **/manifests/**, **/helm/**, **/charts/**, **/kustomize/**, **/*.k8s.yaml"
---

# Kubernetes / Helm / Kustomize rules

- Every workload declares `resources.requests` and `limits` (CPU/memory), liveness and readiness
  probes, a non-root `securityContext` (`runAsNonRoot`, `readOnlyRootFilesystem` where possible,
  dropped capabilities), and labels (`app.kubernetes.io/name`, `version`, `component`, `part-of`).
- One namespace per app/environment; `NetworkPolicy` default-deny for anything production-like;
  `PodDisruptionBudget` for anything with ≥ 2 replicas; anti-affinity across zones for HA.
- Secrets come from an external store (External Secrets, Secrets Store CSI, sealed-secrets) —
  never plaintext `Secret` manifests in git.
- Images pinned by tag **and** digest; never `latest`; pull from the project registry.
- Autoscaling: HPA only with `requests` set and a `behavior` block (scale-down stabilization);
  memory-based HPA scales up but rarely down; use KEDA for RPS/queue-driven workloads; never two
  HPAs on one Deployment; HPA and VPA do not share a metric (see `role-sre` references).
- Workflow: `kubectl apply --dry-run=server` or `kubectl diff` → review → `apply` (asks);
  `helm lint` + `helm template` → review → `upgrade --install --atomic --timeout` (asks).
  Always print `kubectl config current-context` before a mutation; production contexts ask.
- Manifests numbered by apply order (`00-namespace.yaml`, `01-deployment.yaml`, …) or managed
  by Kustomize/Helm; ingress annotations documented; cleanup order documented (ingress first so
  cloud load balancers are released).
