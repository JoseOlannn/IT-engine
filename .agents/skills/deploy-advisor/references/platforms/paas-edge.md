# PaaS and edge — deployment reference

last-verified: 2026-10-25 · Sources: official documentation — page names in parentheses, full URLs in `SOURCES.md`. `[verify]` = not confirmed in official docs or preview — confirm before relying on it.

## Deployment primitives
- Immutable deployments with instant rollback (Vercel, Netlify, Cloudflare); releases (Heroku, DO); machines (Fly.io); health-check cutover (Render, Railway).

## Strategy support
| Platform | Recreate | Rolling | Blue/green | Canary (traffic %) | A/B or header | Shadow | Automated analysis |
|---|---|---|---|---|---|---|---|
| Vercel | - | N immutable, alias swap | N promote/rollback | N Rolling Releases (Pro/Ent, GA) | cohort forcing by query param | - | - (stages auto or manual-approval) |
| Netlify | - | N atomic deploys | N Publish Deploy | not documented `[verify]` | - | - | - |
| CF Workers | - | - | - | N gradual deployments (2 versions) | - | - | - |
| CF Pages | - | - | - | - | - | - | - |
| Heroku | - | N preboot; rolling in Private Spaces | - | - | - | - | - |
| Render | - | N zero-downtime default | M | M (duplicate services + Cloudflare weights) | - | - | - |
| Fly.io | - | N (default) | N `bluegreen` | N `canary` (one machine, not %) | - | - | N health checks gate |
| Railway | - | N healthcheck overlap | - | - | - | - | - |
| DO App Platform | - | `[verify]` | - | - | - | - | - |

## Traffic controls
- Vercel Rolling Releases: stages must increase, last is 100% (added automatically), percent 1-99; bucket by cookie (client-IP hash); `vcrrForceCanary=true` / `vcrrForceStable=true` force a cohort; enable Skew Protection (vercel.com/docs/rolling-releases). CLI (`vercel rr`): `rolling-release configure --enable --advancement-type=automatic|manual-approval --stage=10,5m`, `start --dpl=ID`, `approve --dpl=ID --currentStageIndex=N`, `abort`, `complete`, `inspect`.
- `vercel promote [id|url]` (timeout 3 m; promoting a Preview asks confirmation unless `--yes`). Promote on a deployment in an active rolling release completes it to 100%: do not use it to start/complete in CI.
- Cloudflare Workers: `wrangler versions upload` (no deploy), `wrangler versions deploy` (split between two versions; repeat for 100%); version affinity pins a user; Durable Objects run one version at a time; last 100 versions; Wrangler 3.40.0+ (before 3.73.0 needs `--x-versions`). `wrangler deploy` = upload + 100%. GA label `[verify]`.
- Fly.io: `fly deploy --strategy rolling|immediate|canary|bluegreen` or `[deploy] strategy`; `max_unavailable` bounds rolling; `immediate` skips health checks; zero-downtime needs 2+ machines.
- Heroku preboot: `heroku features:enable preboot -a APP`; old/new overlap about 3 min; Private Spaces replace up to 25% of dynos at a time (2+ dynos).
- Render: old instance is signalled after 60 s; a failed instance cancels the deploy; pre-deploy command timeout 30 min.
- Railway: `RAILWAY_DEPLOYMENT_OVERLAP_SECONDS`, `RAILWAY_DEPLOYMENT_DRAINING_SECONDS` (default 0).

## Rollback
- Vercel: `vercel rollback [id|url]`; env vars are not reverted; only deployments once aliased to production qualify.
- Netlify: Publish Deploy on an earlier deploy (no rebuild); a new Git deploy overwrites it unless auto publishing is locked. CLI rollback `[verify]`.
- Cloudflare Workers: `wrangler rollback` (new deployment of a chosen version; from a split the chosen version gets 100%). Pages: dashboard rollback to a built production deployment; CLI verb `[verify]`.
- Heroku: `heroku rollback [vNN]` creates a new release copying slug and config vars; add-ons and data not reverted.
- Fly.io: no rollback command: `fly releases --app APP --image`, then `fly deploy --image registry.fly.io/APP:TAG` (add `--strategy immediate` for speed); migrations not undone.
- Railway: dashboard Rollback, image + variables, no rebuild. Render: rollback steps `[verify]`.
- DO: any of the 10 most recent successful deployments; API `POST /v2/apps/{app_id}/rollback` with `deployment_id`; `doctl` form `[verify]`.

## Prerequisites and limits
- Vercel: Rolling Releases Pro (one project) / Enterprise; Hobby can only roll back to the previous production deployment. After a rollback Vercel turns off auto-assignment of production domains: new pushes do not go live until you promote again (vercel.com/docs/instant-rollback).
- Fly.io canary and bluegreen cannot be used with attached volumes (docs.fly.io/launch/deploy).
- Render: attaching a persistent disk disables zero-downtime deploys (render.com/docs/deploys).
- Heroku preboot: Common Runtime, standard/performance dynos, web only; not on Private Spaces; blocks formation changes during a release. Rollback artifacts kept for the last 20 releases or 30 days (devcenter.heroku.com/articles/releases).
- Cloudflare rollback is blocked by Durable Object class lifecycle changes or deleted/modified bound resources; KV/D1/R2 data not reverted.
- Railway image retention: Free/Trial 24 h, Hobby 72 h, Pro 120 h, Enterprise 360 h. Netlify keeps deploys 30 days (90 paid).

## Cost notes
- Fly bluegreen briefly runs a second full set of machines (inference). Heroku preboot can exhaust add-on connection limits.

## Commands that change production
`vercel promote|rollback`, `vercel --prod` / `vercel deploy --prod`, `vercel rolling-release start|approve|complete|abort`; `netlify deploy --prod`; `wrangler deploy|versions deploy|rollback`; `heroku rollback`, `heroku features:enable|disable preboot`, `git push heroku`; `fly deploy ...` (all strategies, `--image` rollback); `railway up|redeploy`; DO `POST /v2/apps/{id}/rollback`.
All of these ask for confirmation (critical-action policy; `git push` through the permission rules). Not covered: `heroku features:enable|disable preboot` — a release setting, change it deliberately.

## Verification
- `vercel promote status`, `vercel rolling-release inspect`; `heroku releases`, `heroku releases:info vNN`; `fly releases --app APP --image`.
