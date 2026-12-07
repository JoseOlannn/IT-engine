#!/usr/bin/env python3
"""IT Engine Lab — Unified Secret Detection Engine (Constitution Art. IV, pure stdlib).

Shared by agy_hooks_src.py (PreInvocation prompt scan), harness_gates.py (Gate G4 credentials scan),
and harness_cli.py (pre-commit Git hook generator) so secret coverage never drifts.
"""

from __future__ import annotations

import re


# High-confidence provider key / credential patterns (safe for both prompt scan and credentials.md scan)
STRICT_SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("AWS access key", re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b")),
    (
        "AWS secret key",
        re.compile(
            r"(aws_secret_access_key|secret[ _-]?(access[ _-]?)?key)[^A-Za-z0-9]{1,6}[A-Za-z0-9/+]{30,}",
            re.IGNORECASE,
        ),
    ),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    (
        "GitHub token",
        re.compile(r"(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"),
    ),
    ("GitLab token", re.compile(r"glpat-[A-Za-z0-9_-]{20,}")),
    ("Slack token", re.compile(r"xox[abprs]-[A-Za-z0-9-]{10,}")),
    ("Stripe live/webhook key", re.compile(r"\b(sk_live|rk_live|whsec)_[A-Za-z0-9]{16,}\b")),
    ("HuggingFace token", re.compile(r"\bhf_[A-Za-z0-9]{24,}\b")),
    ("npm token", re.compile(r"\bnpm_[A-Za-z0-9]{24,}\b")),
    ("PyPI token", re.compile(r"\bpypi-[A-Za-z0-9_-]{32,}\b")),
    ("SendGrid API key", re.compile(r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{20,}\b")),
    ("API key (sk-...)", re.compile(r"sk-(ant-|proj-)?[A-Za-z0-9_-]{20,}")),
    ("Google API key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    (
        "Azure key",
        re.compile(
            r"AccountKey=[A-Za-z0-9/+=]{40,}|SharedAccessSignature=|sig=[A-Za-z0-9%/+=]{30,}"
        ),
    ),
    (
        "JWT",
        re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    ),
]

# Contextual assignment / URL patterns used in chat prompts & pre-commit checks
CONTEXTUAL_SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "password/token assignment",
        re.compile(
            r'(password|passwd|pwd|token|api[_-]?key|client[_-]?secret)[ "]*[:=][ "]*[^ "$<{][^ "]{7,}',
            re.IGNORECASE,
        ),
    ),
    ("credentials in a URL", re.compile(r"[a-z]+://[^/ :@]+:[^/ @]{6,}@", re.IGNORECASE)),
]

ALL_SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    *STRICT_SECRET_PATTERNS,
    *CONTEXTUAL_SECRET_PATTERNS,
]


def detect_secrets_in_text(text: str, strict_only: bool = False) -> list[str]:
    """Return unique secret category labels found in text without ever echoing secret values."""
    if not text:
        return []
    one_line = text.replace("\n", " ").replace("\r", " ")
    patterns = STRICT_SECRET_PATTERNS if strict_only else ALL_SECRET_PATTERNS
    found: list[str] = []
    for label, rx in patterns:
        if rx.search(one_line) and label not in found:
            found.append(label)
    if not strict_only:
        nosha = re.sub(r"([^A-Za-z0-9/+])[0-9a-f]{40}([^A-Za-z0-9/+=]|$)", r"\1<sha>\2", one_line)
        if (
            re.search(r"[^A-Za-z0-9/+][A-Za-z0-9/+]{40}([^A-Za-z0-9/+=]|$)", nosha)
            and re.search(r"(AKIA|ASIA|aws|secret)", one_line, re.IGNORECASE)
            and "AWS secret key" not in found
        ):
            found.append("AWS secret key")
    return found


def has_leaked_secret(text: str, strict_only: bool = True) -> bool:
    """Boolean check for Gate G4 credentials.md and pre-commit secret scanning."""
    return bool(detect_secrets_in_text(text, strict_only=strict_only))
