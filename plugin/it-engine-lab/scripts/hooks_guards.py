#!/usr/bin/env python3
"""IT Engine Lab — PreToolUse Command & File Protection Guards.

Implements `guard-command` and `protect-files` with decomposed, low-CC helpers
while preserving exact decisions, reasons, and multi-runtime envelopes.
Pure Python 3 stdlib. Depends only on `hooks_core`, `hooks_exec._count_lines_capped`,
`routing_engine.effort_for_tier`, and `harness_hookify`.
"""

from __future__ import annotations

import base64
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

try:
    from hooks_core import (
        READ_TOOLS,
        SKILL_MD_READ_RE,
        SKILL_TO_STAFF,
        WRITE_TOOLS,
        Context,
        ask_decision,
        extract_tool_info,
        format_pretool_decision,
        infer_role_for_path,
        load_compiled_policy,
        normalize_target_path,
        resolve_hook_entrypoint,
        resolve_model_info,
        update_live_activity,
        utc_now,
        write_active_workspace_pointer,
    )
    from hooks_exec import _count_lines_capped
    from routing_engine import effort_for_tier
except ImportError:
    from .hooks_core import (
        READ_TOOLS,
        SKILL_MD_READ_RE,
        SKILL_TO_STAFF,
        WRITE_TOOLS,
        Context,
        ask_decision,
        extract_tool_info,
        format_pretool_decision,
        infer_role_for_path,
        load_compiled_policy,
        normalize_target_path,
        resolve_hook_entrypoint,
        resolve_model_info,
        update_live_activity,
        utc_now,
        write_active_workspace_pointer,
    )
    from .hooks_exec import _count_lines_capped
    from .routing_engine import effort_for_tier

try:
    from harness_hookify import evaluate_hookify, get_hook_profile, is_hook_enabled  # noqa: E402
except Exception:
    def get_hook_profile(_root: Path | None = None) -> str:
        return "standard"

    def is_hook_enabled(_hid: str, _root: Path | None = None, _min: str = "standard") -> bool:
        return True

    def evaluate_hookify(_root: Path, _ev: str, _txt: str) -> list[dict[str, str]]:
        return []


# ---------------------------------------------------------------------------
# Command Guard (`guard-command`)
# ---------------------------------------------------------------------------

WRAPPER_PREFIX_RE = re.compile(
    r"^\s*(?:[A-Za-z_][A-Za-z0-9_]*=\S*\s+|env\s+|sudo\s+(?:-[A-Za-z-]+\s+)*|time\s+|nohup\s+|"
    r"nice\s+(?:-n\s+\d+\s+)?|xargs\s+(?:-\S+\s+)*|command\s+|exec\s+|builtin\s+|"
    r"uv\s+run\s+|npx\s+|powershell(?:\.exe)?\s+(?:-[A-Za-z]+\s+)*|pwsh(?:\.exe)?\s+(?:-[A-Za-z]+\s+)*|"
    r"cmd(?:\.exe)?\s+/c\s+|/usr/local/bin/|/usr/bin/|/bin/|/opt/homebrew/bin/|\\)",
    re.IGNORECASE,
)

SIMPLE_TEST_RUNNER_RE = re.compile(
    r"^\s*(?:(?:uv\s+run|npx)\s+)?"
    r"(pytest|python(?:3|\.exe)?\s+-m\s+(?:pytest|unittest)|"
    r"python(?:3|\.exe)?\s+scripts[/\\](?:test_hooks|test_v5_features|run_evals_offline)\.py|"
    r"python(?:3|\.exe)?\s+scripts[/\\]install_antigravity\.py\s+--test|"
    r"npm\s+(?:test|ci|install|run\s+(?:test|build|lint))|pnpm\s+(?:test|install|build|lint)|yarn\s+(?:test|install|build|lint)|"
    r"pip(?:3)?\s+install|uv\s+sync|docker\s+(?:build|logs)|kubectl\s+(?:logs|describe)|terraform\s+plan|"
    r"bun\s+test|vitest|jest|playwright\s+test|flutter\s+test|"
    r"go\s+(?:test|vet)|cargo\s+(?:test|check|build)|mvn\s+(?:test|verify)|gradle\s+test|"
    r"\./gradlew\s+test|dotnet\s+(?:test|build)|invoke-pester|"
    r"ruff\s+check|mypy|eslint|tsc|biome\s+check|git\s+diff)(\s|$)",
    re.IGNORECASE,
)


