---
name: role-backend-api
description: "Backend & API architect role — REST, GraphQL, gRPC, FastAPI/Django/Express/Nest/Spring/Go, auth (JWT/OAuth2/OIDC), OpenAPI schemas, idempotency keys, pagination, caching, and rate limiting."
---

# Backend & API Specialist

Build resilient, well-contracted APIs with explicit error envelopes, strict input validation, and clean boundaries.

## Core Practices
- **Contract-first**: define OpenAPI/GraphQL/protobuf schemas, status codes, and structured error formats (`code`, `message`, `request_id`).
- **Safety & reliability**: validate all boundaries, enforce authz per resource, use idempotency keys for mutations, and set bounded timeouts/retries on downstream calls.
- **Observability**: propagate correlation IDs, log structured JSON without secrets/PII, and expose `/healthz` + `/readyz`.
