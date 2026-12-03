# Hallucination protocol

What to do when the agent might be — or turns out to be — wrong about facts. Hallucination here
means any confident statement that was not grounded in something observed: an API that does not
exist, a flag that was never there, a file "that was updated" but was not, a test "that passed"
with no output, a cloud limit quoted from memory.

## 1. Prevention (always on)

| Rule | Mechanism |
|---|---|
| Evidence rule: claims about code/infra/data cite `path:line`, command + output, or fetched URL | Constitution Art. I, `AGENTS.md` |
| Unverifiable statements carry the literal label `UNVERIFIED` | `AGENTS.md`, sub-agent prompts |
| Facts about the world as it is now (versions, prices, limits, service availability, API shapes) are looked up, not recalled | `researcher` sub-agent, `WebFetch` allowlist of official docs |
| Verification before done, with the output read | `stop-gate.sh`, `post-edit-check.sh`, phase 6 |
| Independent review in a fresh context | `critic` sub-agent (phases 2, 3 and 6); `evaluator` on the running system (phase 6) |
| State on disk, not in memory | `PROGRESS.md`, `DECISIONS.md`, `tasks.md` |
| Instructions that must hold every time are hooks, not prose | `.agents/hooks.json` hooks |

## 2. Detection signals

Treat any of these as a trigger to stop and verify before continuing:

- A command fails with "unknown flag", "not found", "no such option", or a 4xx on an API path the
  agent named from memory.
- A sub-agent reports success without a command/output pair, or the output is paraphrased
  ("tests passed") instead of shown.
- The same fix is attempted a third time ("correcting over and over").
- A number (quota, price, latency, version) appears without a source.
- The plan references a file, module, resource or endpoint that `Grep`/`Glob`/`describe` cannot find.
- The critic's findings contradict the implementer's summary.
- The user says "that's not what I asked" or "that doesn't exist".

## 3. Response procedure

1. **Stop** the current action (do not "fix forward" on an unverified premise).
2. **Isolate** the claim: write it down verbatim, mark it `UNVERIFIED`, and list what would make it
   verified (a command, a file read, a docs page).
3. **Verify** with the cheapest observation: `Grep`/`Read` for code, `--help`/`--version` for
   CLIs, `describe`/`get` for cloud and cluster resources, the official docs page for APIs
   (`researcher` sub-agent when the search is noisy).
4. **Correct the record**: fix the statement, and every artifact that inherited it (spec, plan,
   tasks, docs, runbook). Add a line to `DECISIONS.md` if the correction changes a decision.
5. **Undo side effects** made on the wrong premise: revert the commit or the file, destroy the
   resource (confirmation required), re-run the check.
6. **Record the lesson** in `harness/feedback/LESSONS.md` with the pattern that caused it, and
   propose the harness patch that would have prevented it (a rule, a reference file, a hook
   pattern, an allowlisted docs domain).
7. **Reset context if needed**: after two failed corrections on the same issue, `/clear` (or
   `/compact` with instructions) and restart from the spec and `PROGRESS.md` with a sharper prompt.

## 4. Scope of uncertainty, by domain

| Domain | Default stance |
|---|---|
| Cloud service limits, pricing, regions, API versions | always look up (docs.aws.amazon.com, learn.microsoft.com) |
| Kubernetes/Helm/Terraform provider schemas | `kubectl explain`, `terraform providers schema`, registry docs |
| Library APIs | read the installed package (`pip show -f`, `node_modules`, `go doc`) before using an API |
| Internal code | `Grep`/`Read`; never describe a function without opening it |
| External SaaS (JIRA, Confluence, Datadog…) | official REST docs; verify auth with a read-only call first |

## 5. What the user can expect

Fewer confident errors, explicit `UNVERIFIED` markers, visible verification output, and an entry in
`LESSONS.md` every time the harness catches itself — the feedback loop is the long-term fix.