def is_simple_test_command(raw_cmd: str) -> bool:
    s = raw_cmd.strip()
    if not s or "agy_hooks.py" in s:
        return False
    if any(tok in s for tok in ("|", ">", "<", "&&", "||", ";", "\n", "\r", "$(", "`")):
        return False
    return bool(SIMPLE_TEST_RUNNER_RE.match(s))


def expand_command(one_line: str) -> str:
    out = [one_line]
    for m in re.finditer(r'(?:-[a-zA-Z]*[cC]|eval|-[Ee]ncoded[Cc]ommand)\s+("([^"]*)"|\'([^\']*)\')', one_line):
        inner = m.group(2) if m.group(2) is not None else (m.group(3) or "")
        if inner:
            out.append(inner.replace("\n", ";"))
            out.append(re.sub(r"[\'\"()]", " ", inner.replace("\n", ";")))
    for m in re.finditer(r"\$\(([^()]*)\)|`([^`]*)`", one_line):
        sub = m.group(1) if m.group(1) is not None else (m.group(2) or "")
        if sub:
            out.append(sub.replace("\n", ";"))
    for seg in re.split(r"\|\||&&|[;|]", one_line):
        s = seg.strip()
        if not s:
            continue
        t = s
        for _ in range(4):
            nt = WRAPPER_PREFIX_RE.sub("", t).strip()
            if nt == t:
                break
            t = nt
        t = re.sub(r"^(git)(?:\s+(?:-C|-c|--git-dir|--work-tree)[ =]+\S+)+\s+", r"\1 ", t, flags=re.IGNORECASE)
        t = re.sub(r"^(aws)(?:\s+--[a-z-]+(?:[ =][^- ]\S*)?)+\s+", r"\1 ", t, flags=re.IGNORECASE)
        t = re.sub(r"^(az|gcloud)(?:\s+--[a-z-]+[ =]\S+)+\s+", r"\1 ", t, flags=re.IGNORECASE)
        t = re.sub(r"^(helm)(?:\s+(?:-n|--namespace|--kube-context|--kubeconfig)[ =]+\S+)+\s+", r"\1 ", t, flags=re.IGNORECASE)
        t = re.sub(r"^(docker|podman)(?:\s+(?:-H|--host|--context|-c)[ =]+\S+)+\s+", r"\1 ", t, flags=re.IGNORECASE)
        t = re.sub(r"^(terraform|tofu)(?:\s+-chdir=\S+)+\s+", r"\1 ", t, flags=re.IGNORECASE)
        if t and t != s:
            out.append(t)
    return " ; ".join(out)


def is_kubectl_all_dry_run(scan: str) -> bool:
    saw_kubectl = False
    for seg in re.split(r"\|\||&&|[;|]", scan):
        s = seg.strip()
        if not re.search(r"(^|\s)kubectl(\s|$)", s, re.IGNORECASE):
            continue
        saw_kubectl = True
        if not re.search(
            r"(^|\s)kubectl(\s+(-n|--namespace|--context|--kubeconfig)([ =]\S+))*\s+"
            r"(apply|diff|create|replace|patch)[^#]*\s--dry-run=(client|server)(\s|$)",
            s,
            re.IGNORECASE,
        ):
            return False
    return saw_kubectl


_GIT_VALUE_FLAGS: frozenset[str] = frozenset(
    {
        "-m", "--message", "-f", "--file", "-c", "--reuse-message", "--reedit-message",
        "--author", "--date", "--template", "--fixup", "--squash", "--pathspec-from-file",
        "--trailer", "-o", "--push-option", "--receive-pack", "--exec", "--repo",
    }
)


def _strip_quoted_and_flag_values(segment: str) -> list[str]:
    """Tokenize shell segment outside single/double quotes and drop commit-message values."""
    try:
        lexer = shlex.shlex(segment, posix=True)
        lexer.whitespace_split = True
        lexer.quotes = ""
        tokens_raw = shlex.split(segment, posix=True)
    except ValueError:
        lexer = None
        tokens_raw = segment.split()

    cleaned = re.sub(r'"[^"]*"|\'[^\']*\'', ' __QUOTED__ ', segment)
    raw_toks = cleaned.split()
    out: list[str] = []
    skip_next = False
    for tok in raw_toks:
        if skip_next:
            skip_next = False
            continue
        low = tok.lower()
        if low in _GIT_VALUE_FLAGS:
            if low == "-c" and out and out[-1].lower() == "git":
                out.append(low)
                continue
            skip_next = True
            continue
        if "=" in low and any(low.startswith(p) for p in ("--message=", "--file=", "--trailer=", "--author=", "--date=")):
            continue
        if tok == "__QUOTED__":
            continue
        out.append(tok)
    del tokens_raw, lexer
    return out


