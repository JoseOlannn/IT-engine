# Autoscaling lab — reference manifests, k6 scenarios, test procedure

Copy-and-adapt assets for proving an autoscaling policy with evidence (companion to
`kubernetes-autoscaling.md`, which explains the myths each test validates). Replace every
`<placeholder>`; never hard-code account IDs, registries or endpoints. Run on a non-production
cluster.

## Test target contract
Any HTTP service works if it exposes endpoints that let you choose the load profile. Minimum:

| Endpoint | Behaviour | Used by |
|---|---|---|
| `GET /cpu?seconds=<s>` | burns `<s>` seconds of CPU, then returns 200 | T1, T2, T4, T5 |
| `GET /work?cpu_ms=<n>&io_ms=<m>` | `n` ms CPU + `m` ms sleep (simulated I/O) | T6 |
| `GET /memory/allocate?mb=<n>` · `/memory/release` · `/memory/status` | grows / frees a ballast; status reports RSS | T3 |
| `GET /healthz` · `/livez` | readiness / liveness | probes |
| `GET /metrics` | Prometheus counter `http_requests_total` | KEDA RPS |

Cap the parameters server-side (max seconds, max MB per call) so a test cannot take the node down.
An env var such as `STARTUP_DELAY_SECONDS` lets you simulate slow-starting runtimes (T2 variant).

## Manifests

### Deployment — the HPA computes utilization against `requests`
```yaml
apiVersion: apps/v1
kind: Deployment
metadata: { name: <app>, namespace: <namespace>, labels: { app: <app> } }
spec:
  replicas: 2          # remove once an HPA owns the Deployment, or every `kubectl apply` resets it
  selector: { matchLabels: { app: <app> } }
  template:
    metadata: { labels: { app: <app> } }
    spec:
      topologySpreadConstraints:          # replicas on one node/AZ are not HA (myth 5)
        - { maxSkew: 1, topologyKey: topology.kubernetes.io/zone, whenUnsatisfiable: ScheduleAnyway,
            labelSelector: { matchLabels: { app: <app> } } }
        - { maxSkew: 1, topologyKey: kubernetes.io/hostname,      whenUnsatisfiable: ScheduleAnyway,
            labelSelector: { matchLabels: { app: <app> } } }
      containers:
        - name: <app>
          image: <registry>/<app>:<tag>
          ports: [ { name: http, containerPort: 8080 } ]
          resources:                       # no requests ⇒ HPA shows <unknown>
            requests: { cpu: 250m, memory: 128Mi }
            limits:   { cpu: 500m, memory: 256Mi }
          readinessProbe: { httpGet: { path: /healthz, port: http }, initialDelaySeconds: 2, periodSeconds: 5 }
          livenessProbe:  { httpGet: { path: /livez,   port: http }, initialDelaySeconds: 5, periodSeconds: 10 }
```

### PodDisruptionBudget — the HA the HPA does not give you
```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata: { name: <app>, namespace: <namespace> }
spec: { minAvailable: 1, selector: { matchLabels: { app: <app> } } }
```

### HPA on CPU — fast up, slow down
```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata: { name: <app>-cpu, namespace: <namespace> }
spec:
  scaleTargetRef: { apiVersion: apps/v1, kind: Deployment, name: <app> }
  minReplicas: 2                      # 1 is not HA
  maxReplicas: 10
  metrics:
    - type: Resource
      resource: { name: cpu, target: { type: Utilization, averageUtilization: 60 } }  # 60 % of 250m = 150m/pod
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 0
      policies:
        - { type: Percent, value: 100, periodSeconds: 30 }   # at most double…
        - { type: Pods,    value: 4,   periodSeconds: 30 }   # …or add 4 pods
      selectPolicy: Max
    scaleDown:
      stabilizationWindowSeconds: 300
      policies: [ { type: Pods, value: 1, periodSeconds: 60 } ]  # one pod per minute
```

### HPA on CPU + memory — exists to demonstrate myth 4
With several metrics the HPA follows the one asking for **more** replicas. Add to the `metrics` list
above (and apply instead of, never alongside, the CPU-only HPA):
```yaml
    - type: Resource
      resource: { name: memory, target: { type: Utilization, averageUtilization: 70 } }  # ~90Mi of 128Mi
```

### KEDA on requests per second — for I/O-bound services (myth 7)
Prerequisites: Prometheus scraping the app (ServiceMonitor below), KEDA installed, and **no other
HPA on the Deployment** (`kubectl delete hpa -n <namespace> --all`) — KEDA creates its own.
```yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata: { name: <app>-rps, namespace: <namespace> }
spec:
  scaleTargetRef: { name: <app> }
  minReplicaCount: 2
  maxReplicaCount: 10
  pollingInterval: 15
  cooldownPeriod: 120
  triggers:
    - type: prometheus
      metadata:
        serverAddress: http://<prometheus-service>.<monitoring-namespace>.svc:9090
        query: sum(rate(http_requests_total{namespace="<namespace>"}[1m]))
        threshold: "50"               # target RPS per replica — derive it from T1
```
```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: <app>
  namespace: <namespace>
  labels: { release: <prometheus-helm-release> }   # must match the Prometheus operator's selector
spec:
  selector: { matchLabels: { app: <app> } }
  endpoints: [ { port: http, path: /metrics, interval: 15s } ]
```

