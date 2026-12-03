# Project specs

One folder per project, named by slug: `harness/specs/projects/<slug>/`.

```
<slug>/
├── spec.md          # phase 1–2  (what, why, validation report)
├── plan.md          # phase 3    (how, stack, repos, gates)
├── tasks.md         # phase 3–5  (ordered, tiered tasks; the implementer's queue)
├── credentials.md   # phase 4    (names, scopes, status — never values)
├── test-plan.md     # phase 6    (depth matrix, checks, results, evidence)
├── runbook.md       # phase 7    (operations, built from executed steps)
└── adr/             # decision records (ADR-001-….md)
```

Create a project with `/protocol start <slug> "<brief>"`. The templates live one level up.
