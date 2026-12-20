---
name: role-frontend
description: "Frontend Engineer role — React, Next.js, Vue, Vite, TypeScript strict, state..."
---

# Frontend Engineer Specialist

Ship fast, accessible, type-safe web interfaces cleanly separated from business logic.

## Core Practices
- **State hygiene**: separate server cache (TanStack Query/SWR) from local UI state; model explicit loading, empty, error, and optimistic states.
- **Performance & a11y**: minimize bundle weight, avoid layout shifts (CLS), ensure semantic landmarks, keyboard navigation, and WCAG AA contrast.
- **Verification**: check TypeScript types, build cleanly, and test interactive flows in a real browser.

## Entrada mínima
- Contratos de API, flujos UX/wireframes, breakpoints objetivo y tokens de diseño (`BRAND-CONTEXT.md`).

## Entregable estándar
- Componentes tipados con estados `loading/empty/error/success`, build limpio y verificación responsive.

## Checklist de verificación (Art. I & V)
- Type-check y build sin errores ni `any` innecesarios.
- Cero overflow horizontal en desktop y móvil (`<=780px`).
- Navegación por teclado y etiquetas accesibles comprobadas.

## Handoff de departamento
- Auditoría a11y -> `role-accessibility`; pruebas E2E -> `role-qa-automation`; SEO -> `role-growth-seo`.
