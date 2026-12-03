# Platform sources — official documentation

last-verified: 2026-10-25 · The family files cite these pages by name in parentheses. Re-check them when
the doctor reports a file older than 180 days, then update `last-verified` in the family file and here.

## Kubernetes (any distribution) → `kubernetes.md`

- https://kubernetes.io/docs/reference/kubectl/generated/kubectl_rollout/kubectl_rollout_undo/
- https://kubernetes.io/docs/concepts/workloads/controllers/deployment/
- https://kubernetes.io/docs/tasks/run-application/configure-pdb/
- https://kubernetes.io/docs/tutorials/stateless-application/canary-deployment/
- https://argo-rollouts.readthedocs.io/en/stable/features/bluegreen/
- https://argo-rollouts.readthedocs.io/en/stable/features/canary/
- https://docs.flagger.app/usage/deployment-strategies
- https://argo-rollouts.readthedocs.io/en/stable/features/traffic-management/
- https://rollouts-plugin-trafficrouter-gatewayapi.readthedocs.io/en/latest/quick-start/
- https://gateway-api.sigs.k8s.io/guides/user-guides/traffic-splitting/
- https://gateway-api.sigs.k8s.io/reference/api-types/httproute/
- https://gateway-api.sigs.k8s.io/geps/gep-3171/
- https://argo-rollouts.readthedocs.io/en/stable/plugins/
- https://argo-rollouts.readthedocs.io/en/stable/generated/kubectl-argo-rollouts/kubectl-argo-rollouts_abort/
- https://argo-rollouts.readthedocs.io/en/stable/generated/kubectl-argo-rollouts/kubectl-argo-rollouts_undo/
- https://argo-rollouts.readthedocs.io/en/latest/features/kubectl-plugin/
- https://argo-cd.readthedocs.io/en/stable/user-guide/commands/argocd_app_rollback/
- https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/
- https://argo-cd.readthedocs.io/en/latest/user-guide/commands/argocd_app/
- https://fluxcd.io/flux/cmd/flux_suspend/
- https://fluxcd.io/flux/cmd/flux_reconcile_kustomization/
- https://fluxcd.io/flux/components/kustomize/kustomizations/
- https://argo-rollouts.readthedocs.io/en/stable/generated/kubectl-argo-rollouts/kubectl-argo-rollouts_promote/

## AWS → `aws.md`

- https://docs.aws.amazon.com/AmazonECS/latest/APIReference/API_DeploymentConfiguration.html
- https://docs.aws.amazon.com/AmazonECS/latest/developerguide/ecs_service-options.html
- https://docs.aws.amazon.com/lambda/latest/dg/configuring-alias-routing.html
- https://aws.amazon.com/about-aws/whats-new/2025/07/amazon-ecs-built-in-blue-green-deployments/
- https://aws.amazon.com/about-aws/whats-new/2025/10/amazon-ecs-built-in-linear-canary-deployments/
- https://aws.amazon.com/about-aws/whats-new/2026/02/amazon-ecs-nlb-linear-canary-deployments/
- https://aws.amazon.com/about-aws/whats-new/2026/10/amazon-ecs-vpc-lattice-blue-green-deployments/
- https://docs.aws.amazon.com/AmazonECS/latest/developerguide/canary-deployment.html
- https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-type-linear.html
- https://docs.aws.amazon.com/AmazonECS/latest/developerguide/blue-green-deployment-how-it-works.html
- https://docs.aws.amazon.com/codedeploy/latest/userguide/deployment-configurations.html
- https://docs.aws.amazon.com/elasticloadbalancing/latest/application/rule-action-types.html
- https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/resource-record-sets-values-weighted.html
- https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/routing-policy-weighted.html
- https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/understanding-continuous-deployment.html
- https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/working-with-staging-distribution-continuous-deployment-policy.html
- https://docs.aws.amazon.com/autoscaling/ec2/userguide/understand-instance-refresh-default-values.html
- https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/using-features.rolling-version-deploy.html
- https://docs.aws.amazon.com/AmazonECS/latest/developerguide/stop-service-deployment.html
- https://docs.aws.amazon.com/codedeploy/latest/userguide/deployment-steps-ecs.html
- https://docs.aws.amazon.com/codedeploy/latest/APIReference/API_StopDeployment.html
- https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/using-features.CNAMESwap.html
- https://docs.aws.amazon.com/apprunner/latest/dg/manage-deploy.html
- https://aws.amazon.com/blogs/devops/choosing-between-amazon-ecs-blue-green-native-or-aws-codedeploy-in-aws-cdk/
- https://docs.aws.amazon.com/amplify/latest/userguide/advanced-deploy-features-chapter.html
- https://docs.aws.amazon.com/AmazonECS/latest/developerguide/continue-service-deployment.html

## Azure → `azure.md`

