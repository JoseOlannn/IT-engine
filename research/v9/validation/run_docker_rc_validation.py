#!/usr/bin/env python3
"""Entrypoint wrapper forwarding to research/v9/docker/run_docker_rc_validation.py."""

from __future__ import annotations

import runpy
from pathlib import Path

TARGET = Path(__file__).resolve().parents[1] / "docker" / "run_docker_rc_validation.py"

if __name__ == "__main__":
    runpy.run_path(str(TARGET), run_name="__main__")