## k6 scenarios
All read `BASE_URL` (`k6 run -e BASE_URL=http://<host> <file>.js`). Shared body:
```javascript
import http from 'k6/http';
import { check, sleep } from 'k6';
const BASE = __ENV.BASE_URL || 'http://localhost:8080';
const PATH = '/cpu?seconds=0.2';   // per scenario, from the table
const PAUSE = 0.3;                 // per scenario, from the table
export const options = {           // per scenario, from the table (T1 shown)
  stages: [ { duration: '3m', target: 40 }, { duration: '4m', target: 40 }, { duration: '3m', target: 0 } ],
  thresholds: { http_req_failed: ['rate<0.01'], http_req_duration: ['p(95)<2000'] },
};
export default function () {
  const res = http.get(`${BASE}${PATH}`, { timeout: '20s' });
  check(res, { 'status 200': (r) => r.status === 200 });
  if (PAUSE) sleep(PAUSE);
}
```

| Scenario | `options.stages` | `PATH` · `PAUSE` | Thresholds | Proves |
|---|---|---|---|---|
| T1 ramp | 3m→40, 4m@40, 3m→0 | `/cpu?seconds=0.2` · 0.3 | `http_req_failed: rate<0.01`, `p(95)<2000` | HPA tracks gradual load; slow scale-down is `behavior`, not a bug |
| T2 spike | 1m@2, 10s→100, 3m@100, 30s→0 | `/cpu?seconds=0.3` · 0 | `rate<0.05`, `p(95)<3000` — **expected to fail** in the first 1–2 min | reaction takes 45 s–3 min (myth 1) |
| T4 sustained | 1m→20, 10m@20, 1m→0 | `/cpu?seconds=0.15` · 0.5 | — | stability vs flapping near the target (myth 6) |
| T6 I/O-bound | 1m→80, 5m@80, 30s→0 | `/work?cpu_ms=10&io_ms=800` · 0 | — | CPU stays low while latency explodes (myth 7) |

T3 (memory) needs only `curl`; T5 (low traffic) `hey -z 10m -q 1 -c 2 "$BASE_URL/cpu?seconds=0.05"`.
Quick check without k6: `hey -z 4m -c 30 "$BASE_URL/cpu?seconds=0.3"`.

## Procedure
Keep three observers open for every test:
```bash
kubectl get hpa -n <namespace> -w            # replicas and metric vs target
watch -n 5 kubectl top pods -n <namespace>   # real consumption per pod
kubectl get pods -n <namespace> -w           # pods born/ready/killed, with timing
```

| Test | Active scaler | Measure | Expected |
|---|---|---|---|
| T1 | HPA CPU | replicas vs time, errors | follows the ramp, errors ≈ 0; scale-down 1 pod/min after 5 min |
| T2 | HPA CPU | T0 spike start → first scale-up → new pods Ready; errors/p95 in minute 1 | Ready − T0 = 45 s–3 min, with p95/timeouts during the gap. Variant: startup delay 60 s multiplies the damage |
| T3 | HPA CPU+mem | allocate ×10 (`?mb=40`) → scale-up → release → RSS → wait 10 min | RSS stays above baseline, extra replicas never leave; allocating past the limit shows `OOMKilled` |
| T4 | HPA CPU, then without `behavior` | count replica changes during the plateau | 1–2 adjustments with `behavior`; more oscillation without it |
| T5 | HPA CPU | does the HPA ever act? | never — fixed replicas + PDB give the same result |
| T6 | HPA CPU, then KEDA RPS | CPU % during saturation; replicas | CPU 10–20 % and no scale-up; with KEDA replicas grow |

Reset between tests: restore the CPU-only HPA and `kubectl rollout restart deployment/<app> -n <namespace>`
(clears memory ballast). Never run two scalers on one Deployment.

## Findings record (attach to the task as evidence)
| Test | Date | Replicas start→peak | Time to 1st scale-up | Time to pods Ready | Error % | p95 | Myth confirmed? | Notes |
|---|---|---|---|---|---|---|---|---|
| T1 ramp | | | | | | | | |
| T2 spike | | | | | | | | startup delay: |
| T3 memory | | | | n/a | | | | RSS after release: ___ MiB |
| T4 sustained | | | changes: ___ | | | | | with / without `behavior` |
| T5 low traffic | | | expected: never | | | | | |
| T6 I/O-bound | | | | | | | | CPU % while saturated: ___ |