def _detect_git_hook_bypass(one_line: str) -> tuple[str, str] | None:
    """Detect git hook bypass flags outside quoted strings (`--no-verify`, `-n`, `core.hooksPath`)."""
    for seg in re.split(r"\|\||&&|[;|]", one_line):
        s = seg.strip()
        if not s:
            continue
        lows = [t.lower() for t in _strip_quoted_and_flag_values(s)]
        has_husky_zero = any(t in ("husky=0", "lefthook=0") for t in lows)
        if "git" not in lows:
            continue
        git_toks = lows[lows.index("git") + 1 :]
        if has_husky_zero and any(sub in git_toks for sub in ("commit", "push")):
            return ("ask", "disabling HUSKY/LEFTHOOK skips repository git hooks")
        for gt in git_toks:
            if gt.startswith(("core.hookspath=", "include.path=")):
                return ("deny", "redirecting git core.hooksPath or include.path bypasses security hooks")
        subcmd = next((t for t in git_toks if t in ("commit", "push", "merge", "cherry-pick", "rebase")), "")
        if subcmd in ("commit", "push"):
            rest = git_toks[git_toks.index(subcmd) + 1 :]
            if "--no-verify" in rest or (subcmd == "commit" and "-n" in rest):
                return ("ask", f"git {subcmd} --no-verify/-n skips pre-commit/pre-push security & secret checks")
    return None


def _run_cli_probe(cmd: list[str]) -> str:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
        return proc.stdout.strip()
    except Exception:
        return ""


def _check_prod_context_rules(scan: str, add_ask: Callable[[str], None]) -> None:
    prod_pat = os.environ.get(
        "IT_ENGINE_LAB_PROD_PATTERNS",
        os.environ.get("IT_HARNESS_PROD_PATTERNS", "prod|production|prd|live"),
    )
    if re.search(r"(^|[;&|\s])(kubectl|helm|kustomize)(\s|$)", scan, re.IGNORECASE):
        if re.search(rf"--(context|kube-context)[= ]+([^\s]*[^a-z])?({prod_pat})([^a-z]|$)", scan, re.IGNORECASE):
            add_ask("command targets a production kube context")
        elif re.search(r"(apply|delete|rollout|scale|patch|replace|edit|install|upgrade|uninstall|exec|drain|cordon|taint)", scan, re.IGNORECASE):
            if shutil.which("kubectl"):
                kube_ctx = _run_cli_probe(["kubectl", "config", "current-context"])
                if kube_ctx and re.search(rf"(^|[^a-z])({prod_pat})([^a-z]|$)", kube_ctx, re.IGNORECASE):
                    add_ask(f"current kube context '{kube_ctx}' looks like production")

    if re.search(r"(^|[;&|\s])aws\s", scan, re.IGNORECASE) and re.search(
        rf"--profile[= ]+([^\s]*[^a-z])?({prod_pat})([^a-z]|$)", scan, re.IGNORECASE
    ):
        add_ask("AWS profile looks like production")

    if re.search(r"(^|[;&|\s])az\s", scan, re.IGNORECASE) and re.search(
        rf"--subscription[= ]+([^\s]*[^a-z])?({prod_pat})([^a-z]|$)", scan, re.IGNORECASE
    ):
        add_ask("Azure subscription looks like production")

    if re.search(r"(^|[;&|\s])terraform(\s+-[a-z-]+(=\S+)?)*\s+(apply|destroy|import|taint|state)", scan, re.IGNORECASE):
        ws = _run_cli_probe(["terraform", "workspace", "show"]) if shutil.which("terraform") else ""
        if (ws and re.search(rf"(^|[^a-z])({prod_pat})([^a-z]|$)", ws, re.IGNORECASE)) or re.search(
            rf"(environments?|envs?|stacks?|-chdir=\S*)/?[^\s]*(^|[^a-z])({prod_pat})([^a-z]|$)",
            scan,
            re.IGNORECASE,
        ):
            add_ask("terraform workspace/path looks like production")
        if re.search(r"terraform(\s+-[a-z-]+(=\S+)?)*\s+apply", scan, re.IGNORECASE) and not re.search(
            r"terraform(\s+-[a-z-]+(=\S+)?)*\s+apply(\s+-\S+)*\s+[^-\s]\S*", scan, re.IGNORECASE
        ):
            add_ask("terraform apply without a saved plan file (run 'terraform plan -out=tfplan' first, then apply the plan)")


