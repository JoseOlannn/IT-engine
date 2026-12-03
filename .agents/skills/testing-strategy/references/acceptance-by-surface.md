# Acceptance evaluation by surface

*Read when:* the `evaluator` exercises a running system against the contract (`accept:` lines in
`tasks.md`), or a test plan needs its *Acceptance evaluation* rows. Unit and integration tests
prove the code; acceptance proves the behaviour a user, client or operator gets.

## Rules for every surface

- Exercise the **running system from outside**: its UI, its endpoints, its outputs. Reading the
  code or the implementer's report is not evidence of behaviour.
- Judge the **end state**, not the path: what is on the screen, what the API returns, what is
  stored. A 200 response with nothing stored is a failure.
- One check per `accept:` line, plus its error or edge path. Record expected and observed.
- Keep the scripts: they live in `acceptance/` in the project repository and are committed, so
  every result can be reproduced (a check that is not in `git ls-files` is `UNVERIFIED`).
- Local targets only unless the dispatch names an environment. Mutating a shared or production
  system is a critical action: prepare the command and report it as OPEN.
- Keep output small: line reporters, `--raw`, bounded snapshots; full logs go to
  `harness/state/eval/`.

## Web UI

Two tools, both from Microsoft's Playwright project; pick by purpose.

| Purpose | Tool | Why |
|---|---|---|
| Explore the app like a user, find what is broken | `npx playwright cli` (Playwright ≥ 1.59; the standalone `@playwright/cli` installs the same tool as `playwright-cli`) | built for coding agents: headless by default, each command returns a compact snapshot with element refs |
| Leave a repeatable check for an `accept:` line | Playwright Test (`npx playwright test`) | the check is a committed file; one command re-runs it |

Explore:
```bash
npx playwright cli open http://localhost:5173      # the session persists between calls
npx playwright cli snapshot --depth=4              # accessibility tree with refs (e12, e15…)
npx playwright cli click e12 && npx playwright cli fill e15 "42"
npx playwright cli console && npx playwright cli requests   # browser errors and failed calls
npx playwright cli screenshot --filename=harness/state/eval/order-form.png
npx playwright cli close
```
Repeatable checks:
```bash
npx playwright test acceptance/ --reporter=line --trace retain-on-failure --output harness/state/eval/pw
npx playwright test --last-failed --reporter=line   # after a fix: re-run the same check
```
- Locate by what the user perceives: `getByRole`, `getByLabel`, `getByText`; test ids when there
  is no accessible name; never CSS or XPath chains.
- Use web-first assertions (`await expect(locator).toBeVisible()`); never `waitForTimeout`.
- Start the app with `webServer` in `playwright.config` (`command`, `url`,
  `reuseExistingServer: true`) and set `use.baseURL`; against an already running server, set
  `baseURL` only.
- After a UI action, assert the server state too (next section): the documented pattern is "create
  through the UI, then check through the API".
- Design and flow are judged from the snapshot and screenshots against `role-ux-ui` conventions:
  states (empty, loading, error), labels, keyboard path, consistency.

## HTTP API

Use the `request` fixture of Playwright Test (no browser is launched), or `curl` for a single
read. It honours `baseURL` and headers from the config.

```ts
test('order is stored and readable', async ({ request }) => {
  const created = await request.post('/orders', { data: { sku: 'A1', qty: 2 } });
  expect(created.status()).toBe(201);
  const { id } = await created.json();
  await expect(await request.get(`/orders/${id}`)).toBeOK();
});
test('invalid order is rejected and nothing is stored', async ({ request }) => {
  const before = (await (await request.get('/orders')).json()).length;
  expect((await request.post('/orders', { data: { qty: -1 } })).status()).toBe(422);
  expect((await (await request.get('/orders')).json()).length).toBe(before);
});
```
Check for every endpoint in the contract: status code, response shape against the contract file,
the stored result, authentication and authorization (no token, wrong role), one malformed input.

## Stored data

Read-only queries against the database or store the system writes to — after acting through the
UI or the API, never instead of it: the row exists with the right values, nothing else changed,
constraints hold (no orphan rows, no duplicates on a retry).

## Data pipeline

Run it on a small, known sample; compare outputs with expected values computed by hand: row
counts in and out, a reconciliation total, null and duplicate rates on keys, schema of the
output. Run it twice: the second run must not duplicate data (idempotency). Feed one bad record:
it is rejected or quarantined, not silently dropped.

## Infrastructure as code

`plan` against the target environment and read the resource changes against the contract. Apply
only when the dispatch names an ephemeral or dev environment the orchestrator already confirmed;
otherwise stop at the plan and report the apply as OPEN. After an apply, probe from outside: the endpoint answers, the port that
must be closed refuses, the role that must be denied gets `AccessDenied`. Destroy what you
created. Applying anywhere shared is a critical action.

## CLI or script

Invoke it as its user would: documented arguments, a wrong argument, missing input, `--help`.
Check exit codes, stdout against stderr, and the files or side effects it claims.

## Optional: Playwright MCP

The harness does not bundle an MCP server (fixed context cost; Microsoft itself points coding
agents to the CLI). A project that prefers it adds it once with
`claude mcp add playwright npx @playwright/mcp@latest`; note that the MCP server is headed by
default (`--headless` to change it).

## Sources

Playwright documentation (`playwright.dev/docs`: test-cli, test-reporters, test-webserver,
api-testing, locators, best-practices, aria-snapshots) and the `microsoft/playwright-cli` and
`microsoft/playwright-mcp` READMEs.
