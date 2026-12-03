# harness/ — operating documents

Canonical, single-source documents the skills and sub-agents point to. Read on demand, never all
at once.

| Path | What | Read when |
|---|---|---|
| `protocol/PROTOCOL.md` + `phases/0N-*.md` | the 7-phase protocol and its gates | starting or advancing a project |
| `specs/TEMPLATE-*.md`, `specs/projects/<slug>/` | spec-driven development templates and per-project artifacts | phases 1, 3, 4, 6, 7 |
| `restrictions/RESTRICTIONS.md`, `restrictions/critical-actions.txt` | what is denied / asks; the regex policy the guard hook enforces | tuning guardrails |
| `guardrails/HALLUCINATION-PROTOCOL.md` | prevention, detection and response to confident errors | any sign of an unverified claim |
| `guardrails/OUTPUT-VALIDATION.md` | validation layers, output contract, filters | accepting a sub-agent result |
| `guardrails/PERMISSIONS-MATRIX.md` | action classes → decision → enforcement | adding a permission rule |
| `context/CONTEXT-POLICY.md` | what loads when, state on disk, session hygiene | long sessions, hand-overs |
| `models/MODEL-ROUTING.md`, `models/routing.yaml` | tiers, routing rules, escalation, cost discipline | phase 3, `/route`, cost questions |
| `loop/AGENT-LOOP.md` | observe → orient → decide → act → verify → record | every task |
| `loop/FEEDBACK-LOOP.md`, `feedback/LESSONS.md`, `feedback/RETRO-TEMPLATE.md` | how the harness learns; the lessons log | phase 7, `/retro` |
| `stack/STACK-SELECTION.md` | method for choosing a stack | phase 3 |
| `repos/REPO-STRATEGY.md`, `repos/GIT-WORKFLOW.md`, `repos/GITFLOW-REFERENCE.md` | repository shapes, GitFlow rules and full reference, commits, releases | phase 3, 5, 7 |
| `state/PROGRESS.md`, `state/DECISIONS.md` | live state (frontmatter read by hooks) and decision log | always current; update at every phase change |

Gitignored runtime files in `state/`: `audit.jsonl`, `last-test-output.log`, `compact-snapshot.md`,
`.unverified`.