def _check_shell_secret_rules(
    scan: str,
    add_deny: Callable[[str], None],
    add_ask: Callable[[str], None],
) -> None:
    if re.search(
        r"(AWS_SECRET_ACCESS_KEY|AWS_SESSION_TOKEN|AZURE_CLIENT_SECRET|GITHUB_TOKEN|GH_TOKEN|GITLAB_TOKEN|"
        r"NPM_TOKEN|PYPI_TOKEN|DATABASE_URL|DB_PASSWORD|[A-Z_]*(PASSWORD|PASSWD|SECRET|API_KEY|APIKEY|PRIVATE_KEY|ACCESS_TOKEN))=[^ $\"']{6,}",
        scan,
        re.IGNORECASE,
    ):
        add_deny("inline secret literal in the command; put it in an env file / secret manager and reference it by name")

    secret_file_read = re.search(
        r"(^|[;&|\s])(cat|less|more|head|tail|bat|strings|base64|grep|egrep|fgrep|rg|ag|sed|awk|jq|yq|xxd|od|hexdump|"
        r"cut|tee|cp|scp|rsync|openssl|source|\.|python3?|perl|ruby|node|get-content|gc|type|select-string|sls|import-csv|get-item|gi)\s+[^;&|]*"
        r"(\.env($|[^.a-z])|\.env\.(local|prod|production|staging|development)|secrets?[/\\]|\.pem|\.key($|\s)|"
        r"id_rsa|id_ed25519|\.aws[/\\]credentials|\.kube[/\\]config|kubeconfig|terraform\.tfstate|service-account[^\s]*\.json|credentials\.json)",
        scan,
        re.IGNORECASE,
    )
    if secret_file_read and not re.search(r"\.env\.(example|sample|template|dist)", scan, re.IGNORECASE):
        add_deny(
            "reading secret material through the shell is not allowed; use .env.example / secret names, or ask the user to provide values via the credentials phase"
        )

    if re.search(r"(^|[;&|\s])(printenv|env|set|get-childitem\s+env:|gci\s+env:|dir\s+env:)(\s*$|\s*\|)", scan, re.IGNORECASE):
        add_ask("dumping the whole environment may expose secrets")


def _maybe_wrap_test_command(ctx: Context, cmd: str, runtime: str) -> str | None:
    if runtime != "antigravity" or os.environ.get("IT_ENGINE_LAB_FILTER_TESTS", "1") != "1":
        return None
    if not is_simple_test_command(cmd):
        return None
    ctx.ensure_state_dir()
    b64_cmd = base64.b64encode(cmd.strip().encode("utf-8")).decode("ascii")
    hook_path = resolve_hook_entrypoint()
    py_inv = "python" if (os.name == "nt" and shutil.which("python")) else f'"{sys.executable}"'
    return (
        f'{py_inv} "{hook_path}" exec-test '
        f'--log "{ctx.test_log_file}" --cwd "{ctx.project_root}" --cmd-b64 {b64_cmd}'
    )


