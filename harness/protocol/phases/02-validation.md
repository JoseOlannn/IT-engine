# Phase 2 — Validation (mandatory independent review)

Goal: an independent reviewer with a fresh context finds the gaps, contradictions and risks in
`spec.md` before any planning or code exists, when fixing them is cheapest.

## Steps

1. Dispatch the `critic` sub-agent with: the path to `spec.md`, the criticality level, the
   Constitution articles to check (I, II, VIII, XI) and the output format below. Do **not** pass
   your own reasoning or the conversation — the critic must evaluate the artifact on its own terms.
2. Receive the report. For each finding decide: fix the spec, ask the user, or accept as residual
   risk (with justification). Record decisions in `DECISIONS.md` when non-obvious.
3. Apply fixes to `spec.md`; if the fixes change scope materially, repeat step 1 once.
4. Append the final critic report under `## Validation report` in `spec.md`.
5. If the spec was already clear and the critic returns PASS with no blocking findings, do not
   invent work: confirm and move on.

## Critic output format (required)

```
VERDICT: PASS | PASS WITH RISKS | FAIL
BLOCKING (must fix before planning): - ...
RISKS (accept or mitigate): - ... [likelihood/impact]
GAPS (missing information): - ...
CONTRADICTIONS: - ...
SIMPLIFICATIONS (Art. VIII): - ...
```

## Gate G2

- Verdict is PASS, or PASS WITH RISKS where every risk is marked *accepted by user* or *mitigated
  in spec*. FAIL loops back to phase 1 with the blocking list as the question set.

## Cost note

This phase costs one sub-agent run on the `Gemini 4 Carbon` (T2) tier. It is the cheapest insurance in the whole
protocol: a wrong plan costs a full phase 5 to redo.