- https://learn.microsoft.com/en-us/azure/app-service/deploy-staging-slots
- https://learn.microsoft.com/en-us/cli/azure/webapp/traffic-routing?view=azure-cli-latest
- https://learn.microsoft.com/en-us/cli/azure/webapp/deployment/slot?view=azure-cli-latest
- https://learn.microsoft.com/en-us/azure/container-apps/traffic-splitting
- https://learn.microsoft.com/en-us/cli/azure/containerapp/ingress/traffic?view=azure-cli-latest
- https://learn.microsoft.com/en-us/azure/container-apps/blue-green-deployment
- https://learn.microsoft.com/en-us/azure/virtual-machine-scale-sets/virtual-machine-scale-sets-configure-rolling-upgrades
- https://learn.microsoft.com/en-us/azure/frontdoor/routing-methods
- https://learn.microsoft.com/en-us/azure/traffic-manager/traffic-manager-routing-methods
- https://learn.microsoft.com/en-us/azure/static-web-apps/traffic-splitting
- https://learn.microsoft.com/en-us/azure/azure-functions/functions-deployment-slots
- https://learn.microsoft.com/en-us/azure/container-apps/revisions
- https://learn.microsoft.com/en-us/azure/azure-functions/flex-consumption-site-updates
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits

## GCP → `gcp.md`

- https://TAG---SERVICE-HASH.a.run.app
- https://docs.cloud.google.com/run/docs/rollouts-rollbacks-traffic-migration
- https://cloud.google.com/functions/docs/configuring/traffic-splitting
- https://docs.cloud.google.com/appengine/docs/standard/splitting-traffic
- https://docs.cloud.google.com/deploy/docs/deployment-strategies/canary/cloud-run
- https://docs.cloud.google.com/sdk/gcloud/reference/compute/instance-groups/managed/rolling-action/start-update
- https://docs.cloud.google.com/compute/docs/instance-groups/rolling-out-updates-to-managed-instance-groups
- https://docs.cloud.google.com/deploy/docs/roll-back
- https://firebase.google.com/docs/hosting/manage-hosting-resources
- https://docs.cloud.google.com/functions/docs/reference/rest/v2/projects.locations.functions/rollbackFunctionUpgradeTraffic
- https://docs.cloud.google.com/run/docs/release-notes

## PaaS / edge → `paas-edge.md`

- https://vercel.com/docs/rolling-releases
- https://vercel.com/docs/cli/rolling-release
- https://vercel.com/docs/cli/promote
- https://vercel.com/docs/cli/rollback
- https://vercel.com/docs/instant-rollback
- https://docs.netlify.com/deploy/manage-deploys/manage-deploys-overview/
- https://docs.netlify.com/api-and-cli-guides/cli-guides/get-started-with-cli/
- https://developers.cloudflare.com/workers/configuration/versions-and-deployments/gradual-deployments/
- https://developers.cloudflare.com/workers/versions-and-deployments/rollbacks/
- https://developers.cloudflare.com/workers/versions-and-deployments/
- https://developers.cloudflare.com/pages/configuration/rollbacks/
- https://developers.cloudflare.com/api/resources/pages/subresources/projects/subresources/deployments/methods/rollback/
- https://devcenter.heroku.com/articles/releases
- https://devcenter.heroku.com/articles/preboot
- https://devcenter.heroku.com/articles/rolling-deploys
- https://render.com/docs/deploys
- https://render.com/blog/blue-green-deployments-on-render-with-canary-traffic-splitting
- https://docs.fly.io/launch/deploy
- https://fly.io/docs/blueprints/seamless-deployments/
- https://fly.io/docs/blueprints/rollback-guide/
- https://docs.railway.com/deployments/reference
- https://docs.railway.com/guides/roll-back-bad-deploy
- https://docs.railway.com/guides/ship-on-merge-pr-canaries
- https://docs.digitalocean.com/products/app-platform/how-to/manage-deployments/
- https://docs.digitalocean.com/products/app-platform/how-to/manage-health-checks/

## VMs / on-prem → `vms-onprem.md`

- https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_strategies.html
- https://developer.hashicorp.com/nomad/docs/job-specification/update
- https://kamal-deploy.org/docs/commands/deploy/
- https://www.haproxy.com/documentation/haproxy-runtime-api/reference/set-weight/
- https://nginx.org/en/docs/http/ngx_http_upstream_module.html
- https://doc.traefik.io/traefik/reference/routing-configuration/http/load-balancing/service/
- https://developer.hashicorp.com/nomad/commands/job/revert
- https://kamal-deploy.org/docs/commands/rollback/
- https://developer.hashicorp.com/nomad/commands/job/promote

## Distribution (app stores, feature flags) → `vms-onprem.md (distribution)`

- https://support.google.com/googleplay/android-developer/answer/6346149?hl=en
- https://developers.google.com/android-publisher/api-ref/rest/v3/edits.tracks
- https://support.google.com/googleplay/android-developer/answer/16285429?hl=en
- https://developer.apple.com/help/app-store-connect/update-your-app/release-a-version-update-in-phases/
- https://developer.apple.com/documentation/appstoreconnectapi/phasedreleasestate
- https://openfeature.dev/specification/sections/flag-evaluation/
- https://openfeature.dev/blog/openfeature-mid-2026-update/
- https://flagd.dev/
- https://flagd.dev/concepts/feature-flagging/
- https://docs.getunleash.io/sdks/openfeature
