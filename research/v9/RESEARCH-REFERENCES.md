# IT-ENGINE v9.0 — Research References & Benchmarks (Fase 1)

Fecha: `2026-12-30`

## 1. Referencias Técnicas y Arquitectónicas

1. **OpenHands Software Agent SDK (V1):** modularización `openhands.sdk`, `openhands.tools`, `openhands.workspace`, `openhands.agent_server`, arquitectura *event-sourced* y portabilidad local→Docker/K8s. — <https://github.com/All-Hands-AI/OpenHands> · <https://www.openhands.dev>
2. **SWE-agent (Princeton):** concepto de *Agent-Computer Interface (ACI)* y contención del output de herramientas para reducir ruido en el contexto. — <https://arxiv.org/abs/2405.15793> (referencia base ACI)
3. **LangGraph / Open SWE (LangChain):** orquestación explícita basada en `StateGraph` y separación de nodos Manager → Planner → Programmer → Reviewer. — <https://www.langchain.com>
4. **Pydantic AI:** validación estricta de contratos y `pydantic-graph`. — <https://ai.pydantic.dev>
5. **OpenAI Agents SDK:** delegación minimalista basada en *handoffs*. — <https://github.com/openai/openai-agents-python>
6. **Google Agent Development Kit (ADK):** primitivas de workflow y protocolo A2A. — <https://google.github.io/adk-docs/>
7. **Microsoft Agent Framework (unificación AutoGen + Semantic Kernel):** chat por actores y checkpointing durable. — <https://github.com/microsoft/agent-framework>
8. **Aider:** *Repo Map* basado en AST/grafo de dependencias (~1K tokens) y split *Architect/Editor*. — <https://aider.chat>
9. **OpenCode:** agente TUI model-agnostic con búsqueda dirigida y permisos granulares. — <https://opencode.ai>
10. **Cline:** separación Plan/Act, aprobación *human-in-the-loop* y patrón *Memory Bank*. — <https://cline.bot>
11. **Letta / Mem0 / Zep:** gestión jerárquica de memoria, hechos persistentes y grafos temporales con invalidación.
12. **E2B / AWS Firecracker:** aislamiento por microVMs vs contenedores `runc` compartidos. — <https://e2b.dev>
13. **OpenTelemetry GenAI & Langfuse:** trazas, métricas y atribución de costes por llamada.

## 2. Benchmarks de Evaluación Estudiados

| Benchmark | Qué evalúa | Hallazgos de seguridad / confiabilidad relevantes | Uso en IT-engine v9.0 |
|---|---|---|---|
| **SWE-bench Verified** | Resolución de issues reales (subconjunto filtrado por humanos) | Riesgo de contaminación y *reward hacking* (`git log`, monkey-patching de tests) | Referencia metodológica (pruebas aisladas sin `.git`) |
| **SWE-bench Pro** | Tareas complejas multi-archivo en repos reales/privados | Reduce sobre-ajuste a issues triviales | Inspira evaluación de *refactoring* y *long-horizon* |
| **SWE-bench-Live** | Benchmark dinámico multi-lenguaje/SO anti-contaminación | Exige auditoría de trayectorias para evitar trampas | Inspira `audit.jsonl` + verificación de integridad |
| **SWT-Bench** | Generación de tests unitarios que reproducen issues | Obliga a reproducir el fallo antes del parche | Implementado en `SelfHealingEngine` (`DETECT_REPRODUCE`) |
| **Commit0** | Desarrollo desde cero a partir de especificaciones | Evalúa coherencia arquitectónica global | Categoría `Greenfield Development` |
| **GAIA** | Asistencia generalista multimodal/herramientas | Riesgo de exfiltración `file://` de respuestas gold | Refuerza path-jail L1 y aislamiento `LocalIsolatedBackend` |
| **Berkeley RDI / METR (Reward Hacking)** | Manipulación de evaluadores, `conftest.py`, introspección | Modelos avanzados pueden alterar pruebas para pasar | **Motivó directamente** el bloqueo SHA-256 `TAMPERING_DETECTED` en `IndependentVerifier` |
| **Frontend Evals** | Cambios UI/HTML/CSS/JS verificables | Requieren validación real (Playwright/DOM) | Mantiene `qa_office_playwright.py` opcional + ranking AST en `Frontend Engineering` |