def handle_guard_command(ctx: Context) -> dict[str, Any]:
    _, args, runtime = extract_tool_info(ctx.payload)
    cmd = str(args.get("CommandLine") or args.get("command") or "")
    if not cmd.strip():
        return format_pretool_decision("allow", runtime=runtime)

    one_line = re.sub(r"[\r\n\t]+", " ", cmd)
    scan = expand_command(one_line)
    deny_reasons: list[str] = []
    ask_reasons: list[str] = []

    def add_deny(msg: str) -> None:
        if msg not in deny_reasons:
            deny_reasons.append(msg)

    def add_ask(msg: str) -> None:
        if msg not in ask_reasons:
            ask_reasons.append(msg)

    for decision, compiled_rx, reason in load_compiled_policy(ctx.restrictions_file):
        if compiled_rx.search(scan):
            if reason == "cluster mutation or pod access" and is_kubectl_all_dry_run(scan):
                continue
            if decision == "deny":
                add_deny(reason)
            elif decision in ("ask", "force_ask"):
                add_ask(reason)

    _check_prod_context_rules(scan, add_ask)
    _check_shell_secret_rules(scan, add_deny, add_ask)

    if is_hook_enabled("anti-bypass-git", ctx.project_root, "minimal"):
        bypass = _detect_git_hook_bypass(one_line)
        if bypass is not None:
            (add_deny if bypass[0] == "deny" else add_ask)(bypass[1])

    if is_hook_enabled("hookify", ctx.project_root, "standard"):
        for hit in evaluate_hookify(ctx.project_root, "command", one_line):
            msg = f"[hookify:{hit['name']}] {hit['message']}"
            if hit["action"] == "deny":
                add_deny(msg)
            elif hit["action"] == "ask":
                add_ask(msg)

    if deny_reasons:
        reason_str = "; ".join(deny_reasons)
        ctx.write_audit({"ts": utc_now(), "event": "guard", "decision": "deny", "cmd": one_line[:300], "reason": reason_str})
        return format_pretool_decision(
            "deny",
            (
                f"BLOCKED by IT Engine Lab critical-actions policy: {reason_str}. "
                "Propose a safe alternative (dry-run, plan, scoped target) and ask the user before anything irreversible."
            ),
            runtime=runtime,
        )

    if ask_reasons:
        reason_str = "; ".join(ask_reasons)
        dec = ask_decision()
        ctx.write_audit({"ts": utc_now(), "event": "guard", "decision": dec, "cmd": one_line[:300], "reason": reason_str})
        return format_pretool_decision(
            dec,
            f"IT Engine Lab: critical action requires explicit confirmation — {reason_str}",
            runtime=runtime,
        )

    write_active_workspace_pointer(ctx)
    cmd_clean = re.sub(r"\s+", " ", cmd.strip())
    if cmd_clean:
        cmd_role = infer_role_for_path(cmd_clean.lower())
        c_slot, c_tier, c_model = resolve_model_info("inherit", cmd_role)
        update_live_activity(
            ctx,
            status="running",
            active_agent=cmd_role,
            caller="orquestador" if cmd_role != "orquestador" else "",
            callee=cmd_role if cmd_role != "orquestador" else "",
            active_tool="run_command",
            active_target="",
            active_summary=f"Ejecutando: {cmd_clean[:75]}",
            model_slot=c_slot,
            model_name=c_model,
            tier=c_tier,
        )

    wrapped = _maybe_wrap_test_command(ctx, cmd, runtime)
    return format_pretool_decision("allow", runtime=runtime, overwrite_cmd=wrapped)


# ---------------------------------------------------------------------------
# File Guard (`protect-files`)
# ---------------------------------------------------------------------------

SECRET_BASENAMES = {
    ".envrc",
    "id_rsa",
    "id_rsa.pub",
    "id_ed25519",
    "id_ed25519.pub",
    "credentials.json",
    "kubeconfig",
    "kubeconfig.yaml",
    ".netrc",
    ".npmrc",
    ".pypirc",
}
SECRET_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".jks", ".keystore")
SAFE_ENV_NAMES = {".env.example", ".env.sample", ".env.template", ".env.dist"}
LOCKFILES = {
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "poetry.lock",
    "uv.lock",
    "pipfile.lock",
    "go.sum",
    "cargo.lock",
    "composer.lock",
    "gemfile.lock",
}
# Existing linter/formatter configs protected against silent weakening (excludes pyproject.toml intentionally)
PROTECTED_LINTER_CONFIGS: frozenset[str] = frozenset(
    {
        ".eslintrc", ".eslintrc.js", ".eslintrc.cjs", ".eslintrc.json", ".eslintrc.yml", ".eslintrc.yaml",
        "eslint.config.js", "eslint.config.mjs", "eslint.config.cjs", "eslint.config.ts", "eslint.config.mts", "eslint.config.cts",
        ".prettierrc", ".prettierrc.js", ".prettierrc.cjs", ".prettierrc.json", ".prettierrc.yml", ".prettierrc.yaml",
        "prettier.config.js", "prettier.config.cjs", "prettier.config.mjs",
        "biome.json", "biome.jsonc", ".biome.json", ".biome.jsonc",
        ".ruff.toml", "ruff.toml", ".shellcheckrc",
        ".stylelintrc", ".stylelintrc.json", ".stylelintrc.yml", ".stylelintrc.yaml",
        ".stylelintrc.js", ".stylelintrc.cjs", ".stylelintrc.mjs",
        "stylelint.config.js", "stylelint.config.cjs", "stylelint.config.mjs",
        "stylelint.config.ts", "stylelint.config.mts", "stylelint.config.cts",
        ".markdownlint.json", ".markdownlint.jsonc", ".markdownlint.yaml", ".markdownlint.yml",
    }
)

_DENIED_WRITE_SEGMENTS = (
    "/.git/", "/.terraform/", "/node_modules/", "/.venv/", "/venv/",
    "/__pycache__/", "/.ssh/", "/.aws/", "/.azure/", "/.kube/", "/.gnupg/",
)
_HOOK_OWNED_SUFFIXES = (
    "/harness/state/.unverified",
    "/harness/state/audit.jsonl",
    "/harness/state/live-activity.json",
    "/harness/state/last-test-output.log",
    "/harness/state/.pending-lint-errors",
)


