#!/usr/bin/env python3
"""IT Engine Lab — Pure-Stdlib ANSI Color, Box-Table & Progress Bar CLI Renderer (v6.3.0).

Supports Windows VT100 consoles automatically, falls back cleanly on cp1252 pipes,
and disables escape codes automatically when stdout is piped or NO_COLOR / --no-color is active.
"""

from __future__ import annotations

import os
import re
import sys


_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
_COLOR_OVERRIDE: bool | None = None
_VT_READY = False


def set_color_override(val: bool | None) -> None:
    """Force color output True/False (e.g. from --color / --no-color) or None for auto."""
    global _COLOR_OVERRIDE
    _COLOR_OVERRIDE = val


def _enable_win_vt100() -> None:
    global _VT_READY
    if _VT_READY or os.name != "nt":
        _VT_READY = True
        return
    try:
        import ctypes

        k32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle = k32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        if handle and handle != -1:
            mode = ctypes.c_uint32()
            if k32.GetConsoleMode(handle, ctypes.byref(mode)):
                k32.SetConsoleMode(handle, mode.value | 0x0004)  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
    except Exception:
        pass
    _VT_READY = True


def use_color() -> bool:
    if _COLOR_OVERRIDE is not None:
        if _COLOR_OVERRIDE:
            _enable_win_vt100()
        return _COLOR_OVERRIDE
    if os.environ.get("FORCE_COLOR") == "1" or os.environ.get("IT_ENGINE_LAB_COLOR") == "1":
        _enable_win_vt100()
        return True
    if "NO_COLOR" in os.environ or os.environ.get("IT_ENGINE_LAB_COLOR") == "0":
        return False
    try:
        is_tty = bool(sys.stdout.isatty())
    except Exception:
        is_tty = False
    if is_tty:
        _enable_win_vt100()
    return is_tty


def _use_unicode() -> bool:
    enc = (getattr(sys.stdout, "encoding", None) or "").lower()
    return "utf" in enc


def strip_ansi(text: str) -> str:
    return _ANSI_RE.sub("", text)


def _c(code: str, text: str) -> str:
    if not use_color():
        return text
    return f"\x1b[{code}m{text}\x1b[0m"


def bold(text: str) -> str:
    return _c("1", text)


def dim(text: str) -> str:
    return _c("90", text)


def gold(text: str) -> str:
    return _c("1;33", text)


def green(text: str) -> str:
    return _c("1;32", text)


def blue(text: str) -> str:
    return _c("1;34", text)


def cyan(text: str) -> str:
    return _c("36", text)


def amber(text: str) -> str:
    return _c("33", text)


def red(text: str) -> str:
    return _c("1;31", text)


_BADGE_FN = {
    "ok": green,
    "pass": green,
    "allow": green,
    "warn": amber,
    "ask": amber,
    "force_ask": amber,
    "err": red,
    "fail": red,
    "deny": red,
    "info": blue,
    "gold": gold,
    "accent": cyan,
}


def badge(label: str, kind: str = "info") -> str:
    fn = _BADGE_FN.get(kind.strip().lower(), blue)
    return fn(f"[{label}]")


def bar(value: float, total: float, width: int = 16, kind: str = "auto") -> str:
    pct = max(0.0, min(1.0, (float(value) / float(total)) if total > 0 else 0.0))
    filled = int(round(pct * width))
    u = _use_unicode()
    ch_full = "█" if u else "#"
    ch_empty = "░" if u else "-"
    if kind == "auto":
        k = "ok" if pct >= 0.75 else ("warn" if pct >= 0.45 else "err")
    else:
        k = kind
    fn = _BADGE_FN.get(k, green)
    return fn(ch_full * filled) + dim(ch_empty * (width - filled))


def _pad_vis(text: str, width: int, right: bool = False) -> str:
    vis = len(strip_ansi(text))
    gap = max(0, width - vis)
    return (" " * gap + text) if right else (text + " " * gap)


def header(title: str, subtitle: str = "", badge_txt: str = "", badge_kind: str = "ok") -> str:
    u = _use_unicode()
    tl, tr, bl, br, hz, vt = ("╭", "╮", "╰", "╯", "─", "│") if u else ("+", "+", "+", "+", "-", "|")
    line1 = bold(title) + (f"  {badge(badge_txt, badge_kind)}" if badge_txt else "")
    lines = [line1] + ([dim(subtitle)] if subtitle else [])
    w = max(54, min(104, max(len(strip_ansi(x)) for x in lines)))
    out = [gold(tl + hz * (w + 2) + tr)]
    for ln in lines:
        out.append(gold(vt) + " " + _pad_vis(ln, w) + " " + gold(vt))
    out.append(gold(bl + hz * (w + 2) + br))
    return "\n".join(out)


def kv_box(title: str, rows: list[tuple[str, str]], accent: str = "gold") -> str:
    u = _use_unicode()
    tl, tr, bl, br, hz, vt = ("╭", "╮", "╰", "╯", "─", "│") if u else ("+", "+", "+", "+", "-", "|")
    afn = _BADGE_FN.get(accent, gold)
    kw = max([len(strip_ansi(k)) for k, _ in rows] or [6])
    rendered = [f"{bold(_pad_vis(k, kw))}  {v}" for k, v in rows]
    w = max(48, len(strip_ansi(title)) + 4, *(len(strip_ansi(r)) for r in rendered))
    top_title = f" {title} "
    dash_rem = max(2, w + 2 - len(strip_ansi(top_title)))
    out = [afn(tl + hz) + bold(top_title) + afn(hz * max(0, dash_rem - 1) + tr)]
    for r in rendered:
        out.append(afn(vt) + " " + _pad_vis(r, w) + " " + afn(vt))
    out.append(afn(bl + hz * (w + 2) + br))
    return "\n".join(out)


def table(
    headers: list[str],
    rows: list[list[str]],
    title: str = "",
    right_cols: set[int] | None = None,
) -> str:
    u = _use_unicode()
    if u:
        tl, tm, tr, ml, mm, mr, bl, bm, br, hz, vt = ("┌", "┬", "┐", "├", "┼", "┤", "└", "┴", "┘", "─", "│")
    else:
        tl, tm, tr, ml, mm, mr, bl, bm, br, hz, vt = ("+", "+", "+", "+", "+", "+", "+", "+", "+", "-", "|")
    rset = right_cols or set()
    ncols = len(headers)
    widths = [len(strip_ansi(h)) for h in headers]
    for row in rows:
        for i in range(min(ncols, len(row))):
            widths[i] = max(widths[i], len(strip_ansi(str(row[i]))))

    def sep(lc: str, mc: str, rc: str) -> str:
        return dim(lc + mc.join(hz * (w + 2) for w in widths) + rc)

    out: list[str] = []
    if title:
        out.append(bold(title))
    out.append(sep(tl, tm, tr))
    hdr_cells = [bold(_pad_vis(headers[i], widths[i], i in rset)) for i in range(ncols)]
    out.append(dim(vt) + "".join(f" {hdr_cells[i]} {dim(vt)}" for i in range(ncols)))
    out.append(sep(ml, mm, mr))
    for row in rows:
        cells = [_pad_vis(str(row[i]) if i < len(row) else "", widths[i], i in rset) for i in range(ncols)]
        out.append(dim(vt) + "".join(f" {cells[i]} {dim(vt)}" for i in range(ncols)))
    out.append(sep(bl, bm, br))
    return "\n".join(out)
