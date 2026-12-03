# Kubernetes autoscaling — myths and realities

Field-tested guidance from an EKS autoscaling lab (Terraform, k6, KEDA). Validate any policy with
the test plan below before trusting it in production; ready-to-adapt manifests, k6 scenarios and the
step-by-step procedure are in `autoscaling-lab.md`.

## How the HPA decides (3 steps)
1. Reads metrics (Metrics Server for CPU/memory; custom/external metrics via adapters/KEDA).
2. `desiredReplicas = ceil(currentReplicas × currentMetric / targetMetric)` per metric; takes the
   max across metrics; ignores pods without `requests` or not ready.
3. Applies `behavior` (stabilization windows, scale policies) and min/max bounds.

## Ten myths → realities

| Myth | Reality | Design consequence |
|---|---|---|
| 1. "HPA reacts instantly to spikes" | metrics scrape (15–60 s) + sync period (15 s) + pod start (image pull, readiness) ⇒ 45 s–3 min | pre-scale for known events; keep headroom (`minReplicas` ≥ 2); fast readiness probes; small images |
| 2. "HPA lowers the bill automatically" | pods scale, nodes do not — without Cluster Autoscaler/Karpenter pods stay `Pending`; nodes bill per hour anyway | pair HPA with node autoscaling; right-size `requests`; measure cost before/after |
| 3. "Every workload needs HPA" | steady low-traffic services never cross the threshold; HPA is dead config | HPA only where load varies; otherwise fixed replicas + PDB |
| 4. "Memory scaling works like CPU" | memory rarely returns to the runtime, so scale-down never triggers ⇒ ghost replicas | scale on memory only for leak-prone or batch workloads; prefer CPU/RPS; set `behavior.scaleDown` |
| 5. "More replicas = high availability" | replicas on one node/AZ die together; no PDB ⇒ drains kill them all | anti-affinity across zones, PDB, readiness probes, multi-AZ nodes |
| 6. "Set it once and forget it" | without `behavior`, near-threshold load flaps (up/down every few minutes) | `scaleDown.stabilizationWindowSeconds: 300`, policies limiting % per minute; revisit after load profile changes |
| 7. "CPU 50 % is the universal target" | I/O-bound services saturate with low CPU; the right metric is RPS/queue depth/latency | KEDA ScaledObject on Prometheus RPS, queue length; target from load tests |
| 8. "HPA and VPA coexist happily" | both acting on CPU/memory fight each other | VPA in recommendation mode, or split metrics (HPA on custom, VPA on resources) |
| 9. "HPA protects from any load incident" | thundering herds, slow dependencies, DB connection limits are not solved by replicas | rate limiting, circuit breakers, caches, connection pools, capacity limits upstream |
| 10. "With HPA, no capacity planning" | `maxReplicas`, node pools, quotas and dependencies still bound the system | plan capacity from load tests; know the limits; set budgets |

## Reference policy
```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
spec:
  minReplicas: 2
  maxReplicas: 10
  metrics:
    - type: Resource
      resource: { name: cpu, target: { type: Utilization, averageUtilization: 60 } }
  behavior:
    scaleUp:   { stabilizationWindowSeconds: 0,   policies: [ { type: Percent, value: 100, periodSeconds: 60 } ] }
    scaleDown: { stabilizationWindowSeconds: 300, policies: [ { type: Percent, value: 25,  periodSeconds: 60 } ] }
```
Requires `resources.requests` on the Deployment, Metrics Server installed, readiness probes, and a
PDB. One HPA per Deployment (KEDA creates its own — delete the manual one first).

## Test plan (run on a non-production cluster)
| Test | Tool | Validates |
|---|---|---|
| T1 gradual ramp | `k6` ramp 0→N VUs over 5 min | scale-up tracks load |
| T2 vertical spike | `hey -z 2m -c 200` | reaction latency (expect 45 s–3 min) |
| T3 memory scaling | inflate memory endpoint, then release | no scale-down on memory |
| T4 sustained near threshold | `k6` constant at ~target | flapping without `behavior` |
| T5 low constant traffic | `k6` 2 VUs 10 min | HPA never acts |
| T6 I/O-bound | `k6` against a sleeping endpoint | CPU stays low; RPS/KEDA needed |
Observe with `kubectl get hpa -w`, `kubectl top pods`, `kubectl get events -w`; record replicas vs. time.
Full procedure, expected results and the findings table: `autoscaling-lab.md`.

## Node scaling
Cluster Autoscaler (reacts to Pending pods; minutes) or Karpenter (provisions right-sized nodes
faster; consolidation). Set node pool limits, taints for workloads, and PDBs so consolidation
does not evict critical pods.

## Troubleshooting quick table
| Symptom | Likely cause | Check |
|---|---|---|
| `<unknown>/60%` | no Metrics Server, or no `requests`, or pods not ready | `kubectl top pods`, Deployment spec |
| scales but pods Pending | no node capacity | `kubectl describe pod`, node autoscaler logs |
| replicas never decrease | memory metric, or scaleDown window | metrics in HPA status, `behavior` |
| flapping | no stabilization window | `kubectl describe hpa` events |
| ImagePullBackOff after scale | wrong arch/tag, registry auth | `kubectl describe pod`, build `--platform` |
`kubectl describe hpa <name>` explains what it decided and why (Events + Conditions).

## Cleanup order (demo clusters)
Ingress first (releases the cloud LB) → namespace → optional components (KEDA, Prometheus) →
controllers → `terraform destroy` → verify no orphan load balancers/target groups in the console.
