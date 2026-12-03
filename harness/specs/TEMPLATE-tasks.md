# Tasks — <project name>

Slug: `<slug>` · Plan version: vN · Legend: `[ ]` todo · `[~]` in progress (WIP = 1) · `[x]` done
· `[!]` blocked · `[P]` parallelizable (disjoint files)

Tier (from `harness/models/routing.yaml`): T0 haiku · T1 sonnet · T2 opus · T3 fable.
Effort: low | medium | high | xhigh. Size: S (≤ 1 h) · M (≤ half day) · L (must be split).

Each task carries a three-line **contract**: `done:` what will exist · `accept:` the behaviour
someone outside the code can observe on the running system (what the `evaluator` exercises in
phase 6; write `accept: —` for tasks with no observable behaviour, such as formatting) ·
`verify:` the command that proves it and that would fail if the work were missing or wrong.

## Definition of Ready (a task enters the list only if)

1. Mapped to a plan deliverable and a spec requirement (FR-n / SC-n)
2. Done criteria are verifiable, a verification command is named, and `accept:` states observable
   behaviour (or `—`)
3. Size ≤ M (L tasks are split first)
4. Dependencies listed and resolvable or mockable
5. Data/model impact declared (migration? backfill? index? IAM?)
6. From criticality medium: the contract passed the critic's contract review (phase 3, step 5)

## Definition of Done (a task is `[x]` only if)

1. Done criteria have evidence (command output, test result, diff)
2. Verification command passed and its output was read
3. Lint/format/type checks for the touched language pass
4. Committed with a conventional message; no secrets, no generated files edited by hand
5. `PROGRESS.md` log line written; non-obvious decisions in `DECISIONS.md`

## Task list

```
- [ ] T-001 [P] <imperative title>
      role: role-devops · tier: T1 · effort: medium · size: S · depends: — · req: FR-1 · repo: <name>-iac
      files: infra/modules/vpc/*
      done: VPC module validates and plans cleanly with the dev tfvars
      accept: the dev plan creates the VPC, 2 private subnets and no public ingress
      verify: terraform -chdir=infra/environments/dev validate && terraform -chdir=infra/environments/dev plan -out=tfplan
- [ ] T-002 <imperative title>
      role: role-developer · tier: T1 · effort: medium · size: M · depends: T-001 · req: FR-2
      files: app/src/orders/*
      done: POST /orders creates an order and returns 201 with the schema in contracts/orders.yaml
      accept: a valid order returns 201 and can be read back; an invalid one returns 422 and nothing is stored
      verify: pytest app/tests/test_orders.py -q
```

## Carried over / blocked

| Task | Reason | Unblocked by |
|---|---|---|
