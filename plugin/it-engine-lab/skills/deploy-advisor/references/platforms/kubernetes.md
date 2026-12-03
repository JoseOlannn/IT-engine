# Kubernetes — deployment reference

last-verified: 2026-10-25 · Sources: official documentation — page names in parentheses, full URLs in `SOURCES.md`. `[verify]` = not confirmed in official docs or preview — confirm before relying on it.

## Deployment primitives
- Deployment: strategy `RollingUpdate` or `Recreate`, one ReplicaSet per revision; `kubectl rollout status|history|undo|pause|resume|restart` (kubernetes.io kubectl_rollout_undo).
- Defaults `[verify]`: RollingUpdate, maxSurge 25%, maxUnavailable 25%, revisionHistoryLimit 10, progressDeadlineSeconds 600, minReadySeconds 0 (kubernetes.io Deployment concept page). PodDisruptionBudget exists; whether it bounds rolling updates is `[verify]`.
- Argo Rollouts: `Rollout` CRD replaces Deployment; `blueGreen` and `canary` (argo-rollouts.readthedocs.io features/bluegreen, features/canary).
- Flagger: operator that automates canary, A/B and blue/green on an existing Deployment (docs.flagger.app/usage/deployment-strategies).
- Argo CD / Flux apply manifests from Git; the release strategy comes from the objects above.

## Strategy support
| Option | Recreate | Rolling | Blue/green | Canary (traffic %) | A/B or header | Shadow | Automated analysis |
|---|---|---|---|---|---|---|---|
| Deployment | N | N | M (2 Deployments + Service selector) | M (replica ratio only; granularity `[verify]`) | M (Ingress/Gateway) | M | - |
| Argo Rollouts | - | N (canary without `steps`) | N (active/preview Service) | N (exact % needs a traffic router, else replica approximation) | N `setHeaderRoute` (Istio; Gateway API plugin) | N `setMirrorRoute` (Istio only) | N AnalysisRun |
| Flagger | - | - | A (no mesh needed) | A (needs L7 mesh/ingress) | A (Istio, App Mesh, NGINX, Contour, Gloo, Gateway API) | A "Blue/Green Mirroring" (Istio, Gateway API) | N metrics + webhooks |

## Traffic controls
- Gateway API `HTTPRoute.backendRefs[].weight`: share = weight / sum; unset = 1; 0 keeps the backend with no traffic (gateway-api.sigs.k8s.io traffic-splitting). HTTPRoute is Standard since v0.5.0, matches path, headers, query, method. Percentage mirroring (GEP-3171): per-implementation support `[verify]`.
- Argo Rollouts routers: ALB, Ambassador, APISIX, Google Cloud, Gateway API (plugin, maturity `[verify]`), Istio, Kong, NGINX, SMI, Traefik (features/traffic-management).
- Argo canary steps: `setWeight`, `pause` (timed or until promoted), `setCanaryScale`; maxSurge/maxUnavailable default 25%, both 0 is rejected.
- Flagger knobs: `interval`, `stepWeight(s)`, `maxWeight`, `threshold`, `iterations` (A/B, blue/green), `skipAnalysis` (emergencies). Canary routers: Istio, Linkerd, App Mesh (AWS ends App Mesh support 2026-09-30 `[verify]` — avoid for new work), NGINX, Skipper, Contour, Gloo, Traefik, Kuma, Gateway API, APISIX, Knative; session affinity only on Istio and Gateway API.

## Rollback
- Deployment: `kubectl rollout undo deployment/NAME [--to-revision=N]`; inspect with `kubectl rollout history deployment/NAME` (flag semantics `[verify]`).
- Argo Rollouts: `kubectl argo rollouts abort ROLLOUT` (previous ReplicaSet active again; `spec.template` still holds the new version, so revert the template for a full revert); `kubectl argo rollouts undo ROLLOUT [--to-revision N]`. Blue/green `postPromotionAnalysis` failure switches back automatically.
- With a traffic router the stable ReplicaSet stays at full scale, so abort is immediate; `dynamicStableScale: true` (v1.1+) saves cost but weakens instant rollback.
- Flagger: after `threshold` failed checks all traffic returns to primary and the canary scales to 0 (rollback time = interval x threshold).
- Argo CD: `argocd app rollback APPNAME [ID] [--prune] [--timeout]`; refused when automated sync is enabled (argo-cd.readthedocs.io auto_sync).
- Flux: no rollback verb found; `flux suspend kustomization NAME` stops new revisions, then revert in Git `[verify]`.

## Prerequisites and limits
- Argo Rollouts needs its controller and the kubectl plugin; exact-% canary needs a supported router.
- Flagger blue/green needs only Kubernetes; canary and A/B need an L7 mesh or ingress.
- Argo CD rollback requires turning automated sync off first (`argocd app set`, exact flag `[verify]`).
- Argo Rollouts blue/green `autoPromotionEnabled` defaults to true; set false for a manual gate.

## Cost notes
- Argo blue/green preview stack defaults to 100% of replicas (both versions full size); `previewReplicaCount` reduces it; `scaleDownDelaySeconds` 30; `autoPromotionSeconds` nil.
- Canary with a router keeps stable at full scale (pods temporarily double).
- Flagger promotion time = interval x (maxWeight / stepWeight).

## Commands that change production
`kubectl rollout undo|restart`, `kubectl set image`, `kubectl apply` (Deployment, HTTPRoute weights); `kubectl argo rollouts promote ROLLOUT [--full]` (`--full` skips analysis, pauses and steps), `abort|undo|retry|restart|set image|terminate`; `argocd app sync|rollback|set`; `flux reconcile|suspend|resume`; `helm upgrade|rollback`.
All of these ask for confirmation (critical-action policy, tested in `scripts/test-hooks.sh`).

## Verification
- `kubectl rollout status deployment/NAME`, `kubectl rollout history deployment/NAME`.
- Argo Rollouts plugin read verbs: `get`, `status`, `lint`, `dashboard`.
- `argocd app history APPNAME`, `argocd app diff APPNAME`.
