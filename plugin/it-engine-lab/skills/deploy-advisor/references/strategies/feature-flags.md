# Feature flags

## What it is

Decouple **deploy** from **release**: code ships switched off and is turned on later, for chosen users,
without a new deployment. Covers release toggles, kill switches, dark launches (code runs, output
hidden) and gradual exposure by percentage or audience.

## Use it when / avoid it when

- **Use** to ship incomplete work safely, to turn off a risky feature in seconds, to expose by audience
  or percentage, and as the mechanism under A/B tests and rings (`ab-testing.md`, `rings-waves.md`).
- **Avoid** as a substitute for backward-compatible data (a flag cannot undo a migration) and when the
  team cannot maintain cleanup discipline. Both code paths must work with the flag on and off (F1).

## Prerequisites

- A flag service or library, evaluated with a safe default if the provider is unreachable.
- OpenFeature as the vendor-neutral SDK standard; providers can be open source (flagd, Unleash) or SaaS.
- Flag inventory: owner, purpose, type (release, ops, experiment), creation and expiry date.
- Audit trail and access control for flag changes: a flag change is a production configuration change
  (F9).
- Tests for both states and monitoring that tags requests by flag value.

## Cost shape

Low in infrastructure; moderate in tooling (self-hosted service or a subscription) and in the code
complexity of branches that remain until cleaned up.

## Rollback

Turn the flag off: seconds, without redeploy. Data created while it was on stays, so the off path must
tolerate it. Keep kill switches for risky features permanently and test them.

## On each platform

| Platform family | Mechanism (details and commands in `platforms/<family>.md`) |
|---|---|
| Kubernetes | OpenFeature with flagd (sidecar or service) or Unleash; flags in a ConfigMap synced by GitOps for simple cases |
| AWS | AppConfig feature flags; OpenFeature with a SaaS or self-hosted provider |
| Azure | App Configuration feature management `[verify]`; OpenFeature provider |
| GCP | Firebase Remote Config for apps; OpenFeature with flagd, Unleash or SaaS |
| PaaS / edge | provider SDKs at the edge; platform-provided flag or config stores `[verify]` |
| VMs / on-prem | self-hosted Unleash or flagd, or a config file read at runtime |
| Mobile stores | remote config flags, so a feature can be disabled without a store release |

## Common failures

- Flag debt: old flags never removed, producing combinations nobody tests.
- Provider outage with no safe default, or flag evaluated on every request without caching.
- Flag changed in production with no audit, no review and no owner.
- Dependent flags interact in untested ways; a kill switch that was never exercised fails when needed.
- Targeting leaks the flag state (or personal data) into the client.

## Promotion and abort gates

- Dark launch first: code on, output hidden, compare behaviour; then internal, small percentage, wider.
- Step up only while error rate, latency and the business metric stay within tolerance.
- Abort by switching off at the first breach; remove the flag once at 100 % and stable (set an expiry date at creation).

## Evidence it works

A staging drill that flipped the flag on and off under load within the revert target, plus a check
that the application uses its default when the provider is down, with timestamps recorded.

## Runbook skeleton

1. **Deploy** the code with the flag off; verify nothing changed.
2. **Release**: enable for the first audience; watch the gates; widen in steps.
3. **Abort**: turn the flag off; record the reason and metric.
4. **Finish**: at 100 % and stable, remove the flag and the dead code path in a follow-up release.

## Critical actions

Changing a production flag (enable, widen, or disable), editing targeting rules and changing a
kill switch are production changes: show the flag, the audience and the current/target state, then
wait for confirmation (the critical-action hook asks).