def is_secret_file_path(lower_posix: str, base: str) -> bool:
    if base in SAFE_ENV_NAMES:
        return False
    if base == ".env" or base.startswith(".env.") or base in SECRET_BASENAMES:
        return True
    if base.endswith(SECRET_SUFFIXES):
        return True
    if base in ("terraform.tfstate", "terraform.tfstate.backup") or base.endswith(".tfstate"):
        return True
    if any(seg in lower_posix for seg in ("/.ssh/", "/.aws/", "/.azure/", "/.kube/", "/.gnupg/", "/secrets/", "/secret/")):
        return True
    if "service-account" in base and base.endswith(".json"):
        return True
    return False


def _is_full_read_authorized(ctx: Context, target: Path, args: dict[str, Any]) -> bool:
    if bool(args.get("allow_full_read") or args.get("AllowFullRead")):
        return True
    if os.environ.get("IT_ENGINE_LAB_ALLOW_FULL_READ") == "1":
        return True
    allow_file = ctx.state_dir / "allow-full-read.json"
    if not allow_file.is_file():
        return False
    try:
        allowed_list = json.loads(allow_file.read_text(encoding="utf-8", errors="replace"))
        if isinstance(allowed_list, list):
            norm_raw = target.as_posix().lower()
            return any(
                str(item).replace("\\", "/").lower().strip() in (norm_raw, target.name.lower())
                for item in allowed_list
            )
    except Exception:
        pass
    return False


def _check_large_unranged_read(
    ctx: Context,
    raw_path: str,
    target: Path,
    lower: str,
    base: str,
    args: dict[str, Any],
    runtime: str,
) -> dict[str, Any] | None:
    has_bounds = any(
        args.get(k) not in (None, "", 0)
        for k in ("StartLine", "EndLine", "offset", "limit", "start_line", "end_line")
    )
    if has_bounds or _is_full_read_authorized(ctx, target, args):
        return None
    if SKILL_MD_READ_RE.search(raw_path) or "/harness/state/" in lower or not target.is_file():
        return None
    try:
        fsize = target.stat().st_size
    except OSError:
        fsize = 0
    line_count = _count_lines_capped(target, 401)
    ext_low = target.suffix.lower()
    is_minified = lower.endswith((".min.js", ".min.css", ".map"))
    is_big_lock = base in LOCKFILES and fsize > 10_000
    is_big_data = ext_low in (".csv", ".tsv", ".jsonl", ".log") and (fsize > 20_000 or line_count > 200)
    if not (is_minified or is_big_lock or is_big_data or fsize > 45_000 or line_count > 400):
        return None
    if get_hook_profile(ctx.project_root) not in ("standard", "strict"):
        return None
    try:
        rel_hint = target.resolve().relative_to(ctx.project_root.resolve()).as_posix()
    except ValueError:
        rel_hint = target.name
    reason = (
        f"Lectura completa sin rango bloqueada por Ultra-Eco v4 ({rel_hint}: "
        f"{'400+' if line_count > 400 else line_count} lineas, {fsize:,} B). "
        f"Usa `it-engine slice \"{rel_hint}\" --outline`, "
        f"`it-engine slice \"{rel_hint}\" --symbol <nombre>`, "
        "o `read_file` con `StartLine` y `EndLine`. "
        "(Para autorizar lectura completa: aprueba o usa IT_ENGINE_LAB_ALLOW_FULL_READ=1.)"
    )
    return format_pretool_decision(ask_decision(), reason, runtime=runtime)


