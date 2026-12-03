# AWS — deployment reference

last-verified: 2026-10-25 · Sources: official documentation — page names in parentheses, full URLs in `SOURCES.md`. `[verify]` = not confirmed in official docs or preview — confirm before relying on it.

## Deployment primitives
- ECS `deploymentConfiguration.strategy`: `ROLLING | BLUE_GREEN | LINEAR | CANARY`; controllers ECS, CODE_DEPLOY, EXTERNAL (AmazonECS API_DeploymentConfiguration).
- Lambda versions + alias `routing-config` (lambda configuring-alias-routing); CodeDeploy automates shifts.
- EC2 Auto Scaling instance refresh, Beanstalk deployment policies, CloudFront continuous deployment (staging distribution), ALB weighted target groups, Route 53 weighted records, App Runner, Amplify Hosting.

## Strategy support
| Service | Recreate | Rolling | Blue/green | Canary (traffic %) | A/B or header | Shadow | Automated analysis |
|---|---|---|---|---|---|---|---|
| ECS built-in | M (`minimumHealthyPercent` 0) `[verify]` | N (default) | N (since 2025-07) | N CANARY and LINEAR (since 2025-10) | N test traffic via listener rule/header or Service Connect header rules | - | A CloudWatch alarms, lifecycle hooks; circuit breaker is rolling-only |
| ECS + CodeDeploy | - | - | N | N ECSCanary/ECSLinear | N test listener | - | A alarms, Lambda hooks |
| Lambda alias | - | - | N alias flip | N alias weights (2 versions max) | - | - | A CodeDeploy alarms/hooks |
| EC2 ASG | - | N instance refresh | M (2nd ASG + ALB weights) | M | - | - | N alarms in refresh prefs |
| Beanstalk | N all-at-once | N rolling, +batch, immutable | N CNAME swap | N traffic splitting (needs ALB) | - | - | N health-based |
| CloudFront | - | - | - | N staging dist, 1-15% | N header-based | - | M |
| ALB / Route 53 | - | - | N weights | N weights | N listener rules | - | M |

## Traffic controls
- ECS canary: default 10% then 100% with bake time (10-30 min recommended). Linear: `stepPercent` 3.0-100.0, `stepBakeTimeInMinutes` 0-1440. `bakeTimeInMinutes` required for BLUE_GREEN; its production shift is immediate 100% (ECS guide: canary-deployment, deployment-type-linear).
- ECS hooks: Lambda or pause; stage up to 24 h, deployment timeout 30 days. Rolling defaults: maximumPercent 200, minimumHealthyPercent 100.
- Lambda: `--routing-config AdditionalVersionWeights={"2"=0.05}`; max two versions; same execution role and DLQ config; not `$LATEST`; probabilistic at low traffic. CodeDeploy: `LambdaCanary10Percent{5,10,15,30}Minutes`, `LambdaLinear10PercentEvery{1,2,3,10}Minute(s)`, `LambdaAllAtOnce`.
- ALB forward weights 0-999, no automatic failover to a healthy group; use target-group stickiness (`AWSALBTG`). Route 53 weights 0-255; 0 stops routing unless all are 0; resolver caching delays effect.
- CloudFront continuous deployment: weight 0.01-0.15 with optional stickiness 300-3600 s, or header-based (names start `aws-cf-cd-`); primary and staging do not share a cache (understanding-continuous-deployment).
- Instance refresh defaults: MinHealthyPercentage 90, MaxHealthyPercentage 100, AutoRollback off, BakeTime 0. Beanstalk splitting: `NewVersionPercent`, `EvaluationTime`.

## Rollback
- ECS: `aws ecs stop-service-deployment --service-deployment-arn ARN --stop-type ROLLBACK` (ARN from `aws ecs list-service-deployments`); `ABORT` not documented `[verify]` (stop-service-deployment). Automatic rollback on alarm, validation failure or stage timeout.
- CodeDeploy: rollback reroutes to the original task set/alias; manual = redeploy the previous revision (deployment-steps-ecs). `StopDeployment` has `autoRollbackEnabled`; CLI spelling `--auto-rollback-enabled` `[verify]`.
- Lambda: `aws lambda update-alias --name A --function-name F --function-version OLD --routing-config AdditionalVersionWeights={}` (rollback use inferred).
- Beanstalk: redeploy a known-good version; swap CNAMEs back; `AbortEnvironmentUpdate`. CLI forms `aws elasticbeanstalk swap-environment-cnames`, `eb swap` `[verify]`.
- CloudFront, App Runner, Amplify: no documented rollback `[verify]`. Instance refresh cancel/rollback verbs `[verify]`.

## Prerequisites and limits
- ECS blue/green, linear, canary need ALB, NLB, Service Connect or VPC Lattice (NLB linear/canary 2026-02; VPC Lattice announced 2026-10-02). Hooks `PRODUCTION_TRAFFIC_SHIFT`, `TEST_TRAFFIC_SHIFT` are Lambda-only. CodeDeploy with NLB supports only ECSAllAtOnce.
- AWS recommends ECS-native for new projects; CodeDeploy stays valid for CodePipeline-heavy setups, not stated deprecated (AWS DevOps blog).
- App Runner is no longer open to new customers (AWS points to ECS Express Mode); no documented blue/green or traffic splitting.

## Cost notes
- ECS blue/green, linear, canary run both revisions at full scale (about double tasks).
- Beanstalk immutable and traffic splitting: about double instances temporarily; rolling with batch: one extra batch.
- Instance refresh with MaxHealthyPercentage above 100 adds temporary capacity.

## Commands that change production
`aws ecs update-service|stop-service-deployment|continue-service-deployment`; `aws lambda update-alias ... --routing-config`; `aws deploy create-deployment|stop-deployment`; `aws elbv2 modify-listener|modify-rule`; `aws route53 change-resource-record-sets`; `aws cloudfront update-distribution-with-staging-config|update-distribution`; `aws autoscaling start-instance-refresh`; `aws elasticbeanstalk swap-environment-cnames`, `eb swap`, `eb deploy`; `aws apprunner start-deployment`.
All of these ask for confirmation (critical-action policy, tested in `scripts/test-hooks.sh`).

## Verification
- `aws ecs list-service-deployments`; describe-style reads (`aws ecs describe-services`, `aws deploy get-deployment`, `aws lambda get-alias`) `[verify]`, not in the fact sheet.
- Watch the CloudWatch alarms tied to the deployment during bake time.
