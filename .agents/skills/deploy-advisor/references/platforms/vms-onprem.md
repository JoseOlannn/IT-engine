# VMs and on-prem — deployment reference

last-verified: 2026-10-25 · Sources: official documentation — page names in parentheses, full URLs in `SOURCES.md`. `[verify]` = not confirmed in official docs or preview — confirm before relying on it.

## Deployment primitives
- Ansible `serial` batches; Nomad `update` block + deployments; Kamal (Docker + kamal-proxy); HAProxy, Nginx, Traefik weights.
- App-store staged rollouts (Google Play, App Store) and feature flags (OpenFeature with flagd or Unleash) for clients that cannot be redeployed.

## Strategy support
| Option | Recreate | Rolling | Blue/green | Canary (traffic %) | A/B or header | Shadow | Automated analysis |
|---|---|---|---|---|---|---|---|
| Ansible | M | N `serial` | M | `serial: [1, "20%", "100%"]` batches | - | - | M (`max_fail_percentage` `[verify]`) |
| Nomad | - | N `max_parallel` | N (canary = group count) | N `canary = N` | - | - | N health checks + `auto_revert` |
| Kamal | - | N per host | - | - | - | - | N `/up` health gate |
| HAProxy | - | - | M | N server weights | ACL `[verify]` | - | - |
| Nginx OSS | - | - | M | `weight=` on upstream server | - | - | - (active checks Plus-only) |
| Traefik | - | - | M | N `weighted` service | - | N `mirroring` (percent) | - |
| Google Play | - | - | - | N `userFraction`, manual steps | - | - | - |
| App Store | - | - | - | N fixed 7-day phased release | - | - | - |

## Traffic controls
- Ansible `serial`: number, percent or list (`[1, 5, "20%"]`); a percent yields at least 1 host; each batch runs the whole play (docs.ansible.com playbooks_strategies). `strategy: linear` default.
- Nomad `update` defaults: `max_parallel` 1, `health_check` "checks", `min_healthy_time` 10s, `healthy_deadline` 5m, `progress_deadline` 10m, `auto_revert` false, `auto_promote` false, `canary` 0 (developer.hashicorp.com nomad update).
- Kamal: new container routed after `GET /up` returns 200 on port 80, then old stopped (kamal-deploy.org commands/deploy).
- HAProxy runtime API: `set weight BACKEND/SERVER VALUE` (percent form such as `50%`); percent base and persistence across reload `[verify]`.
- Nginx upstream `server ... weight=N` (default 1), `max_fails` 1, `fail_timeout` 10s, `down`, `backup`; `slow_start` and active health checks are NGINX Plus only (nginx.org upstream module).
- Traefik `weighted` service; `mirroring` service with `percent` per mirror (default 0; body buffered unless `mirrorBody` false); OSS vs Hub availability `[verify]`.
- Google Play: Manage rollout, Update rollout (percentage never rises automatically), Halt/Resume. API `edits.tracks` status `draft|inProgress|halted|completed`; `userFraction` 0-1 exclusive, only for `inProgress`/`halted` (support.google.com/googleplay answer 6346149; developers.google.com/android-publisher).
- App Store phased release: day 1 1%, 2 2%, 3 5%, 4 10%, 5 20%, 6 50%, 7 100%; only users with automatic updates on; pause up to 30 total days; "Release to All Users" skips the rest (developer.apple.com release-a-version-update-in-phases).
- OpenFeature: evaluation never throws, returns the default on error. Spec v0.9.0 changed fractional bucketing (users may move between variants: matters for A/B); SDK compliance still in progress and flagd hashing consistency across languages is open (openfeature.dev mid-2026 update). flagd: sidecar/in-process engine, `fractional` operation for progressive rollouts, no UI or persistence; CNCF status `[verify]`. Operator v0.9+ needs Kubernetes 1.29+. Unleash providers: Node.js, PHP, Python, Ruby, Rust, Swift, Android (docs.getunleash.io/sdks/openfeature).

## Rollback
- Nomad: `nomad job history JOB`, `nomad job revert [-detach] [-verbose] JOB VERSION|TAG`; `auto_revert = true` reverts a failed deployment.
- Kamal: `kamal rollback [VERSION]` restarts the previous container from the server (no registry pull); the target must still exist (`kamal app containers -q`); old containers pruned after 3 days on `kamal deploy`.
- Ansible: no native rollback; re-run the playbook with the previous artifact version (inference). Load balancers: restore old weights or re-enable the old server.
- Google Play: no rollback of installed users; fix with a new, higher version. Halting a 100% release is supported on non-internal tracks (not the first release of a track) (answer 16285429).
- App Store: no rollback of installed builds; submit a new version (inference).

## Prerequisites and limits
- Nomad canary needs service checks (`health_check = "checks"`). Kamal needs the app to answer `/up` with 200.
- Nginx OSS cannot ramp weights gradually and has no active health checks.
- Play: countries cannot be removed once a rollout starts. App Store: managing phased release needs Account Holder, Admin or App Manager.

## Cost notes
- Nomad canary and blue/green run extra allocations until promotion; blue/green doubles them. Store rollouts need no infrastructure but are slow to reverse.

## Commands that change production
`ansible-playbook <deploy.yml>`; `nomad job run|stop|revert|promote [-group G] JOB`, `nomad deployment fail|promote`; `kamal deploy|rollback|proxy reboot`; HAProxy `set weight` / `set server ... state`; `nginx -s reload`; Traefik weight edits; Play Update/Halt rollout (`edits.tracks.update`); App Store Release to All Users, Pause (API PATCH `appStoreVersionPhasedReleases`); flagd file/CRD or Unleash toggle changes. The harness critical-action hook asks for confirmation on the covered Bash verbs.
`nginx -s reload` asks (critical-action policy); `systemctl` asks through the permission rules; `kamal proxy reboot` is blocked by the host-reboot rule — run it yourself. Not covered: HAProxy runtime-socket commands and changes made in store consoles or flag-provider UIs — outside the shell, so they follow your team's change process.

## Verification
- `nomad job history JOB`; `kamal app containers -q`.
- Play: rollout status in Play Console; App Store: phased-release state in App Store Connect.
- Check weights with the HAProxy runtime API or the Nginx/Traefik config in effect `[verify]`.
