---
trigger: glob
description: "CloudFormation, CDK, and Bicep template validation and change-set safety"
globs: "**/cloudformation/**, **/*.template.json, **/*.template.yaml, **/*.template.yml, **/cfn/**, **/cdk/**, **/*.bicep"
---

# CloudFormation / CDK / Bicep rules

- Validate before anything: `aws cloudformation validate-template`, `cfn-lint`, `cdk synth`,
  `az bicep build` / `az deployment group what-if`.
- Deploy through change sets (`create-change-set` → review → `execute-change-set`) or `cdk diff`
  before `cdk deploy`; `what-if` before Bicep deployments. The execute/deploy step asks.
- Stacks are small and layered (network → data → compute → app); cross-stack values via
  exports/SSM parameters, not hard-coded IDs.
- Parameters typed with constraints and `NoEcho` for secrets; secrets from Secrets Manager /
  Key Vault references, never inline.
- `DeletionPolicy: Retain` + `UpdateReplacePolicy: Retain` on stateful resources; termination
  protection on production stacks.
- Tags on every resource; IAM least privilege; no `*` without justification.
- Rollback behaviour stated in the runbook (stack rollback, previous template version).
