# Day-2 operations reference

## Operations calendar (defaults; adjust per criticality)
| Cadence | Activity |
|---|---|
| daily | alert review, backup job status, failed pipelines/jobs, capacity hot spots |
| weekly | patch window (non-prod), cost anomalies, security findings triage, access requests |
| monthly | cost review and cleanup, restore test, quota review, runbook accuracy check, alert noise review |
| quarterly | DR drill (high/critical), access recertification, dependency/version upgrades, capacity plan |

## Change record (lightweight)
```
CR-YYYYMMDD-nn · <title> · requester · window · risk (low/med/high)
Pre-check: <commands/outputs> · Action: <steps> · Post-check: <commands/outputs>
Rollback: <steps> · Communication: before/after · Evidence links
```

## Cost review procedure
1. Pull spend by service/tag for the month (`aws ce get-cost-and-usage` / Azure Cost Management).
2. Find untagged and idle resources (stopped-but-attached volumes, unattached IPs/disks, idle load
   balancers, old snapshots, oversized instances, warehouses without auto-suspend, dev
   environments running at night).
3. Rightsizing: review Compute Optimizer / Azure Advisor; test in non-prod first.
4. Commitments: steady 24×7 load → savings plans/reservations; spot for tolerant batch.
5. Storage: lifecycle to colder tiers, delete orphan snapshots, log retention tuned.
6. Record actions with expected savings; verify next month.

## Backup / restore checklist
Inventory of what is backed up (DBs, volumes, buckets, configs, secrets metadata) · schedule and
retention · encryption · cross-region/account copy for high/critical · restore test: pick one
system, restore to scratch, validate integrity, record time (RTO) and data loss (RPO) ·
runbook updated.

## Patching checklist
Scope and versions · non-prod first · snapshot/AMI/backup before · maintenance window and
notification · apply (managed services: engine upgrades with maintenance windows; hosts: OS
patches with reboot plan; clusters: node image/version upgrades with PDBs and drains) ·
post-check: services, dashboards, error rates · record versions.

## Cheat sheet (read-only unless noted)
```
# AWS
aws sts get-caller-identity; aws ec2 describe-instances --query 'Reservations[].Instances[].{id:InstanceId,type:InstanceType,state:State.Name}'
aws ce get-cost-and-usage --time-period Start=2026-10-01,End=2026-11-01 --granularity MONTHLY --metrics UnblendedCost --group-by Type=DIMENSION,Key=SERVICE
aws service-quotas list-service-quotas --service-code ec2 --query 'Quotas[?UsageMetric]'
aws rds describe-db-snapshots --query 'DBSnapshots[].{id:DBSnapshotIdentifier,time:SnapshotCreateTime}'
aws cloudwatch describe-alarms --state-value ALARM
# Azure
az account show; az vm list -d -o table; az consumption usage list --top 50 -o table
az advisor recommendation list --category Cost -o table
az monitor metrics alert list -o table; az backup job list --resource-group <rg> --vault-name <v> -o table
az quota list --scope /subscriptions/<id>/providers/Microsoft.Compute/locations/<region>
```
Mutating equivalents (resize, delete, stop, update) go through the change record and ask for
confirmation.
