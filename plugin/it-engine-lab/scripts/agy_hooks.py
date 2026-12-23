#!/usr/bin/env python3
"""IT Engine Lab — Antigravity lifecycle hook engine (entrypoint & compatible facade).

Delegates cohesive responsibilities to flat sibling modules:
  - `hooks_core.py`:    PolicyCache (thread-safe FIFO), Context, I/O, role inference
  - `hooks_exec.py`:    exec-test runner, Win32 Job Object, process-tree kill, compactors
  - `hooks_guards.py`:  guard-command & protect-files (secrets, linter configs, Ultra-Eco v4)
  - `hooks_session.py`: session-start, pre-invocation, post-edit, track, audit-verify, stop-gate
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

try:
    from hooks_core import (  # noqa: E402
        ARGON_AGENTS,
        CARBON_AGENTS,
        CLAUDE_TOOL_NAMES,
        GEMINI_HOOK_EVENTS,
        GEMINI_TOOL_NAMES,
        HYDROGEN_AGENTS,
        READ_TOOLS,
        ROLE_SKILL_RE,
        SKILL_MD_READ_RE,
        SKILL_TO_STAFF,
        TIER_RANK,
        UX_HINT_RE,
        WRITE_TOOLS,
        Context,
        PolicyCache,
        _POLICY_CACHE,
        ask_decision,
        classify_task_effort,
        detect_prompt_role_or_skill,
        detect_prompt_secrets,
        effort_for_tier,
        emit,
        extract_tool_info,
        find_workspace_harness,
        format_pretool_decision,
        infer_role_for_path,
        load_compiled_policy,
        neutral_output,
        normalize_target_path,
        plugin_data_write_dirs,
        read_stdin_json,
        resolve_hook_entrypoint,
        resolve_model_info,
        update_live_activity,
        utc_now,
        write_active_workspace_pointer,
        write_atomic_json,
    )
    from hooks_exec import (  # noqa: E402
        ANSI_ESCAPE_RE,
        TEST_ERR_RE,
        _Win32JobObject,
        _collapse_stacktraces,
        _compact_large_diff,
        _compact_raw_output,
        _count_lines_capped,
        _kill_process_tree,
        handle_exec_test,
    )
    from hooks_guards import (  # noqa: E402
        LOCKFILES,
        PROTECTED_LINTER_CONFIGS,
        SAFE_ENV_NAMES,
        SECRET_BASENAMES,
        SECRET_SUFFIXES,
        SIMPLE_TEST_RUNNER_RE,
        WRAPPER_PREFIX_RE,
        _GIT_VALUE_FLAGS,
        _detect_git_hook_bypass,
        _strip_quoted_and_flag_values,
        expand_command,
        handle_guard_command,
        handle_protect_files,
        is_kubectl_all_dry_run,
        is_secret_file_path,
        is_simple_test_command,
    )
    from hooks_session import (  # noqa: E402
        CODE_EXTS,
        VERIFY_CMD_RE,
        _DEBUG_SKIP_PATH_RE,
        _DEBUG_STMT_RE,
        _fast_lint_enabled,
        _scan_modified_debug_statements,
        handle_audit_and_verify,
        handle_post_edit,
        handle_pre_invocation,
        handle_session_start,
        handle_stop_gate,
        handle_track_activity,
        is_code_file,
        run_syntax_check,
    )
except ImportError:
    from .hooks_core import (  # noqa: E402
        ARGON_AGENTS,
        CARBON_AGENTS,
        CLAUDE_TOOL_NAMES,
        GEMINI_HOOK_EVENTS,
        GEMINI_TOOL_NAMES,
        HYDROGEN_AGENTS,
        READ_TOOLS,
        ROLE_SKILL_RE,
        SKILL_MD_READ_RE,
        SKILL_TO_STAFF,
        TIER_RANK,
        UX_HINT_RE,
        WRITE_TOOLS,
        Context,
        PolicyCache,
        _POLICY_CACHE,
        ask_decision,
        classify_task_effort,
        detect_prompt_role_or_skill,
        detect_prompt_secrets,
        effort_for_tier,
        emit,
        extract_tool_info,
        find_workspace_harness,
        format_pretool_decision,
        infer_role_for_path,
        load_compiled_policy,
        neutral_output,
        normalize_target_path,
        plugin_data_write_dirs,
        read_stdin_json,
        resolve_hook_entrypoint,
        resolve_model_info,
        update_live_activity,
        utc_now,
        write_active_workspace_pointer,
        write_atomic_json,
    )
    from .hooks_exec import (  # noqa: E402
        ANSI_ESCAPE_RE,
        TEST_ERR_RE,
        _Win32JobObject,
        _collapse_stacktraces,
        _compact_large_diff,
        _compact_raw_output,
        _count_lines_capped,
        _kill_process_tree,
        handle_exec_test,
    )
    from .hooks_guards import (  # noqa: E402
        LOCKFILES,
        PROTECTED_LINTER_CONFIGS,
        SAFE_ENV_NAMES,
        SECRET_BASENAMES,
        SECRET_SUFFIXES,
        SIMPLE_TEST_RUNNER_RE,
        WRAPPER_PREFIX_RE,
        _GIT_VALUE_FLAGS,
        _detect_git_hook_bypass,
        _strip_quoted_and_flag_values,
        expand_command,
        handle_guard_command,
        handle_protect_files,
        is_kubectl_all_dry_run,
        is_secret_file_path,
        is_simple_test_command,
    )
    from .hooks_session import (  # noqa: E402
        CODE_EXTS,
        VERIFY_CMD_RE,
        _DEBUG_SKIP_PATH_RE,
        _DEBUG_STMT_RE,
        _fast_lint_enabled,
        _scan_modified_debug_statements,
        handle_audit_and_verify,
        handle_post_edit,
        handle_pre_invocation,
        handle_session_start,
        handle_stop_gate,
        handle_track_activity,
        is_code_file,
        run_syntax_check,
    )


def main() -> int:
    if len(sys.argv) < 2:
        emit({"decision": "allow"})
        return 0

    event = sys.argv[1].strip()
    if event == "exec-test":
        return handle_exec_test(sys.argv[2:])

    payload, err = read_stdin_json()
    if err is not None or payload is None:
        if event in ("guard-command", "protect-files"):
            emit(
                {
                    "decision": ask_decision(),
                    "reason": f"IT Engine Lab hook fail-closed ({err or 'malformed input'}): confirm before proceeding.",
                }
            )
            return 0
        emit(neutral_output(event))
        return 0

    # Fast-path deduplication: plugin mode inside a workspace with local .agents/ hooks exits in <20ms
    is_plugin_ctx = bool(os.environ.get("PLUGIN_ROOT", "").strip()) or (SCRIPT_DIR.parent / "plugin.json").is_file()
    if is_plugin_ctx:
        ws_paths = payload.get("workspacePaths") or []
        raw_cwd = payload.get("cwd") or (ws_paths[0] if ws_paths else None) or os.getcwd()
        try:
            fast_root = Path(raw_cwd).resolve()
        except Exception:
            fast_root = Path.cwd().resolve()
        if find_workspace_harness(fast_root):
            emit(neutral_output(event))
            return 0

    ctx = Context(event, payload)
    if ctx.mode == "plugin" and find_workspace_harness(ctx.project_root):
        emit(neutral_output(event))
        return 0

    handlers = {
        "session-start": handle_session_start,
        "pre-invocation": handle_pre_invocation,
        "track-activity": handle_track_activity,
        "guard-command": handle_guard_command,
        "protect-files": handle_protect_files,
        "post-edit": handle_post_edit,
        "audit-and-verify": handle_audit_and_verify,
        "stop-gate": handle_stop_gate,
    }
    handler = handlers.get(event)
    if handler is None:
        emit(neutral_output(event))
        return 0

    emit(handler(ctx))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
