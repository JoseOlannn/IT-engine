---
trigger: glob
description: "Containerfile/Dockerfile multi-stage builds, non-root users, and .dockerignore hygiene"
globs: "**/Dockerfile*, **/Containerfile*, **/docker-compose*.yml, **/docker-compose*.yaml, **/compose*.yml, **/compose*.yaml, **/.dockerignore"
---

# Docker / Podman rules

- Multi-stage builds; final stage on a slim or distroless base pinned by tag (and digest for
  production); `USER` non-root; `WORKDIR` set; no `curl | sh` in images.
- `.dockerignore` always present (`.git`, `.env*`, `venv/`, `node_modules/`, `__pycache__/`,
  `*.sqlite3`, secrets, state).
- Secrets never in `ENV`/`ARG` layers; use BuildKit `--mount=type=secret` at build time and
  runtime injection (env from a secret store, Docker/Compose secrets files).
- `HEALTHCHECK` in the image or `healthcheck:` in Compose; explicit `depends_on` with conditions.
- Build for the target platform (`--platform linux/amd64` vs `arm64`): mismatched architecture is
  a classic `ImagePullBackOff`/`exec format error` cause.
- Scan images (`trivy image`, `hadolint Dockerfile`) in CI; keep SBOM when the org requires it.
- Compose files: one per environment (`compose.yml` + `compose.override.yml`/`compose.prod.yml`),
  networks declared, volumes named, no host-mounted Docker socket unless justified by an ADR.
- Podman: prefer rootless; `podman-compose` differences noted in the README.
