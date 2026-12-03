# Azure — deployment reference

last-verified: 2026-10-25 · Sources: official documentation — page names in parentheses, full URLs in `SOURCES.md`. `[verify]` = not confirmed in official docs or preview — confirm before relying on it.

## Deployment primitives
- App Service deployment slots; Functions slots; Container Apps revisions + labels; VM Scale Sets rolling upgrade policy; Static Web Apps preview environments; Front Door / Traffic Manager weighted routing. AKS: see `kubernetes.md`.

## Strategy support
| Service | Recreate | Rolling | Blue/green | Canary (traffic %) | A/B or header | Shadow | Automated analysis |
|---|---|---|---|---|---|---|---|
| App Service | - | - | N slot swap | N slot Traffic % | M (`x-ms-routing-name` query/cookie) | - | M (warm-up checks only) |
| Functions (slots) | - | - | N slots | not documented | not documented | - | - |
| Functions Flex | N (default strategy) | N rolling update (opt-in) | - (no slots) | - | - | - | - |
| Container Apps | - | N single mode, zero-downtime | N revisions + labels (labels preview) | N revision weights | label URLs (test only) | - | M |
| VMSS | N Manual mode | N Rolling policy | M | - | - | - | N health extension gates batches |
| Static Web Apps | - | - | - | N traffic splitting (preview) | - | - | - |
| Front Door / Traffic Manager | - | - | M | N weights | - | - | M |

## Traffic controls
- App Service slot Traffic % 0-100; clients pinned about 1 hour by the `x-ms-routing-name` cookie (`staging`/`self`); explicit 0% hides the slot but allows `?x-ms-routing-name=staging` (learn.microsoft.com app-service/deploy-staging-slots). CLI: `az webapp traffic-routing set --distribution staging=50`, `show`, `clear`.
- Swap: `az webapp deployment slot swap -g RG -n APP --slot staging --target-slot production [--action swap|preview|reset]`. Swap with preview pauses after applying target settings to the source; complete = `--action swap`, cancel = `--action reset`. Not available when site authentication is on in one slot. Auto swap is not supported on Linux or Web App for Containers.
- Container Apps: `az containerapp ingress traffic set -n APP -g RG --revision-weight latest=80 REV=20` or `--label-weight a=80 b=20`; weights total 100; needs ingress and multiple revision mode (container-apps traffic-splitting). Label URL for tests: `APP---label.DOMAIN`.
- VMSS rolling policy fields: maxBatchInstancePercent, maxUnhealthyInstancePercent, maxUnhealthyUpgradedInstancePercent, pauseTimeBetweenBatches, MaxSurge, prioritize-unhealthy, cross-zone, rollback-failed-instances (Uniform only); defaults `[verify]`.
- Front Door weighted: 1-1000, default 50; with latency sensitivity 0 ms weights apply only among equal-latency origins; low RPS skews the split (frontdoor/routing-methods). Traffic Manager weighted: 1-1000, default 1; resolver caching can skew the split.
- Static Web Apps splitting (preview): Standard plan only; incompatible with private endpoints and enterprise-grade edge (static-web-apps/traffic-splitting).

## Rollback
- App Service / Functions slots: swap the same two slots again immediately.
- Container Apps: `az containerapp ingress traffic set --label-weight blue=100 green=0` (documented); `--revision-weight OLD=100` is inferred. In single mode a failed update leaves traffic on the old revision (container-apps revisions).
- Flex Consumption: no built-in rollback; redeploy the previous code (functions flex-consumption-site-updates).
- VMSS: cancel the upgrade in the portal; resume with `az vmss update --name N --resource-group RG`; failed-instance rollback is Uniform only.
- Static Web Apps rollback: not documented `[verify]`.

## Prerequisites and limits
- App Service slots need Standard, Premium or Isolated; no extra charge. Staging slots per app: Standard 5, Premium 20, Isolated 20; Free/Shared/Basic none (azure-subscription-service-limits). A new slot is empty; private endpoints are not cloned.
- Functions slots (including production): Consumption 2, Premium 3, Dedicated 1-20; Flex Consumption has no slots (use site update strategies). Flex: `az functionapp update-strategy config set --name APP --resource-group RG --type RollingUpdate` (Azure CLI 2.87.0+); GA only in East Asia, West Central US, North Central US, West US 2, other regions rolling out. Functions slot-swap CLI verb `[verify]`.
- Container Apps modes: single (default), multiple, labels (preview). Traffic-splitting GA label `[verify]`; inactive revision limit 100.
- VMSS rolling upgrades need application health monitoring (health extension, or LB probe on Uniform).
- Front Door (classic) retires 2027-03-31; use Standard/Premium (frontdoor/routing-methods).

## Cost notes
- Slots add no charge; slot-shares-plan-instances wording `[verify]`.
- Inactive Container Apps revisions are not charged.

## Commands that change production
`az webapp deployment slot swap` (any `--action`), `az webapp deployment slot auto-swap`, `az webapp traffic-routing set|clear`; `az containerapp ingress traffic set`, `az containerapp update`, `az containerapp revision activate|deactivate` `[verify]`; `az functionapp update-strategy config set`; `az vmss update`; Front Door/Traffic Manager weight updates (`az network front-door|afd ...`, `az network traffic-manager endpoint update`, verbs `[verify]`).
All of these ask for confirmation (critical-action policy, tested in `scripts/test-hooks.sh`).

## Verification
- `az webapp traffic-routing show`; slot and revision list/show commands `[verify]`, not in the fact sheet.
- Container Apps: test the label URL `APP---label.DOMAIN` before shifting weights.