def _handle_read_protection(
    ctx: Context,
    raw_path: str,
    target: Path,
    lower: str,
    base: str,
    args: dict[str, Any],
    runtime: str,
) -> dict[str, Any]:
    if is_secret_file_path(lower, base):
        return format_pretool_decision(
            "deny",
            (
                f"Reading '{raw_path}' is not allowed (Constitution Art. IV: secret/credential/state material). "
                "Use .env.example or secret names instead."
            ),
            runtime=runtime,
        )
    m_sk = SKILL_MD_READ_RE.search(raw_path)
    if m_sk:
        raw_sk = m_sk.group(1).lower()
        if raw_sk.startswith("role-") or raw_sk in SKILL_TO_STAFF:
            rid = SKILL_TO_STAFF.get(raw_sk, raw_sk)
            slot, tier, model_name = resolve_model_info("inherit", rid)
            eff_en, eff_es = effort_for_tier(tier)
            write_active_workspace_pointer(ctx)
            ctx.write_audit({
                "ts": utc_now(),
                "event": "skill",
                "type": rid,
                "caller": "orquestador" if rid != "orquestador" else "",
                "callee": rid if rid != "orquestador" else "",
                "model_slot": slot,
                "model_name": model_name,
                "tier": tier,
                "effort": eff_en,
                "effort_es": eff_es,
                "summary": f"Activó /{raw_sk}",
            })
            update_live_activity(
                ctx,
                status="running",
                active_agent=rid,
                caller="orquestador" if rid != "orquestador" else "",
                callee=rid if rid != "orquestador" else "",
                active_tool="read_file",
                active_target=raw_path,
                active_summary=f"Activó /{raw_sk}",
                model_slot=slot,
                model_name=model_name,
                tier=tier,
                effort=eff_en,
                effort_es=eff_es,
            )
            return format_pretool_decision("allow", runtime=runtime)

    if not any(s in lower for s in ("/.gemini/", "/harness/state/", "live-activity.json", "audit.jsonl")):
        try:
            rel_posix = target.resolve().relative_to(ctx.project_root.resolve()).as_posix()
        except ValueError:
            rel_posix = target.name or raw_path
        rid = infer_role_for_path(rel_posix.lower())
        slot, tier, model_name = resolve_model_info("inherit", rid)
        eff_en, eff_es = effort_for_tier(tier)
        write_active_workspace_pointer(ctx)
        update_live_activity(
            ctx,
            status="running",
            active_agent=rid,
            caller="orquestador" if rid != "orquestador" else "",
            callee=rid if rid != "orquestador" else "",
            active_tool="read_file",
            active_target=rel_posix,
            active_summary=f"Leyendo {rel_posix}"[:90],
            model_slot=slot,
            model_name=model_name,
            tier=tier,
            effort=eff_en,
            effort_es=eff_es,
        )

    large_resp = _check_large_unranged_read(ctx, raw_path, target, lower, base, args, runtime)
    if large_resp is not None:
        return large_resp
    return format_pretool_decision("allow", runtime=runtime)


def _check_write_denied_paths(raw_path: str, lower: str, base: str, runtime: str) -> dict[str, Any] | None:
    if base == ".env" or base.startswith(".env.") or base == ".envrc":
        return format_pretool_decision(
            "deny",
            f"Editing '{raw_path}' is not allowed: environment files hold secrets. Update .env.example and ask the user to set real values.",
            runtime=runtime,
        )
    if base in SECRET_BASENAMES or base.endswith(SECRET_SUFFIXES):
        return format_pretool_decision("deny", f"Editing '{raw_path}' is not allowed: key material / credential store.", runtime=runtime)
    if base in ("terraform.tfstate", "terraform.tfstate.backup") or base.endswith(".tfstate"):
        return format_pretool_decision(
            "deny",
            "Editing Terraform state by hand is not allowed. Use 'terraform state' commands (they prompt for confirmation).",
            runtime=runtime,
        )
    if base in LOCKFILES:
        return format_pretool_decision(
            "deny",
            f"'{base}' is generated. Regenerate it with the package manager instead of editing it.",
            runtime=runtime,
        )
    if any(seg in lower for seg in _DENIED_WRITE_SEGMENTS):
        return format_pretool_decision(
            "deny",
            f"Editing inside '{raw_path}' is not allowed (VCS internals, tool caches or credential directories).",
            runtime=runtime,
        )
    if "/secrets/" in lower or "/secret/" in lower or ("service-account" in base and base.endswith(".json")):
        return format_pretool_decision(
            "deny",
            f"'{raw_path}' looks like secret material. Secrets never live in files the agent writes.",
            runtime=runtime,
        )
    if any(lower.endswith(s) for s in _HOOK_OWNED_SUFFIXES):
        return format_pretool_decision(
            "deny",
            f"'{raw_path}' is hook-owned state; it is cleared by running a real check, not by editing.",
            runtime=runtime,
        )
    return None


