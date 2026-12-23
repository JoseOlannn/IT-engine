# Guía Rápida — IT Engine Lab v8.2.0 Enterprise (Linux · Windows · macOS)

No necesitas aprender decenas de comandos para usar todo el sistema. Aquí tienes el camino más rápido para aprovechar los **56 especialistas** (Ingeniería + Dirección CTO + Pre-Sales/RFP + Red Team + MLOps + Marketing/GTM + Ventas + Legal + Finanzas), los **niveles de esfuerzo adaptativo Gemini 4** y la **Oficina Virtual**.

---

## Opción A — Desde el chat de Antigravity (lo más fácil)

1. Abre la carpeta de tu proyecto en **Antigravity** (`Open Folder`).
2. Abre un chat nuevo y pega una de estas frases:

| Quiero... | Pega esto en el chat |
|---|---|
| **Que me guíen paso a paso** | `/quickstart` |
| **Hacer un módulo o app completa** | `/protocol start mi-app "Quiero un sistema de pedidos con usuarios"` |
| **Crear proyecto empresarial o técnico (0 tokens)** | `python scripts/harness_cli.py start mi-saas --template saas "Plataforma B2B"` (`saas\|gtm-launch\|enterprise-app\|api\|web\|data\|iac`) |
| **Campaña Go-To-Market / Marketing** | `Usa /role-marketing-pm y /role-growth-seo con harness/company/BRAND-CONTEXT.md` |
| **Reiniciar por completo el proyecto (Fase 1, G1..G7 pendientes)** | `python scripts/harness_cli.py reset` |
| **Diseñar arquitectura o trade-offs** | `Usa el subagente architect para proponer la arquitectura del sistema` |
| **Mejorar diseño y componentes UI** | `Usa /role-ux-ui y /role-frontend para la interfaz` |
| **Desarrollar apps móviles** | `Usa /role-mobile para configurar la app en Kotlin/Compose o Flutter` |
| **Optimizar costes cloud / FinOps** | `Usa /role-cloud-finops para revisar presupuestos y rightsizing` |
| **Encontrar un bug difícil (causa raíz)** | `Usa el subagente debugger para aislar la causa raíz del error` |
| **Auditar madurez `/80`, cambiar modo o gestionar instintos** | Ejecuta `python scripts/harness_cli.py audit`, `mode review|dev|research`, `hook-profile strict|standard|minimal`, `instinct status` o `checkpoint create <nombre>` |
| **Comprobar salud, drift, compuertas `G1-G7`, tokens y FinOps USD** | Ejecuta `python scripts/harness_cli.py health`, `drift --fix`, `gate check --strict`, `token-audit`, `handoff`, `projects`, `replay` y `map` (o `it-engine ...` tras `python scripts/install_antigravity.py --install-cli` en Linux/Windows/macOS) |
| **Ver la Oficina Virtual en Vivo** | Haz clic en `EN VIVO` en el panel `IT Engine Office` (Antigravity IDE) o ejecuta `python scripts/harness_cli.py office --serve --open` (rotación 3D, zoom `+`/`-`, `WASD` rotado, Modo Enfoque, Auto-Sala y Vista Dual) |

---

## Opción B — Usando el asistente interactivo en terminal (`wizard`)

Si prefieres un menú guiado en español:

```powershell
python scripts/harness_cli.py wizard
```

Desde ese menú puedes con un número:
- **[1]** Iniciar un proyecto SDD nuevo en `harness/specs/projects/<slug>/` sin gastar tokens (reinicia automáticamente `G1..G7`; admite `--template` desde CLI).
- **[2]** Abrir la Oficina Virtual en el navegador (`--serve --open`) con Modo Enfoque, Auto-Sala y Vista Dual.
- **[3]** Instalar IT Engine Lab completo en otro repositorio (`--ide-into` o `--into` con `--profile lean|tech|business|enterprise` y `--no-duplicate` / `dedup`).
- **[4]** Revisar salud (`--check`) y reporte FinOps de tokens Gemini 4 por niveles de esfuerzo adaptativo.
- **[5]** Ver frases listas para copiar y pegar directamente en el chat de Antigravity.
- **[6]** Ejecutar diagnóstico integral (`gate check`, `budget` FinOps y `map` de código).
