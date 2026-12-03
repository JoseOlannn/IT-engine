---
trigger: glob
description: "Shell and PowerShell script safety, strict error handling, quoting, and dry-run support"
globs: "**/*.sh, **/*.bash, **/scripts/**, **/*.ps1"
---

# Shell script rules

- `#!/usr/bin/env bash`, `set -euo pipefail` (or document why not), `IFS` reset when parsing;
  `shellcheck -S warning` clean; `bash -n` before running.
- Quote every expansion; arrays for lists; `"$@"` for argument passthrough; no `eval` without an
  ADR; no parsing `ls`.
- Destructive operations take a `--dry-run` flag and print what they would do; irreversible
  steps ask for confirmation when interactive and refuse when non-interactive unless `--yes`.
- Secrets from environment or files with `0600` permissions; never on the command line
  (visible in `ps`), never echoed.
- Portable between macOS (bash 3.2) and Linux unless the script states a requirement; prefer
  `python3` for anything beyond ~100 lines or with real data structures.
- Log to stderr, data to stdout; exit codes meaningful; `trap` cleanup for temp files.
- PowerShell (`.ps1`): `Set-StrictMode -Version Latest`, `$ErrorActionPreference = 'Stop'`, validate with `[System.Management.Automation.Language.Parser]::ParseFile(...)` and PSScriptAnalyzer when installed; never use `Invoke-Expression` (`iex`) on untrusted input.
