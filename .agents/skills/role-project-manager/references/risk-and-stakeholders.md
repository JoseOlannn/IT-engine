# Risks, stakeholders, communication and trackers

## Risk register
```
| ID | Risk | Likelihood (1-5) | Impact (1-5) | Score | Trigger / early signal | Mitigation | Owner | Review |
```
Review at every protocol gate; closed risks stay with the closing evidence; new risks from
retrospectives and incidents.

## Stakeholder map
```
| Stakeholder | Role / interest | Influence | Needs from us | Cadence | Channel |
```
Decision makers get options with trade-offs and a recommendation; operators get runbooks and
change notices; users get release notes.

## Communication plan
- Status: weekly one-pager (template in `delivery-framework.md`); ad-hoc for red items.
- Gates: a short note per protocol gate (what was decided, what changed, next).
- Changes/maintenance: notice before and after, with impact and rollback.
- Incidents: cadence by severity (`role-sre` references).

## Decision log
Mirror of `harness/state/DECISIONS.md` for stakeholders: date, decision, options considered,
rationale, owner, consequences. Published to Confluence/wiki as a copy; the repo is the source.

## Tracker setup notes
- **JIRA**: project per product, issue types epic/story/task/bug, workflow mirroring the kanban
  columns, required fields (acceptance criteria, milestone, impact), components per repository,
  automation: PR link → "In review", merge → "Merged". Confluence space with: charter, ADRs
  (published copies), runbooks, status reports.
- **Trello**: lists = kanban columns, labels = type/priority, checklists = DoR/DoD, card template
  with the task breakdown; power-ups for GitHub links.
- **GitHub Projects / GitLab issues**: board with the same columns, issue templates with DoR
  fields, milestones per delivery phase, labels for risk/criticality.
- The harness's `tasks.md` remains the agent's execution queue; sync tracker ↔ tasks at gates.
