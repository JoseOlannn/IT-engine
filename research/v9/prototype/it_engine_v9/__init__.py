"""IT-ENGINE v9.0 (experimental alpha) — Autonomous Engineering Intelligence Platform.

Pure Python 3.11+ standard library prototype living strictly inside
`research/v9/prototype/` so the published v8.3.0 baseline remains untouched.
"""

from __future__ import annotations

V9_VERSION = "9.0.0-alpha.1"

from .security import SecurityLevel, SecurityDecision, SecurityPolicy  # noqa: E402
from .execution_fabric import (  # noqa: E402
    ExecutionBackend,
    ExecutionResult,
    LocalIsolatedBackend,
    DockerBackend,
)
from .verifier import IndependentVerifier, VerificationReport  # noqa: E402
from .memory import EngineeringMemory, MEMORY_STORES  # noqa: E402
from .intelligence import ProjectIntelligence  # noqa: E402
from .router import AdaptiveIntelligenceRouter, OutcomeTracker  # noqa: E402
from .core import (  # noqa: E402
    TaskState,
    VALID_TRANSITIONS,
    TaskSpec,
    OperationRecord,
    DagOrchestrator,
)
from .self_healing import SelfHealingEngine  # noqa: E402
from .control_center import EngineeringControlCenter  # noqa: E402

__all__ = [
    "V9_VERSION",
    "SecurityLevel",
    "SecurityDecision",
    "SecurityPolicy",
    "ExecutionBackend",
    "ExecutionResult",
    "LocalIsolatedBackend",
    "DockerBackend",
    "IndependentVerifier",
    "VerificationReport",
    "EngineeringMemory",
    "MEMORY_STORES",
    "ProjectIntelligence",
    "AdaptiveIntelligenceRouter",
    "OutcomeTracker",
    "TaskState",
    "VALID_TRANSITIONS",
    "TaskSpec",
    "OperationRecord",
    "DagOrchestrator",
    "SelfHealingEngine",
    "EngineeringControlCenter",
]
