# A/B testing

## What it is

Route different user groups to different versions or behaviours at the same time, then compare
**business outcomes** (conversion, retention, revenue) to decide which one to keep. It answers "which
is better?", not "is it safe?".

## Use it when / avoid it when

- **Use** when the question is about user behaviour and there is a clear hypothesis and a metric.
- **Avoid** as a safety mechanism: it does not protect against crashes or regressions by itself, so
  combine it with canary or rolling for safety. Avoid when two versions cannot run at once (F1),
  when traffic is too low to reach a sample size (F3), or when per-variant metrics do not exist (F4).

## Prerequisites

- Written hypothesis, one primary metric, guardrail metrics (errors, latency, unsubscribes).
- Sample size and minimum duration computed before the start, covering full weekly cycles.
- Stable assignment: the same user always sees the same variant (user id or a cookie), logged with each event.
- Event pipeline that attributes outcomes to variants; clean cohorts without bots or staff.
- Usually built on feature flags (`feature-flags.md`) or header/cookie routing at the edge.

## Cost shape

Low in infrastructure (both variants run at small scale), but real in analytics effort, engineering
for two code paths and the time to reach significance. Dead variants must be removed afterwards.

## Rollback

Set the experiment to 0 % or all users on the control: seconds, when assignment is configuration.
Users who saw the variant may have stored state that must also remain compatible.

## On each platform

| Platform family | Mechanism (details and commands in `platforms/<family>.md`) |
|---|---|
| Kubernetes | header or cookie routing in ingress, mesh or Gateway API; or app-level flags with an experimentation service |
| AWS | CloudFront with edge functions for cookie-based assignment; ALB rules on headers or cookies; experimentation service or flag provider with analytics `[verify]` |
| Azure | Front Door rules on headers/cookies; App Configuration feature filters with targeting `[verify]` |
| GCP | load balancer header rules; Firebase A/B Testing for mobile and web `[verify]` |
| PaaS / edge | edge middleware assigning variants by cookie; feature-flag provider with experimentation |
| VMs / on-prem | manual (LB weights): Nginx/HAProxy cookie-based split, or application-level flags |
| Mobile stores | remote config and flags in the app; store-level experiments for listings only |

## Common failures

- Peeking at results and stopping early on a lucky difference.
- Too little traffic or duration, so the result is noise (or novelty effect, or a weekday-only run).
- Several overlapping experiments on the same users interfere with each other.
- Assignment is not sticky, or logging is missing, so outcomes cannot be tied to variants.
- Treating a "winner" as safe without checking guardrails; leaving the loser's code in place.

## Promotion and abort gates

- Start only with a hypothesis, metric, sample size and duration written down.
- Abort immediately on guardrail breaches (errors, latency, harm to a key metric); do not wait for significance.
- Decide at the planned end: ship the winner, keep the control, or run a new test. Then remove the experiment.

## Evidence it works

A pre-launch check that assignment is sticky and uniform (an A/A test or sample ratio check) and
that the variant can be switched off, with the data and timestamps recorded.

## Runbook skeleton

1. **Define**: hypothesis, metric, guardrails, sample size, duration, owner.
2. **Launch**: enable at a small share; verify assignment and event logging, then scale to plan.
3. **Abort**: switch to control on a guardrail breach; record the reason.
4. **Finish**: analyse at the planned end, roll out the decision, delete the losing code and flag.

## Critical actions

Starting or widening an experiment on production users, and shipping the winner to everyone, are
production changes: show the exact change and the audience, then wait for confirmation (the
critical-action hook asks).
