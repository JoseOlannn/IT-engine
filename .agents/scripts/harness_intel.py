#!/usr/bin/env python3
"""IT Engine Lab v8.2.0 — Project Understanding Engine v2 & Change Impact Facade.

Zero-token, pure Python 3 stdlib static analyzer. Preserves the complete public
API while delegating implementation to flat sibling modules:
  - `intel_impact.py`:  dependency & alias resolution, `analyze_impact()`
  - `intel_scanner.py`: framework detection, `analyze_repository()`
  - `intel_slice.py`:   AST outline, symbol slicing, `build_context_pack()`
"""

from __future__ import annotations

try:
    from intel_impact import (
        CODE_EXTS,
        FRAMEWORK_CONFIG_NAMES,
        JS_TS_EXTS,
        SKIP_DIRS,
        _extract_js_ts_imports,
        _is_test_file,
        _load_js_ts_config,
        _probe_js_ts_file,
        _read_json_safe,
        _read_text_safe,
        _resolve_js_ts_spec,
        _resolve_py_imports,
        _strip_jsonc,
        _walk_repo_files,
        analyze_impact,
    )
    from intel_scanner import (
        ENTRY_NAMES,
        EXT_LANG,
        MANIFEST_NAMES,
        analyze_repository,
        detect_frameworks,
    )
    from intel_slice import (
        _find_brace_end,
        build_context_pack,
        outline_file,
        slice_symbol,
    )
except ImportError:
    from .intel_impact import (
        CODE_EXTS,
        FRAMEWORK_CONFIG_NAMES,
        JS_TS_EXTS,
        SKIP_DIRS,
        _extract_js_ts_imports,
        _is_test_file,
        _load_js_ts_config,
        _probe_js_ts_file,
        _read_json_safe,
        _read_text_safe,
        _resolve_js_ts_spec,
        _resolve_py_imports,
        _strip_jsonc,
        _walk_repo_files,
        analyze_impact,
    )
    from .intel_scanner import (
        ENTRY_NAMES,
        EXT_LANG,
        MANIFEST_NAMES,
        analyze_repository,
        detect_frameworks,
    )
    from .intel_slice import (
        _find_brace_end,
        build_context_pack,
        outline_file,
        slice_symbol,
    )

__all__ = [
    "SKIP_DIRS",
    "EXT_LANG",
    "JS_TS_EXTS",
    "CODE_EXTS",
    "MANIFEST_NAMES",
    "FRAMEWORK_CONFIG_NAMES",
    "ENTRY_NAMES",
    "detect_frameworks",
    "analyze_repository",
    "analyze_impact",
    "outline_file",
    "slice_symbol",
    "build_context_pack",
]
