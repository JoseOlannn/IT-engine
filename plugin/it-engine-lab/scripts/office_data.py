#!/usr/bin/env python3
"""IT Engine Lab — Live telemetry and Virtual Office state collector (pure stdlib)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from routing_engine import plugin_data_read_dirs  # noqa: E402


_GIT_CACHE: dict[str, dict[str, Any]] = {}


PHASES_META = [
    {"num": 1, "name": "Framing", "es": "Encuadre (Spec)", "gate": "G1", "artifact": "spec.md", "agents": ["planner"], "roles": ["role-project-manager", "role-solutions-architect"]},
    {"num": 2, "name": "Validation", "es": "Validación Crítica", "gate": "G2", "artifact": "spec.md", "agents": ["critic"], "roles": ["role-software-engineer"]},
    {"num": 3, "name": "Structuring", "es": "Arquitectura y Tareas", "gate": "G3", "artifact": "plan.md", "agents": ["planner", "critic", "researcher"], "roles": ["role-solutions-architect", "role-ux-ui"]},
    {"num": 4, "name": "Credentials", "es": "Accesos Read-Only", "gate": "G4", "artifact": "credentials.md", "agents": ["credential-checker"], "roles": ["role-devsecops", "role-sysadmin"]},
    {"num": 5, "name": "Development", "es": "Desarrollo [P]", "gate": "G5", "artifact": "tasks.md", "agents": ["implementer", "tester"], "roles": ["role-developer", "role-software-engineer", "role-data-engineer", "role-devops"]},
    {"num": 6, "name": "Test & Acceptance", "es": "Comité QA + Eval", "gate": "G6", "artifact": "test-plan.md", "agents": ["tester", "security-reviewer", "critic", "evaluator"], "roles": ["role-devsecops", "role-sre"]},
    {"num": 7, "name": "Finalization", "es": "Runbook y Retro", "gate": "G7", "artifact": "runbook.md", "agents": ["doc-writer", "retro"], "roles": ["role-sysops", "role-data-analyst"]},
]

DEPARTMENTS = [
    {
        "id": "suite-arquitectura",
        "name": "Despacho de Dirección y Arquitectura",
        "subtitle": "Framing, diseño cloud, ADRs y desglose de tareas",
        "accent": "indigo",
        "agents": [
            {
                "id": "planner",
                "title": "Planner",
                "tier": "T2",
                "model": "Gemini 4 Carbon",
                "phases": [1, 3],
                "icon": "blueprint",
                "tools": ["read_file", "write_file", "edit_file", "run_command", "search_web"],
                "duty": "Redacta spec.md, plan.md y desglosa tasks.md con contratos done/accept/verify.",
                "bubble": "Estructurando arquitectura y asignando niveles T0-T2...",
                "prompt": "Usa el subagente planner para redactar o revisar el spec/plan del proyecto actual.",
            },
            {
                "id": "architect",
                "title": "Architect-Sub",
                "tier": "T2",
                "model": "Gemini 4 Carbon",
                "phases": [1, 3],
                "icon": "blueprint",
                "tools": ["read_file", "run_command", "search_web"],
                "duty": "Diseña límites de módulos, topología cloud, trade-offs de escalabilidad y ADRs.",
                "bubble": "Definiendo límites, contratos y ADRs en contexto limpio...",
                "prompt": "Lanza el subagente architect para diseñar límites, ADRs y topología.",
            },
        ],
        "roles": [
            {"id": "role-solutions-architect", "label": "Solutions Architect", "desc": "AWS/Azure Well-Architected, HA/DR, costos"},
            {"id": "role-project-manager", "label": "Project Manager", "desc": "Alcance, riesgos, DoR/DoD, hitos"},
            {"id": "role-product-owner", "label": "Product Owner", "desc": "Historias, RICE/MoSCoW, Given/When/Then"},
        ],
    },
    {
        "id": "sala-critica",
        "name": "Sala de Crítica y Contratos",
        "subtitle": "Revisión adversarial en contexto limpio (sin sesgo)",
        "accent": "amber",
        "agents": [
            {
                "id": "critic",
                "title": "Critic",
                "tier": "T2",
                "model": "Gemini 4 Carbon",
                "phases": [2, 3, 6],
                "icon": "gavel",
                "tools": ["read_file", "run_command", "manage_task"],
                "duty": "Audita specs, rechaza verificaciones infalsificables y revisa diffs vs plan.",
                "bubble": "Buscando supuestos ocultos y contratos débiles...",
                "prompt": "Lanza el subagente critic para auditar el spec.md o el diff contra tasks.md.",
            }
        ],
        "roles": [],
    },
    {
        "id": "cuartel-ingenieria",
        "name": "Cuartel de Desarrollo e Investigación",
        "subtitle": "Implementación paralela [P], APIs, datos, ML y UX",
        "accent": "sky",
        "agents": [
            {
                "id": "implementer",
                "title": "Implementer",
                "tier": "T1",
                "model": "Gemini 4 Neon",
                "phases": [5],
                "icon": "code",
                "tools": ["read_file", "write_file", "edit_file", "run_command", "search_web"],
                "duty": "Ejecuta una tarea a la vez (o en paralelo con workspace=share) y verifica su contrato.",
                "bubble": "Construyendo código limpio y pasando checks locales...",
                "prompt": "Usa /parallel-workflows o lanza implementer sobre la siguiente tarea de tasks.md.",
            },
            {
                "id": "refactorer",
                "title": "Refactorer",
                "tier": "T1",
                "model": "Gemini 4 Neon",
                "phases": [5, 6],
                "icon": "code",
                "tools": ["read_file", "edit_file", "run_command"],
                "duty": "Divide monolitos en módulos claros, elimina duplicación y reduce complejidad manteniendo pruebas verdes.",
                "bubble": "Extrayendo helpers limpios sin alterar contratos ni tests...",
                "prompt": "Lanza refactorer para dividir módulos largos sin romper pruebas.",
            },
            {
                "id": "researcher",
                "title": "Researcher",
                "tier": "T1_fast",
                "model": "Gemini 4 Argon",
                "phases": [1, 3, 5],
                "icon": "search",
                "tools": ["read_file", "run_command", "search_web"],
                "duty": "Consulta documentación oficial actualizada, límites cloud, versiones y precios.",
                "bubble": "Verificando documentación oficial con citas reales...",
                "prompt": "Lanza researcher para validar límites de servicio o APIs oficiales.",
            },
        ],
        "roles": [
            {"id": "role-software-engineer", "label": "Software Engineer", "desc": "Diseño de módulos, APIs, refactors"},
            {"id": "role-developer", "label": "Developer", "desc": "Python, Go, Java, TypeScript, Bash"},
            {"id": "role-backend-api", "label": "Backend & API", "desc": "REST, GraphQL, gRPC, OAuth2, OpenAPI"},
            {"id": "role-frontend", "label": "Frontend Engineer", "desc": "React/Next/Vue, TS estricto, Core Web Vitals"},
            {"id": "role-ux-ui", "label": "UX/UI", "desc": "Flujos, accesibilidad, React/Tailwind"},
            {"id": "role-accessibility", "label": "Accessibility (a11y)", "desc": "WCAG 2.2 AA, teclado, ARIA y contraste"},
            {"id": "role-mobile", "label": "Mobile Engineer", "desc": "Android/Compose, iOS/SwiftUI, Flutter, offline"},
            {"id": "role-ai-engineer", "label": "AI & LLM Engineer", "desc": "Prompts, RAG, embeddings, evals"},
            {"id": "role-automation", "label": "Automation", "desc": "n8n, webhooks, cron, bots e integraciones"},
            {"id": "role-dba", "label": "DBA", "desc": "PostgreSQL/MySQL, índices, EXPLAIN ANALYZE"},
            {"id": "role-data-engineer", "label": "Data Engineer", "desc": "ETL/ELT, dbt, pipelines, calidad"},
            {"id": "role-data-analyst", "label": "Data Analyst", "desc": "SQL, KPIs, tableros"},
            {"id": "role-data-scientist", "label": "Data Scientist", "desc": "ML, experimentos, leakage"},
        ],
    },
    {
        "id": "lab-qa",
        "name": "Laboratorio de QA, Debug y Rendimiento",
        "subtitle": "Tests E2E, Playwright, raíz de fallos, profiling y caja negra",
        "accent": "emerald",
        "agents": [
            {
                "id": "tester",
                "title": "Tester",
                "tier": "T1",
                "model": "Gemini 4 Neon",
                "phases": [5, 6],
                "icon": "flask",
                "tools": ["read_file", "write_file", "edit_file", "run_command"],
                "duty": "Escribe pruebas unitarias/integración y re-verifica comandos de Fase 5 y 6.",
                "bubble": "Ejecutando suite con filtro de salida para ahorrar tokens...",
                "prompt": "Lanza tester para cubrir el test-plan.md y verificar regresiones.",
            },
            {
                "id": "debugger",
                "title": "Debugger",
                "tier": "T2",
                "model": "Gemini 4 Carbon",
                "phases": [5, 6],
                "icon": "search",
                "tools": ["read_file", "run_command", "edit_file", "manage_task"],
                "duty": "Aísla causa raíz exacta (reproduce -> stack -> fix mínimo + test de regresión).",
                "bubble": "Reproduciendo fallo y aislando causa raíz exacta...",
                "prompt": "Lanza el subagente debugger para investigar la causa raíz del fallo.",
            },
            {
                "id": "performance-profiler",
                "title": "Perf-Profiler",
                "tier": "T1",
                "model": "Gemini 4 Neon",
                "phases": [5, 6],
                "icon": "bolt",
                "tools": ["read_file", "run_command", "search_web"],
                "duty": "Mide latencia, memoria, consultas N+1 y tamaño de bundle antes/después.",
                "bubble": "Midiendo p95 y cuellos de botella antes de optimizar...",
                "prompt": "Lanza performance-profiler para perfilar latencia y consumo.",
            },
            {
                "id": "evaluator",
                "title": "Evaluator",
                "tier": "T2",
                "model": "Gemini 4 Carbon",
                "phases": [6],
                "icon": "eye",
                "tools": ["read_file", "write_file", "run_command", "browser"],
                "duty": "Prueba el sistema vivo desde fuera (HTTP, SQL, CLI, Chrome Browser); nunca promedia FAIL.",
                "bubble": "Probando el sistema real en ejecución desde el exterior...",
                "prompt": "Lanza evaluator contra la app en marcha según EVALUATION-RUBRIC.md.",
            },
        ],
        "roles": [
            {"id": "role-qa-automation", "label": "QA Automation", "desc": "Playwright, Cypress, E2E y contratos API"},
        ],
    },
    {
        "id": "bunker-secops",
        "name": "Búnker DevSecOps, Cloud y SRE",
        "subtitle": "Secretos, escáneres, credenciales read-only y operación",
        "accent": "rose",
        "agents": [
            {
                "id": "security-reviewer",
                "title": "Security Reviewer",
                "tier": "T2",
                "model": "Gemini 4 Carbon",
                "phases": [6],
                "icon": "shield",
                "tools": ["read_file", "run_command", "manage_task"],
                "duty": "Revisión DevSecOps de IAM, red, contenedores, IaC y código (checkov, trivy, semgrep).",
                "bubble": "Auditando IAM, secretos y exposición de red...",
                "prompt": "Lanza security-reviewer para auditar cambios antes de aprobar G6.",
            },
            {
                "id": "credential-checker",
                "title": "Credential Checker",
                "tier": "T1_fast",
                "model": "Gemini 4 Argon",
                "phases": [4],
                "icon": "key",
                "tools": ["read_file", "edit_file", "run_command"],
                "duty": "Valida conexiones externas en modo solo lectura sin imprimir ni guardar secretos.",
                "bubble": "Comprobando accesos read-only en cuentas y clusters...",
                "prompt": "Ejecuta /harness-credentials para validar las conexiones de Fase 4.",
            },
        ],
        "roles": [
            {"id": "role-devsecops", "label": "DevSecOps", "desc": "IAM least privilege, supply-chain, gates"},
            {"id": "role-api-security", "label": "API Security", "desc": "OWASP API Top 10, BOLA/IDOR, OAuth2/JWT"},
            {"id": "role-devops", "label": "DevOps", "desc": "CI/CD, Docker, Terraform, ArgoCD"},
            {"id": "role-sre", "label": "SRE", "desc": "SLIs/SLOs, autoscaling, incidentes"},
            {"id": "role-observability", "label": "Observability", "desc": "OpenTelemetry, Prometheus RED, trazas"},
            {"id": "role-incident-commander", "label": "Incident Cmdr", "desc": "SEV1-SEV3, contención, rollback, postmortem"},
            {"id": "role-cloud-finops", "label": "Cloud FinOps", "desc": "Presupuestos AWS/Azure/GCP y mix Gemini 4"},
            {"id": "role-sysops", "label": "SysOps", "desc": "Día-2, backups, costos, parches"},
            {"id": "role-sysadmin", "label": "SysAdmin", "desc": "Linux/Windows, firewall, systemd"},
        ],
    },
    {
        "id": "archivo-retro",
        "name": "Archivo de Runbooks y Retrospectiva",
        "subtitle": "Manuales basados en evidencia y mejora continua",
        "accent": "slate",
        "agents": [
            {
                "id": "doc-writer",
                "title": "Doc Writer",
                "tier": "T0",
                "model": "Gemini 4 Hydrogen",
                "phases": [7],
                "icon": "book",
                "tools": ["read_file", "write_file", "edit_file", "run_command"],
                "duty": "Redacta READMEs, notas de arquitectura y runbooks usando solo evidencia real.",
                "bubble": "Compilando runbook operativo desde audit.jsonl y tests...",
                "prompt": "Ejecuta /runbook para generar el manual operativo desde la evidencia.",
            },
            {
                "id": "release-manager",
                "title": "Release-Mgr",
                "tier": "T0",
                "model": "Gemini 4 Hydrogen",
                "phases": [7],
                "icon": "tag",
                "tools": ["read_file", "run_command", "write_file"],
                "duty": "Prepara versiones SemVer, changelogs basados en evidencia, checklists y notas de rollback.",
                "bubble": "Preparando changelog SemVer y checklist de release...",
                "prompt": "Lanza release-manager para preparar el changelog SemVer y plan de rollback.",
            },
            {
                "id": "retro",
                "title": "Retro",
                "tier": "T0",
                "model": "Gemini 4 Hydrogen",
                "phases": [7],
                "icon": "history",
                "tools": ["read_file", "write_file", "edit_file", "run_command"],
                "duty": "Extrae lecciones a LESSONS.md y propone parches concretos al harness.",
                "bubble": "Analizando métricas del proyecto para mejorar el harness...",
                "prompt": "Ejecuta /retro para cerrar el proyecto y registrar lecciones.",
            },
        ],
        "roles": [],
    },
    {
        "id": "growth-negocio",
        "name": "Growth, Marketing y Negocio",
        "subtitle": "Lanzamiento GTM, SEO, copy, ventas B2B, soporte, legal y finanzas",
        "accent": "amber",
        "agents": [
            {
                "id": "gtm-strategist",
                "title": "GTM-Strat",
                "tier": "T2",
                "model": "Gemini 4 Carbon",
                "phases": [1, 6, 7],
                "icon": "compass",
                "tools": ["read_file", "write_file", "run_command", "search_web", "manage_task"],
                "duty": "Audita posicionamiento, pricing, SEO técnico, analítica, privacidad y lanzamiento GTM.",
                "bubble": "Validando checklist pre-lanzamiento y GTM readiness...",
                "prompt": "Lanza gtm-strategist para auditar la salida a mercado.",
            },
            {
                "id": "business-analyst",
                "title": "Biz-Analyst",
                "tier": "T1",
                "model": "Gemini 4 Neon",
                "phases": [1, 3],
                "icon": "chart",
                "tools": ["read_file", "write_file", "edit_file", "run_command", "search_web"],
                "duty": "Traduce metas de negocio en casos de negocio, KPIs, flujos y requerimientos.",
                "bubble": "Mapeando caso de negocio y flujos funcionales...",
                "prompt": "Lanza business-analyst para estructurar requisitos de negocio.",
            },
        ],
        "roles": [
            {"id": "role-marketing-pm", "label": "Marketing PM", "desc": "Lanzamientos GTM, campañas y UTMs"},
            {"id": "role-growth-seo", "label": "Growth & SEO", "desc": "SEO técnico, JSON-LD, embudos AARRR"},
            {"id": "role-copywriter-brand", "label": "Copy & Brand", "desc": "Landing copy, emails, microcopy y tono"},
            {"id": "role-sales-revops", "label": "Sales RevOps", "desc": "Pricing B2B, CRM y LTV/CAC"},
            {"id": "role-customer-success", "label": "Cust Success", "desc": "Onboarding, FAQs, SLAs y retención"},
            {"id": "role-legal-compliance", "label": "Legal Tech", "desc": "GDPR/LFPDPPP, ToS, licencias OSS, SOC2"},
            {"id": "role-finance-bizops", "label": "Finance BizOps", "desc": "Presupuestos, unit economics y ROI"},
        ],
    },
]


def parse_progress(path: Path) -> tuple[dict[str, Any], list[str]]:
    if not path.is_file():
        return {"project": "none", "slug": "none", "phase": 0, "phase_status": "idle", "gates": {}, "next": ""}, []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    fm: dict[str, Any] = {"gates": {}}
    log_lines: list[str] = []
    if lines and lines[0].strip() == "---":
        for i, line in enumerate(lines[1:], 1):
            if line.strip() == "---":
                body_lines = lines[i + 1 :]
                break
            if ":" in line:
                k, v = line.split(":", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k == "phase":
                    try:
                        fm[k] = int(v)
                    except ValueError:
                        fm[k] = 0
                elif k == "gates" and v.startswith("{") and v.endswith("}"):
                    gates_map: dict[str, str] = {}
                    inner = v[1:-1].strip()
                    if inner:
                        for part in inner.split(","):
                            if ":" in part:
                                gk, gv = part.split(":", 1)
                                gates_map[gk.strip()] = gv.strip().strip('"').strip("'")
                    fm["gates"] = gates_map
                else:
                    fm[k] = v
        else:
            body_lines = []
        log_lines = [ln[2:].strip() for ln in body_lines if ln.startswith("- ")][-8:]
    return fm, log_lines


def parse_tasks(tasks_path: Path) -> list[dict[str, Any]]:
    if not tasks_path.is_file():
        return []
    lines = tasks_path.read_text(encoding="utf-8", errors="replace").splitlines()
    tasks: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    for line in lines:
        m = re.match(r"^- \[([ xX!])\]\s+(.+)$", line)
        if m:
            if cur:
                tasks.append(cur)
            mark, title = m.group(1), m.group(2).strip()
            status = "done" if mark.lower() == "x" else ("blocked" if mark == "!" else "pending")
            tid_m = re.search(r"\b(T\d+(?:\.\d+)?)\b", title)
            cur = {
                "id": tid_m.group(1) if tid_m else f"T{len(tasks) + 1}",
                "title": title,
                "status": status,
                "parallel": "[P]" in title,
                "tier": "T1",
                "role": "role-developer",
                "verify": "",
            }
        elif cur and line.startswith("  "):
            s = line.strip()
            if "[P]" in s:
                cur["parallel"] = True
            t_m = re.search(r"\b(T[0-3])\b", s)
            if t_m:
                cur["tier"] = t_m.group(1)
            r_m = re.search(r"(role-[a-z-]+)", s)
            if r_m:
                cur["role"] = r_m.group(1)
            v_m = re.search(r"verify:\s*(.+)", s, re.IGNORECASE)
            if v_m:
                cur["verify"] = v_m.group(1).strip()
    if cur:
        tasks.append(cur)
    return tasks


def load_policy_summary(restrict_path: Path) -> dict[str, Any]:
    if not restrict_path.is_file():
        return {"total": 0, "deny": 0, "ask": 0, "sample_rules": []}
    deny_n = 0
    ask_n = 0
    rules: list[dict[str, str]] = []
    for raw in restrict_path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = raw.strip()
        if not s or s.startswith("#") or " ::: " not in s:
            continue
        parts = s.split(" ::: ", 2)
        if len(parts) != 3:
            continue
        dec = parts[0].strip().lower()
        if dec == "deny":
            deny_n += 1
        elif dec in ("ask", "force_ask"):
            ask_n += 1
        rules.append({"d": "deny" if dec == "deny" else "force_ask", "p": parts[1], "r": parts[2].strip()})
    return {"total": len(rules), "deny": deny_n, "ask": ask_n, "rules": rules}


def resolve_state_dir(project_root: Path, harness_root: Path) -> Path:
    if (project_root / "harness").is_dir():
        return project_root / "harness" / "state"
    proj_str = str(project_root.resolve())
    sanitized = re.sub(r"[^A-Za-z0-9_-]+", "_", proj_str).strip("_") or "project"
    digest = hashlib.sha256(proj_str.encode("utf-8", errors="replace")).hexdigest()[:8]
    sub_name = f"{sanitized[:48]}_{digest}"
    existing: list[tuple[float, Path]] = []
    for base_data in plugin_data_read_dirs():
        candidate = base_data / "state" / sub_name
        if candidate.is_dir():
            mtimes = [
                (candidate / fname).stat().st_mtime
                for fname in ("live-activity.json", "audit.jsonl")
                if (candidate / fname).is_file()
            ]
            existing.append((max(mtimes) if mtimes else 0.0, candidate))
    if existing:
        existing.sort(key=lambda pair: pair[0], reverse=True)
        return existing[0][1]
    return harness_root / "harness" / "state"


def infer_role_from_text(text: str) -> str:
    low = (text or "").lower()
    if any(tok in low for tok in ("architect", "adr", "topolog")):
        return "architect"
    if any(tok in low for tok in ("refactor", "split", "modular")):
        return "refactorer"
    if any(tok in low for tok in ("release", "changelog", "semver")):
        return "release-manager"
    if any(tok in low for tok in ("playwright", "cypress", "e2e", "qa-automation")):
        return "role-qa-automation"
    if any(tok in low for tok in ("debug", "traceback", "stack")):
        return "debugger"
    if any(tok in low for tok in ("perf", "benchmark", "latency", "profiler")):
        return "performance-profiler"
    if any(tok in low for tok in ("wcag", "aria", "a11y", "accessibility")):
        return "role-accessibility"
    if any(tok in low for tok in ("android", "kotlin", "swift", "flutter", "mobile", "compose")):
        return "role-mobile"
    if any(tok in low for tok in ("ux", "ui", ".html", ".css", "oficina", "office", "diseñ", "visual")):
        return "role-ux-ui"
    if any(tok in low for tok in ("react", "frontend", ".tsx", ".jsx", ".vue")):
        return "role-frontend"
    if any(tok in low for tok in ("bola", "idor", "owasp", "api-security")):
        return "role-api-security"
    if any(tok in low for tok in ("openapi", "graphql", "endpoint", "backend-api")):
        return "role-backend-api"
    if any(tok in low for tok in ("rag", "prompt", "embedding", "ai-engineer")):
        return "role-ai-engineer"
    if any(tok in low for tok in ("n8n", "webhook", "automation", "cron")):
        return "role-automation"
    if any(tok in low for tok in (".sql", "postgres", "dba", "migration")):
        return "role-dba"
    if any(tok in low for tok in ("product", "story", "backlog")):
        return "role-product-owner"
    if any(tok in low for tok in ("otel", "opentelemetry", "prometheus", "observability", "trace")):
        return "role-observability"
    if any(tok in low for tok in ("sev1", "incident", "postmortem", "rollback")):
        return "role-incident-commander"
    if any(tok in low for tok in ("test", "pytest", "eval", "validate")):
        return "tester"
    if any(tok in low for tok in ("readme", "doc", "runbook", "retro")):
        return "doc-writer"
    if any(tok in low for tok in ("secret", "guard", "security", "iam", "hook")):
        return "role-devsecops"
    if any(tok in low for tok in ("docker", "terraform", "k8s", "helm", "deploy", "git", "cursor", "vscode")):
        return "role-devops"
    if any(tok in low for tok in ("marketing-pm", "marketing", "campaña", "campaign", "utm")):
        return "role-marketing-pm"
    if any(tok in low for tok in ("growth-seo", "seo", "opengraph", "sitemap", "aarrr", "funnel")):
        return "role-growth-seo"
    if any(tok in low for tok in ("copywriter", "copywriting", "brand", "microcopy", "release notes")):
        return "role-copywriter-brand"
    if any(tok in low for tok in ("revops", "sales", "crm", "pricing", "ltv", "cac")):
        return "role-sales-revops"
    if any(tok in low for tok in ("customer-success", "onboarding", "faq", "churn", "soporte")):
        return "role-customer-success"
    if any(tok in low for tok in ("legal-compliance", "gdpr", "ccpa", "lfpdppp", "privacy", "soc2", "legal")):
        return "role-legal-compliance"
    if any(tok in low for tok in ("finance-bizops", "unit economics", "roi", "margin", "presupuesto")):
        return "role-finance-bizops"
    if any(tok in low for tok in ("gtm-strategist", "go-to-market", "gtm", "launch readiness")):
        return "gtm-strategist"
    if any(tok in low for tok in ("business-analyst", "business case", "bpmn")):
        return "business-analyst"
    if any(tok in low for tok in ("finops", "budget", "cost", "token")):
        return "role-cloud-finops"
    if any(tok in low for tok in ("spec", "plan", "tasks")):
        return "planner"
    return "role-developer"


def get_cached_git_info(project_root: Path) -> tuple[str, list[tuple[str, str]]]:
    key = str(project_root)
    now_t = time.time()
    cached = _GIT_CACHE.get(key)
    if cached and (now_t - float(cached.get("ts", 0.0))) < 15.0:
        return str(cached.get("branch", "")), list(cached.get("commits", []))
    branch = ""
    commits: list[tuple[str, str]] = []
    if (project_root / ".git").exists():
        try:
            br = subprocess.run(
                ["git", "-C", key, "rev-parse", "--abbrev-ref", "HEAD"],
                capture_output=True,
                text=True,
                timeout=1,
            )
            if br.returncode == 0:
                branch = br.stdout.strip()
            gp = subprocess.run(
                ["git", "-C", key, "log", "-n", "6", "--pretty=format:%cs|%s"],
                capture_output=True,
                text=True,
                timeout=1,
            )
            if gp.returncode == 0:
                for raw_ln in reversed(gp.stdout.splitlines()):
                    if "|" in raw_ln:
                        cdate, cmsg = raw_ln.split("|", 1)
                        commits.append((cdate.strip(), cmsg.strip()))
        except Exception:
            pass
    _GIT_CACHE[key] = {"ts": now_t, "branch": branch, "commits": commits}
    return branch, commits


def _normalize_real_model_bucket(slot: str, model_name: str) -> str:
    low_slot = (slot or "").strip().lower()
    low_name = (model_name or "").strip().lower()
    if low_slot == "flash_lite":
        return "Gemini 4 Hydrogen [flash_lite]"
    if low_slot == "flash":
        return "Gemini 4 Argon [flash]" if "argon" in low_name else "Gemini 4 Neon [flash]"
    if low_slot == "pro":
        return "Gemini 4 Carbon [pro]"
    if low_slot in ("inherit", "session"):
        return "Orquestador [inherit]"
    if "hydrogen" in low_name:
        return "Gemini 4 Hydrogen [flash_lite]"
    if "argon" in low_name:
        return "Gemini 4 Argon [flash]"
    if "neon" in low_name:
        return "Gemini 4 Neon [flash]"
    if "carbon" in low_name and "orquestador" not in low_name:
        return "Gemini 4 Carbon [pro]"
    return "Orquestador [inherit]"


def read_live_activity(state_dir: Path) -> dict[str, Any]:
    live_file = state_dir / "live-activity.json"
    tier_effort = {
        "T0": ("low", "Bajo"),
        "T1_fast": ("low_medium", "Bajo-Medio"),
        "T1": ("medium", "Medio"),
        "T2": ("high", "Alto"),
        "T3": ("very_high", "Muy Alto"),
    }
    default_live: dict[str, Any] = {
        "status": "idle",
        "active_agent": "orquestador",
        "caller": "",
        "callee": "",
        "active_tool": "",
        "active_target": "",
        "active_summary": "",
        "model_slot": "inherit",
        "model_name": "Gemini 4 Carbon",
        "tier": "T2",
        "effort": "high",
        "effort_es": "Alto",
        "current_focus": "",
        "steps": [],
        "updated_at": "",
        "stale_seconds": 999,
    }
    if not live_file.is_file():
        return default_live
    try:
        raw = json.loads(live_file.read_text(encoding="utf-8", errors="replace"))
        if not isinstance(raw, dict):
            return default_live
    except Exception:
        return default_live

    merged = {**default_live, **raw}
    eff_en, eff_es = tier_effort.get(str(merged.get("tier") or "T2"), ("high", "Alto"))
    if not raw.get("effort") or raw.get("effort") != eff_en:
        merged["effort"] = eff_en
    if not raw.get("effort_es") or raw.get("effort_es") != eff_es:
        merged["effort_es"] = eff_es
    stale = 0
    ts_str = str(merged.get("updated_at") or "").strip()
    if ts_str:
        try:
            dt_upd = datetime.strptime(ts_str, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            stale = max(0, int((datetime.now(timezone.utc) - dt_upd).total_seconds()))
        except Exception:
            stale = 0
    else:
        stale = 999
    merged["stale_seconds"] = stale
    if stale > 90 and merged.get("status") != "idle":
        merged["status"] = "idle"
        merged["caller"] = ""
        merged["callee"] = ""
    return merged


def collect_office_state(project_root: Path, harness_root: Path) -> dict[str, Any]:
    project_root = project_root.resolve()
    harness_root = harness_root.resolve()
    state_dir = resolve_state_dir(project_root, harness_root)

    progress, progress_logs = parse_progress(state_dir / "PROGRESS.md")
    phase_num = int(progress.get("phase") or 0)
    slug = str(progress.get("slug") or "none")
    proj_name_raw = str(progress.get("project") or "none")
    is_protocol_active = proj_name_raw not in ("", "none") and slug not in ("", "none")
    git_branch, cached_commits = get_cached_git_info(project_root)
    display_name = (
        proj_name_raw
        if is_protocol_active
        else f"{project_root.name or 'Workspace'} · Modo Tarea Rápida"
    )
    live_info = read_live_activity(state_dir)

    spec_dir = project_root / "harness" / "specs" / "projects" / slug
    artifacts: list[dict[str, Any]] = []
    for fname in ("spec.md", "deployment.md", "plan.md", "tasks.md", "credentials.md", "test-plan.md", "runbook.md"):
        fpath = spec_dir / fname
        artifacts.append(
            {
                "name": fname,
                "exists": slug != "none" and fpath.is_file() and fpath.stat().st_size > 0,
                "path": str(fpath) if slug != "none" else "",
            }
        )

    tasks = parse_tasks(spec_dir / "tasks.md") if slug != "none" else []

    audit_events: list[dict[str, Any]] = []
    audit_file = state_dir / "audit.jsonl"
    if audit_file.is_file():
        for ln in audit_file.read_text(encoding="utf-8", errors="replace").splitlines()[-80:]:
            ln = ln.strip()
            if not ln:
                continue
            try:
                audit_events.append(json.loads(ln))
            except Exception:
                pass

    agent_counts: dict[str, int] = {}
    agent_actions: dict[str, list[dict[str, str]]] = {}
    agent_last_model: dict[str, str] = {}
    agent_last_effort: dict[str, str] = {}
    tier_effort_es = {
        "T0": "Bajo",
        "T1_fast": "Bajo-Medio",
        "T1": "Medio",
        "T2": "Alto",
        "T3": "Muy Alto",
    }
    real_model_runs: dict[str, int] = {
        "Gemini 4 Hydrogen [flash_lite]": 0,
        "Gemini 4 Argon [flash]": 0,
        "Gemini 4 Neon [flash]": 0,
        "Gemini 4 Carbon [pro]": 0,
        "Orquestador [inherit]": 0,
    }
    activity_feed: list[dict[str, str]] = []
    recent_agents: list[str] = []
    route_counts: dict[str, int] = {"T0": 0, "T1_fast": 0, "T1": 0, "T2": 0, "T3": 0}
    recent_routes: list[dict[str, str]] = []
    guard_blocks = 0
    guard_asks = 0
    commands_ok = 0

    def record_action(
        aid: str,
        ts_val: str,
        kind_val: str,
        summary_val: str,
        target_val: str = "",
        source: str = "Audit en vivo",
        model_label: str = "",
        caller_val: str = "",
        callee_val: str = "",
        effort_label: str = "",
    ) -> None:
        if aid:
            agent_counts[aid] = agent_counts.get(aid, 0) + 1
            recent_agents.append(aid)
            if model_label:
                agent_last_model[aid] = model_label
            if effort_label:
                agent_last_effort[aid] = effort_label
            lst = agent_actions.setdefault(aid, [])
            lst.append(
                {
                    "ts": ts_val,
                    "kind": kind_val,
                    "summary": summary_val,
                    "target": target_val,
                    "source": source,
                    "model": model_label,
                    "effort": effort_label,
                }
            )
        activity_feed.append(
            {
                "ts": ts_val,
                "agent": aid or "orquestador",
                "kind": kind_val,
                "summary": summary_val,
                "target": target_val,
                "source": source,
                "model": model_label,
                "effort": effort_label,
                "caller": caller_val,
                "callee": callee_val,
            }
        )

    for ev in audit_events:
        kind = str(ev.get("event") or "")
        ts_val = str(ev.get("ts") or "")
        ev_slot = str(ev.get("model_slot") or ev.get("model") or "")
        ev_model = str(ev.get("model_name") or "")
        ev_tier = str(ev.get("tier") or "")
        ev_effort = str(ev.get("effort_es") or tier_effort_es.get(ev_tier, ""))
        ev_caller = str(ev.get("caller") or "")
        ev_callee = str(ev.get("callee") or "")
        if kind == "route":
            t_key = ev_tier if ev_tier in route_counts else "T2"
            rt_summary = str(ev.get("summary") or "")
            last_rt = recent_routes[-1] if recent_routes else None
            if not (last_rt and last_rt["tier"] == t_key and last_rt["summary"] == rt_summary[:85]):
                route_counts[t_key] = route_counts.get(t_key, 0) + 1
                recent_routes.append(
                    {
                        "ts": ts_val,
                        "tier": t_key,
                        "effort": ev_effort or tier_effort_es.get(t_key, "Alto"),
                        "model": ev_model or "Gemini 4 Carbon",
                        "slot": ev_slot or "pro",
                        "role": str(ev.get("type") or "orquestador"),
                        "summary": rt_summary[:85],
                    }
                )
            record_action(str(ev.get("type") or "orquestador"), ts_val, "route", f"Esfuerzo {ev_effort or tier_effort_es.get(t_key, 'Alto')} ({t_key}): {rt_summary[:65]}", "", "Audit en vivo", ev_model, effort_label=ev_effort)
        elif kind in ("agent", "skill", "edit"):
            at = str(ev.get("type") or "")
            summary = str(ev.get("summary") or ev.get("path") or (f"Ejecutó {at}" if at else kind))
            if kind == "agent" or ev_slot or ev_model:
                bucket = _normalize_real_model_bucket(ev_slot, ev_model)
                real_model_runs[bucket] = real_model_runs.get(bucket, 0) + 1
            record_action(at, ts_val, kind, summary, str(ev.get("path") or ""), "Audit en vivo", ev_model, ev_caller, ev_callee, ev_effort)
        elif kind == "guard":
            dec = str(ev.get("decision") or "")
            if dec == "deny":
                guard_blocks += 1
            elif dec in ("ask", "force_ask"):
                guard_asks += 1
            cmd_txt = str(ev.get("cmd") or ev.get("tool") or "")
            if cmd_txt:
                record_action("role-devsecops", ts_val, "guard", f"Guardrail ({dec}): {cmd_txt[:70]}", "", "Audit en vivo", "Gemini 4 Carbon", effort_label="Alto")
        elif kind == "command":
            cmd_txt = str(ev.get("cmd") or ev.get("command") or "")
            if not ev.get("error"):
                commands_ok += 1
            if cmd_txt:
                inferred = str(ev.get("type") or "") or infer_role_from_text(cmd_txt)
                if ev_slot or ev_model:
                    bucket = _normalize_real_model_bucket(ev_slot, ev_model)
                    real_model_runs[bucket] = real_model_runs.get(bucket, 0) + 1
                record_action(inferred, ts_val, "command", f"Ejecutó: {cmd_txt[:70]}", "", "Audit en vivo", ev_model, ev_caller, ev_callee, ev_effort)

    if len(activity_feed) < 6:
        for log_ln in progress_logs[-5:]:
            inferred = infer_role_from_text(log_ln)
            record_action(inferred, str(progress.get("updated") or ""), "progress", log_ln[:110], "PROGRESS.md", "Historial del repo")
        for cdate, cmsg in cached_commits:
            record_action(infer_role_from_text(cmsg), cdate, "commit", f"Commit: {cmsg[:85]}", "", "Historial del repo")
        try:
            recent_files: list[tuple[float, Path]] = []
            for base_sub in (project_root / "assets" / "office", project_root / "scripts", project_root):
                if base_sub.is_dir():
                    for fp in base_sub.iterdir() if base_sub == project_root else base_sub.rglob("*"):
                        if fp.is_file() and fp.suffix in (".py", ".html", ".css", ".js", ".md"):
                            recent_files.append((fp.stat().st_mtime, fp))
            for mtime, fp in sorted(recent_files, reverse=True)[:5]:
                rel = fp.relative_to(project_root).as_posix()
                ts_f = datetime.fromtimestamp(mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                record_action(infer_role_from_text(rel), ts_f, "workspace", f"Archivo actualizado: {rel}", rel, "Historial del repo")
        except Exception:
            pass

    last_five_agents = set(recent_agents[-5:])
    departments_out: list[dict[str, Any]] = []
    for dept in DEPARTMENTS:
        agents_out = []
        for ag in dept["agents"]:
            aid = ag["id"]
            if phase_num in ag["phases"] or aid in last_five_agents:
                st = "active"
            elif agent_counts.get(aid, 0) > 0:
                st = "standby"
            else:
                st = "idle"
            agents_out.append({**ag, "status": st, "dispatches": agent_counts.get(aid, 0)})
        departments_out.append({**dept, "agents": agents_out})

    decisions: list[str] = []
    dec_file = state_dir / "DECISIONS.md"
    if dec_file.is_file():
        decisions = [ln[3:].strip() for ln in dec_file.read_text(encoding="utf-8", errors="replace").splitlines() if ln.startswith("## ")][-6:]

    lessons: list[str] = []
    les_file = project_root / "harness" / "feedback" / "LESSONS.md"
    if les_file.is_file():
        lessons = [ln[2:].strip() for ln in les_file.read_text(encoding="utf-8", errors="replace").splitlines() if ln.startswith("- ")][-6:]

    proj_restrict = project_root / "harness" / "restrictions" / "critical-actions.txt"
    restrict_path = proj_restrict if proj_restrict.is_file() else (harness_root / "harness" / "restrictions" / "critical-actions.txt")
    policy = load_policy_summary(restrict_path)

    unverified_file = state_dir / ".unverified"
    unverified = unverified_file.is_file() and unverified_file.stat().st_size > 0
    snapshot_file = state_dir / "compact-snapshot.md"
    snapshot_text = snapshot_file.read_text(encoding="utf-8", errors="replace").strip() if snapshot_file.is_file() else ""

    skills_dir = project_root / ".agents" / "skills"
    if not skills_dir.is_dir():
        skills_dir = harness_root / "skills"
    skills_count = len([p for p in skills_dir.iterdir() if p.is_dir()]) if skills_dir.is_dir() else 29

    tier_to_model = {
        "T0": "Gemini 4 Hydrogen",
        "T1_fast": "Gemini 4 Argon",
        "T1": "Gemini 4 Neon",
        "T2": "Gemini 4 Carbon",
        "T3": "Gemini 4 Carbon",
    }
    roster_mix: dict[str, int] = {
        "Gemini 4 Hydrogen": 0,
        "Gemini 4 Argon": 0,
        "Gemini 4 Neon": 0,
        "Gemini 4 Carbon": 0,
    }
    model_mix: dict[str, int] = {
        "Gemini 4 Hydrogen": 0,
        "Gemini 4 Argon": 0,
        "Gemini 4 Neon": 0,
        "Gemini 4 Carbon": 0,
    }
    for staff_item in STAFF_DEFS:
        model_label = tier_to_model.get(staff_item["tier"], "Gemini 4 Neon")
        roster_mix[model_label] = roster_mix.get(model_label, 0) + 1
        dispatches = agent_counts.get(staff_item["id"], 0)
        if dispatches > 0:
            model_mix[model_label] = model_mix.get(model_label, 0) + dispatches
    test_log = state_dir / "last-test-output.log"
    test_log_bytes = test_log.stat().st_size if test_log.is_file() else 0
    saved_test_bytes = max(0, test_log_bytes - min(test_log_bytes, 1400))
    finops = {
        "roster_mix": roster_mix,
        "model_mix": model_mix,
        "real_model_runs": real_model_runs,
        "test_log_bytes": test_log_bytes,
        "saved_test_bytes": saved_test_bytes,
        "est_saved_tokens": saved_test_bytes // 4,
    }

    last_audit_ts = str(audit_events[-1].get("ts") or "") if audit_events else ""
    last_live_ts = str(live_info.get("updated_at") or "")
    live_stale = int(live_info.get("stale_seconds")) if last_live_ts else 999
    audit_stale = 999
    if last_audit_ts:
        try:
            dt_a = datetime.strptime(last_audit_ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            audit_stale = max(0, int((datetime.now(timezone.utc) - dt_a).total_seconds()))
        except Exception:
            audit_stale = 999
    stale_secs = min(live_stale, audit_stale)
    last_ev_ts = last_audit_ts if (last_audit_ts and audit_stale <= live_stale) else (last_live_ts or last_audit_ts)
    real_subagent_runs = sum(
        v for k, v in real_model_runs.items() if k != "Orquestador [inherit]"
    )
    health_info = {
        "hooks_alive": bool(live_info.get("updated_at") or audit_events) and stale_secs <= 300,
        "stale_seconds": stale_secs,
        "last_event_ts": last_ev_ts,
        "route_counts": route_counts,
        "recent_routes": list(reversed(recent_routes[-6:])),
        "real_subagent_runs": real_subagent_runs,
    }

    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "workspace": str(project_root),
        "workspace_name": project_root.name or str(project_root),
        "mode": "workspace" if (project_root / ".agents").is_dir() else "plugin",
        "project": {
            "name": proj_name_raw,
            "display_name": display_name,
            "is_protocol_active": is_protocol_active,
            "branch": git_branch,
            "slug": slug,
            "phase": phase_num,
            "phase_status": progress.get("phase_status", "idle"),
            "gates": progress.get("gates", {}),
            "next": progress.get("next", ""),
            "updated": progress.get("updated", ""),
            "logs": progress_logs,
        },
        "live": live_info,
        "phases": PHASES_META,
        "departments": departments_out,
        "staff": build_staff_profiles(agent_counts, agent_actions, agent_last_model, agent_last_effort),
        "artifacts": artifacts,
        "tasks": tasks,
        "audit": list(reversed(audit_events[-35:])),
        "activity_feed": list(reversed(activity_feed[-20:])),
        "metrics": {
            "skills_count": skills_count,
            "subagents_count": sum(1 for s in STAFF_DEFS if s.get("kind") == "subagent"),
            "roles_count": sum(1 for s in STAFF_DEFS if s.get("kind") == "role"),
            "staff_count": len(STAFF_DEFS),
            "policy_total": policy["total"],
            "policy_deny": policy["deny"],
            "policy_ask": policy["ask"],
            "guard_blocks": guard_blocks,
            "guard_asks": guard_asks,
            "commands_ok": commands_ok,
            "agent_runs": sum(agent_counts.values()),
            "unverified": unverified,
        },
        "finops": finops,
        "health": health_info,
        "policy_rules": policy.get("rules", []),
        "decisions": decisions,
        "lessons": lessons,
        "snapshot": snapshot_text,
    }


STAFF_DEFS: list[dict[str, Any]] = [
    {"id": "orquestador", "name": "Orquestador", "kind": "orchestrator", "tier": "T2", "effort": "Alto", "model": "Gemini 4 Carbon", "room": "suite-1", "shirt": "#18181b", "hair": "#1e293b", "skin": "#f1c27d", "accessory": "crown", "screen": "blueprint", "quips": ["Coordinando Fases 1-7 y compuertas G1-G7", "Asignando tiers Gemini 4 sin desperdicio", "Verificando evidencia antes de avanzar"], "phases": [1, 2, 3, 4, 5, 6, 7], "tools": ["update_steps", "invoke_subagent", "run_workflow", "ask_question"], "duty": "Orquestador principal del IT Engine Lab: coordina las 7 fases, selecciona roles/tiers y valida cada compuerta G1-G7.", "prompt": "/protocol status"},
    {"id": "planner", "name": "Planner", "kind": "subagent", "tier": "T2", "effort": "Alto", "model": "Gemini 4 Carbon", "room": "suite-2", "shirt": "#334155", "hair": "#3f2e21", "skin": "#ffdbac", "accessory": "tablet", "screen": "blueprint", "quips": ["Refinando spec.md y criterios de aceptación", "Dividiendo tareas [P] por tier", "Cero código sin contrato verify:"], "phases": [1, 3], "tools": ["read_file", "write_file", "edit_file", "run_command", "search_web"], "duty": "Redacta spec.md, plan.md y desglosa tasks.md con contratos done/accept/verify.", "prompt": "Usa el subagente planner para redactar o revisar el spec y plan del proyecto actual."},
    {"id": "architect", "name": "Architect-Sub", "kind": "subagent", "tier": "T2", "effort": "Alto", "model": "Gemini 4 Carbon", "room": "suite-2", "shirt": "#0f766e", "hair": "#27272a", "skin": "#e0ac69", "accessory": "tablet", "screen": "arch", "quips": ["Modelando límites, ADRs y topología", "Comparando trade-offs de escalabilidad", "Contexto limpio antes de implementar"], "phases": [1, 3], "tools": ["read_file", "run_command", "search_web"], "duty": "Subagente de arquitectura: diseña límites de módulos, modelos de datos, topología cloud y ADRs.", "prompt": "Lanza el subagente architect para evaluar límites, datos y ADRs."},
    {"id": "critic", "name": "Critic", "kind": "subagent", "tier": "T2", "effort": "Alto", "model": "Gemini 4 Carbon", "room": "suite-3", "shirt": "#92400e", "hair": "#0f172a", "skin": "#e0ac69", "accessory": "glasses", "screen": "diff", "quips": ["Buscando brechas en el diff...", "¿Dónde está la evidencia path:line?", "Compuerta estricta: sin promedios"], "phases": [2, 3, 6], "tools": ["read_file", "run_command", "manage_task"], "duty": "Revisor adversarial independiente: audita specs, rechaza verificaciones débiles y revisa diffs contra plan.md.", "prompt": "Lanza el subagente critic para auditar el spec.md o el diff actual contra tasks.md."},
    {"id": "security-reviewer", "name": "Security", "kind": "subagent", "tier": "T2", "effort": "Alto", "model": "Gemini 4 Carbon", "room": "suite-4", "shirt": "#881337", "hair": "#27272a", "skin": "#c68642", "accessory": "shield", "screen": "radar", "quips": ["Auditando IAM y cero secretos expuestos", "Revisando contenedores y reglas deny", "Pre-commit e higiene de tokens OK"], "phases": [6], "tools": ["read_file", "run_command", "manage_task"], "duty": "Revisor DevSecOps: audita IAM, red, secretos, contenedores, IaC y dependencias.", "prompt": "Lanza security-reviewer para realizar una auditoría DevSecOps completa."},
    {"id": "doc-writer", "name": "Doc-Writer", "kind": "subagent", "tier": "T0", "effort": "Bajo", "model": "Gemini 4 Hydrogen", "room": "reception", "shirt": "#52525b", "hair": "#5c3a21", "skin": "#f1c27d", "accessory": "quill", "screen": "docs", "quips": ["Escribiendo runbook con Hydrogen ultra rápido", "Solo comandos realmente ejecutados", "Manual operativo listo para handover"], "phases": [7], "tools": ["read_file", "write_file", "edit_file", "run_command"], "duty": "Redacta READMEs, notas de arquitectura y runbooks operativos desde evidencia real.", "prompt": "Ejecuta /runbook para generar el manual operativo basado en evidencia."},
    {"id": "release-manager", "name": "Release-Mgr", "kind": "subagent", "tier": "T0", "effort": "Bajo", "model": "Gemini 4 Hydrogen", "room": "reception", "shirt": "#3f3f46", "hair": "#1f2937", "skin": "#e0ac69", "accessory": "clipboard", "screen": "docs", "quips": ["Preparando changelog SemVer con evidencia", "Checklist de rollback verificado", "Etiqueta lista en Hydrogen"], "phases": [7], "tools": ["read_file", "run_command", "write_file"], "duty": "Prepara versiones SemVer, changelogs basados en pruebas/commits, checklists y notas de rollback.", "prompt": "Lanza release-manager para preparar el changelog SemVer y plan de rollback."},
    {"id": "retro", "name": "Retro", "kind": "subagent", "tier": "T0", "effort": "Bajo", "model": "Gemini 4 Hydrogen", "room": "reception", "shirt": "#57534e", "hair": "#1f2937", "skin": "#ffdbac", "accessory": "clipboard", "screen": "retro", "quips": ["Extrayendo lecciones a LESSONS.md", "Revisando audit.jsonl del proyecto", "¿Qué parches mejoran el harness?"], "phases": [7], "tools": ["read_file", "write_file", "edit_file", "run_command"], "duty": "Analiza audit.jsonl y DECISIONS.md al cierre para registrar lecciones en LESSONS.md.", "prompt": "Ejecuta /retro para cerrar el proyecto y generar mejoras al harness."},
    {"id": "credential-checker", "name": "Cred-Checker", "kind": "subagent", "tier": "T1_fast", "effort": "Bajo-Medio", "model": "Gemini 4 Argon", "room": "entrance", "shirt": "#7f1d1d", "hair": "#111827", "skin": "#8d5524", "accessory": "badge", "screen": "vault", "quips": ["Validando accesos en modo read-only", "Nunca imprimo ni guardo secretos", "Puesto de control G4 activo"], "phases": [4], "tools": ["read_file", "edit_file", "run_command"], "duty": "Valida conexiones externas en modo solo lectura sin imprimir ni guardar secretos.", "prompt": "Ejecuta /harness-credentials para verificar accesos en modo read-only."},
    {"id": "researcher", "name": "Researcher", "kind": "subagent", "tier": "T1_fast", "effort": "Bajo-Medio", "model": "Gemini 4 Argon", "room": "wood-cowork", "shirt": "#1e3a5f", "hair": "#4a3728", "skin": "#ffdbac", "accessory": "glasses", "screen": "web", "quips": ["Consultando docs oficiales y límites cloud", "Datos frescos con fuentes citadas", "Resumen <=30 líneas en Argon"], "phases": [1, 3, 5], "tools": ["read_file", "run_command", "search_web"], "duty": "Investiga límites cloud, APIs oficiales, precios y versiones con fuentes verificadas.", "prompt": "Lanza researcher para verificar documentación oficial y límites del stack."},
    {"id": "role-solutions-architect", "name": "Architect", "kind": "role", "tier": "T2", "effort": "Alto", "model": "Gemini 4 Carbon", "room": "wood-cowork", "shirt": "#1e293b", "hair": "#334155", "skin": "#e0ac69", "accessory": "tablet", "screen": "arch", "quips": ["Evaluando Well-Architected y HA/DR", "Comparando trade-offs en AWS/Azure", "ADRs y topología listos en pizarra"], "phases": [1, 3], "tools": ["role-solutions-architect"], "duty": "Arquitectura AWS/Azure Well-Architected, HA/DR, redes, identidad y estimación de costos.", "prompt": "Aplica la skill /role-solutions-architect para diseñar la arquitectura cloud."},
    {"id": "role-project-manager", "name": "Project-Mgr", "kind": "role", "tier": "T2", "effort": "Alto", "model": "Gemini 4 Carbon", "room": "wood-cowork", "shirt": "#334155", "hair": "#1e293b", "skin": "#f1c27d", "accessory": "clipboard", "screen": "kanban", "quips": ["Alineando hitos, riesgos y DoR/DoD", "Desbloqueando dependencias críticas", "Estado del sprint al día"], "phases": [1, 3, 7], "tools": ["role-project-manager"], "duty": "Alcance, desglose, dependencias, registro de riesgos y criterios DoR/DoD.", "prompt": "Aplica la skill /role-project-manager para organizar hitos y riesgos."},
    {"id": "role-ux-ui", "name": "UX-UI", "kind": "role", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "wood-cowork", "shirt": "#0f766e", "hair": "#7c2d12", "skin": "#ffdbac", "accessory": "visor", "screen": "ui", "quips": ["Cuidando contraste, tokens y micro-detalles", "Flujos accesibles sin fricción", "Estudio sobrio libre de ruido visual"], "phases": [3, 5], "tools": ["role-ux-ui"], "duty": "Flujos de usuario, arquitectura de información, accesibilidad, React y Tailwind.", "prompt": "Aplica la skill /role-ux-ui para revisar usabilidad, estados y accesibilidad."},
    {"id": "role-accessibility", "name": "A11y-WCAG", "kind": "role", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "wood-cowork", "shirt": "#115e59", "hair": "#27272a", "skin": "#c68642", "accessory": "glasses", "screen": "ui", "quips": ["Auditando WCAG 2.2 AA y foco por teclado", "Contrastes >= 4.5:1 verificados", "Semántica ARIA limpia en componentes"], "phases": [3, 5, 6], "tools": ["role-accessibility"], "duty": "Especialista WCAG 2.2 AA: navegación por teclado, foco, ARIA, lectores de pantalla y contraste.", "prompt": "Aplica /role-accessibility para auditar WCAG 2.2 AA y navegación por teclado."},
    {"id": "role-mobile", "name": "Mobile-Eng", "kind": "role", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "wood-cowork", "shirt": "#1e40af", "hair": "#0f172a", "skin": "#f1c27d", "accessory": "tablet", "screen": "ui", "quips": ["Compose y SwiftUI fluidos a 60fps", "Sincronización offline-first segura", "Deep links y releases móviles al día"], "phases": [3, 5], "tools": ["role-mobile"], "duty": "Ingeniería móvil: Android (Kotlin/Compose), iOS (Swift/SwiftUI), Flutter, React Native y sync offline.", "prompt": "Aplica /role-mobile para diseñar o construir la app móvil."},
    {"id": "role-data-engineer", "name": "Data-Eng", "kind": "role", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "wood-cowork", "shirt": "#155e75", "hair": "#0f172a", "skin": "#c68642", "accessory": "headphones", "screen": "etl", "quips": ["Pipelines idempotentes y sin duplicados", "Backfills verificados en dbt/Airflow", "Chequeando latencia y particiones"], "phases": [5], "tools": ["role-data-engineer"], "duty": "Pipelines ETL/ELT batch y streaming, Airflow/Dagster, dbt, calidad e idempotencia.", "prompt": "Aplica la skill /role-data-engineer para diseñar el pipeline de datos."},
    {"id": "role-data-analyst", "name": "Data-Analyst", "kind": "role", "tier": "T1_fast", "effort": "Bajo-Medio", "model": "Gemini 4 Argon", "room": "wood-cowork", "shirt": "#0d9488", "hair": "#3f2e21", "skin": "#f1c27d", "accessory": "glasses", "screen": "kpi", "quips": ["Validando SQL y KPIs contra fuente real", "Sin métricas inventadas en dashboards", "Cruces estadísticos verificados"], "phases": [7], "tools": ["role-data-analyst"], "duty": "SQL analítico, definición de métricas/KPIs, dashboards y validación estadística.", "prompt": "Aplica la skill /role-data-analyst para definir KPIs y consultas SQL."},
    {"id": "role-data-scientist", "name": "Data-Sci", "kind": "role", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "wood-cowork", "shirt": "#1e3a8a", "hair": "#18181b", "skin": "#8d5524", "accessory": "visor", "screen": "ml", "quips": ["Buscando fuga de datos (data leakage)", "Baseline simple antes de complejidad", "Evaluando métricas fuera de muestra"], "phases": [5], "tools": ["role-data-scientist"], "duty": "Modelado predictivo, feature engineering, baselines, leakage checks y MLOps.", "prompt": "Aplica la skill /role-data-scientist para evaluar el modelo o experimento."},
    {"id": "implementer", "name": "Implementer", "kind": "subagent", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "purple-lab", "shirt": "#0f766e", "hair": "#1e293b", "skin": "#f1c27d", "accessory": "headphones", "screen": "code", "quips": ["Una tarea S/M a la vez en Neon", "Código limpio + verify: antes de commit", "Listo para paralelo [P] en workspace=share"], "phases": [5], "tools": ["read_file", "write_file", "edit_file", "run_command", "search_web"], "duty": "Ejecuta una tarea de tasks.md a la vez (o en paralelo [P] en workspace=share) y verifica su contrato.", "prompt": "Usa /parallel-workflows o lanza implementer sobre la siguiente tarea de tasks.md."},
    {"id": "refactorer", "name": "Refactorer", "kind": "subagent", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "purple-lab", "shirt": "#3f6212", "hair": "#27272a", "skin": "#ffdbac", "accessory": "glasses", "screen": "diagram", "quips": ["Reduciendo complejidad sin cambiar conducta", "Extrayendo lógica repetida a helpers", "Manteniendo suite de pruebas en verde"], "phases": [5, 6], "tools": ["read_file", "edit_file", "run_command"], "duty": "Divide monolitos en módulos claros, elimina código duplicado y reduce complejidad manteniendo tests verdes.", "prompt": "Lanza el subagente refactorer para modularizar archivos largos."},
    {"id": "tester", "name": "Tester", "kind": "subagent", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "purple-lab", "shirt": "#166534", "hair": "#3f2e21", "skin": "#ffdbac", "accessory": "cap", "screen": "test", "quips": ["Suite al 100% sin tests relajados", "Filtrando logs largos -> ahorro tokens", "Re-verificando contrato ajeno"], "phases": [5, 6], "tools": ["read_file", "write_file", "edit_file", "run_command"], "duty": "Escribe pruebas unitarias/integración y re-verifica contratos con salida filtrada.", "prompt": "Lanza tester para ejecutar la estrategia de pruebas de Fase 6."},
    {"id": "evaluator", "name": "Evaluator", "kind": "subagent", "tier": "T2", "effort": "Alto", "model": "Gemini 4 Carbon", "room": "purple-lab", "shirt": "#14532d", "hair": "#0f172a", "skin": "#e0ac69", "accessory": "visor", "screen": "browser", "quips": ["Probando el sistema vivo desde fuera", "Rúbrica G6 estricta: 1 FAIL cierra gate", "Verificando UI y API en ejecución"], "phases": [6], "tools": ["read_file", "write_file", "run_command", "browser"], "duty": "Evaluador de aceptación caja negra: ejercita el sistema vivo (HTTP, SQL, CLI, Chrome Browser).", "prompt": "Lanza evaluator contra el sistema en marcha según EVALUATION-RUBRIC.md."},
    {"id": "role-software-engineer", "name": "Soft-Eng", "kind": "role", "tier": "T2", "effort": "Alto", "model": "Gemini 4 Carbon", "room": "purple-lab", "shirt": "#334155", "hair": "#27272a", "skin": "#c68642", "accessory": "glasses", "screen": "diagram", "quips": ["Interfaces claras, cero sobre-ingeniería", "Revisando acoplamiento y contratos", "Manteniendo módulos simples y probables"], "phases": [2, 3, 5], "tools": ["role-software-engineer"], "duty": "Diseño de módulos, interfaces, contratos, mantenibilidad y estrategia de refactor.", "prompt": "Aplica la skill /role-software-engineer para revisar diseño e interfaces."},
    {"id": "role-developer", "name": "Developer", "kind": "role", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "purple-lab", "shirt": "#1e3a5f", "hair": "#1f2937", "skin": "#ffdbac", "accessory": "headphones", "screen": "terminal", "quips": ["Tipado estricto y cero duplicación", "Reglas por lenguaje aplicadas al 100%", "Compilando y probando módulo"], "phases": [5], "tools": ["role-developer"], "duty": "Desarrollo en Python, Go, Java/Kotlin, TypeScript y Bash siguiendo reglas glob.", "prompt": "Aplica la skill /role-developer para implementar la funcionalidad."},
    {"id": "role-devops", "name": "DevOps", "kind": "role", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "purple-lab", "shirt": "#44403c", "hair": "#3b2f2f", "skin": "#f1c27d", "accessory": "cap", "screen": "cicd", "quips": ["Pipelines GitOps e IaC reproducibles", "Dry-run y plan antes de tocar cloud", "Contenedores mínimos y versionados"], "phases": [5, 6], "tools": ["role-devops"], "duty": "CI/CD (GitHub Actions, GitLab), Docker, Terraform/Bicep, Helm y GitOps.", "prompt": "Aplica la skill /role-devops para construir pipelines, Docker o IaC."},
    {"id": "role-devsecops", "name": "DevSecOps", "kind": "role", "tier": "T2", "effort": "Alto", "model": "Gemini 4 Carbon", "room": "purple-lab", "shirt": "#881337", "hair": "#111827", "skin": "#8d5524", "accessory": "shield", "screen": "sec", "quips": ["Minimum privilege IAM + SBOM firmado", "108 reglas de bloqueo vigilando CLI", "Cero secretos en repo o artefactos"], "phases": [4, 6], "tools": ["role-devsecops"], "duty": "Gates de seguridad, SBOM, least privilege, hardening y cumplimiento.", "prompt": "Aplica la skill /role-devsecops para endurecer pipelines y políticas IAM."},
    {"id": "role-api-security", "name": "API-Sec", "kind": "role", "tier": "T2", "effort": "Alto", "model": "Gemini 4 Carbon", "room": "purple-lab", "shirt": "#7f1d1d", "hair": "#18181b", "skin": "#e0ac69", "accessory": "shield", "screen": "sec", "quips": ["Blindando BOLA/IDOR y OWASP API Top 10", "Verificando JWT, JWKS y webhooks HMAC", "Pruebas negativas de autorización"], "phases": [3, 5, 6], "tools": ["role-api-security"], "duty": "Seguridad OWASP API Top 10, prevención BOLA/IDOR, hardening OAuth2/JWT y SSRF/CSRF.", "prompt": "Aplica /role-api-security para auditar autorización y OWASP API Top 10."},
    {"id": "role-sre", "name": "SRE", "kind": "role", "tier": "T2", "effort": "Alto", "model": "Gemini 4 Carbon", "room": "purple-lab", "shirt": "#134e4a", "hair": "#475569", "skin": "#e0ac69", "accessory": "visor", "screen": "metrics", "quips": ["SLOs, error budgets y alertas útiles", "Latencia p99 bajo presupuesto", "Revisando resiliencia y autoscaling"], "phases": [6, 7], "tools": ["role-sre"], "duty": "SLIs/SLOs, error budgets, observabilidad, autoscaling K8s y postmortems.", "prompt": "Aplica la skill /role-sre para definir SLOs, alertas y capacidad."},
    {"id": "role-observability", "name": "Observability", "kind": "role", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "purple-lab", "shirt": "#115e59", "hair": "#3f2e21", "skin": "#ffdbac", "accessory": "radar", "screen": "metrics", "quips": ["Trazas OpenTelemetry con trace_id vivo", "Métricas RED en Prometheus/Grafana", "Alertas por burn-rate sin ruido"], "phases": [5, 6, 7], "tools": ["role-observability"], "duty": "OpenTelemetry, logs JSON estructurados, métricas RED y alertas burn-rate por SLO.", "prompt": "Aplica /role-observability para instrumentar trazas, métricas y logs."},
    {"id": "role-incident-commander", "name": "Incident-Cmd", "kind": "role", "tier": "T3", "effort": "Muy Alto", "model": "Gemini 4 Carbon (+ /boost)", "room": "purple-lab", "shirt": "#9a3412", "hair": "#0f172a", "skin": "#f1c27d", "accessory": "megaphone", "screen": "radar", "quips": ["Conteniendo blast-radius en SEV1-SEV3", "Decidiendo rollback seguro con evidencia", "Postmortem sin culpa y acciones claras"], "phases": [6, 7], "tools": ["role-incident-commander"], "duty": "Respuesta SEV1-SEV3, contención rápida de impacto, triage de telemetría, rollback y postmortem.", "prompt": "Aplica /role-incident-commander para coordinar respuesta a incidentes SEV1-SEV3."},
    {"id": "role-sysops", "name": "SysOps", "kind": "role", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "purple-lab", "shirt": "#475569", "hair": "#1e293b", "skin": "#ffdbac", "accessory": "clipboard", "screen": "finops", "quips": ["Chequeando backups, cuotas y parches", "Operación día-2 estable y medible", "Mantenimiento y ventanas bajo control"], "phases": [7], "tools": ["role-sysops"], "duty": "Operación día-2 en AWS/Azure: monitoreo, backups, parches, derechos y costos.", "prompt": "Aplica la skill /role-sysops para revisar operación día-2 y costos."},
    {"id": "role-sysadmin", "name": "SysAdmin", "kind": "role", "tier": "T1_fast", "effort": "Bajo-Medio", "model": "Gemini 4 Argon", "room": "purple-lab", "shirt": "#334155", "hair": "#5c3a21", "skin": "#c68642", "accessory": "cap", "screen": "server", "quips": ["Racks con LEDs en verde en Estudio", "Firewall, systemd y discos saludables", "Host endurecido con Argon rápido"], "phases": [4, 5], "tools": ["role-sysadmin"], "duty": "Linux, Windows Server, systemd, firewall, acceso SSH y clusters locales.", "prompt": "Aplica la skill /role-sysadmin para administrar y endurecer hosts."},
    {"id": "debugger", "name": "Debugger", "kind": "subagent", "tier": "T2", "effort": "Alto", "model": "Gemini 4 Carbon", "room": "purple-lab", "shirt": "#991b1b", "hair": "#0f172a", "skin": "#f1c27d", "accessory": "magnifier", "screen": "diff", "quips": ["Reproduciendo bug antes de tocar código", "Aislando causa raíz path:line", "Agregando test de regresión exacto"], "phases": [5, 6], "tools": ["read_file", "run_command", "edit_file", "manage_task"], "duty": "Depuración sistemática de raíz: reproduce, aísla estado y añade test de regresión.", "prompt": "Lanza el subagente debugger para investigar la causa raíz del fallo."},
    {"id": "performance-profiler", "name": "Perf-Profiler", "kind": "subagent", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "purple-lab", "shirt": "#b45309", "hair": "#3f2e21", "skin": "#e0ac69", "accessory": "bolt", "screen": "metrics", "quips": ["Midiendo p95 y consultas N+1", "Comparando memoria antes vs. después", "Sin optimizar a ciegas sin perfilado"], "phases": [5, 6], "tools": ["read_file", "run_command", "search_web"], "duty": "Perfilado de latencia, memoria, consultas lentas y tamaño de bundles.", "prompt": "Lanza performance-profiler para medir y optimizar rendimiento."},
    {"id": "role-qa-automation", "name": "QA-Auto", "kind": "role", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "purple-lab", "shirt": "#15803d", "hair": "#1e293b", "skin": "#ffdbac", "accessory": "magnifier", "screen": "test", "quips": ["Flujos Playwright sin sleeps fijos", "Contratos API y regresión visual verdes", "Cero tests frágiles en CI"], "phases": [5, 6], "tools": ["role-qa-automation"], "duty": "Automatización E2E (Playwright/Cypress), contratos API y pruebas visuales.", "prompt": "Aplica la skill /role-qa-automation para crear pruebas E2E robustas."},
    {"id": "role-backend-api", "name": "Backend-API", "kind": "role", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "purple-lab", "shirt": "#1d4ed8", "hair": "#27272a", "skin": "#c68642", "accessory": "bolt", "screen": "code", "quips": ["Contratos OpenAPI y errores tipados", "Auth OAuth2, rate-limit e idempotencia", "Validando límites en cada endpoint"], "phases": [3, 5], "tools": ["role-backend-api"], "duty": "Diseño de APIs REST/GraphQL/gRPC, seguridad Auth0/JWT y tolerancia a fallos.", "prompt": "Aplica la skill /role-backend-api para diseñar o implementar endpoints."},
    {"id": "role-frontend", "name": "Frontend", "kind": "role", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "wood-cowork", "shirt": "#0f766e", "hair": "#4a3728", "skin": "#ffdbac", "accessory": "visor", "screen": "ui", "quips": ["React/Next/Vite tipado al 100%", "Core Web Vitals y cero layout shifts", "Estados loading/empty/error claros"], "phases": [3, 5], "tools": ["role-frontend"], "duty": "Interfaces modernas en React/Next/Vue, TypeScript estricto y rendimiento web.", "prompt": "Aplica la skill /role-frontend para construir componentes y vistas."},
    {"id": "role-ai-engineer", "name": "AI-Eng", "kind": "role", "tier": "T2", "effort": "Alto", "model": "Gemini 4 Carbon", "room": "ai-hub", "shirt": "#0e7490", "hair": "#0f172a", "skin": "#e0ac69", "accessory": "sparkles", "screen": "ml", "quips": ["Evals con dataset antes de tunear", "RAG con citas y cero inyecciones", "Ahorrando tokens por tier Gemini 4"], "phases": [3, 5, 6], "tools": ["role-ai-engineer"], "duty": "Prompts estructurados, RAG, embeddings, evaluaciones LLM y FinOps de IA.", "prompt": "Aplica la skill /role-ai-engineer para diseñar flujos RAG o evals LLM."},
    {"id": "role-automation", "name": "Automation", "kind": "role", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "ai-hub", "shirt": "#3f3f46", "hair": "#3f2e21", "skin": "#f1c27d", "accessory": "bolt", "screen": "cicd", "quips": ["Webhooks HMAC + reintentos backoff", "Conectando n8n, Slack y GitHub Actions", "Secretos fuera del flujo en vault"], "phases": [5, 7], "tools": ["role-automation"], "duty": "Workflows n8n, bots, webhooks seguros, cron jobs y automatización.", "prompt": "Aplica la skill /role-automation para automatizar flujos y webhooks."},
    {"id": "role-dba", "name": "DBA", "kind": "role", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "ai-hub", "shirt": "#0369a1", "hair": "#1f2937", "skin": "#8d5524", "accessory": "db", "screen": "kpi", "quips": ["EXPLAIN ANALYZE antes de indexar", "Migraciones expand->contract sin lock", "Backups PITR probados con restore"], "phases": [3, 5, 6], "tools": ["role-dba"], "duty": "PostgreSQL/MySQL/SQL Server: modelado, índices, tuning y migraciones seguras.", "prompt": "Aplica la skill /role-dba para optimizar SQL, índices o migraciones."},
    {"id": "role-cloud-finops", "name": "Cloud-FinOps", "kind": "role", "tier": "T1_fast", "effort": "Bajo-Medio", "model": "Gemini 4 Argon", "room": "ai-hub", "shirt": "#115e59", "hair": "#27272a", "skin": "#e0ac69", "accessory": "clipboard", "screen": "finops", "quips": ["Optimizando Hydrogen/Argon/Neon/Carbon", "Podando recursos ociosos y presupuestos", "Rightsizing K8s con métricas reales"], "phases": [3, 5, 7], "tools": ["role-cloud-finops"], "duty": "FinOps Cloud e IA: presupuestos AWS/Azure/GCP, rightsizing K8s y ruteo eficiente de tokens.", "prompt": "Aplica /role-cloud-finops para optimizar gasto cloud y consumo de tokens."},
    {"id": "role-product-owner", "name": "Product-Owner", "kind": "role", "tier": "T2", "effort": "Alto", "model": "Gemini 4 Carbon", "room": "wood-cowork", "shirt": "#9a3412", "hair": "#5c3a21", "skin": "#ffdbac", "accessory": "megaphone", "screen": "kanban", "quips": ["Historias Given/When/Then claras", "Priorizando MVP por impacto real", "Alineando alcance con el usuario"], "phases": [1, 2, 3], "tools": ["role-product-owner"], "duty": "Historias de usuario, criterios Given/When/Then y priorización MVP/RICE.", "prompt": "Aplica la skill /role-product-owner para definir historias y MVP."},
    {"id": "role-marketing-pm", "name": "Mktg-PM", "kind": "role", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "business-hub", "shirt": "#b45309", "hair": "#3f2e21", "skin": "#f1c27d", "accessory": "megaphone", "screen": "kpi", "quips": ["Alineando calendario GTM y campañas", "UTMs y medición listos antes de lanzar", "Coordinando Producto, Diseño y Ventas"], "phases": [1, 3, 7], "tools": ["role-marketing-pm"], "duty": "Marketing Project Manager: calendarios de lanzamiento GTM, briefs, UTMs y campañas.", "prompt": "Aplica /role-marketing-pm para organizar la campaña y salida a mercado."},
    {"id": "role-growth-seo", "name": "Growth-SEO", "kind": "role", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "business-hub", "shirt": "#0f766e", "hair": "#1f2937", "skin": "#ffdbac", "accessory": "chart", "screen": "web", "quips": ["Auditando meta tags, JSON-LD y sitemap", "Instrumentando embudo AARRR real", "Diseñando test A/B sin dañar LCP"], "phases": [3, 5, 7], "tools": ["role-growth-seo"], "duty": "Growth & SEO técnico: OpenGraph, Schema JSON-LD, sitemap, embudos AARRR y A/B testing.", "prompt": "Aplica /role-growth-seo para optimizar SEO técnico y conversión."},
    {"id": "role-copywriter-brand", "name": "Copy-Brand", "kind": "role", "tier": "T0", "effort": "Bajo", "model": "Gemini 4 Hydrogen", "room": "business-hub", "shirt": "#7c2d12", "hair": "#4a3728", "skin": "#e0ac69", "accessory": "quill", "screen": "docs", "quips": ["Propuesta de valor clara sin humo IA", "Microcopy UX y correos de onboarding", "Voz coherente con BRAND-CONTEXT.md"], "phases": [5, 7], "tools": ["role-copywriter-brand"], "duty": "Copywriting y marca: landings, onboarding emails, release notes para clientes y microcopy.", "prompt": "Aplica /role-copywriter-brand para redactar copy alineado a la marca."},
    {"id": "role-sales-revops", "name": "Sales-RevOps", "kind": "role", "tier": "T1_fast", "effort": "Bajo-Medio", "model": "Gemini 4 Argon", "room": "business-hub", "shirt": "#1e3a8a", "hair": "#0f172a", "skin": "#c68642", "accessory": "clipboard", "screen": "kpi", "quips": ["Estructurando tiers de precio B2B", "Integrando CRM con webhooks seguros", "Midiendo LTV/CAC y payback real"], "phases": [3, 5, 7], "tools": ["role-sales-revops"], "duty": "Sales Ops & RevOps: propuestas B2B, pricing, CRM HubSpot/Salesforce y métricas LTV/CAC.", "prompt": "Aplica /role-sales-revops para definir pricing B2B y embudo comercial."},
    {"id": "role-customer-success", "name": "Cust-Success", "kind": "role", "tier": "T0", "effort": "Bajo", "model": "Gemini 4 Hydrogen", "room": "business-hub", "shirt": "#0d9488", "hair": "#5c3a21", "skin": "#ffdbac", "accessory": "headphones", "screen": "docs", "quips": ["Reduciendo tiempo a primer valor", "FAQs y SLAs P1..P4 actualizados", "Convirtiendo soporte en backlog real"], "phases": [6, 7], "tools": ["role-customer-success"], "duty": "Customer Success y soporte: FAQs, onboarding día-1, SLAs y retención/churn.", "prompt": "Aplica /role-customer-success para crear guías de onboarding y soporte."},
    {"id": "gtm-strategist", "name": "GTM-Strat", "kind": "subagent", "tier": "T2", "effort": "Alto", "model": "Gemini 4 Carbon", "room": "business-hub", "shirt": "#92400e", "hair": "#18181b", "skin": "#e0ac69", "accessory": "compass", "screen": "browser", "quips": ["Auditando GTM readiness antes de lanzar", "Tracking, SEO, legal y pricing alineados", "Veredicto PASS/HOLD basado en evidencia"], "phases": [1, 6, 7], "tools": ["read_file", "write_file", "run_command", "search_web", "manage_task"], "duty": "Estratega Go-To-Market: audita posicionamiento, pricing, SEO, analítica y salida a mercado.", "prompt": "Lanza el subagente gtm-strategist para auditar el lanzamiento comercial."},
    {"id": "business-analyst", "name": "Biz-Analyst", "kind": "subagent", "tier": "T1", "effort": "Medio", "model": "Gemini 4 Neon", "room": "business-hub", "shirt": "#155e75", "hair": "#334155", "skin": "#f1c27d", "accessory": "tablet", "screen": "diagram", "quips": ["Convirtiendo metas en KPIs medibles", "Diagramando procesos antes de spec.md", "Alineando negocio y arquitectura"], "phases": [1, 3], "tools": ["read_file", "write_file", "edit_file", "run_command", "search_web"], "duty": "Analista de negocio: redacta business case, KPIs, flujos de proceso y requisitos G1.", "prompt": "Lanza business-analyst para estructurar el caso de negocio antes del spec."},
    {"id": "role-legal-compliance", "name": "Legal-Tech", "kind": "role", "tier": "T2", "effort": "Alto", "model": "Gemini 4 Carbon", "room": "business-hub", "shirt": "#881337", "hair": "#111827", "skin": "#8d5524", "accessory": "shield", "screen": "sec", "quips": ["Revisando GDPR, LFPDPPP y ToS", "Auditando licencias OSS compatibles", "Siempre requiere revisión legal humana"], "phases": [2, 3, 6], "tools": ["role-legal-compliance"], "duty": "Legal Tech & Compliance: ToS, Privacidad GDPR/CCPA/LFPDPPP, licencias OSS y SOC2.", "prompt": "Aplica /role-legal-compliance para revisar privacidad, licencias y cumplimiento."},
    {"id": "role-finance-bizops", "name": "Fin-BizOps", "kind": "role", "tier": "T1_fast", "effort": "Bajo-Medio", "model": "Gemini 4 Argon", "room": "business-hub", "shirt": "#3f6212", "hair": "#27272a", "skin": "#f1c27d", "accessory": "chart", "screen": "finops", "quips": ["Calculando unit economics por usuario", "Midiendo margen bruto y break-even", "Conectando costo IA con presupuesto"], "phases": [1, 3, 7], "tools": ["role-finance-bizops"], "duty": "Finance & BizOps: presupuestos, unit economics, margen bruto, break-even y KPIs de ROI.", "prompt": "Aplica /role-finance-bizops para modelar costos, márgenes y ROI."},
]


def build_staff_profiles(
    agent_counts: dict[str, int],
    agent_actions: dict[str, list[dict[str, str]]] | None = None,
    agent_last_model: dict[str, str] | None = None,
    agent_last_effort: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    actions_map = agent_actions or {}
    models_map = agent_last_model or {}
    efforts_map = agent_last_effort or {}
    out: list[dict[str, Any]] = []
    for item in STAFF_DEFS:
        hist = list(reversed(actions_map.get(item["id"], [])[-5:]))
        last_act = hist[0]["summary"] if hist else ""
        last_mod = models_map.get(item["id"], "") or (hist[0].get("model", "") if hist else "")
        last_eff = efforts_map.get(item["id"], "") or (hist[0].get("effort", "") if hist else "") or item.get("effort", "Medio")
        out.append(
            {
                **item,
                "dispatches": agent_counts.get(item["id"], 0),
                "last_action": last_act,
                "last_model": last_mod,
                "last_effort": last_eff,
                "recent_actions": hist,
            }
        )
    return out
