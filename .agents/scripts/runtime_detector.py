#!/usr/bin/env python3
"""IT Engine Lab — Real Runtime, Model & Transcript Telemetry Detector (Pure Python 3 stdlib).

Read-only and zero-secret: reads only model/token metadata from Antigravity's local
transcript.jsonl and model fields from local CLI configs (~/.gemini, ~/.claude, ~/.codex,
ollama). Hooks cannot override Antigravity's main-chat model selector; real switching
occurs on subagent tiers (flash_lite/flash/pro) and CLI/IDE overrides (.harness-models.json).
"""

from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def parse_os_release_text(text: str) -> dict[str, str]:
    """Parse `/etc/os-release` key=value content using pure stdlib."""
    out: dict[str, str] = {}
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip().upper()
        val = v.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        out[key] = val
    return out


_LINUX_FAMILY_MAP: dict[str, str] = {
    "debian": "debian",
    "ubuntu": "debian",
    "linuxmint": "debian",
    "pop": "debian",
    "kali": "debian",
    "raspbian": "debian",
    "elementary": "debian",
    "zorin": "debian",
    "mx": "debian",
    "fedora": "redhat",
    "rhel": "redhat",
    "rocky": "redhat",
    "almalinux": "redhat",
    "centos": "redhat",
    "ol": "redhat",
    "nobara": "redhat",
    "arch": "arch",
    "manjaro": "arch",
    "endeavouros": "arch",
    "garuda": "arch",
    "cachyos": "arch",
    "steamos": "arch",
    "opensuse": "suse",
    "opensuse-leap": "suse",
    "opensuse-tumbleweed": "suse",
    "sles": "suse",
    "sled": "suse",
    "suse": "suse",
    "alpine": "alpine",
    "nixos": "nixos",
    "gentoo": "gentoo",
}


def classify_linux_family(os_id: str, id_like: str = "") -> str:
    """Classify a Linux distribution into a canonical family from ID / ID_LIKE tokens."""
    primary = str(os_id or "").strip().lower()
    if primary in _LINUX_FAMILY_MAP:
        return _LINUX_FAMILY_MAP[primary]
    for tok in str(id_like or "").lower().replace(",", " ").split():
        if tok in _LINUX_FAMILY_MAP:
            return _LINUX_FAMILY_MAP[tok]
    return "independent"


