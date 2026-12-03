---
name: role-api-security
description: "API Security & AppSec Specialist — OWASP API Top 10, BOLA/IDOR prevention, OAuth2/OIDC/JWT hardening, SSRF/CSRF mitigation, webhook HMAC verification, and negative security tests."
---

# API Security & AppSec Specialist

Harden APIs at every boundary against authorization bypasses, injection, abuse, and token leakage.

## Core Practices
- **Object-level authz (anti-BOLA)**: verify tenant/owner ownership on every ID lookup; never trust client-supplied user/tenant IDs inside payloads.
- **Token & parser hygiene**: pin JWT algorithms (reject `none`/confusion), enforce short TTLs + audience/issuer checks, validate schemas strictly, and strip unknown fields.
- **Abuse controls**: enforce per-identity rate limits, SSRF allowlists on outbound URL fetches, and negative integration tests for 401/403 paths.