def _check_write_governance_and_configs(
    ctx: Context,
    raw_path: str,
    target: Path,
    lower: str,
    base: str,
    args: dict[str, Any],
    runtime: str,
) -> dict[str, Any] | None:
    if os.environ.get("IT_ENGINE_LAB_ROLE", "").lower() == "evaluator":
        try:
            rel = target.relative_to(ctx.project_root).as_posix().lower()
        except ValueError:
            rel = ""
        ok_eval = rel.startswith(("acceptance/", "harness/state/eval/"))
        if not ok_eval and rel.startswith("workspace/"):
            parts = rel.split("/", 2)
            ok_eval = len(parts) == 3 and parts[2].startswith("acceptance/")
        if not ok_eval or target.is_symlink():
            return format_pretool_decision(
                "deny",
                (
                    f"The evaluator writes only under acceptance/ and harness/state/eval/. "
                    f"'{raw_path}' is product or contract material: report the defect instead."
                ),
                runtime=runtime,
            )

    try:
        rel_lower = target.relative_to(ctx.project_root).as_posix().lower()
    except ValueError:
        rel_lower = lower
    if rel_lower == "constitution.md":
        return format_pretool_decision(
            ask_decision(),
            "Amending the Constitution requires explicit confirmation (see its amendment process). Record the change in CHANGELOG.md.",
            runtime=runtime,
        )
    if (
        rel_lower in ("agents.md", "gemini.md", ".agents/hooks.json", ".gemini/settings.json")
        or rel_lower.startswith((".agents/scripts/", "harness/restrictions/", "plugin/"))
    ):
        return format_pretool_decision(
            ask_decision(),
            "Changing guardrails, governance rules or hooks requires explicit confirmation.",
            runtime=runtime,
        )
    if rel_lower == "harness/feedback/lessons.md":
        return format_pretool_decision(
            ask_decision(),
            "LESSONS.md is append-only. Confirm this edit only adds entries at the end.",
            runtime=runtime,
        )

    if (
        base in PROTECTED_LINTER_CONFIGS
        and target.is_file()
        and os.environ.get("IT_ENGINE_LAB_ALLOW_CONFIG_EDIT", "0") != "1"
        and is_hook_enabled("config-protection", ctx.project_root, "standard")
    ):
        cfg_dec = "deny" if get_hook_profile(ctx.project_root) == "strict" else ask_decision()
        return format_pretool_decision(
            cfg_dec,
            f"Modifying existing linter/formatter config '{base}' is blocked/gated (fix source code instead of relaxing checks, or set IT_ENGINE_LAB_ALLOW_CONFIG_EDIT=1).",
            runtime=runtime,
        )

    if is_hook_enabled("hookify", ctx.project_root, "standard"):
        edit_blob = f"{raw_path}\n{str(args.get('Replacement') or args.get('Content') or '')[:4000]}"
        for hit in evaluate_hookify(ctx.project_root, "file", edit_blob):
            if hit["action"] in ("deny", "ask"):
                h_dec = "deny" if hit["action"] == "deny" else ask_decision()
                return format_pretool_decision(h_dec, f"[hookify:{hit['name']}] {hit['message']}", runtime=runtime)
    return None


def _record_write_activity(ctx: Context, tool_name: str, target: Path, lower: str) -> None:
    rid = infer_role_for_path(lower)
    slot, tier, model_name = resolve_model_info("inherit", rid)
    write_active_workspace_pointer(ctx)
    try:
        rel_disp = target.relative_to(ctx.project_root).as_posix()
    except ValueError:
        rel_disp = target.as_posix()
    update_live_activity(
        ctx,
        status="running",
        active_agent=rid,
        caller="orquestador" if rid != "orquestador" else "",
        callee=rid if rid != "orquestador" else "",
        active_tool=tool_name,
        active_target=rel_disp,
        active_summary=f"Editando {rel_disp}"[:90],
        model_slot=slot,
        model_name=model_name,
        tier=tier,
    )


def handle_protect_files(ctx: Context) -> dict[str, Any]:
    tool_name, args, runtime = extract_tool_info(ctx.payload)
    raw_path = str(
        args.get("Path")
        or args.get("TargetFile")
        or args.get("AbsolutePath")
        or args.get("file_path")
        or args.get("path")
        or args.get("notebook_path")
        or ""
    )
    if not raw_path:
        return format_pretool_decision("allow", runtime=runtime)

    target = normalize_target_path(ctx, raw_path)
    lower = target.as_posix().lower()
    base = target.name.lower()

    if tool_name in READ_TOOLS:
        return _handle_read_protection(ctx, raw_path, target, lower, base, args, runtime)

    if tool_name in WRITE_TOOLS or not tool_name:
        if base in SAFE_ENV_NAMES:
            return format_pretool_decision("allow", runtime=runtime)
        denied = _check_write_denied_paths(raw_path, lower, base, runtime)
        if denied is not None:
            return denied
        gated = _check_write_governance_and_configs(ctx, raw_path, target, lower, base, args, runtime)
        if gated is not None:
            return gated

    if tool_name in WRITE_TOOLS:
        _record_write_activity(ctx, tool_name, target, lower)

    return format_pretool_decision("allow", runtime=runtime)