def detect_platform_profile(
    *,
    os_release_path: Path | None = None,
    env: dict[str, str] | None = None,
    sys_platform: str | None = None,
    machine: str | None = None,
    systemd_path: Path | None = None,
    which_fn: Any = None,
) -> dict[str, Any]:
    """Detect OS family, Linux distribution/libc/init/desktop, arch, and clipboard/browser capabilities."""
    e = dict(os.environ if env is None else env)
    plat = str(sys.platform if sys_platform is None else sys_platform).lower()
    raw_arch = str(platform.machine() if machine is None else machine).strip().lower()
    which = which_fn if which_fn is not None else shutil.which

    if raw_arch in ("amd64", "x86_64", "x64"):
        arch = "x86_64"
    elif raw_arch in ("aarch64", "arm64"):
        arch = "arm64"
    else:
        arch = raw_arch or "unknown"

    if plat.startswith("win"):
        os_family = "windows"
    elif plat == "darwin":
        os_family = "macos"
    elif plat.startswith("linux"):
        os_family = "linux"
    else:
        os_family = "other"

    distro_id = ""
    distro_name = ""
    distro_version = ""
    linux_family = "n/a"
    libc = "unknown"
    init_system = "unknown"
    desktop_env = "headless"
    is_headless = True
    clipboard_backend = "none"
    can_open_browser = False

    if os_family == "windows":
        libc = "win32"
        init_system = "win32"
        desktop_env = "windows"
        is_headless = False
        clipboard_backend = "win32"
        can_open_browser = True
    elif os_family == "macos":
        libc = "darwin"
        init_system = "launchd"
        desktop_env = "macos"
        is_headless = False
        clipboard_backend = "pbcopy" if which("pbcopy") else "none"
        can_open_browser = True
    elif os_family == "linux":
        os_rel_p = os_release_path if os_release_path is not None else Path("/etc/os-release")
        os_rel: dict[str, str] = {}
        if os_rel_p.is_file():
            try:
                os_rel = parse_os_release_text(os_rel_p.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                os_rel = {}
        distro_id = os_rel.get("ID", "").lower() or "linux"
        distro_name = os_rel.get("PRETTY_NAME") or os_rel.get("NAME") or distro_id
        distro_version = os_rel.get("VERSION_ID", "")
        linux_family = classify_linux_family(distro_id, os_rel.get("ID_LIKE", ""))

        # Detect libc without external binaries when possible
        if os_release_path is None:
            libc_name, _ = platform.libc_ver()
            if "glibc" in libc_name.lower():
                libc = "glibc"
            elif distro_id == "alpine" or any(Path("/lib").glob("ld-musl-*.so.*")):
                libc = "musl"
            else:
                libc = libc_name.lower() or "unknown"
        else:
            libc = "musl" if distro_id == "alpine" else "glibc"

        sd_p = systemd_path if systemd_path is not None else Path("/run/systemd/system")
        init_system = "systemd" if sd_p.exists() else "non-systemd"

        has_wayland = bool(str(e.get("WAYLAND_DISPLAY") or "").strip())
        has_x11 = bool(str(e.get("DISPLAY") or "").strip())
        is_headless = not (has_wayland or has_x11)
        can_open_browser = not is_headless

        raw_desk = " ".join(
            str(e.get(k) or "") for k in ("XDG_CURRENT_DESKTOP", "DESKTOP_SESSION", "XDG_SESSION_DESKTOP")
        ).lower()
        if is_headless:
            desktop_env = "headless"
        elif "hyprland" in raw_desk:
            desktop_env = "hyprland"
        elif "sway" in raw_desk:
            desktop_env = "sway"
        elif "gnome" in raw_desk:
            desktop_env = "gnome"
        elif "kde" in raw_desk or "plasma" in raw_desk:
            desktop_env = "kde"
        elif "xfce" in raw_desk:
            desktop_env = "xfce"
        elif has_wayland:
            desktop_env = "wayland"
        else:
            desktop_env = "x11"

        if has_wayland and which("wl-copy"):
            clipboard_backend = "wl-copy"
        elif which("xclip"):
            clipboard_backend = "xclip"
        elif which("xsel"):
            clipboard_backend = "xsel"
        elif which("wl-copy"):
            clipboard_backend = "wl-copy"
        else:
            clipboard_backend = "none"

    pv = sys.version_info
    return {
        "os_family": os_family,
        "sys_platform": plat,
        "arch": arch,
        "distro_id": distro_id,
        "distro_name": distro_name,
        "distro_version": distro_version,
        "linux_family": linux_family,
        "libc": libc,
        "init_system": init_system,
        "desktop_env": desktop_env,
        "is_headless": is_headless,
        "clipboard_backend": clipboard_backend,
        "can_open_browser": can_open_browser,
        "python_version": f"{pv.major}.{pv.minor}.{pv.micro}",
        "python_ok": (pv.major, pv.minor) >= (3, 11),
        "requires_glibc": False,
        "requires_systemd": False,
        "requires_package_manager": False,
    }


OVERRIDES_FILENAME = ".harness-models.json"
ALLOWED_TIERS: tuple[str, ...] = ("T0", "T1_fast", "T1", "T2", "T3")
ALLOWED_FIELDS: tuple[str, ...] = ("gemini4", "agy_slot", "gemini_cli", "vscode", "claude_cli", "codex_cli")

_EFFORT_MAP = {
    "low": "Bajo",
    "low_medium": "Bajo-Medio",
    "medium": "Medio",
    "high": "Alto",
    "very_high": "Muy Alto",
    "max": "Muy Alto",
}


def normalize_model_label(raw_model: str | None) -> tuple[str, str]:
    """Convert raw runtime model IDs into (display_name, effort_es)."""
    raw = str(raw_model or "").strip()
    if not raw:
        return ("Sin detectar", "N/A")
    low = raw.lower()
    effort_es = "Medio"
    for suffix, label in (
        ("-very-high", "Muy Alto"),
        ("-xhigh", "Muy Alto"),
        ("-high", "Alto"),
        ("-medium", "Medio"),
        ("-med", "Medio"),
        ("-low", "Bajo"),
        ("-fast", "Bajo-Medio"),
        ("-thinking", "Alto"),
    ):
        if low.endswith(suffix):
            effort_es = label
            low = low[: -len(suffix)]
            break

    family_map = (
        ("gemini-4-hydrogen", "Gemini 4 Hydrogen"),
        ("gemini-4-argon", "Gemini Helium"),
        ("gemini-4-neon", "Gemini 4 Neon"),
        ("gemini-4-carbon", "Gemini 4 Carbon"),
        ("gemini-helium", "Gemini Helium"),
        ("gemini-pro-orchestrator-neon", "Orchestrator (Neon)"),
        ("gemini-pro-orchestrator", "Orchestrator (Carbon)"),
        ("gemini-2.5-flash-lite", "Gemini 2.5 Flash Lite"),
        ("gemini-2.5-flash", "Gemini 2.5 Flash"),
        ("gemini-2.5-pro", "Gemini 2.5 Pro"),
        ("claude-opus-5-5", "Claude Opus 5.5"),
        ("claude-sonnet-5-5", "Claude Sonnet 5.5"),
        ("claude-opus", "Claude Opus"),
        ("claude-sonnet", "Claude Sonnet"),
        ("claude-haiku", "Claude Haiku"),
        ("gpt-5-codex-mini", "GPT-5 Codex Mini"),
        ("gpt-5-codex", "GPT-5 Codex"),
        ("gpt-5-mini", "GPT-5 Mini"),
        ("gpt-5", "GPT-5"),
    )
    for prefix, display in family_map:
        if low.startswith(prefix):
            return (display, effort_es)

    cleaned = re.sub(r"[-_]+", " ", low).strip().title()
    return (cleaned or raw, effort_es)


def _candidate_transcript_files(conversation_id: str | None = None) -> list[tuple[str, Path]]:
    """Locate Antigravity transcript.jsonl files safely (supports test env override)."""
    env_dir = os.environ.get("IT_ENGINE_LAB_TRANSCRIPT_DIR", "").strip()
    roots: list[Path] = []
    if env_dir:
        roots.append(Path(env_dir))
    else:
        roots.append(Path.home() / ".gemini" / "antigravity" / "brain")

    found: list[tuple[float, str, Path]] = []
    for root in roots:
        if not root.exists():
            continue
        direct = root / "transcript.jsonl"
        if direct.is_file():
            try:
                found.append((direct.stat().st_mtime, conversation_id or root.name, direct))
            except OSError:
                pass
        if conversation_id:
            conv_log = root / conversation_id / ".system_generated" / "logs" / "transcript.jsonl"
            if conv_log.is_file():
                try:
                    found.append((conv_log.stat().st_mtime, conversation_id, conv_log))
                except OSError:
                    pass
                continue
        for pattern in ("*/.system_generated/logs/transcript.jsonl", "*/transcript.jsonl"):
            for log_file in root.glob(pattern):
                if not log_file.is_file():
                    continue
                conv_name = log_file.parents[2].name if log_file.parent.name == "logs" else log_file.parent.name
                if conversation_id and conv_name != conversation_id:
                    continue
                try:
                    found.append((log_file.stat().st_mtime, conv_name, log_file))
                except OSError:
                    continue
    found.sort(key=lambda item: item[0], reverse=True)
    return [(cid, path) for _, cid, path in found]


def _tail_read_lines(path: Path, max_bytes: int = 262_144, tail_lines: int = 120) -> list[str]:
    """Read up to max_bytes from the end of a file without loading multi-MB transcripts."""
    try:
        size = path.stat().st_size
        with path.open("rb") as fh:
            if size > max_bytes:
                fh.seek(size - max_bytes)
                raw = fh.read()
                lines = raw.splitlines()[1:]  # drop potentially truncated first line
            else:
                lines = fh.read().splitlines()
    except OSError:
        return []
    return [ln.decode("utf-8", errors="replace") for ln in lines[-tail_lines:] if ln.strip()]


def read_antigravity_transcript_telemetry(
    conversation_id: str | None = None,
    tail_lines: int = 120,
) -> dict[str, Any]:
    """Extract active model and token/cache telemetry from Antigravity transcript.jsonl."""
    base: dict[str, Any] = {
        "available": False,
        "conversation_id": conversation_id or "",
        "transcript_path": "",
        "active_model_raw": "",
        "active_model_display": "Sin detectar",
        "active_effort_es": "N/A",
        "models_seen": [],
        "response_count": 0,
        "input_tokens": 0,
        "cache_read_tokens": 0,
        "output_tokens": 0,
        "latest_context_tokens": 0,
        "cache_hit_pct": 0.0,
    }
    candidates = _candidate_transcript_files(conversation_id)
    if not candidates:
        return base

    cid, t_path = candidates[0]
    lines = _tail_read_lines(t_path, max_bytes=262_144, tail_lines=max(10, int(tail_lines)))
    if not lines:
        return base

    models_seen: list[str] = []
    seen_set: set[str] = set()
    active_raw = ""
    input_total = 0
    cache_total = 0
    output_total = 0
    latest_ctx = 0
    resp_count = 0

    for line in lines:
        try:
            obj = json.loads(line)
        except Exception:
            continue
        if not isinstance(obj, dict):
            continue
        raw_model = str(obj.get("model") or "").strip()
        usage = obj.get("usage") if isinstance(obj.get("usage"), dict) else {}
        inp = obj.get("input_tokens") if obj.get("input_tokens") is not None else usage.get("input_tokens")
        cache = (
            obj.get("cache_read_tokens")
            if obj.get("cache_read_tokens") is not None
            else usage.get("cache_read_tokens")
        )
        out = obj.get("output_tokens") if obj.get("output_tokens") is not None else usage.get("output_tokens")

        if raw_model:
            active_raw = raw_model
            if raw_model not in seen_set:
                seen_set.add(raw_model)
                models_seen.append(raw_model)

        has_tok = any(isinstance(v, (int, float)) for v in (inp, cache, out))
        if has_tok:
            i_val = max(0, int(inp or 0))
            c_val = max(0, int(cache or 0))
            o_val = max(0, int(out or 0))
            input_total += i_val
            cache_total += c_val
            output_total += o_val
            latest_ctx = i_val + c_val
            resp_count += 1

    denom = input_total + cache_total
    cache_hit_pct = round((cache_total / denom) * 100.0, 1) if denom > 0 else 0.0
    display, effort_es = normalize_model_label(active_raw)
    return {
        "available": bool(active_raw or resp_count > 0),
        "conversation_id": cid,
        "transcript_path": str(t_path),
        "active_model_raw": active_raw,
        "active_model_display": display,
        "active_effort_es": effort_es,
        "models_seen": models_seen,
        "response_count": resp_count,
        "input_tokens": input_total,
        "cache_read_tokens": cache_total,
        "output_tokens": output_total,
        "latest_context_tokens": latest_ctx,
        "cache_hit_pct": cache_hit_pct,
    }


def _read_json_model_field(path: Path, keys: tuple[str, ...]) -> str:
    """Read ONLY explicit non-secret model keys from a JSON settings file."""
    if not path.is_file():
        return ""
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return ""
    if not isinstance(data, dict):
        return ""
    for k in keys:
        val = data.get(k)
        if isinstance(val, str) and val.strip():
            return val.strip()[:100]
        if isinstance(val, dict):
            nested = val.get("name") or val.get("default")
            if isinstance(nested, str) and nested.strip():
                return nested.strip()[:100]
    return ""


def _read_codex_model_toml(path: Path) -> str:
    """Read ONLY the `model = "..."` field from ~/.codex/config.toml (never keys/env)."""
    if not path.is_file():
        return ""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")[:16_384]
    except OSError:
        return ""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        m = re.match(r'^model\s*=\s*["\']([^"\']{1,100})["\']', stripped)
        if m:
            return m.group(1).strip()
    return ""


def _find_binary(names: tuple[str, ...], extra_paths: tuple[Path, ...] = ()) -> str:
    for name in names:
        hit = shutil.which(name)
        if hit:
            return hit
    for cand in extra_paths:
        if cand.is_file():
            return str(cand)
    return ""


def _probe_ollama_models(ollama_bin: str) -> list[str]:
    if not ollama_bin:
        return []
    try:
        res = subprocess.run(
            [ollama_bin, "list"],
            capture_output=True,
            text=True,
            timeout=1.5,
        )
    except Exception:
        return []
    if res.returncode != 0 or not res.stdout:
        return []
    models: list[str] = []
    for idx, line in enumerate(res.stdout.splitlines()):
        stripped = line.strip()
        if not stripped or (idx == 0 and stripped.upper().startswith("NAME")):
            continue
        name = stripped.split()[0].strip()
        if name and name not in models:
            models.append(name[:80])
    return models[:20]


def _parse_agy_models_output(raw_text: str) -> tuple[list[dict[str, str]], list[str]]:
    rows: list[dict[str, str]] = []
    families: list[str] = []
    seen_fam: set[str] = set()
    for line in (raw_text or "").splitlines():
        s = line.strip()
        if not s or s.lower().startswith("fetching ") or s.lower().startswith("usage"):
            continue
        if "\t" in s:
            mid, lbl = s.split("\t", 1)
        else:
            parts = s.split(None, 1)
            mid = parts[0]
            lbl = parts[1] if len(parts) > 1 else parts[0]
        mid = mid.strip()
        lbl = lbl.strip()
        if not re.match(r"^[a-z0-9][a-z0-9._-]{2,80}$", mid, re.IGNORECASE):
            continue
        disp, eff_es = normalize_model_label(mid)
        fam = re.sub(r"\s*\([^)]*\)\s*$", "", lbl or disp).strip() or disp
        rows.append({"id": mid, "label": lbl or disp, "family": fam, "effort_es": eff_es})
        if fam and fam not in seen_fam:
            seen_fam.add(fam)
            families.append(fam)
    return rows, families


def _agy_models_cache_path() -> Path:
    env_pd = os.environ.get("PLUGIN_DATA", "").strip()
    base = Path(env_pd) if env_pd else (Path.home() / ".gemini" / "antigravity" / "plugin_data" / "it-engine-lab")
    return base / "agy-models-cache.json"


def detect_agy_available_models(agy_bin: str | None = None, ttl: int = 300) -> dict[str, Any]:
    """Query `agy models` (cached 5 min) so new models (Helium, Orchestrator, Claude 5.5) auto-appear."""
    mock_out = os.environ.get("IT_ENGINE_LAB_AGY_MODELS_MOCK")
    if mock_out is not None:
        rows, fams = _parse_agy_models_output(mock_out)
        return {"models": rows, "families": fams, "source": "mock"}
    if os.environ.get("IT_ENGINE_LAB_OFFLINE_DETECT") == "1":
        return {"models": [], "families": [], "source": "offline"}

    cache_p = _agy_models_cache_path()
    try:
        import time as _t

        if cache_p.is_file() and (_t.time() - cache_p.stat().st_mtime) < ttl:
            cached = json.loads(cache_p.read_text(encoding="utf-8", errors="replace"))
            if isinstance(cached, dict) and isinstance(cached.get("models"), list):
                return cached
    except Exception:
        pass

    home = Path.home()
    bin_path = agy_bin or _find_binary(
        ("agy", "agy.exe"),
        (
            home / ".gemini" / "bin" / "agy.exe",
            home / ".gemini" / "bin" / "agy",
            home / ".local" / "bin" / "agy",
        ),
    )
    if not bin_path:
        return {"models": [], "families": [], "source": "missing"}
    try:
        res = subprocess.run([bin_path, "models"], capture_output=True, text=True, timeout=3.0)
        rows, fams = _parse_agy_models_output((res.stdout or "") + "\n" + (res.stderr or ""))
    except Exception:
        return {"models": [], "families": [], "source": "error"}

    out = {"models": rows, "families": fams, "source": "agy models"}
    if rows:
        try:
            cache_p.parent.mkdir(parents=True, exist_ok=True)
            cache_p.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8", newline="\n")
        except Exception:
            pass
    return out


def detect_local_runtimes(
    conversation_id: str | None = None,
    include_ollama: bool = True,
) -> dict[str, Any]:
    """Detect installed local AI CLIs/IDEs and live Antigravity model/token telemetry."""
    home = Path.home()
    agy_bin = _find_binary(
        ("agy", "agy.exe"),
        (
            home / ".gemini" / "bin" / "agy.exe",
            home / ".gemini" / "bin" / "agy",
            home / ".local" / "bin" / "agy",
        ),
    )
    vscode_bin = _find_binary(("code", "code.cmd", "code.exe"))
    cursor_bin = _find_binary(("cursor", "cursor.cmd", "cursor.exe"))
    gemini_bin = _find_binary(("gemini", "gemini.cmd", "gemini.exe"))
    claude_bin = _find_binary(("claude", "claude.cmd", "claude.exe"))
    codex_bin = _find_binary(("codex", "codex.cmd", "codex.exe"))
    ollama_bin = _find_binary(("ollama", "ollama.exe"))

    gemini_model = _read_json_model_field(home / ".gemini" / "settings.json", ("model", "defaultModel"))
    claude_model = _read_json_model_field(home / ".claude" / "settings.json", ("model", "defaultModel"))
    codex_model = _read_codex_model_toml(home / ".codex" / "config.toml")
    ollama_models = _probe_ollama_models(ollama_bin) if (include_ollama and ollama_bin) else []
    live = read_antigravity_transcript_telemetry(conversation_id=conversation_id)
    agy_cat = detect_agy_available_models(agy_bin=agy_bin or None)

    runtimes: list[dict[str, Any]] = [
        {
            "id": "antigravity",
            "label": "Antigravity (agy)",
            "installed": bool(agy_bin or live.get("available")),
            "path": agy_bin,
            "configured_model": live.get("active_model_raw") or "",
            "display_model": live.get("active_model_display") if live.get("available") else "",
            "source": "transcript.jsonl" if live.get("available") else ("binary" if agy_bin else ""),
        },
        {
            "id": "vscode",
            "label": "VS Code",
            "installed": bool(vscode_bin),
            "path": vscode_bin,
            "configured_model": "",
            "display_model": "",
            "source": "binary" if vscode_bin else "",
        },
        {
            "id": "cursor",
            "label": "Cursor",
            "installed": bool(cursor_bin),
            "path": cursor_bin,
            "configured_model": "",
            "display_model": "",
            "source": "binary" if cursor_bin else "",
        },
        {
            "id": "gemini_cli",
            "label": "Gemini CLI",
            "installed": bool(gemini_bin or gemini_model),
            "path": gemini_bin,
            "configured_model": gemini_model,
            "display_model": normalize_model_label(gemini_model)[0] if gemini_model else "",
            "source": "settings.json" if gemini_model else ("binary" if gemini_bin else ""),
        },
        {
            "id": "claude_cli",
            "label": "Claude Code",
            "installed": bool(claude_bin or claude_model),
            "path": claude_bin,
            "configured_model": claude_model,
            "display_model": normalize_model_label(claude_model)[0] if claude_model else "",
            "source": "settings.json" if claude_model else ("binary" if claude_bin else ""),
        },
        {
            "id": "codex_cli",
            "label": "Codex CLI",
            "installed": bool(codex_bin or codex_model),
            "path": codex_bin,
            "configured_model": codex_model,
            "display_model": normalize_model_label(codex_model)[0] if codex_model else "",
            "source": "config.toml" if codex_model else ("binary" if codex_bin else ""),
        },
        {
            "id": "ollama",
            "label": "Ollama (Local)",
            "installed": bool(ollama_bin),
            "path": ollama_bin,
            "configured_model": ollama_models[0] if ollama_models else "",
            "display_model": f"{len(ollama_models)} locales" if ollama_models else "",
            "models": ollama_models,
            "source": "ollama list" if ollama_models else ("binary" if ollama_bin else ""),
        },
    ]

    return {
        "detected_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "platform": detect_platform_profile(),
        "runtimes": runtimes,
        "installed_ids": [r["id"] for r in runtimes if r["installed"]],
        "antigravity_live": live,
        "agy_available_models": agy_cat.get("models", []),
        "agy_model_families": agy_cat.get("families", []),
        "ollama_models": ollama_models,
        "notes": (
            "Antigravity main-chat model selector is read-only from hooks; "
            "adaptive switching applies to subagent tiers (flash_lite/flash/pro) "
            "and CLI/IDE overrides via .harness-models.json."
        ),
    }


def _overrides_path(project_root: Path) -> Path:
    return project_root / OVERRIDES_FILENAME


def load_model_overrides(project_root: Path | None = None) -> dict[str, dict[str, str]]:
    """Load optional per-repo .harness-models.json tier overrides cleanly."""
    if project_root is None:
        return {}
    for cand in (_overrides_path(project_root), project_root / "harness" / OVERRIDES_FILENAME):
        if not cand.is_file():
            continue
        try:
            data = json.loads(cand.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            return {}
        if not isinstance(data, dict):
            return {}
        raw_tiers = data.get("tiers") if isinstance(data.get("tiers"), dict) else data
        clean: dict[str, dict[str, str]] = {}
        for tier, vals in raw_tiers.items():
            if tier not in ALLOWED_TIERS or not isinstance(vals, dict):
                continue
            entry: dict[str, str] = {}
            for field in ALLOWED_FIELDS:
                v = vals.get(field)
                if isinstance(v, str) and v.strip():
                    entry[field] = v.strip()[:100]
            if entry:
                clean[tier] = entry
        return clean
    return {}


def save_model_overrides(project_root: Path, overrides: dict[str, dict[str, str]]) -> Path:
    """Persist sanitized tier overrides into <project_root>/.harness-models.json."""
    clean_tiers: dict[str, dict[str, str]] = {}
    for tier, vals in (overrides or {}).items():
        if tier not in ALLOWED_TIERS or not isinstance(vals, dict):
            continue
        entry = {
            k: str(v).strip()[:100]
            for k, v in vals.items()
            if k in ALLOWED_FIELDS and isinstance(v, str) and v.strip()
        }
        if entry:
            clean_tiers[tier] = entry

    target = _overrides_path(project_root)
    payload = {
        "schema_version": 1,
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tiers": clean_tiers,
    }
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return target


def sync_detected_models(project_root: Path, apply: bool = False) -> dict[str, Any]:
    """Build (and optionally write) .harness-models.json from detected CLI/runtime models."""
    detected = detect_local_runtimes()
    existing = load_model_overrides(project_root)
    proposed: dict[str, dict[str, str]] = {t: dict(v) for t, v in existing.items()}
    changes: list[str] = []

    by_id = {r["id"]: r for r in detected.get("runtimes", [])}
    mappings = (
        ("gemini_cli", "gemini_cli", ("T1_fast", "T1", "T2")),
        ("claude_cli", "claude_cli", ("T1", "T2")),
        ("codex_cli", "codex_cli", ("T1", "T2")),
    )
    for rt_id, field, tiers in mappings:
        rt = by_id.get(rt_id) or {}
        model_val = str(rt.get("configured_model") or "").strip()
        if not model_val:
            continue
        for tier in tiers:
            if proposed.get(tier, {}).get(field) != model_val:
                proposed.setdefault(tier, {})[field] = model_val
                changes.append(f"{tier}.{field} -> {model_val}")

    written_path = ""
    if apply and changes:
        written_path = str(save_model_overrides(project_root, proposed))
    elif apply and not _overrides_path(project_root).is_file():
        written_path = str(save_model_overrides(project_root, proposed))

    return {
        "ok": True,
        "applied": bool(apply),
        "path": written_path or str(_overrides_path(project_root)),
        "changes": changes,
        "tiers": proposed,
        "detected": detected,
    }


if __name__ == "__main__":
    print(json.dumps(detect_local_runtimes(), indent=2, ensure_ascii=False))
