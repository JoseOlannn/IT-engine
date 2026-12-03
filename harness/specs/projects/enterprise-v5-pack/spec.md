# Spec — enterprise-v5-pack

- **Fecha**: 2026-12-03
- **Plantilla**: `saas`
- **Estado**: Aprobado (G1–G7)
- **Criticidad**: `medium`

## Objetivo y Alcance
Evolucionar IT Engine Lab a **v5.0.0 Enterprise & Business Pack**: sumar 7 roles empresariales/marketing (`role-marketing-pm`, `role-growth-seo`, `role-copywriter-brand`, `role-sales-revops`, `role-customer-success`, `role-legal-compliance`, `role-finance-bizops`) + 2 subagentes (`gtm-strategist`, `business-analyst`), perfiles `--profile tech|business|enterprise`, plantilla de contexto de marca `harness/company/BRAND-CONTEXT.md`, plantillas GTM en CLI (`saas`, `gtm-launch`, `enterprise-app`) y el ala 3D **"Growth, Marketing y Negocio"** (**51** especialistas en **7** departamentos).

## Requerimientos Funcionales
- [x] **Pack Empresarial (`enterprise_pack_v5.py`):** 7 skills de rol (`<= 135` chars descripción), 2 subagentes (`gtm-strategist` en `pro`, `business-analyst` en `flash`) y plantilla `BRAND-CONTEXT.md`.
- [x] **Perfiles `--profile`:** `install_antigravity.py --into / --ide-into --profile tech|business|enterprise` ajusta skills/agentes y contexto de marca sin sobrecargar tokens.
- [x] **Enrutamiento y CLI:** `routing_engine.py`, `office_data.py` y `harness_cli.py start --template saas|gtm-launch|enterprise-app`.
- [x] **Oficina Virtual 3D v5.0:** ala `business-hub` con 4 escritorios (`26` total) y `51` `SEAT_SPOTS` sin solapamiento (`>= 1.1`) y Patio Jardín despejado.

## Criterios de Aceptación
- [x] `--check` (`14 pass, 0 warn, 0 fail`), `--test` (`231 passed, 0 failed`), `run_evals_offline.py` (`8/8 passed`), `benchmark_tokens.py` (`>= 55%` ahorro estático) y `critic` (`VERDICT: PASS`).
